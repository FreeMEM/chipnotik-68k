#!/usr/bin/env python3
"""Maneja la ventana de Chipnotik con el ratón y el teclado, en un Amiga emulado, y mira que haga lo que se le pide.

    pruebas/ventana.py Chipnotik [mui mui32] [--fotos CARPETA]

Cada cosa se hace en la ventana y se comprueba por ARexx. Los sitios donde se pulsa son los de la ventana recién abierta
en una pantalla de 640x256 con la letra del sistema. Pide DASH y las variables de pruebas/amiga.py.
"""

import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import amiga
from hace_mod import azar
from mando import corta

AQUI = Path(__file__).resolve().parent.parent
ANTERIOR, TOCA, PARA, SIGUIENTE = "@CLIC 59 79", "@CLIC 158 79", "@CLIC 257 79", "@CLIC 357 79"
ANADE, QUITA, VACIA, REPITE = "@CLIC 69 207", "@CLIC 156 207", "@MENU 1 6", "@CLIC 489 207"
CIERRA = "@CLIC 7 5"


def linea(n):
    return f"60 {110 + 13 * n}"


# Lo que se hace, y lo que tiene que contestar después.
MANDOS = [
    (["GETSTATE", "GETPOS"], ["[STOPPED]", "[0 0 0 0 0]"]),
    ([TOCA, "GETSTATE", SIGUIENTE, "GETSTATE", PARA, QUITA, VACIA, "GETSTATE"], ["[STOPPED]"] * 3),
    (["ADD uno.mod", "ADD dos.mod", "ADD tres.mod", "GETTITLE", "GETSTATE"], ["[1]", "[2]", "[3]", "[azar 11]", "[PLAYING]"]),
    ([TOCA, "GETSTATE", TOCA, "GETSTATE", "@TECLA t", "GETSTATE", "@TECLA t", "GETSTATE"],
     ["[PAUSED]", "[PLAYING]", "[PAUSED]", "[PLAYING]"]),
    ([SIGUIENTE, "GETTITLE", SIGUIENTE, "GETTITLE", SIGUIENTE, "GETTITLE", ANTERIOR, "GETTITLE"],
     ["[azar 12]", "[azar 13]", "[azar 13]", "[azar 12]"]),
    ([f"@DOBLE {linea(1)}", "GETTITLE", f"@DOBLE {linea(3)}", "GETTITLE", PARA, "GETSTATE", TOCA, "GETSTATE"],
     ["[azar 11]", "[azar 13]", "[STOPPED]", "[PLAYING]"]),
    # Quitar una que no suena, y la que suena.
    ([f"@CLIC {linea(2)}", QUITA, "GETPOS", "GETTITLE", f"@DOBLE {linea(1)}", "GETTITLE", QUITA, "GETPOS", "GETTITLE", "GETSTATE"],
     ["^\\[2 2 ", "[azar 13]", "[azar 11]", "^\\[1 1 ", "[azar 13]", "[PLAYING]"]),
    ([VACIA, "GETPOS", "GETSTATE"], ["[0 0 0 0 0]", "[STOPPED]"]),
    # Al acabar la lista se para; con Repetir, vuelve a empezar.
    (["ADD corta.mod", "@ESPERA 200", "GETSTATE", REPITE, TOCA, "@ESPERA 200", "GETSTATE", "ADD corta.mod", "@ESPERA 400", "GETSTATE",
      REPITE, "@ESPERA 300", "GETSTATE"],
     ["[1]", "[STOPPED]", "[PLAYING]", "[2]", "[PLAYING]", "[STOPPED]"]),
]
MENUS = [
    (["OPEN corta.mod", "ADD uno.mod", "@MENU 0 3", "@HAY Acerca"], ["[corta]", "[2]", "true"]),
    # Con esa otra ventana abierta, la música sigue pasando de canción.
    (["@ESPERA 200", "GETTITLE", "@RAW 69", "@ESPERA 20", "@HAY Acerca", "GETSTATE"], ["[azar 11]", "false", "[PLAYING]"]),
    (["@MENU 1 0", "GETSTATE", "@MENU 1 0", "GETSTATE", "@MENU 1 1", "GETSTATE"], ["[PAUSED]", "[PLAYING]", "[STOPPED]"]),
    (["@MENU 0 4", "@HAY Chipnotik", "PLAY", "GETSTATE", "SHOW", "@ESPERA 50", "@HAY Chipnotik", TOCA, "GETSTATE"],
     ["false", "[]", "[PLAYING]", "[]", "true", "[PAUSED]"]),
    (["HIDE", "@ESPERA 30", "@HAY Chipnotik", "SHOW", "@ESPERA 50", "@HAY Chipnotik"], ["[]", "false", "[]", "true"]),
    # El diálogo: cancelar, y elegir escribiendo el nombre.
    ([ANADE, "@ESPERA 50", "@ACTIVA", "@ENCIMA 7 5", "@ESPERA 30", "@HAY Elige", "GETPOS"], ["Elige una", "false", "^\\[2 2 "]),
    (["ADD musica", "GETPOS"], ["[5]", "^\\[2 5 "]),
    (["OPEN musica", "GETFILE", "NEXT", "GETFILE", "NEXT", "GETFILE", "NEXT"],
     ["[azar 21]", "[musica/mod.uno]", "[azar 22]", "[musica/dentro/dos.mod]", "[azar 23]", "[musica/dentro/mas/MOD.tres]", "[]"]),
    (["OPEN musica/nada", "GETERROR", "GETTITLE"], ["[]", "[musica/nada: no hay ninguna canción que se sepa tocar]", "[azar 23]"]),
    (["VERSION", "ADD nada.mod"], ["^\\[Chipnotik ", "[]"]),
]
# La ventana de preferencias, que sale centrada: sus sitios se cuentan desde ella.
PREFS = ["@MENU 0 1", "@ESPERA 50"]
FILTRO, ESCUCHAS, CAJON, DIBUJO, COMO_ICONO = "@ENCIMA 201 48", "@ENCIMA 25 115", "@ENCIMA 350 137", "@ENCIMA 25 181", "@ENCIMA 25 201"
GUARDA, USA, CANCELA = "@ENCIMA 79 228", "@ENCIMA 218 228", "@ENCIMA 358 228"


def lee(*ajustes, donde="ENVARC"):
    return [f"@LEE {donde}:Chipnotik.{x}" for x in ajustes]


ELIGE = [
    # Usar: el filtro cambia ya, pero no queda guardado.
    (["ADD uno.mod", *PREFS, "@HAY Preferencias", FILTRO, USA, "@HAY Preferencias", "@FILTRO", *lee("filtro", donde="ENV"), *lee("filtro")],
     ["[1]", "true", "false", "false", "[quitado]", "[]"]),
    ([*PREFS, FILTRO, ESCUCHAS, DIBUJO, GUARDA, "@ESPERA 20", "@FILTRO", *lee("filtro", "escuchas", "dibujo", "icono", "sigue", "cajon"), "GETSTATE"],
     ["true", "[puesto]", "[no]", "[no]", "[]", "[]", "[]", "[PLAYING]"]),
    ([*PREFS, DIBUJO, CANCELA, "@HAY Preferencias", *lee("dibujo", donde="ENV")], ["false", "[no]"]),
    # Un cajón que no lo es: la ventana sigue ahí y no se guarda nada.
    ([*PREFS, CAJON, "@ESCRIBE x", USA, "@HAY Preferencias", *lee("cajon", donde="ENV"), CANCELA], ["true", "[]"]),
    ([*PREFS, DIBUJO, COMO_ICONO, GUARDA, *lee("dibujo", "icono"), "@HAY Chipnotik"], ["[]", "[si]", "true"]),
]
# Y la siguiente vez que se abre, escondida y con el filtro puesto.
LUEGO = [(["GETSTATE", "@ESPERA 100", "@HAY Chipnotik", "@FILTRO", "SHOW", "@ESPERA 150", "@HAY Chipnotik"], ["[PLAYING]", "false", "true", "[]", "true"])]


def pide(*ordenes):
    trozos, va = [], []
    for o in ordenes:
        va.append(o)
        if len("|".join(va)) > 180:
            trozos.append(va)
            va = []
    return [f'{AQUI / "build/pide"} CHIPNOTIK "{"|".join(t)}"' for t in trozos + [va] if t]


def mira(salida, pasos):
    """Una línea por respuesta esperada, en orden."""
    lineas = [x for x in salida.splitlines() if " -> " in x]
    esperadas = [e for _, es in pasos for e in es]
    pedidas = [o for os_, _ in pasos for o in os_ if not o.startswith("@") or o.startswith(("@HAY", "@ACTIVA", "@FILTRO", "@LEE"))]
    mal = [] if len(lineas) == len(esperadas) else [f"contestó {len(lineas)} de {len(esperadas)}"]
    mal += [x for x in salida.splitlines() if " -> " not in x and x]
    for x, o, e in zip(lineas, pedidas, esperadas):
        r = re.sub(r" \d+$", "", x.partition(" -> ")[2]) if not o.startswith("@") else x.partition(" -> ")[2]
        r = r.partition(" ")[2] if not o.startswith("@") else r
        if not (re.match(e[1:], r) if e.startswith("^") else r.startswith(e)):
            mal.append(f"{x}: esperaba {e}")
    return mal


def mandos(programa, maquina, d, fotos):
    tijera = AQUI / "build/corta"
    ordenes = pide("@PUERTO", "@VENTANA", "@ESPERA 25", *(o for os_, _ in MANDOS for o in os_))
    r = amiga.corre([*ordenes, str(AQUI / "build/canales"), f"{tijera} 5"], [d / x for x in ("uno.mod", "dos.mod", "tres.mod", "corta.mod")],
                    maquina, tope=110, fondo=[str(programa)], foto=[(30.0, f"{fotos}/{maquina}-mandos.png")] if fotos else None)
    mal = ["no acabó"] if any(x.timed_out for x in r) else []
    mal += mira("".join(x.output or "" for x in r[:len(ordenes)]), MANDOS)
    if r[-2].output != "canales libres\n":
        mal.append(f"parado, no suelta los canales: {r[-2].output!r}")
    if "cortado" not in (r[-1].output or ""):
        mal.append(f"Ctrl-C: {r[-1].output!r}")
    return mal


def menus(programa, maquina, d, fotos):
    ordenes = pide("@PUERTO", "@VENTANA", "@ESPERA 25", *(o for os_, _ in MENUS for o in os_))
    r = amiga.corre([*ordenes, f"{programa}", *pide(CIERRA, "@ESPERA 50", "GETSTATE")],
                    [d / x for x in ("uno.mod", "corta.mod", "musica")], maquina, tope=110, fondo=[str(programa)],
                    foto=[(20.0, f"{fotos}/{maquina}-menus.png")] if fotos else None)
    mal = ["no acabó"] if any(x.timed_out for x in r) else []
    mal += mira("".join(x.output or "" for x in r[:len(ordenes)]), MENUS)
    if r[-2].rc != 0 or r[-2].output:
        mal.append(f"la segunda copia: {r[-2].rc} {r[-2].output!r}")
    if "GETSTATE -> -1 " not in (r[-1].output or ""):
        mal.append(f"al cerrar la ventana: {r[-1].output!r}")
    return mal


def memoria(programa, maquina, d, fotos):
    """Abrir, tocar y cerrar tres veces no puede perder más memoria que abrir una ventana de MUI con lo mismo dentro."""
    mide = f"{AQUI / 'build/corta'} 40 no"
    veces = [mide]
    for _ in range(3):
        veces += [f"{AQUI / 'build/lanza'} {programa.name} uno.mod dos.mod",
                  *pide("@PUERTO", "@ESPERA 250", SIGUIENTE, "GETTITLE", "QUIT", "@ESPERA 50"), mide]
    for _ in range(3):
        veces += [str(AQUI / "build/muisolo"), mide]
    r = amiga.corre(veces, [d / "uno.mod", d / "dos.mod", programa], maquina, tope=110)
    mal = ["no acabó"] if any(x.timed_out for x in r) else []
    if sum("[azar 12]" in (x.output or "") for x in r) != 3:
        mal.append(repr([x.output for x in r]))
    libres = [int(m[1]) for x in r for m in [re.search(r"total (\d+)", x.output or "")] if m]
    falta = [a - b for a, b in zip(libres, libres[1:])]
    # La primera de cada una deja en memoria librerías y clases.
    if len(falta) != 6 or max(falta[1:3]) > max(falta[4:6]):
        mal.append(f"falta memoria: {falta[:3]}, y con solo MUI {falta[3:]}")
    return mal


def preferencias(programa, maquina, d, fotos):
    def pasos(que, *antes):
        return pide("@PUERTO", *antes, *(o for os_, _ in que for o in os_), "QUIT", "@ESPERA 100")
    uno, otro = pasos(ELIGE, "@VENTANA"), pasos(LUEGO)
    # Guardar escribe en ENVARC:, que solo está puesto en el sistema de la web.
    r = amiga.corre([*uno, f"{AQUI / 'build/lanza'} {programa.name} uno.mod", *otro], [d / "uno.mod", programa], "muissl", tope=100,
                    fondo=[str(programa)], foto=[(14.0, f"{fotos}/{maquina}-prefs.png")] if fotos else None)
    mal = ["no acabó"] if any(x.timed_out for x in r) else []
    mal += mira("".join(x.output or "" for x in r[:len(uno)]), [*ELIGE, (["QUIT"], ["[]"])])
    return mal + mira("".join(x.output or "" for x in r[-len(otro):]), [*LUEGO, (["QUIT"], ["[]"])])


def icono(programa, maquina, d, fotos):
    """El icono del disco del que arranca, arrastrado hasta la ventana: mete todo lo que lleva, y lo toca."""
    pasos = [(["@ICONO DH0", "@ESPERA 150", "GETSTATE", "GETPOS"], ["[PLAYING]", "^\\[1 4 "])]
    r = amiga.corre(pide("@PUERTO", "@VENTANA", "@ESPERA 50", *pasos[0][0], "QUIT"), [d / x for x in ("uno.mod", "musica")], maquina,
                    tope=80, fondo=[str(programa)], foto=[(25.0, f"{fotos}/{maquina}-icono.png")] if fotos else None)
    return mira("".join(x.output or "" for x in r), [*pasos, (["QUIT"], ["[]"])])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa")
    ap.add_argument("maquinas", nargs="*")
    ap.add_argument("--fotos")
    ap.add_argument("--solo", help="mandos, menus, preferencias, memoria o icono")
    ar = ap.parse_args()
    programa = Path(ar.programa).resolve()
    for h in ("pide", "canales", "corta", "lanza", "muisolo"):
        subprocess.run([Path(os.environ["DASH"]) / "dash", AQUI / f"pruebas/{h}.dash", "-o", AQUI / f"build/{h}"], check=True)
    fallos = 0
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        for i, x in enumerate(("uno.mod", "dos.mod", "tres.mod")):
            (d / x).write_bytes(azar(11 + i, 6))
        (d / "corta.mod").write_bytes(corta())
        (d / "musica/dentro/mas").mkdir(parents=True)
        (d / "musica/nada").mkdir()
        (d / "musica/mod.uno").write_bytes(azar(21, 6))
        (d / "musica/mod.uno.info").write_bytes(b"no es un modulo")
        (d / "musica/leeme.txt").write_bytes(b"no es un modulo")
        (d / "musica/dentro/dos.mod").write_bytes(azar(22, 6))
        (d / "musica/dentro/mas/MOD.tres").write_bytes(azar(23, 6))
        casos = [(f.__name__, programa, m, d, ar.fotos) for m in ar.maquinas or ("mui", "mui32")
                 for f in (mandos, menus, preferencias, memoria, icono) if (f is not icono or m == "mui32") and (f is not preferencias or m == "mui") and ar.solo in (None, f.__name__)]
        with concurrent.futures.ProcessPoolExecutor(max_workers=len(casos)) as grupo:
            for caso, mal in zip(casos, grupo.map(_uno, casos)):
                print(f"{'MAL ' if mal else 'bien'} {caso[2]}: {caso[0]}")
                for x in mal:
                    print("     " + x)
                fallos += bool(mal)
    return 1 if fallos else 0


def _uno(caso):
    return globals()[caso[0]](*caso[1:])


if __name__ == "__main__":
    sys.exit(main())
