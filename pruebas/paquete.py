#!/usr/bin/env python3
"""El paquete, como lo tendrá quien lo baje: se descomprime, se abre su cajón en un Workbench 3.2 y se lanza con su icono.

    pruebas/paquete.py build/Chipnotik.lha [--fotos CARPETA]

Mira que los ficheros sean los de build/paquete, que arranque, que toque lo que se le mande y que hable inglés, que es lo que
sale sin idioma puesto. Quiere las variables de pruebas/amiga.py y un lha en el PC.
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import amiga
from hace_mod import azar
from ventana import pide

AQUI = Path(__file__).resolve().parent.parent
DEBE = {"Chipnotik.info", "Chipnotik.readme", "Chipnotik/Chipnotik", "Chipnotik/Chipnotik.info", "Chipnotik/README", "Chipnotik/README.info", "Chipnotik/LEEME",
        "Chipnotik/LEEME.info", "Chipnotik/Instalar", "Chipnotik/Instalar.info", "Chipnotik/Catalogs/english/Chipnotik.catalog", "Chipnotik/Licenses/LICENSE-MIT", "Chipnotik/Licenses/LICENSE-APACHE"}
# Lo que propone Hangar va siempre con su licencia: o los dos o ninguno.
DE_HANGAR = {"Chipnotik/Ofrece", "Chipnotik/Licenses/GPL-3-Ofrece"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lha", type=Path)
    ap.add_argument("--fotos", type=Path)
    ar = ap.parse_args()
    for h in ("pide", "bancada"):
        subprocess.run([Path(os.environ["DASH"]) / "dash", AQUI / f"pruebas/{h}.dash", "-o", AQUI / f"build/{h}"], check=True)
    mal = []
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        subprocess.run(["lha", "xq", ar.lha.resolve()], cwd=d, check=True, stdout=subprocess.DEVNULL)
        hay = {str(f.relative_to(d)) for f in d.rglob("*") if f.is_file()}
        debe = DEBE | DE_HANGAR if hay & DE_HANGAR else DEBE
        print("con Ofrece" if hay & DE_HANGAR else "sin Ofrece")
        if hay != debe:
            mal.append(f"sobra {hay - debe}, falta {debe - hay}")
        for f in hay:
            orig = AQUI / "build/paquete" / f
            if orig.exists() and orig.read_bytes() != (d / f).read_bytes():
                mal.append(f"{f} no es el que se metió")
        (d / "uno.mod").write_bytes(azar(11, 6))
        cajon = "WINDOW 'DH0:Chipnotik' OPEN"
        ordenes = [f"""{AQUI / "build/bancada"} @200 "{cajon}" @250 "ICON WINDOW 'DH0:Chipnotik' NAMES 'Chipnotik' OPEN" @150""",
                   *pide("@PUERTO", "@ESPERA 100", "@HAY Chipnotik", "OPEN DH0:uno.mod", "GETSTATE", "OPEN DH0:nada.mod", "GETERROR", "@ESPERA 250", "VERSION", "QUIT")]
        r = amiga.corre(ordenes, [d / "Chipnotik", d / "Chipnotik.info", d / "uno.mod"], "mui32", tope=60,
                        foto=[(float(x), f"{ar.fotos}/paquete-{x}.png") for x in (10, 12, 14, 17, 20)] if ar.fotos else None)
    sale = "".join(x.output or "" for x in r)
    for e in ("@HAY Chipnotik -> true", "[azar 11]", "[PLAYING]", "doesn't exist", "[Chipnotik ", "QUIT -> 0"):
        if e not in sale:
            mal.append(f"falta {e!r}")
    if mal:
        print(sale)
    print(*([f"MAL  {x}" for x in mal] or ["bien"]), sep="\n")
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
