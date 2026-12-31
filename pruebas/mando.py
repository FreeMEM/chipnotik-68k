#!/usr/bin/env python3
"""Manda órdenes ARexx a Chipnotik en un Amiga emulado y mira que haga lo que dice docs/AREXX.md.

    pruebas/mando.py Chipnotik [maquina...]

Pone dos escenas, cada una en su Amiga: una copia sin canciones a la que se le pide de todo, también cosas imposibles; y
otra con canciones a la que una segunda copia le pasa las suyas. Pide DASH y las variables de pruebas/amiga.py.
"""

import concurrent.futures
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import amiga
from hace_mod import azar

AQUI = Path(__file__).resolve().parent.parent

# Lo que se pide, el RC que tiene que dar y el resultado: un texto, o una expresión regular si empieza por ^.
DE_VACIA = [
    ("GETSTATE", 0, "STOPPED"), ("GETTITLE", 0, ""), ("GETFILE", 0, ""), ("GETPOS", 0, "0 0 0 0 0"),
    ("PLAY", 10, ""), ("GETERROR", 0, "no hay ninguna canción"), ("PAUSE", 5, ""), ("NEXT", 5, ""), ("STOP", 0, ""),
    ("VERSION", 0, "^Chipnotik "),
]
ORDENES = [
    ("OPEN {}uno.mod", 0, "azar 11"), ("GETSTATE", 0, "PLAYING"), ("GETTITLE", 0, "azar 11"), ("GETFILE", 0, "{}uno.mod"),
    ("@ESPERA 30", None, None), ("PAUSE", 0, ""), ("GETPOS", 0, "^1 1 "), ("@ESPERA 60", None, None),
    ("GETPOS", 0, "igual"), ("GETSTATE", 0, "PAUSED"), ("PAUSE", 0, ""), ("PLAY", 0, ""), ("@ESPERA 30", None, None),
    ("GETPOS", 0, "distinto"), ("GETSTATE", 0, "PLAYING"), ("PLAY", 0, ""),
    ("GETVOLUME", 0, "64"), ("VOLUME 12", 0, ""), ("VOLUME 65", 10, ""), ("GETERROR", 0, "el volumen va de 0 a 64"), ("VOLUME -1", 10, ""),
    ("VOLUME", 10, ""), ("VOLUME 1 2", 10, ""), ("VOLUME 99999999999", 10, ""), ("GETVOLUME", 0, "12"), ("volume 0", 0, ""), ("VOLUME 64", 0, ""),
    # Nada de esto puede parar lo que suena.
    ("OPEN {}nada.mod", 10, ""), ("GETERROR", 0, "{}nada.mod: no existe"), ("OPEN NoHay:x.mod", 10, ""), ("OPEN", 10, ""),
    ("OPEN CON:", 10, ""), ("OPEN S:", 10, ""), ("OPEN {}ocho.mod", 10, ""),
    ("GETERROR", 0, "{}ocho.mod: tiene 8 canales, y Paula solo cuatro"), ("OPEN {}corto.txt", 10, ""), ("ADD {}corto.txt", 10, ""),
    ("@LARGA 400", 10, ""), ("@LARGA 6000", 10, ""), ("GETERROR", 0, "la orden es demasiado larga"),
    ("@RARA", 10, ""), ("@VACIA", 10, ""), ("@VACIA", 10, ""), ("GETERROR", 0, "la orden está vacía"),
    ("BAILA", 10, ""), ("SHOW", 5, ""), ("GETERROR", 0, "no hay ventana"), ("open\"uno.mod\"", 10, ""),
    ("GETSTATE", 0, "PLAYING"), ("GETTITLE", 0, "azar 11"),
    # La lista.
    ("ADD {}dos.mod", 0, "2"), ("ADD \"{}tres con espacios.mod\"", 0, "3"), ("GETTITLE", 0, "azar 11"),
    ("next", 0, "azar 12"), ("NEXT", 0, "azar 13"), ("GETFILE", 0, "{}tres con espacios.mod"), ("NEXT", 5, ""),
    ("GETERROR", 0, "no hay más canciones"), ("GETSTATE", 0, "PLAYING"), ("PREV", 0, "azar 12"), ("PREV", 0, "azar 11"),
    ("PREV", 5, ""),
    # Al acabar una, sola, la siguiente.
    ("OPEN {}corta.mod", 0, "corta"), ("ADD {}dos.mod", 0, "2"), ("@ESPERA 220", None, None), ("GETTITLE", 0, "azar 12"),
    # Y al acabar la lista, se queda callado esperando.
    ("OPEN {}corta.mod", 0, "corta"), ("@ESPERA 220", None, None), ("GETSTATE", 0, "STOPPED"), ("GETPOS", 0, "1 1 0 0 0"),
    ("PLAY", 0, ""), ("GETSTATE", 0, "PLAYING"), ("STOP", 0, ""), ("GETSTATE", 0, "STOPPED"),
]


def corta() -> bytes:
    """Un módulo que dura menos de dos segundos."""
    m = bytearray(azar(20, 1))
    m[0:20] = b"corta".ljust(20, b"\0")
    m[1084:1084 + 1024] = bytes(1024)
    m[1084:1088] = bytes([1, 0x53, 0x10, 0])                        # una nota
    m[1084 + 12:1084 + 16] = bytes([0, 0, 0x0F, 1])                 # velocidad 1
    return bytes(m)


def pide(maquina, *ordenes, puerto="CHIPNOTIK"):
    """Las líneas de Shell que mandan esas órdenes: varias, porque una no puede ser muy larga."""
    trozos, va = [], []
    for o in ordenes:
        va.append(o.replace("{}", donde(maquina)).replace('"', '*"'))
        if len("|".join(va)) > 180:
            trozos.append(va)
            va = []
    return [f'{AQUI / "build/pide"} {puerto} "{"|".join(t)}"' for t in trozos + [va] if t]


def donde(maquina):
    return "DASHRUN:" if maquina.startswith("coffin") else ""


def mira_ordenes(salida: str, ordenes, maquina) -> list[str]:
    mal, lineas, antes = [], [x for x in salida.splitlines() if " -> " in x], ""
    pedidas = [(o.replace("{}", donde(maquina)), rc, r.replace("{}", donde(maquina))) for o, rc, r in ordenes if rc is not None]
    if len(lineas) != len(pedidas):
        mal.append(f"contestó {len(lineas)} de {len(pedidas)}")
    for linea, (orden, rc, resultado) in zip(lineas, pedidas):
        m = re.match(r"(.*) -> (-?\d+) \[(.*)\] (\d+)$", linea)
        if not m or m[1] != orden or int(m[2]) != rc:
            mal.append(f"{linea}: esperaba {rc}")
            continue
        if resultado == "igual" or resultado == "distinto":
            bien = (m[3] == antes) == (resultado == "igual")
        else:
            bien = bool(re.match(resultado, m[3])) if resultado.startswith("^") else m[3] == resultado
        if orden == "GETPOS":
            antes = m[3]
        if not bien:
            mal.append(f"{linea}: esperaba [{resultado}]")
        if int(m[4]) > 3000:
            mal.append(f"{linea}: tarda demasiado")
    return mal


def ordenes(programa, maquina, d):
    """Una copia sin canciones, a la que se le pide de todo dos veces, y al final que se vaya."""
    canales = str(AQUI / "build/canales")
    fs = [d / x for x in ("uno.mod", "dos.mod", "tres con espacios.mod", "ocho.mod", "corta.mod", "corto.txt")]
    primera, segunda = pide(maquina, *(o for o, _, _ in DE_VACIA + ORDENES)), pide(maquina, *(o for o, _, _ in ORDENES))
    libre = pide(maquina, "@LIBRE")
    partes = [pide(maquina, "@PUERTO"), primera, [canales], libre, segunda, [canales], libre,
              pide(maquina, "QUIT", "@ESPERA 20", "GETSTATE"), [canales]]
    r = amiga.corre([x for p in partes for x in p], fs, maquina, tope=170, fondo=[f"{programa} SINVENTANA"])
    mal = ["no acabó"] if any(x.timed_out for x in r) else []
    s = []
    for p in partes:
        s.append("".join(r.pop(0).output or "" for _ in p))
    mal += [f"1.ª vez: {x}" for x in mira_ordenes(s[1], DE_VACIA + ORDENES, maquina)]
    mal += [f"2.ª vez: {x}" for x in mira_ordenes(s[4], ORDENES, maquina)]
    for i, que in (2, "tras STOP"), (5, "tras STOP, la 2.ª vez"), (8, "tras QUIT"):
        if s[i] != "canales libres\n":
            mal.append(f"{que} no suelta los canales: {s[i]!r}")
    if s[3] != s[6] and "coffin" not in maquina:
        mal.append(f"falta memoria: {s[3]!r}, {s[6]!r}")
    if not re.match(r"QUIT -> 0 \[\] \d+\nGETSTATE -> -1 ", s[7]):
        mal.append(f"QUIT: {s[7]!r}")
    tiempos = sorted(int(x) for t in s for x in re.findall(r"^GET\w+ -> .* (\d+)$", t, re.M))
    print(f"  {maquina}: {2 * len(ORDENES) + len(DE_VACIA)} órdenes; una pregunta tarda {tiempos[len(tiempos) // 2]} ms, y {tiempos[-1]} la que más"
          if tiempos else f"  {maquina}: nadie contesta")
    return mal


def copias(programa, maquina, d):
    """Una copia sonando y otra que le pasa sus canciones."""
    canales, tijera = AQUI / "build/canales", AQUI / "build/corta"
    disco, v = d / f"copias-{maquina}", donde(maquina)
    dos = "tres con espacios.mod"
    r = amiga.corre([*pide(maquina, "@PUERTO", "@ESPERA 60", "GETTITLE", "GETSTATE"), str(programa), f"{programa} {v}nada.mod",
                     f"{programa} {v}ocho.mod", *pide(maquina, "GETTITLE", "GETSTATE"), f'{programa} {v}dos.mod "{v}{dos}"',
                     *pide(maquina, "GETTITLE", "GETFILE", "GETPOS", "NEXT", "GETFILE"), str(canales), f"{tijera} 5",
                     str(canales), f"{programa} {v}corta.mod SINVENTANA", f"{programa} {v}corta.mod {v}nada.mod {v}corta.mod MIDE"],
                    [d / x for x in ("uno.mod", "dos.mod", dos, "ocho.mod", "corta.mod")], maquina, tope=120,
                    fondo=[f"{programa} {v}uno.mod REPITE SINVENTANA"], guarda=str(disco))
    s, rc = [x.output or "" for x in r], [x.rc for x in r]
    mal = ["no acabó"] if any(x.timed_out for x in r) else []
    for que, bien in {
        "la primera suena": "[azar 11]" in s[0] and "[PLAYING]" in s[0],
        "la segunda, sin canciones, dice que ya está abierto": rc[1] == 5 and "ya está abierto" in s[1],
        "un fichero que no existe": rc[2] == 10 and "no existe" in s[2],
        "uno que no se puede tocar": rc[3] == 10 and "8 canales" in s[3],
        "y sigue sonando la de antes": "[azar 11]" in s[4] and "[PLAYING]" in s[4],
        "la segunda le pasa dos": rc[5] == 0 and "azar 12" in s[5],
        "y las toca": "[azar 12]" in s[6] and re.search(r"GETFILE -> 0 \[[^\]]+:dos\.mod\]", s[6])
                      and re.search(r"GETPOS -> 0 \[1 2 ", s[6]) and "[azar 13]" in s[6] and ":tres con espacios.mod]" in s[6],
        "mientras, los canales están cogidos": "canales cogidos" in s[7],
        "Ctrl-C la para": "cortado" in s[8],
        "y suelta los canales": s[9] == "canales libres\n",
        "otra copia toca y acaba sola": rc[10] == 0 and s[10].count("corta (") == 1,
        "una lista con un fichero que falta en medio": rc[11] == 0 and s[11].count("corta (") == 2 and "no existe" in s[11]
                                                      and s[11].count(" tics en ") == 2,
    }.items():
        if not bien:
            mal.append(que)
    if mal:
        mal.append(repr(s) + repr((disco / "bg0.txt").read_text("latin-1")))
    return mal


def guion(programa, maquina, d):
    """Un guion de ARexx de verdad. Solo donde el sistema arranca RexxMast."""
    if not maquina.startswith("coffin"):
        return []
    (d / "guion.rexx").write_text("""/* Chipnotik desde ARexx */
options results
address CHIPNOTIK
'OPEN "DASHRUN:tres con espacios.mod"'
titulo = result
'GETSTATE'
estado = result
'OPEN DASHRUN:nada.mod'
malo = rc
'QUIT'
return titulo'/'estado'/'malo'/'rc
""", "latin-1")
    r = amiga.corre([*pide(maquina, "@PUERTO", "@ESPERA 100"), *pide(maquina, "DASHRUN:guion.rexx", puerto="REXX")],
                    [d / "guion.rexx", d / "tres con espacios.mod"], maquina, tope=100, fondo=[f"{programa} SINVENTANA"])
    return [] if "[azar 13/PLAYING/10/0]" in (r[1].output or "") else [repr([x.output for x in r])]


def main() -> int:
    programa = Path(sys.argv[1]).resolve()
    for h in ("pide", "canales", "corta"):
        subprocess.run([Path(os.environ["DASH"]) / "dash", AQUI / f"pruebas/{h}.dash", "-o", AQUI / f"build/{h}"], check=True)
    fallos = 0
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "uno.mod").write_bytes(azar(11, 6))
        (d / "dos.mod").write_bytes(azar(12, 6))
        (d / "tres con espacios.mod").write_bytes(azar(13, 6))
        ocho = bytearray(azar(14, 2))
        ocho[1080:1084] = b"8CHN"
        (d / "ocho.mod").write_bytes(ocho)
        (d / "corta.mod").write_bytes(corta())
        (d / "corto.txt").write_text("esto no es música\n" * 100, "latin-1")
        casos = [(f, m) for m in sys.argv[2:] or ("a1200", "a500fast") for f in (ordenes, copias, guion)
                 if f is not guion or m.startswith("coffin")]
        with concurrent.futures.ProcessPoolExecutor(max_workers=len(casos)) as grupo:
            for (f, m), mal in zip(casos, grupo.map(_uno, [(f.__name__, programa, m, d) for f, m in casos])):
                print(f"{'MAL ' if mal else 'bien'} {m}: {f.__name__}")
                for x in mal:
                    print("     " + x)
                fallos += bool(mal)
    return 1 if fallos else 0


def _uno(caso):
    return globals()[caso[0]](*caso[1:])


if __name__ == "__main__":
    sys.exit(main())
