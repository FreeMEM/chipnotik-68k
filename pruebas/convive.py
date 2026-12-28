#!/usr/bin/env python3
"""Mira en un Amiga emulado que Chipnotik convive con el sistema y lo devuelve todo.

    pruebas/convive.py Chipnotik cancion_corta.mod [maquina...]

Con los canales en manos de otro programa (pruebas/canales.dash), tiene que decirlo y salir; cuando los suelta, sonar
hasta el final; y después de repetirlo no puede faltar memoria. Lo de las dos copias y Ctrl-C está en pruebas/mando.py.
Pide DASH y las variables de pruebas/amiga.py.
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
    programa, corta = (Path(x).resolve() for x in sys.argv[1:3])
    for h in ("corta", "canales"):
        subprocess.run([Path(os.environ["DASH"]) / "dash", AQUI / f"pruebas/{h}.dash", "-o", AQUI / f"build/{h}"], check=True)
    tijera, canales = AQUI / "build/corta", AQUI / "build/canales"
    mal = 0
    for maquina in sys.argv[3:] or ("a1200", "a500fast"):
        toca, mide = f"{programa} {corta.name} SINVENTANA", f"{tijera} 5 no"
        with tempfile.TemporaryDirectory() as d:
            disco = Path(d) / "disco"
            r = amiga.corre([f"{tijera} 50 no", toca, f"{tijera} 500 no", toca, mide, toca, mide], [corta], maquina, tope=100,
                            fondo=[f"{canales} 400"], guarda=str(disco))
            fondo = (disco / "bg0.txt").read_text("latin-1")
        salidas = [x.output or "" for x in r]
        libres = [int(m[1]) for s in salidas[2:] for m in [re.search(r"total (\d+)", s)] if m]
        for que, bien in {
            "acaban todos": not any(x.timed_out for x in r),
            "con los canales cogidos, lo dice y sale": "otro programa tiene los canales" in salidas[1] and r[1].rc == 10,
            "y no se los quita al otro": fondo == "canales libres\n",
            "después suena, dos veces, hasta el final": r[3].rc == r[5].rc == 0,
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
