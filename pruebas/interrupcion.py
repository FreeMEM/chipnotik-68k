#!/usr/bin/env python3
"""Mira que lo que corre dentro de la interrupción solo haga cuentas.

    pruebas/interrupcion.py [programa.dash] [función]

Con ahi_tarea como función, mira la tarea que alimenta a AHI.

Saca el C que genera Dash y sigue todas las llamadas desde paula_fase(). Falla si alguna pide memoria, escribe texto o
llama al sistema: en una interrupción, eso cuelga el Amiga. DASH dice dónde está el repositorio de Dash.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
if "DASH" not in os.environ:
    sys.exit("falta la variable DASH: el repositorio de Dash")
DASH = Path(os.environ["DASH"])

# Lo del runtime de Dash que solo hace cuentas o mira la memoria.
VALE = {"_DASH_MUL", "_DASH_DIV", "_DASH_MOD", "_DASH_NN", "_DASH_NNW", "__typeof__",
        "_dash_buffer_get_byte", "_dash_buffer_get_word", "_dash_buffer_get_long",
        "_dash_buffer_copy",  # CopyMem() se puede llamar desde una interrupción.
        "_dash_buffer_set_byte", "_dash_buffer_set_word", "_dash_buffer_set_long"}
# Y lo que además puede hacer la tarea que alimenta a AHI, que no corre en una interrupción pero tampoco es el programa.
DE_LA_TAREA = {"_dash_time_ms", "_dash_buffer_fill"}
# Y solo en la función con la que empieza: apuntarse las cuatro voces, que no toca nadie más, y soltarlas al final.
AL_EMPEZAR = {"_dash_obj_set", "_dash_release"}
# Las tres primeras son de las instrucciones en ensamblador: move.w (a0).
DE_C = {"w", "l", "b", "if", "while", "for", "switch", "return", "sizeof", "volatile"}


def main() -> int:
    programa = Path(sys.argv[1] if len(sys.argv) > 1 else AQUI / "chipnotik.dash").resolve()
    primera = sys.argv[2] if len(sys.argv) > 2 else "paula_fase"
    with tempfile.TemporaryDirectory() as d:
        sale = Path(d) / "p.c"
        subprocess.run([sys.executable, "-m", "compiler.main", programa, "-o", sale], cwd=DASH, check=True,
                       stdout=subprocess.DEVNULL)
        c = sale.read_text(errors="replace")
    funciones = {m[1]: m[2] for m in re.finditer(r"^static [\w\* ]+?(\w+)\([^;{]*\) \{\n(.*?)^\}", c, re.M | re.S)}
    if primera not in funciones:
        print(f"no encuentro {primera}")
        return 2
    vale = VALE | (DE_LA_TAREA if primera == "ahi_tarea" else set())
    pendientes, vistas, mal = [primera], set(), []
    while pendientes:
        f = pendientes.pop()
        if f in vistas:
            continue
        vistas.add(f)
        for otra in sorted(set(re.findall(r"\b([A-Za-z_]\w*)\s*\(", funciones[f])) - DE_C - vale - (AL_EMPEZAR if f == primera == "ahi_tarea" else set())):
            # Las funciones de Dash, no las de su runtime, se siguen por dentro.
            if otra in funciones and not otra.startswith("_dash_"):
                pendientes.append(otra)
            elif otra not in ("__asm__", "LONG", "APTR", "UBYTE", "UWORD", "ULONG"):
                mal.append(f"{f} llama a {otra}")
    for m in mal:
        print("MAL " + m)
    print(f"{len(vistas)} funciones en la interrupción, {len(mal)} llamadas que no deberían estar")
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
