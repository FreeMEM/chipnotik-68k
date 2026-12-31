#!/usr/bin/env python3
"""Corre programas en un Amiga emulado, sin ventana, y si se pide graba lo que suena.

    pruebas/amiga.py [--maquina a1200|a500|coffin|coffin-fsuae] [--graba sale.wav] [--tope segundos] [--foto s.png]
                      [--fichero f]... "programa argumentos"...

Se apoya en tools/emu_run.py de Dash (DASH dice dónde está), que necesita sus variables: DASH_KICKSTART,
DASH_KICKSTART_A500 y DASH_EMU_SYS. Los programas ya van compilados; los ficheros quedan en el disco del que arrancan.
Con --graba, la salida de sonido del emulador va a un fichero en vez de a los altavoces.

Las máquinas "mui" y "mui32" llevan MUI, para la ventana: quieren DASH_EMU_SYS_MUI y DASH_EMU_SYS_32_MUI. "muired" tiene
además la red del PC, sin AmiSSL. "muissl" lleva también AmiSSL: quiere DASH_EMU_SYS_MUISSL, un sistema con MUI al que se le haya pasado
tools/emu_sys_amissl.sh de Dash, que le pone también la autoridad de las pruebas.

La máquina "coffin" es un CoffinOS entero en Amiberry (68040 con JIT, tarjeta gráfica, MUI): tools/coffin de Dash. Con
"coffin-fsuae", el mismo sistema en FS-UAE. Quieren DASH_KICKSTART_32 y DASH_EMU_DISK_COFFIN, y arranca siempre una copia del disco, que se tira al acabar.
"""

import argparse
import os
import shutil
import subprocess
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
    # Con MUI y sitio de sobra, para la ventana. El segundo, con AmigaOS 3.2 y su Workbench.
    "mui": ("DASH_KICKSTART", "A1200", ""),
    "mui32": ("DASH_KICKSTART_32", "A1200", ""),
    # Con AmiSSL además, y la red del PC.
    "muissl": ("DASH_KICKSTART", "A1200", "bsdsocket_library = 1\n"),
    # Con AmiSSL y deprisa: para lo que son muchas conexiones y no se mira lo que tardan.
    "muisslrapido": ("DASH_KICKSTART", "A1200", "cpu = 68040-NOMMU\njit_compiler = 1\nuae_cpu_speed = max\nzorro_iii_memory = 65536\n"
                                                "bsdsocket_library = 1\n"),
    "muired": ("DASH_KICKSTART", "A1200", "bsdsocket_library = 1\n"),
    "coffin-fsuae": ("DASH_KICKSTART_32", "A1200", emu_run.COFFIN_CONFIG),
}


# De dónde salen los ficheros del sistema, si no es DASH_EMU_SYS, y si arranca el Workbench.
SISTEMAS = {"mui": ("DASH_EMU_SYS_MUI", False), "mui32": ("DASH_EMU_SYS_32_MUI", True),
            "muired": ("DASH_EMU_SYS_MUI", False), "muissl": ("DASH_EMU_SYS_MUISSL", False),
            "muisslrapido": ("DASH_EMU_SYS_MUISSL", False)}


def corre(ordenes, ficheros=(), maquina="a1200", graba=None, tope=60.0, fondo=(), guarda=None, foto=None):
    """ordenes: textos "programa argumentos"; fondo: otras que se quedan corriendo, con su salida en bg0.txt, bg1.txt... de
    la carpeta guarda, donde se copia el disco al acabar. En ficheros puede haber carpetas. Da los resultados de emu_run (.output y .rc)."""
    disco = {}
    if maquina.startswith("coffin"):
        # Los programas y los ficheros están en DASHRUN:, que no es la carpeta en la que arrancan.
        nombres = {Path(f).name for f in ficheros}
        en_su_sitio = lambda o: " ".join("DASHRUN:" + x if x in nombres else x for x in o.split(" "))
        ordenes, fondo = [en_su_sitio(o) for o in ordenes], [en_su_sitio(o) for o in fondo]
        disco = dict(disk=os.environ["DASH_EMU_DISK_COFFIN"])
    if maquina == "coffin":
        return _amiberry(disco, graba, _comun(ordenes, ficheros, tope, fondo, guarda, foto))
    rom, modelo, config = MAQUINAS[maquina]
    if maquina in SISTEMAS:
        disco = dict(system=os.environ[SISTEMAS[maquina][0]], workbench=SISTEMAS[maquina][1])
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
            return emu_run.run_programs(kickstart=os.environ.get(rom), model=modelo, extra_config=config, **disco,
                                        **_comun(ordenes, ficheros, tope, fondo, guarda, foto))
        finally:
            os.environ["PATH"] = antes


def _comun(ordenes, ficheros, tope, fondo, guarda, foto):
    partes = [o.partition(" ") for o in ordenes]
    return dict(programs=[p[0] for p in partes], args=[p[2] for p in partes], timeout=tope, keep=guarda,
                background=[(f.partition(" ")[0], f.partition(" ")[2]) for f in fondo], screenshot=foto,
                on_disk=lambda hd: [(shutil.copytree(f, Path(hd) / Path(f).name) if Path(f).is_dir() else shutil.copy(f, hd))
                                    for f in ficheros])


def _amiberry(disco, graba, comun):
    antes = os.environ["PATH"]
    with tempfile.TemporaryDirectory() as d:
        crudo = Path(d) / "sonido.raw"
        if graba:
            # Un amiberry de paso: el controlador "disk" de SDL escribe el sonido tal cual en un fichero. No lo pide al ritmo al que
            # sale y mete cortes de unas milésimas con cualquier programa: para juzgar el sonido, "coffin-fsuae".
            paso = Path(d) / "amiberry"
            paso.write_text(f'#!/bin/sh\nexport SDL_AUDIODRIVER=disk SDL_AUDIO_DRIVER=disk SDL_DISKAUDIOFILE="{crudo}" '
                            f'SDL_AUDIO_DISK_OUTPUT_FILE="{crudo}"\nexec "{shutil.which("amiberry")}" "$@"\n')
            paso.chmod(0o755)
            os.environ["PATH"] = f"{d}:{antes}"
        try:
            r = emu_run.run_programs(kickstart=os.environ["DASH_KICKSTART_32"], emulator="amiberry",
                                     amiberry_config=emu_run.COFFIN_AMIBERRY, **disco, **comun)
        finally:
            os.environ["PATH"] = antes
        if graba and crudo.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", "44100", "-ac", "2", "-i", crudo, "-ar", "48000",
                            "-c:a", "pcm_s16le", graba], check=True)
        return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ordenes", nargs="+")
    ap.add_argument("--maquina", choices=[*MAQUINAS, "coffin"], default="a1200")
    ap.add_argument("--graba")
    ap.add_argument("--foto", help="captura de la pantalla del Amiga a los --cuando segundos de arrancar")
    ap.add_argument("--cuando", type=float, default=20.0)
    ap.add_argument("--tope", type=float, default=60.0)
    ap.add_argument("--fichero", action="append", default=[])
    ar = ap.parse_args()
    mal = 0
    for r in corre(ar.ordenes, ar.fichero, ar.maquina, ar.graba, ar.tope,
                   foto=(ar.cuando, ar.foto) if ar.foto else None):
        print(f"== {r.name}: {'no acabó' if r.timed_out else f'código {r.rc}'}")
        print(r.output or "", end="")
        mal |= r.timed_out
    sys.exit(1 if mal else 0)
