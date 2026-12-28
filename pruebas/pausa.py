#!/usr/bin/env python3
"""Graba una canción con una pausa en medio y mira que se calle del todo y que siga por donde iba.

    pruebas/pausa.py Chipnotik cancion.mod [maquina]

La grabación, sin el trozo callado, tiene que parecerse a la de openmpt123 (pruebas/sonido.py) como si no hubiera habido
pausa. Pide DASH, las variables de pruebas/amiga.py, numpy y openmpt123.
"""

import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

import amiga
from sonido import HZ, abre

AQUI = Path(__file__).resolve().parent.parent


def main() -> int:
    programa, cancion = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    with tempfile.TemporaryDirectory() as d:
        copia, wav, junto = Path(d) / "m.mod", Path(d) / "s.wav", Path(d) / "junto.wav"
        copia.write_bytes(cancion.read_bytes())
        ordenes = "@PUERTO|OPEN m.mod|@ESPERA 300|PAUSE|@ESPERA 150|PLAY|@ESPERA 400|STOP|@ESPERA 50|QUIT"
        amiga.corre([f'{AQUI / "build/pide"} CHIPNOTIK "{ordenes}"'], [copia], sys.argv[3] if len(sys.argv) > 3 else "a500",
                    graba=str(wav), tope=60, fondo=[str(programa)])
        x = abre(wav)
        suena = np.abs(x).max(axis=1) > 0.004
        donde = np.where(suena)[0]
        huecos = np.diff(donde)
        k = int(np.argmax(huecos))
        a, b = donde[k], donde[k + 1]
        print(f"suena {(a - donde[0]) / HZ:.2f} s, calla {(b - a) / HZ:.2f} s y suena {(donde[-1] - b) / HZ:.2f} s")
        bien = 2.8 < (b - a) / HZ < 3.3 and 5.5 < (a - donde[0]) / HZ < 6.8
        queda = np.concatenate([x[:a], x[b:]])
        with wave.open(str(junto), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(HZ)
            w.writeframes((queda * 32767).astype("<i2").tobytes())
        subprocess.run([sys.executable, AQUI / "pruebas/sonido.py", junto, copia, "13"], check=True)
    print("bien" if bien else "MAL: la pausa no dura lo que debe")
    return 0 if bien else 1


if __name__ == "__main__":
    sys.exit(main())
