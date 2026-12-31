#!/usr/bin/env python3
"""Mira en la pantalla de un Amiga emulado que el dibujo de la ventana sea lo que suena.

    pruebas/visor.py Chipnotik [mui mui32] [--fotos CARPETA]

Toca un tono de 259 Hz, una onda cuadrada por un solo canal, y va sacando capturas: tienen que encenderse su barra y las de
sus armónicos impares, y moverse un solo canal; con la pausa tiene que caer todo; quitado en el menú, no dibuja; y vuelve
al ponerlo, al cambiar de pestaña y al esconder y enseñar la ventana. Los sitios son los de pruebas/ventana.py. Pide DASH,
las variables de pruebas/amiga.py, numpy y Pillow.
"""

import argparse
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

import amiga
from ventana import PARA, TOCA, pide

AQUI = Path(__file__).resolve().parent.parent
BARRAS = 24
DIBUJO, VISTA = "@MENU 1 11", "@CLIC 358 99"
# Los huecos del dibujo en una pantalla de 640x256: x, y, ancho y alto.
CHICO, GRANDE = (440, 26, 102, 35), (101, 113, 438, 103)
# Lo que se hace antes de cada captura.
PASOS = {
    "suena": ["@PUERTO", "@ESPERA 100", "OPEN tono.mod", "@ESPERA 300"],
    "pausa": [TOCA, "@ESPERA 200", "GETSTATE"],
    "quitado": [TOCA, DIBUJO, "@ESPERA 100", "GETSTATE"],
    "puesto": [DIBUJO, "@ESPERA 150"],
    "pestana": [VISTA, "@ESPERA 150"],
    "vuelve": ["HIDE", "@ESPERA 50", "SHOW", "@ESPERA 200"],
    "parado": [PARA, "@ESPERA 200", "GETSTATE"],
}


def tono() -> bytes:
    """Una onda cuadrada de 32 muestras, repitiéndose, por el canal 1: 8287 / 32 = 259 Hz."""
    muestra = bytes([64] * 16 + [192] * 16) * 2
    d = b"tono de 259 Hz".ljust(20, b"\0") + b"onda".ljust(22, b"\0") + struct.pack(">HBBHH", 32, 0, 64, 0, 32)
    d += (b"\0" * 22 + struct.pack(">HBBHH", 0, 0, 0, 0, 1)) * 30
    d += bytes([16, 127]) + bytes(128) + b"M.K."
    return d + struct.pack(">HBB", 428, 0x10, 0) + bytes(1020) + muestra


def recorta(foto, sitio):
    """Los puntos encendidos de ese hueco: los que no son del color del fondo del dibujo."""
    x, y, ancho, alto = sitio
    trozo = foto[y:y + alto, x:x + ancho].astype(int).sum(axis=2)
    return trozo > 60


def barras(encendido, margen, arriba):
    """La altura encendida de cada barra, de 0 a 1."""
    ancho = (encendido.shape[1] - 2 * margen) // BARRAS
    x = margen + (encendido.shape[1] - 2 * margen - ancho * BARRAS + 1) // 2
    return [encendido[arriba:, x + i * ancho + ancho // 2 - 1].mean() for i in range(BARRAS)]


def es_el_tono(b):
    mal = []
    if max(b) != b[3] or b[3] < 0.3:
        mal.append("la más alta no es la cuarta")
    if not (b[9] > b[6] + 0.1 and b[9] > b[11]):
        mal.append("no se ve el tercer armónico")
    return [f"{x}: {[round(100 * v) for v in b]}" for x in mal]


def mira(fotos):
    mal = []
    for n in ("suena", "puesto", "pestana", "vuelve"):
        mal += [f"{n}: {x}" for x in es_el_tono(barras(recorta(fotos[n], CHICO), 3, 2))]
    for n in ("pausa", "quitado", "parado"):
        if recorta(fotos[n], CHICO).any():
            mal.append(f"{n}: quedan barras")
    # La lista está debajo hasta que se abre la pestaña.
    for n in ("pestana", "vuelve", "parado"):
        e = recorta(fotos[n], GRANDE)
        arriba = e.shape[0] * 2 // 5
        ancho = (e.shape[1] - 20) // 4
        ondas = [e[:arriba, 4 + c * (ancho + 4):4 + c * (ancho + 4) + ancho] for c in range(4)]
        altos = [int(o.any(axis=1).sum()) for o in ondas]
        if n == "parado":
            if altos != [1] * 4 or e[arriba:].any():
                mal.append(f"{n}: la pestaña se sigue moviendo: {altos}")
            continue
        mal += [f"{n}, la pestaña: {x}" for x in es_el_tono(barras(e, 4, arriba + 3))]
        # La muestra va de -64 a 64: media altura.
        if abs(altos[0] - ondas[0].shape[0] / 2) > 2 or altos[1:] != [1] * 3:
            mal.append(f"{n}: no es la onda de un solo canal: {altos}")
    return mal


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa")
    ap.add_argument("maquinas", nargs="*")
    ap.add_argument("--fotos")
    ar = ap.parse_args()
    subprocess.run([amiga.DASH / "dash", AQUI / "pruebas/pide.dash", "-o", AQUI / "build/pide"], check=True)
    fallos = 0
    for maquina in ar.maquinas or ["mui", "mui32"]:
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "tono.mod").write_bytes(tono())
            ordenes = []
            for n, pasos in PASOS.items():
                ordenes += [*pide(*pasos), f"{amiga.emu_run.shot_tool()} 0 DH0:{n}.ppm"]
            r = amiga.corre([*ordenes, *pide("QUIT")], [d / "tono.mod"], maquina, tope=100, fondo=[str(Path(ar.programa).resolve())],
                            guarda=str(d / "disco"))
            salida = "".join(x.output or "" for x in r)
            mal = ["no acabó"] if any(x.timed_out for x in r) else []
            estados = [x.split("[")[1].split("]")[0] for x in salida.splitlines() if x.startswith("GETSTATE")]
            if estados != ["PAUSED", "PLAYING", "STOPPED"]:
                mal.append(f"estados: {estados}")
            fotos = {}
            for n in PASOS:
                f = next(iter((d / "disco").rglob(f"{n}.ppm")), None)
                if f is None:
                    mal.append(f"falta la captura {n}")
                    continue
                im = Image.open(f).convert("RGB")
                if ar.fotos:
                    im.save(f"{ar.fotos}/{maquina}-{n}.png")
                fotos[n] = np.asarray(im)
            if len(fotos) == len(PASOS):
                mal += mira(fotos)
        fallos += len(mal)
        print(f"{maquina}: {len(mal)} mal")
        for x in mal:
            print("   ", x)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
