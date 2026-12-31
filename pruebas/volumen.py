#!/usr/bin/env python3
"""Graba lo que suena en un Amiga emulado mientras se le cambia el volumen por ARexx, y mide que baje lo que tiene que bajar.

    pruebas/volumen.py Chipnotik

También mira que el volumen quede apuntado para la próxima vez. Pide DASH, las variables de pruebas/amiga.py y numpy.
"""

import os
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

import amiga
from hace_mod import azar
from mando import pide

# Cada volumen, y lo que dura en cincuentavos.
PASOS = [(64, 200), (32, 200), (8, 200), (0, 100), (64, 100)]


def main() -> int:
    programa = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(dir=os.environ.get("CLAUDE_JOB_DIR")) as t:
        d = Path(t)
        (d / "uno.mod").write_bytes(azar(11, 6))
        ordenes = ["@PUERTO", "OPEN uno.mod"]
        for vol, dura in PASOS:
            ordenes += [f"VOLUME {vol}", f"@ESPERA {dura}"]
        r = amiga.corre(pide("a1200", *ordenes, "VOLUME 8", "GETVOLUME", "QUIT"), [d / "uno.mod"], "a1200", graba=d / "s.wav", tope=60, fondo=[f"{programa} SINVENTANA"], guarda=d / "disco")
        sale = "".join(x.output or "" for x in r)
        with wave.open(str(d / "s.wav")) as w:
            hz = w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, w.getnchannels()).astype(float)
    trozo = hz // 4
    fuerza = np.array([np.sqrt((x[i:i + trozo] ** 2).mean()) for i in range(0, len(x) - trozo, trozo)])
    suena = np.nonzero(fuerza > fuerza.max() * 0.4)[0]
    empieza = suena[0] if len(suena) else 0
    mal, medias, i = [], {}, float(empieza)
    for vol, dura in PASOS:
        n = dura / 50 * 4
        medias.setdefault(vol, np.median(fuerza[int(i) + 2:int(i + n) - 1]))
        i += n
    print("  " + ", ".join(f"a {v}: {m / medias[64]:.3f}" for v, m in medias.items()))
    for v, m in medias.items():
        if abs(m / medias[64] - v / 64) > 0.05 + v / 640:
            mal.append(f"a volumen {v} suena a {m / medias[64]:.3f} del máximo")
    if "GETVOLUME -> 0 [8]" not in sale:
        mal.append(f"contesta {sale!r}")
    print("MAL" if mal else "bien", *mal, sep="\n     ")
    return bool(mal)


if __name__ == "__main__":
    sys.exit(main())
