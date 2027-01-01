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
ANTERIOR, TOCA, PARA, SIGUIENTE = "@CLIC 22 79", "@CLIC 116 79", "@CLIC 210 79", "@CLIC 236 79"
ANADE, QUITA, VACIA, REPITE = "@CLIC 253 207", "@CLIC 325 207", "@MENU 3 11", "@CLIC 497 79"
CORAZON, A_LISTA, TODAS, NUEVA = "@CLIC 390 207", "@CLIC 427 207", "@CLIC 456 121", "@CLIC 114 207"
CIERRA = "@CLIC 7 5"


def linea(n):
    """Una fila de la derecha; la primera es la 1."""
    return f"340 {131 + 13 * n}"


def sitio(n):
    """Una fila de la izquierda: la cola es la 0, las favoritas la 1, En este Amiga la 2, y luego las listas."""
    return f"68 {123 + 13 * n}"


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
    (["OPEN corta.mod", "ADD uno.mod", "@MENU 0 4", "@HAY Acerca"], ["[corta]", "[2]", "true"]),
    # Con esa otra ventana abierta, la música sigue pasando de canción.
    (["@ESPERA 200", "GETTITLE", "@RAW 69", "@ESPERA 20", "@HAY Acerca", "GETSTATE"], ["[azar 11]", "false", "[PLAYING]"]),
    (["@MENU 1 0", "GETSTATE", "@MENU 1 0", "GETSTATE", "@MENU 1 1", "GETSTATE"], ["[PAUSED]", "[PLAYING]", "[STOPPED]"]),
    (["@MENU 0 5", "@HAY Chipnotik", "PLAY", "GETSTATE", "SHOW", "@ESPERA 50", "@HAY Chipnotik", TOCA, "GETSTATE"],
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
# Sus tres pestañas, que se quedan en la última que se vio, y lo que hay en cada una.
SONIDO, LA_WEB, PROGRAMA = ["@ENCIMA 80 28", "@ESPERA 25"], ["@ENCIMA 216 28", "@ESPERA 25"], ["@ENCIMA 355 28", "@ESPERA 25"]
FILTRO = "@ENCIMA 201 52"
SIGUE, ESCUCHAS, CAJON = "@ENCIMA 25 49", "@ENCIMA 25 69", "@ENCIMA 350 91"
DIBUJO, COMO_ICONO, NOVEDADES = "@ENCIMA 25 49", "@ENCIMA 25 69", "@ENCIMA 25 89"
GUARDA, USA, CANCELA = "@ENCIMA 79 124", "@ENCIMA 218 124", "@ENCIMA 358 124"


def lee(*ajustes, donde="ENVARC"):
    return [f"@LEE {donde}:Chipnotik.{x}" for x in ajustes]


ELIGE = [
    # Usar: el filtro cambia ya, pero no queda guardado.
    (["ADD uno.mod", *PREFS, "@HAY Preferencias", FILTRO, USA, "@HAY Preferencias", "@FILTRO", *lee("filtro", donde="ENV"), *lee("filtro")],
     ["[1]", "true", "false", "false", "[quitado]", "[]"]),
    ([*PREFS, FILTRO, *LA_WEB, ESCUCHAS, *PROGRAMA, DIBUJO, NOVEDADES, GUARDA, "@ESPERA 20", "@FILTRO",
      *lee("filtro", "escuchas", "dibujo", "novedades", "icono", "sigue", "cajon"), "GETSTATE"],
     ["true", "[puesto]", "[no]", "[no]", "[no]", "[]", "[]", "[]", "[PLAYING]"]),
    ([*PREFS, DIBUJO, CANCELA, "@HAY Preferencias", *lee("dibujo", donde="ENV")], ["false", "[no]"]),
    # Un cajón que no lo es: la ventana sigue ahí, vuelve a enseñar esa pestaña y no se guarda nada.
    ([*PREFS, *LA_WEB, CAJON, "@ESCRIBE x", *SONIDO, USA, "@HAY Preferencias", *lee("cajon", donde="ENV"), CANCELA], ["true", "[]"]),
    ([*PREFS, *PROGRAMA, DIBUJO, COMO_ICONO, GUARDA, *lee("dibujo", "icono"), "@HAY Chipnotik"], ["[]", "[si]", "true"]),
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
    pedidas = [o for os_, _ in pasos for o in os_ if not o.startswith("@") or o.startswith(("@HAY", "@ACTIVA", "@FILTRO", "@LEE", "@HASTA"))]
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
                  *pide("@PUERTO", "@VENTANA", "@ESPERA 100", SIGUIENTE, "GETTITLE", "QUIT", "@ESPERA 50"), mide]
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
    pasos = [(["@ICONO DH0", "@HASTA GETPOS 1 4 ", "GETSTATE"], ["true", "[PLAYING]"])]
    r = amiga.corre(pide("@PUERTO", "@VENTANA", "@ESPERA 50", *pasos[0][0], "QUIT"), [d / x for x in ("uno.mod", "musica")], maquina,
                    tope=80, fondo=[str(programa)], foto=[(25.0, f"{fotos}/{maquina}-icono.png")] if fotos else None)
    return mira("".join(x.output or "" for x in r), [*pasos, (["QUIT"], ["[]"])])


# La ventana de añadir a una lista, que sale centrada: la fila de cada lista, y el botón, que dice Añadir o Quitar.
def en_la_lista(n):
    return [A_LISTA, "@ESPERA 75", f"@ENCIMA 60 {47 + 13 * n}", "@ESPERA 20", "@ENCIMA 102 151", "@ESPERA 40"]


BIBLIOTECA = [
    # En la cola están la corta y dos.mod; en la lista Mia, la corta, uno.mod y tres.mod. Tras la corta de la lista va la lista, no la cola.
    (["ADD corta.mod", "ADD dos.mod", PARA, f"@CLIC {sitio(3)}", "@ESPERA 40", TODAS, "@ESPERA 250", "GETTITLE", SIGUIENTE, "GETTITLE", ANTERIOR, "GETTITLE"],
     ["[1]", "[2]", "[azar 11]", "[azar 13]", "[azar 11]"]),
    # Con Repetir, una lista con la corta la primera tampoco se queda en ella.
    ([REPITE, f"@DOBLE {sitio(4)}", "@ESPERA 250", "GETTITLE", REPITE], ["[azar 12]"]),
    # Lo elegido, a favoritas con el corazón y fuera con el corazón.
    ([f"@CLIC {sitio(3)}", "@ESPERA 40", f"@CLIC {linea(3)}", CORAZON, "@ESPERA 30", f"@CLIC {linea(2)}", CORAZON, "@ESPERA 30", CORAZON, "@ESPERA 30"], []),
    # uno.mod, a la lista Una; y tres.mod, fuera de Mia.
    ([f"@CLIC {linea(2)}", *en_la_lista(2), f"@CLIC {linea(3)}", *en_la_lista(1), "@HAY Añadir"], ["false"]),
    # Una lista nueva, que se queda a la vista: lo elegido en otra va a ella.
    ([NUEVA, "@ESPERA 50", "@ESCRIBE Otra", "@RAW 68", "@ESPERA 50", f"@CLIC {sitio(1)}", "@ESPERA 40", f"@CLIC {linea(1)}", *en_la_lista(3)], []),
    # Quitar en una lista no quita de la cola, y al revés.
    ([f"@CLIC {sitio(3)}", "@ESPERA 40", f"@CLIC {linea(1)}", QUITA, "@ESPERA 30", f"@CLIC {sitio(0)}", "@ESPERA 40", VACIA, "@ESPERA 30", "GETPOS", "GETSTATE"],
     ["[0 0 0 0 0]", "[STOPPED]"]),
]


def _listas(d):
    """Dos listas con canciones del disco, y unas favoritas vacías."""
    (d / "Listas").mkdir()
    (d / "Listas/indice").write_bytes(b"Chipnotik listas 1\ncuenta\t\n0\t\t0\t0\t-1\t\n1\t\t0\t3\t-1\tMia\n2\t\t0\t2\t-1\tUna\n")
    for n, van in ((1, ("corta", "uno", "tres")), (2, ("corta", "dos"))):
        (d / f"Listas/{n}").write_bytes(b"".join(f"0\t{x}\t\t\tDH0:{x}.mod\n".encode() for x in van))


def _hay(disco, n):
    f = disco / f"Listas/{n}"
    return [x.split("\t")[-1].removeprefix("DH0:") for x in f.read_text("latin-1").split("\n") if x] if f.exists() else None


def biblioteca(programa, maquina, d, fotos):
    """Tocar una lista entera, el corazón, meter y sacar de las listas y hacer una nueva, y que quede en el disco."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _listas(t)
        r = amiga.corre(pide("@PUERTO", "@VENTANA", "@ESPERA 50", *(o for os_, _ in BIBLIOTECA for o in os_), "QUIT"),
                        [*(d / x for x in ("uno.mod", "dos.mod", "tres.mod", "corta.mod")), t / "Listas"], maquina, tope=110, fondo=[str(programa)],
                        guarda=t / "disco", foto=[(45.0, f"{fotos}/{maquina}-biblioteca.png")] if fotos else None)
        mal = ["no acabó"] if any(x.timed_out for x in r) else []
        mal += mira("".join(x.output or "" for x in r), [*BIBLIOTECA, (["QUIT"], ["[]"])])
        hay = [_hay(t / "disco", n) for n in range(4)]
        if hay != [["tres.mod"], ["uno.mod"], ["corta.mod", "dos.mod", "uno.mod"], ["tres.mod"]]:
            mal.append(f"en las listas queda {hay}")
    return mal


def icono_en_lista(programa, maquina, d, fotos):
    """El icono del disco, soltado con una lista a la vista: va a la lista, no a la cola, y sin repetir lo que ya estaba."""
    pasos = [([f"@CLIC {sitio(3)}", "@ESPERA 50", "@ICONO DH0", "@ESPERA 250", "GETSTATE", "GETPOS"], ["[STOPPED]", "[0 0 0 0 0]"])]
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _listas(t)
        r = amiga.corre(pide("@PUERTO", "@VENTANA", "@ESPERA 50", *pasos[0][0], "QUIT"), [*(d / x for x in ("uno.mod", "dos.mod", "musica")), t / "Listas"],
                        maquina, tope=80, fondo=[str(programa)], guarda=t / "disco", foto=[(x, f"{fotos}/{maquina}-icono_en_lista{x:.0f}.png") for x in (22.0, 25.0, 28.0, 31.0)] if fotos else None)
        mal = mira("".join(x.output or "" for x in r), [*pasos, (["QUIT"], ["[]"])])
        hay = _hay(t / "disco", 1)
        if hay is None or hay[:3] != ["corta.mod", "uno.mod", "tres.mod"] or sorted(hay[3:]) != ["dos.mod", "musica/dentro/dos.mod", "musica/dentro/mas/MOD.tres", "musica/mod.uno"]:
            mal.append(f"en la lista queda {hay}")
    return mal


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa")
    ap.add_argument("maquinas", nargs="*")
    ap.add_argument("--fotos")
    ap.add_argument("--solo", help="mandos, menus, preferencias, memoria, biblioteca, icono o icono_en_lista")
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
                 for f in (mandos, menus, preferencias, memoria, biblioteca, icono, icono_en_lista) if (f not in (icono, icono_en_lista) or m == "mui32") and (f is not preferencias or m == "mui") and ar.solo in (None, f.__name__)]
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
