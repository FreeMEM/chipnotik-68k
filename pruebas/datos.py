#!/usr/bin/env python3
"""Saca los datos (musica/datos.dash) de canciones buenas y de copias estropeadas, vigilando cada lectura.

    pruebas/datos.py canción... [--veces N]

De las buenas enseña el formato y los nombres. De cada una hace N copias rotas (pruebas/hace_mod.py) y mira que no se lea nada
fuera de su búfer ni quede memoria sin soltar. Pide DASH y clang.
"""

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

from aguanta import construye
from hace_mod import rompe

AQUI = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canciones", nargs="+")
    ap.add_argument("--veces", type=int, default=200)
    a = ap.parse_args()
    sale = AQUI / "build/datos_vigila"
    construye(sale, AQUI / "pruebas/datos.dash", 3)
    r = subprocess.run([sale, *a.canciones], capture_output=True)
    print(r.stdout.decode("latin-1"))
    mal = r.returncode != 0
    with tempfile.TemporaryDirectory() as t:
        for c in a.canciones:
            bueno = Path(c).read_bytes()
            van = []
            for i in range(a.veces):
                f = Path(t) / f"{i}"
                f.write_bytes(rompe(i, bueno))
                van.append(f)
            for i in range(0, len(van), 50):
                r = subprocess.run([sale, *van[i:i + 50]], capture_output=True)
                if r.returncode or r.stderr:
                    mal = True
                    print(f"MAL {c}, copias {i} a {i + 50}: {r.returncode} {r.stderr[:300]!r}")
    print("MAL" if mal else f"bien: {len(a.canciones)} canciones, {len(a.canciones) * a.veces} copias rotas")
    return mal


if __name__ == "__main__":
    sys.exit(main())
