#!/usr/bin/env python3
"""Chipnotik por AHI, en CoffinOS emulado, que trae AHI 4: su unidad 3 suena y la 0 se abre pero no acepta sonido.

    pruebas/ahi.py build/Chipnotik cancion.mod otra.mod [--suena 3] [--calla 0]

Mira que por la que suena salga sonido y se paren la pausa y el volumen, que con la que calla siga por Paula, que la tarea
se cierre y que tres vueltas del programa no pierdan memoria. Las canciones, de más de medio minuto. Pide numpy.
"""

import argparse
import re
import sys
import tempfile
from pathlib import Path

import numpy as np

import amiga

AQUI = Path(__file__).resolve().parent.parent


def pide(*ordenes):
    return f'{AQUI / "build/pide"} CHIPNOTIK "{"|".join(ordenes)}"'


def tramos(ruta):
    """Lo fuerte que suena cada cuarto de segundo."""
    w = ruta.read_bytes()
    i = w.index(b"data") + 8
    a = np.frombuffer(w[i:len(w) - (len(w) - i) % 4], dtype="<i2").astype(float)
    return [float(np.sqrt((a[k:k + 24000] ** 2).mean())) for k in range(0, len(a) - 24000, 24000)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa", type=Path)
    ap.add_argument("canciones", type=Path, nargs=2)
    ap.add_argument("--suena", type=int, default=3)
    ap.add_argument("--calla", type=int, default=0)
    op = ap.parse_args()
    mal = []
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        ficheros = [op.programa.resolve()]
        for i, c in enumerate(op.canciones):
            (d / f"c{i}.mod").write_bytes(c.read_bytes())
            ficheros.append(d / f"c{i}.mod")
        lanza = f"{AQUI / 'build/lanza'} DASHRUN:{op.programa.name} DASHRUN:c0.mod DASHRUN:c1.mod SINVENTANA"
        vuelta = pide("@PUERTO", "@ESPERA 100", "GETOUTPUT", "NEXT", "@ESPERA 50", "GETOUTPUT", "QUIT", "@ESPERA 100", "@TAREA", "@LIBRE")
        larga = pide("@PUERTO", "@ESPERA 250", "PAUSE", "GETPOS", "@ESPERA 250", "GETPOS", "PLAY", "@ESPERA 100", "GETPOS", "QUIT",
                     "@ESPERA 100", "@LIBRE")
        r = amiga.corre([pide(f"@ENV Chipnotik.salida ahi{op.suena}"), lanza, vuelta, lanza, vuelta, lanza, vuelta, lanza, larga],
                        ficheros, "coffin-fsuae", graba=d / "a.wav", tope=85)
        dicho = [(x.output or "") for x in r]
        if any(x.timed_out for x in r) or sum(o.count(f"[AHI {op.suena} ") for o in dicho) != 6:
            mal.append("no ha sonado por AHI: " + " / ".join(dicho))
        else:
            if any("@TAREA -> true" in o for o in dicho):
                mal.append("la tarea no se cierra")
            libre = [int(n) for o in dicho for n in re.findall(r"libre (\d+)", o)]
            if len(libre) != 4 or libre[0] - libre[-1] > 2000:
                mal.append(f"pierde memoria: {libre}")
            sitios = re.findall(r"GETPOS -> 0 \[(.*?)\]", dicho[-1])
            if len(sitios) != 3 or sitios[0] != sitios[1] or sitios[1] == sitios[2]:
                mal.append(f"la pausa no para, o no sigue: {sitios}")
            suena = [v > 20 for v in tramos(d / "a.wav")]
            # Las cuatro vueltas, y la última partida en dos por la pausa. Un silencio de menos de un segundo es pasar de
            # canción.
            dibujo = "".join("#" if v else "." for v in suena)
            # Al acabar, CoffinOS hace un ruido de menos de un segundo, también sin Chipnotik.
            dibujo = re.sub(r"\.{4,}#{1,3}$", "", dibujo)
            trozos = len(re.findall("#+", re.sub(r"(?<=#)\.{1,3}(?=#)", "#", dibujo)))
            if trozos != 5:
                mal.append(f"debería sonar cinco veces, y han sido {trozos}: {dibujo}")
        r = amiga.corre([pide(f"@ENV Chipnotik.salida ahi{op.calla}"), lanza,
                         pide("@PUERTO", "@ESPERA 100", "GETOUTPUT", "GETSTATE", "QUIT")], ficheros, "coffin-fsuae", tope=60)
        dicho = " ".join(x.output or "" for x in r)
        if "[PAULA]" not in dicho or "[PLAYING]" not in dicho:
            mal.append(f"con la unidad {op.calla} no sigue por Paula: {dicho}")
    for m in mal:
        print("MAL", m)
    if not mal:
        print("bien")
    sys.exit(bool(mal))


if __name__ == "__main__":
    main()
