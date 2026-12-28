#!/usr/bin/env python3
"""Corre programas en un Amiga emulado, sin ventana, y si se pide graba lo que suena.

    pruebas/amiga.py [--maquina a1200|a500] [--graba sale.wav] [--tope segundos] [--fichero f]... "programa argumentos"...

Se apoya en tools/emu_run.py de Dash (DASH dice dónde está), que necesita sus variables: DASH_KICKSTART,
DASH_KICKSTART_A500 y DASH_EMU_SYS. Los programas ya van compilados; los ficheros quedan en el disco del que arrancan.
Con --graba, la salida de sonido del emulador va a un fichero en vez de a los altavoces.
"""

import argparse
import os
import shutil
import sys
import tempfile
from pathlib import Path

if "DASH" not in os.environ:
    sys.exit("falta la variable DASH: el repositorio de Dash")
DASH = Path(os.environ["DASH"])
sys.path.insert(0, str(DASH / "tools"))
import emu_run   # noqa: E402

# El A500, a su paso: 68000 a 7 MHz, 512 KB de chip y 512 KB lentos. El A1200, 68020 a 14 MHz y 2 MB de chip.
MAQUINAS = {
    "a1200": ("DASH_KICKSTART", "A1200", "fast_memory = 0\nuae_cpu_speed = real\n"),
    "a1200rapido": ("DASH_KICKSTART", "A1200", ""),
    "a500": ("DASH_KICKSTART_A500", "A500", "amiga_model = A500\nchip_memory = 512\nslow_memory = 512\nfast_memory = 0\n"
                                            "uae_cpu_speed = real\n"),
    "a500fast": ("DASH_KICKSTART_A500", "A500", "amiga_model = A500\nchip_memory = 1024\nfast_memory = 4096\n"
                                                "uae_cpu_speed = real\n"),
}


def corre(ordenes, ficheros=(), maquina="a1200", graba=None, tope=60.0, fondo=(), guarda=None):
    """ordenes: textos "programa argumentos"; fondo: otras que se quedan corriendo, con su salida en bg0.txt, bg1.txt... de
    la carpeta guarda, donde se copia el disco al acabar. Da los resultados de emu_run (.output y .rc)."""
    rom, modelo, config = MAQUINAS[maquina]
    antes = os.environ["PATH"]
    with tempfile.TemporaryDirectory() as d:
        if graba:
            # emu_run arranca el emulador mudo: un fs-uae de paso le pone el sonido a un fichero (OpenAL Soft).
            config += "volume = 100\nuae_sound_output = exact\nuae_sound_stereo_separation = 10\nuae_sound_interpol = none\n"
            conf = Path(d) / "alsoft.conf"
            conf.write_text(f"[general]\ndrivers = wave\nfrequency = 44100\nchannels = stereo\nsample-type = int16\n"
                            f"[wave]\nfile = {Path(graba).resolve()}\n")
            paso = Path(d) / "fs-uae"
            paso.write_text(f'#!/bin/sh\nexport ALSOFT_DRIVERS=wave ALSOFT_CONF="{conf}"\nexec "{shutil.which("fs-uae")}" "$@"\n')
            paso.chmod(0o755)
            os.environ["PATH"] = f"{d}:{antes}"
        try:
            partes = [o.split(" ", 1) for o in ordenes]
            return emu_run.run_programs([p[0] for p in partes], timeout=tope, kickstart=os.environ.get(rom), model=modelo,
                                        extra_config=config, args=[p[1] if len(p) > 1 else "" for p in partes],
                                        background=[tuple(f.split(" ", 1)) if " " in f else (f, "") for f in fondo],
                                        keep=guarda, on_disk=lambda hd: [shutil.copy(f, hd) for f in ficheros])
        finally:
            os.environ["PATH"] = antes


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ordenes", nargs="+")
    ap.add_argument("--maquina", choices=MAQUINAS, default="a1200")
    ap.add_argument("--graba")
    ap.add_argument("--tope", type=float, default=60.0)
    ap.add_argument("--fichero", action="append", default=[])
    ar = ap.parse_args()
    mal = 0
    for r in corre(ar.ordenes, ar.fichero, ar.maquina, ar.graba, ar.tope):
        print(f"== {r.name}: {'no acabó' if r.timed_out else f'código {r.rc}'}")
        print(r.output or "", end="")
        mal |= r.timed_out
    sys.exit(1 if mal else 0)
