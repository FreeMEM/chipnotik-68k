#!/usr/bin/env python3
"""Que por AHI la canción vaya a su velocidad aunque la salida pida el sonido en bloques largos, como puede hacer el Bluetooth.

    pruebas/margen.py build/Chipnotik [--tics 3 6 9 13] [--maquina a1200rapido]

Lo que pide el sonido es pruebas/ahi_bloques.dash, un AHI de mentira en el emulador: un bloque cada tantos cincuentavos de
segundo. Mira por dónde va una canción de compás fijo al cabo de un rato, y cuánto del sonido pedido ha llegado. Quiere
build/ahi_bloques, build/pide y build/lanza.
"""

import argparse
import re
import struct
import sys
import tempfile
from pathlib import Path

import amiga

AQUI = Path(__file__).resolve().parent.parent
# Lo que se deja para que se ajuste, y lo que se mide después, en segundos.
AJUSTE, MEDIDA = 9, 9


def cancion():
    """Un módulo de 128 posiciones de filas de 120 ms (lo normal: velocidad 6, 125 por minuto), con una nota cada cuatro."""
    muestra = bytes([64, 64, 192, 192] * 16)
    cabecera = b"compas".ljust(20, b"\0") + b"tono".ljust(22, b"\0") + struct.pack(">HBBHH", 32, 0, 40, 0, 32)
    cabecera += (b"\0" * 22 + struct.pack(">HBBHH", 0, 0, 0, 0, 1)) * 30
    fila = lambda i: struct.pack(">HBB", 428, 0x10, 0) + b"\0" * 12 if i % 4 == 0 else b"\0" * 16
    return cabecera + bytes([128, 127]) + bytes(128) + b"M.K." + b"".join(fila(i) for i in range(64)) + muestra


def mide(programa, tics, maquina):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "compas.mod").write_bytes(cancion())
        vida = AJUSTE + MEDIDA + 4
        r = amiga.corre(
            [f"{AQUI / 'build/pide'} X \"@ESPERA 50|@ENV Chipnotik.salida ahi0\"",
             f"{AQUI / 'build/lanza'} {programa.name} compas.mod SINVENTANA",
             f"{AQUI / 'build/pide'} CHIPNOTIK \"@PUERTO|@ESPERA 50|GETOUTPUT|@ESPERA {AJUSTE * 50}|GETPOS|@ESPERA {MEDIDA * 50}|GETPOS|QUIT|@ESPERA 300\""],
            [programa.resolve(), d / "compas.mod"], maquina, tope=100, fondo=[f"{AQUI / 'build/ahi_bloques'} {tics} {vida}"], guarda=d / "disco")
        dicho = " ".join(x.output or "" for x in r)
        fondo = next((d / "disco").rglob("bg0.txt"), None)
        dicho2 = fondo.read_text(errors="replace").strip() if fondo else "sin bg0.txt"
    sitios = [list(map(int, s.split())) for s in re.findall(r"GETPOS -> 0 \[([\d ]+)\]", dicho)]
    if "AHI 0" not in dicho or len(sitios) != 2:
        return None, f"no ha sonado por AHI: {dicho} / {dicho2}"
    filas = [p[2] * 64 + p[4] for p in sitios]
    return (filas[1] - filas[0]) * 120 / (MEDIDA * 10), dicho2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa", type=Path)
    ap.add_argument("--tics", type=int, nargs="+", default=[2, 6, 9, 13])
    ap.add_argument("--maquina", default="a1200rapido")
    op = ap.parse_args()
    mal = 0
    for tics in op.tics:
        va, dice = mide(op.programa, tics, op.maquina)
        bien = va is not None and 96 <= va <= 104
        mal |= not bien
        print("bien" if bien else "MAL ", f"bloques de {tics * 20} ms:", "" if va is None else f"va al {va:.0f} %;", dice, flush=True)
    sys.exit(mal)


if __name__ == "__main__":
    main()
