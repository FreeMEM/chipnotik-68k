#!/usr/bin/env python3
"""Compara nota a nota los motores de Dash con los de Chipnotik: ProTracker, OctaMED, AHX, SoundFX y Future Composer.

    pruebas/compara.py cancion.mod [carpeta ...] [--detalle N] [--amiga]

De cada módulo saca lo que los dos motores hacen en cada tic (pruebas/traza.dash y pruebas/traza_mod.pacto) y dice en
qué se separan: tempo, fin, filtro, periodo, volumen, qué nota empieza y desde qué byte. Con --amiga, compara el motor de
Dash compilado para el Amiga, en uno emulado (pruebas/amiga.py), con el mismo motor en el PC, por sus sumas de control.

DASH, CHIPNOTIK y PACTO dicen dónde están el repositorio de Dash, el de Chipnotik y el compilador de Pacto.
"""

import argparse
import collections
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
OBRA = AQUI / "build"
try:
    DASH, CHIPNOTIK = Path(os.environ["DASH"]), Path(os.environ["CHIPNOTIK"])
except KeyError as falta:
    sys.exit(f"falta la variable {falta}: el repositorio de Dash (DASH) y el de Chipnotik (CHIPNOTIK)")
PACTO = os.environ.get("PACTO", "pacto")


def mas_nuevo(sale: Path, *entran: Path) -> bool:
    return sale.exists() and all(e.stat().st_mtime <= sale.stat().st_mtime for e in entran)


# En lo que Chipnotik no hace lo que ProTracker, se compara con Chipnotik corregido (salvo con --tal-cual): fichero, lo
# que pone y lo que debería.
CORRIGE = [
    # Deslizar hacia una nota (3xx, 5xx) no la vuelve a empezar, aunque la muestra de antes ya se hubiera acabado.
    ("musica/motor_xm.pacto", "if desliza and v.activa and c.periodo > 0 {",
     "if desliza and (v.activa or m.es_mod or m.es_med) and c.periodo > 0 {"),
    # Un arpegio desde más arriba de la última nota de la tabla no hace nada.
    ("musica/motor_xm.pacto", "if arp != 0 { hz =", "if arp != 0 and not m.es_mod { hz ="),
    # Esto no es que esté mal: los filtros de los AHX, con los enteros que se usan aquí, para que las ondas salgan iguales.
    ("musica/ahx.pacto", "let q = (25 + f * 9).to_f64() * 0.0125;", "let q: I32 = ((25 + f * 9) * 256 + 2) / 5;"),
    ("musica/ahx.pacto", "let mut medio = 0.0;", "let mut medio: I32 = 0;"),
    ("musica/ahx.pacto", "let mut bajo = 0.0;", "let mut bajo: I32 = 0;"),
    ("musica/ahx.pacto", "let alto = tope_f(base[en + i].to_f64() - medio - bajo);",
     "let muestra: I32 = base[en + i];\n                    let alto = tope(muestra * 256 - medio - bajo, -32768, 32512);"),
    ("musica/ahx.pacto", "medio = tope_f(medio + alto * q);", "medio = tope(medio + ((alto * q + 2048) >> 12), -32768, 32512);"),
    ("musica/ahx.pacto", "bajo = tope_f(bajo + medio * q);", "bajo = tope(bajo + ((medio * q + 2048) >> 12), -32768, 32512);"),
    ("musica/ahx.pacto", "bajas.push(bajo.to_i64()); altas.push(alto.to_i64());", "bajas.push(bajo >> 8); altas.push(alto >> 8);"),
]


FORMATOS = ("ahx", "thx", "sfx", "fc", "fc13", "fc14", "smod", "mod", "med", "mmd0", "mmd1", "mmd2", "mmd3")


def construye(tal_cual: bool) -> None:
    OBRA.mkdir(exist_ok=True)
    fuentes = [AQUI / "pruebas/traza.dash", *(AQUI / "musica").glob("*.dash")]
    for sale, opciones in ((OBRA / "traza", ["--linux", "--x64"]), (OBRA / "traza68k", ["--gcc"])):
        if not mas_nuevo(sale, *fuentes):
            subprocess.run([DASH / "dash", *opciones, AQUI / "pruebas/traza.dash", "-o", sale], check=True,
                           stdout=subprocess.DEVNULL)
    ref = OBRA / ("ref_tal_cual" if tal_cual else "ref")
    fuente = AQUI / "pruebas/traza_mod.pacto"
    if not mas_nuevo(ref / "traza_mod", fuente, Path(__file__), *(CHIPNOTIK / "musica").glob("m[eo]*.pacto"), CHIPNOTIK / "musica/ahx.pacto", CHIPNOTIK / "musica/fc.pacto", CHIPNOTIK / "musica/primos.pacto", CHIPNOTIK / "musica/voces.pacto"):
        shutil.rmtree(ref, ignore_errors=True)
        for d in ("musica", "maquinas", "comun", "bibliotecas"):
            shutil.copytree(CHIPNOTIK / d, ref / d)
        shutil.copy(CHIPNOTIK / "pacto.toml", ref)
        for f, pone, debe in [] if tal_cual else CORRIGE:
            texto = (ref / f).read_text()
            if pone not in texto:
                sys.exit(f"{f} de Chipnotik ha cambiado: revisa CORRIGE en compara.py")
            (ref / f).write_text(texto.replace(pone, debe))
        (ref / "pruebas").mkdir()
        shutil.copy(fuente, ref / "pruebas")
        subprocess.run([PACTO, "build", "pruebas/traza_mod.pacto", "-o", "traza_mod"], cwd=ref, check=True)


def muestras(ruta: Path):
    """Dónde empieza cada muestra desde la primera, y sus bytes (de 1 a 31, o a 15), leídos otra vez aquí. Las que tienen
    el bucle en el principio y no llega al final salen con 0 bytes: ahí Dash toca la muestra entera la primera vez, como
    ProTracker, y Chipnotik no."""
    d = ruta.read_bytes()
    firma = d[1080:1084]
    n = 31 if any(firma == f for f in (b"M.K.", b"M!K!", b"M&K!", b"N.T.", b"FLT4", b"NSMS", b"LARD", b"PATT")) \
        or firma[1:] == b"CHN" or firma[:3] == b"TDZ" else 15
    canales = firma[0] - 48 if firma[1:] == b"CHN" else firma[3] - 48 if firma[:3] == b"TDZ" else 4
    cab = 20 + n * 30
    ordenes = d[cab + 2:cab + 130]
    quedan = len(d) - (cab + 130 + (4 if n == 31 else 0)) - (max(ordenes if n == 31 else ordenes[:d[cab]]) + 1) * 256 * canales
    va, r = 0, {}
    for i in range(n):
        largo, _, ini, bucle = (int.from_bytes(d[42 + i * 30 + k:44 + i * 30 + k], "big") * 2 for k in (0, 2, 4, 6))
        largo = max(0, min(largo, quedan - va) & ~1)
        r[i + 1] = (va, 0 if ini == 0 and 2 < bucle < largo else largo)
        va += largo
    return r


def lee(linea: str, de_dash: bool):
    trozos = linea.split("|")
    cab = tuple(int(x) for x in trozos[0][2:].split())
    voces = []
    for t in trozos[1:]:
        p = t.split()
        nota = next((tuple(int(x) for x in q[1:].split(",")) for q in p if q[0] == "n"), None)
        suena = None if de_dash else p[2] == "1"
        detras = next((tuple(int(x) for x in q[1:].split(",")) for q in p if q[0] == "b"), None) if de_dash else None
        voces.append((int(p[0]), int(p[1]), suena, nota, detras[1] * 2 if detras and detras[1] > 1 else 0))
    return cab, voces


def compara_ahx(mia: list, suya: list, detalle: int):
    """Como compara(), para los AHX: el periodo, el volumen y ocho bytes de la onda de cada voz."""
    fallos = collections.Counter()
    # Chipnotik da por acabada la canción al empezar la última fila cuando esta vuelve atrás; aquí se oye entera.
    if not 0 <= len(mia) - len(suya) <= 256 and len(suya) < 30000:
        fallos["dura"] += 1
    for t, (a, b) in enumerate(zip(mia, suya)):
        clases = []
        va, vb = a.split("|"), b.split("|")
        if va[0].split()[1] != vb[0].split()[1]:
            clases.append("tempo")
        for c, (x, y) in enumerate(zip(va[1:], vb[1:])):
            p, q = x.split(), y.split()
            if p[0] != q[0]:
                clases.append(f"periodo c{c + 1}")
            if p[1] != q[1]:
                clases.append(f"volumen c{c + 1}")
            if p[-1] != q[-1]:
                clases.append(f"onda c{c + 1}")
        for clase in clases:
            fallos[clase.split(" c")[0]] += 1
        if clases and detalle > 0:
            detalle -= 1
            print(f"    tic {t}: {', '.join(clases)}\n      Dash      {a}\n      Chipnotik {b}")
    return fallos, min(len(mia), len(suya)), 0


def compara_fc(mia: list, suya: list, detalle: int):
    """Como compara(), para los Future Composer: el periodo, el volumen, si suena, lo que empieza y lo que va detrás."""
    fallos = collections.Counter()
    notas = 0
    if len(mia) != len(suya):
        fallos["dura"] += 1
    # De cada voz, si suena y lo que va detrás: aquí solo se escribe cuando cambia.
    suena, detras = [False] * 4, [(0, 0)] * 4
    for t, (a, b) in enumerate(zip(mia, suya)):
        clases = []
        va, vb = a.split("|"), b.split("|")
        if va[0].split()[1:] != vb[0].split()[1:]:
            clases.append("tempo o fin")
        for c, (x, y) in enumerate(zip(va[1:], vb[1:])):
            p, q = x.split(), y.split()
            empieza = None
            for w in p[2:]:
                donde, palabras, suma = (int(n) for n in w[1:].split(","))
                if w[0] == "n":
                    suena[c] = palabras > 1
                    empieza = f"n{palabras * 2},{suma}" if suena[c] else None
                else:
                    detras[c] = (palabras * 2, suma) if palabras > 1 else (0, 0)
            suyo = next((w for w in q if w[0] == "n"), None)
            notas += suyo is not None
            if suena[c] != (q[2] == "1"):
                clases.append(f"suena c{c + 1}")
            elif suena[c]:
                if p[:2] != q[:2]:
                    clases.append(f"periodo o volumen c{c + 1}")
                if f"b{detras[c][0]},{detras[c][1]}" != q[-1]:
                    clases.append(f"bucle c{c + 1}")
            if empieza != suyo:
                clases.append(f"principio c{c + 1}")
        for clase in clases:
            fallos[clase.split(" c")[0]] += 1
        if clases and detalle > 0:
            detalle -= 1
            print(f"    tic {t}: {', '.join(clases)}\n      Dash      {a}\n      Chipnotik {b}")
    return fallos, min(len(mia), len(suya)), notas


def compara(ruta: Path, mia: list, suya: list, detalle: int):
    """Las diferencias por clase, y cuántos tics y notas se han mirado."""
    if ruta.read_bytes()[:3] == b"THX":
        return compara_ahx(mia, suya, detalle)
    if ruta.read_bytes()[:4] in (b"FC14", b"SMOD"):
        return compara_fc(mia, suya, detalle)
    d = ruta.read_bytes()
    es_med, es_sfx = d[:3] == b"MMD", d[60:64] == b"SONG" or d[124:128] == b"SO31"
    es_mod = not es_med and not es_sfx
    donde = muestras(ruta) if es_mod else {}
    fallos = collections.Counter()
    notas = 0
    if len(mia) != len(suya):
        fallos["dura"] += 1
        if detalle:
            print(f"    dura {len(mia)} tics, y en Chipnotik {len(suya)}")
    for t, (a, b) in enumerate(zip(mia, suya)):
        (ca, va), (cb, vb) = lee(a, True), lee(b, False)
        clases = []
        for i, clase in enumerate(("tempo", "fin", "filtro")):
            # Los pulsos van por 256: el redondeo puede bailar en uno.
            if abs(ca[i] - cb[i]) > (clase == "tempo"):
                clases.append(clase)
        for c, (x, y) in enumerate(zip(va, vb)):
            periodo, vol, suena, nota, _ = y
            if abs(x[0] - periodo) > es_med and (suena or nota):
                clases.append(f"periodo c{c + 1}")
            if x[1] != vol and (suena or nota):
                clases.append(f"volumen c{c + 1}")
            if not es_mod:
                # Una muestra vacía empieza en Chipnotik y calla; aquí suena el silencio.
                de_ref = nota[2:] if nota and nota[2] > 1 else None
                mia_n = (x[3][1] * 2, x[4], x[3][2]) if x[3] and x[3][1] > 1 else None
                if de_ref or mia_n:
                    notas += 1
                    if not de_ref or not mia_n:
                        clases.append(f"{'sobra' if mia_n else 'falta'} nota c{c + 1}")
                    elif mia_n[0] == 131070 and de_ref[0] > 131070:
                        pass  # Paula no toca más de una vez, ni el OctaMED del Amiga.
                    elif abs(de_ref[0] - mia_n[0]) > 1 or abs(de_ref[1] - mia_n[1]) > 1:
                        clases.append(f"largo c{c + 1}")
                    elif de_ref[0] >= 64 and de_ref[2] != mia_n[2]:
                        clases.append(f"principio c{c + 1}")
            elif nota or x[3]:
                notas += 1
                if not nota or not x[3]:
                    clases.append(f"{'sobra' if x[3] else 'falta'} nota c{c + 1}")
                else:
                    base, largo = donde.get(nota[0], (0, 0))
                    if nota[1] < largo and largo > 2 and x[3][0] != base + nota[1]:
                        clases.append(f"principio c{c + 1}")
        for clase in clases:
            fallos[clase.split(" c")[0]] += 1
        if clases and detalle > 0:
            detalle -= 1
            print(f"    tic {t}: {', '.join(clases)}\n      Dash      {a}\n      Chipnotik {b}")
    return fallos, min(len(mia), len(suya)), notas


def dos_trazas(ruta: Path, tal_cual: bool):
    """Lo que escribe cada uno de ese módulo, por líneas."""
    ref = OBRA / ("ref_tal_cual" if tal_cual else "ref") / "traza_mod"
    mia, suya = (subprocess.run(orden, input=entra, capture_output=True, text=True, errors="replace").stdout.splitlines()
                 for orden, entra in (([OBRA / "traza", ruta], None), ([ref, "--root", ruta.parent], ruta.name + "\n\n")))
    return mia, suya


def en_el_amiga(rutas, maquina) -> int:
    """Todas en un solo arranque del Amiga emulado."""
    sys.path.insert(0, str(AQUI / "pruebas"))
    from amiga import corre
    with tempfile.TemporaryDirectory() as d:
        copias = [Path(d) / f"m{i}.mod" for i in range(len(rutas))]
        for r, c in zip(rutas, copias):
            shutil.copy(r, c)
        suyas = corre([f"{OBRA / 'traza68k'} {c.name} 30000 suma" for c in copias], copias, maquina, tope=150)
        mal = 0
        for r, c, s in zip(rutas, copias, suyas):
            pc = subprocess.run([OBRA / "traza", c, "30000", "suma"], capture_output=True, text=True).stdout.splitlines()
            amiga = (s.output or "").splitlines()
            if not pc or pc != amiga:
                mal += 1
                print(f"  MAL {r.name}: PC {pc}, Amiga {amiga}{' (no acabó)' if s.timed_out else ''}")
    print(f"{len(rutas) - mal} iguales en el PC y en el Amiga, {mal} distintos")
    return 1 if mal else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rutas", nargs="+", type=Path)
    ap.add_argument("--detalle", type=int, default=0, metavar="N", help="enseña las N primeras diferencias de cada uno")
    ap.add_argument("--amiga", nargs="?", const="a1200rapido", metavar="MÁQUINA")
    ap.add_argument("--tal-cual", action="store_true", help="con Chipnotik como está, sin las correcciones de CORRIGE")
    ar = ap.parse_args()
    construye(ar.tal_cual)
    rutas = []
    for r in ar.rutas:
        rutas += sorted(x for x in r.rglob("*") if x.is_file() and (x.suffix.lower()[1:] in FORMATOS or x.name.lower().split(".")[0] in FORMATOS)) \
            if r.is_dir() else [r]
    iguales = distintos = fuera = notas = tics = 0
    total = collections.Counter()
    if ar.amiga:
        return en_el_amiga(rutas, ar.amiga)
    with ThreadPoolExecutor(os.cpu_count()) as hilos:
        trazas = hilos.map(lambda r: dos_trazas(r.resolve(), ar.tal_cual), rutas)
    for r, (mia, suya) in zip(rutas, trazas):
        r = r.resolve()
        motivos = [next((x for x in s if x.startswith("ERROR")), "sin salida") for s in (mia, suya)]
        mia, suya = ([x for x in s if x.startswith("T ")] for s in (mia, suya))
        if not mia or not suya:
            fuera += 1
            quien = "ninguno lo abre" if not mia and not suya else "solo lo abre " + ("Dash" if mia else "Chipnotik")
            print(f"  -- {r.name}: {quien}: {motivos[1] if mia else motivos[0]}")
            continue
        fallos, t, n = compara(r, mia, suya, ar.detalle)
        tics += t
        notas += n
        if fallos:
            distintos += 1
            total.update(fallos.keys())
            print(f"  MAL {r.name}: {t} tics; {', '.join(f'{k} {v}' for k, v in fallos.most_common())}")
        else:
            iguales += 1
    print(f"{iguales} iguales, {distintos} distintos, {fuera} fuera; {tics} tics, {notas} notas")
    if total:
        print("módulos con cada diferencia: " + ", ".join(f"{k} {v}" for k, v in total.most_common()))
    return 1 if distintos else 0


if __name__ == "__main__":
    sys.exit(main())
