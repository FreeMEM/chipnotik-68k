#!/usr/bin/env python3
"""Mira que las cuentas del analizador (musica/espectro.dash) sean las de una transformada de Fourier de verdad, en el PC.

    pruebas/espectro.py [salida.txt]

Con un fichero, compara además lo que ha salido en otra máquina con lo del PC, línea a línea. Pide DASH.
"""

import os
import subprocess
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent.parent
BARRAS = 24


def sonido(clase, tono):
    """Los mismos sonidos que hace() de pruebas/espectro.dash."""
    v, azar = [], 4660 + tono
    for i in range(256):
        fase, x = i * tono & 65535, 0
        if clase in (0, 3):
            x = -8000 if fase > 32767 else 8000
        if clase in (1, 3):
            x += (fase >> 2) - 8192
        if clase in (2, 3):
            azar = azar * 75 % 65537
            x += (azar >> 2) - 8192
        v.append(x)
    return np.array(v, float)


def main() -> int:
    prog = AQUI / "build/espectro"
    subprocess.run([Path(os.environ["DASH"]) / "dash", "--linux", "--x64", "--memcheck", AQUI / "pruebas/espectro.dash", "-o", prog], check=True)
    sale = subprocess.run([prog], capture_output=True, text=True, check=True).stdout.splitlines()
    aviso = [x for x in sale if x.startswith("memcheck")]
    sale = [x for x in sale if not x.startswith("memcheck")]
    print("\n".join(aviso))
    campana = (1 - np.cos(2 * np.pi * np.arange(256) / 256)) / 2
    peor, mal = 0.0, 0
    for linea in sale:
        n = [int(x) for x in linea.split()]
        # Lo que divide la cuenta en enteros: la mitad al entrar y un 128 en las siete vueltas.
        bien = np.abs(np.fft.rfft(sonido(n[0], n[1]) * campana))[1:128] / 256
        fuerza, barras = np.array(n[2:129], float), n[129:]
        # El tamaño aproximado se pasa hasta un 7 %, y cada vuelta redondea: unas pocas unidades.
        sobra = np.abs(fuerza - bien) - 0.08 * bien
        peor = max(peor, sobra.max())
        if sobra.max() > 8 or len(barras) != BARRAS or not all(0 <= b <= 64 for b in barras):
            mal += 1
            print(f"{n[0]} {n[1]}: se va {sobra.max():.1f} en la frecuencia {sobra.argmax() + 1}")
    print(f"{len(sale)} sonidos, {mal} mal; lo que más se va, {peor:.1f}")
    if len(sys.argv) > 1:
        otra = [x for x in Path(sys.argv[1]).read_text().splitlines() if x[:1].isdigit()]
        distintas = sum(a != b for a, b in zip(sale, otra)) + abs(len(sale) - len(otra))
        print(f"contra {sys.argv[1]}: {distintas} líneas distintas de {len(sale)}")
        mal += distintas
    return 1 if mal or not sale else 0


if __name__ == "__main__":
    sys.exit(main())
