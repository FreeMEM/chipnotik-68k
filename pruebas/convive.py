#!/usr/bin/env python3
"""Mira en un Amiga emulado que Chipnotik convive con el sistema y lo devuelve todo.

    pruebas/convive.py Chipnotik cancion_larga.mod cancion_corta.mod [maquina...]

Con una copia sonando de fondo, la segunda tiene que decir que los canales están cogidos; un Ctrl-C para la primera;
entonces otra puede sonar hasta el final; y después de repetirlo no puede faltar memoria. Pide DASH y las variables de
pruebas/amiga.py.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import amiga

AQUI = Path(__file__).resolve().parent.parent


def main() -> int:
    programa, larga, corta = (Path(x).resolve() for x in sys.argv[1:4])
    tijera = AQUI / "build/corta"
    subprocess.run([Path(os.environ["DASH"]) / "dash", AQUI / "pruebas/corta.dash", "-o", tijera], check=True)
    mal = 0
    for maquina in sys.argv[4:] or ("a1200", "a500fast"):
        toca, mide = f"{programa} {corta.name}", f"{tijera} 5 no"
        with tempfile.TemporaryDirectory() as d:
            disco = Path(d) / "disco"
            r = amiga.corre([f"{tijera} 150 no", toca, f"{tijera} 5", toca, mide, toca, mide], [larga, corta], maquina, tope=150,
                            fondo=[f"{programa} {larga.name} REPITE MIDE"], guarda=str(disco))
            fondo = (disco / "bg0.txt").read_text("latin-1")
        salidas = [x.output or "" for x in r]
        libres = [int(m[1]) for s in salidas[2:] for m in [re.search(r"total (\d+)", s)] if m]
        for que, bien in {
            "acaban todos": not any(x.timed_out for x in r),
            "la segunda copia dice que los canales están cogidos": "canales de sonido" in salidas[1] and r[1].rc == 10,
            "Ctrl-C para la primera, que hasta entonces sonaba": "cortado" in salidas[2] and re.search(r"^\d{3,} tics", fondo, re.M),
            "después suena otra, dos veces, hasta el final": r[3].rc == r[5].rc == 0,
            # Entre una canción y la siguiente. En un sistema entero hay otros programas pidiendo y soltando la suya.
            "no falta memoria": len(libres) == 3 and abs(libres[1] - libres[2]) <= (1024 if "coffin" in maquina else 0),
        }.items():
            print(f"  {'bien' if bien else 'MAL '} {maquina}: {que}")
            mal += not bien
        if mal:
            print(salidas, repr(fondo))
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
