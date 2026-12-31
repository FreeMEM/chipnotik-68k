#!/usr/bin/env python3
"""Los iconos del paquete: el cajón, el programa, los textos y, si está, el instalador.

    empaquetar/iconos.py CAJON          # CAJON es build/paquete/Chipnotik: escribe los de dentro y, al lado, el suyo
    empaquetar/iconos.py --lamina x.png # cómo se ven

Cada .info lleva dos dibujos: el de cuatro colores, que es el que enseña AmigaOS 3.0 y 3.1, y detrás el de color, para
AmigaOS 3.5 en adelante. Los escriben tools/iconos_wb.py y tools/iconos_color.py de Dash; aquí están los dibujos. DASH dice dónde
está el repositorio de Dash; pide rsvg-convert y Pillow.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["DASH"]) / "tools"))
from iconos_color import poner  # noqa: E402
from iconos_wb import AZUL, BLANCO, GRIS, NEGRO, WBDRAWER, WBPROJECT, WBTOOL, Lienzo, cajon, documento, info, instalador  # noqa: E402

AQUI = Path(__file__).resolve().parent
# El chip con su espiral. Los puntos se han contado algo más altos que anchos: entre una pantalla de 640x256 y una cuadrada.
CHIP = """
......NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN......
......NAAAAAAAAAAANBBBBBBNAAAAAAAAAAAN......
.NNNNNNAAAAAAAAAAAANNNNNNAAAAAAAAAAAANNNNNN.
.NBBBBNAAAAAAAAAAAAAAAAAAAAAAAAAAAAAANBBBBN.
.NNNNNNAAAAAAAAAAABBBBBBBBBAAAAAAAAAANNNNNN.
......NAAAAAAAABBBBBBBBBBBBBBBAAAAAAAN......
.NNNNNNAAAAAABBBBAAAAAAAAAAABBBBAAAAANNNNNN.
.NBBBBNAAAAABBBAAAAAAAAAAAAAAABBBAAAANBBBBN.
.NNNNNNAAAAABBAAAAAABBBBBBAAAAABBAAAANNNNNN.
......NAAAAAAAAAAABBBBAABBBAAAABBBAAAN......
.NNNNNNAAABBBAAAAABBAAAAABBAAAABBBAAANNNNNN.
.NBBBBNAAABBBAAAAABBBAABBBAAAABBBAAAANBBBBN.
.NNNNNNAAAABBBAAAAAABBBBAAAAABBBAAAAANNNNNN.
......NAAAAABBBAAAAAAAAAAAABBBBAAAAAAN......
.NNNNNNAAAAAABBBBAAAAAAAABBBBAAAAAAAANNNNNN.
.NBBBBNAAAAAAAABBBBBBBBBBBBAAAAAAAAAANBBBBN.
.NNNNNNAAAAAAAAAAABBBBBBAAAAAAAAAAAAANNNNNN.
......NAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAN......
......NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN......
""".split()


def chip() -> Lienzo:
    l = Lienzo(len(CHIP[0]), len(CHIP))
    for y, fila in enumerate(CHIP):
        for x, c in enumerate(fila):
            l.punto(x, y, {".": GRIS, "N": NEGRO, "A": AZUL, "B": BLANCO}[c])
    return l


def main() -> None:
    if sys.argv[1] == "--lamina":
        from PIL import Image

        from iconos_color import elegido, normal
        r = Image.new("RGBA", (610, 170), (149, 149, 149, 255))
        colores = {GRIS: (149, 149, 149), NEGRO: (0, 0, 0), BLANCO: (255, 255, 255), AZUL: (59, 103, 162)}
        for n, (svg, l) in enumerate((("cajon", cajon()), ("chipnotik", chip()), ("texto", documento()), ("instalar", instalador()))):
            r.alpha_composite(normal(AQUI / f"{svg}.svg"), (10 + n * 150, 8))
            r.alpha_composite(elegido(AQUI / f"{svg}.svg"), (80 + n * 150, 8))
            for y, fila in enumerate(l.p):
                for x, c in enumerate(fila):
                    for k in range(8):
                        r.putpixel((10 + n * 150 + x * 2 + k % 2, 82 + y * 4 + k // 2), (*colores[c], 255))
        r.save(sys.argv[2])
        return
    dentro = Path(sys.argv[1])
    poner(f"{dentro}.info", info(cajon(), WBDRAWER), AQUI / "cajon.svg", 0, 0, False, ventana=(4, 2))
    poner(dentro / "Chipnotik.info", info(chip(), WBTOOL, pila=16384), AQUI / "chipnotik.svg", 0, 0, False)
    for n, t in enumerate(("README", "LEEME")):
        poner(dentro / f"{t}.info", info(documento(), WBPROJECT, herramienta="SYS:Utilities/MultiView"), AQUI / "texto.svg", 1 + n, 0, False)
    if (dentro / "Instalar").exists():
        poner(dentro / "Instalar.info", info(instalador(), WBPROJECT, herramienta="Installer", tooltypes=["APPNAME=Chipnotik", "MINUSER=AVERAGE", "DEFUSER=AVERAGE"]),
              AQUI / "instalar.svg", 0, 1, False)


if __name__ == "__main__":
    main()
