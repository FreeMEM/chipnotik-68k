#!/usr/bin/env python3
"""Abre y toca módulos estropeados vigilando cada lectura y cada escritura: ni una fuera de su búfer.

    pruebas/aguanta.py cancion.mod [...] [--veces N]

De cada uno hace N copias rotas (pruebas/hace_mod.py) y las toca con pruebas/traza.dash en el PC. Los búferes de Dash no
comprueban sus límites, y en un Amiga salirse cuelga el ordenador, así que aquí el C que genera Dash se compila con una
comprobación en cada acceso. También mira que lo que se le daría a Paula caiga siempre dentro de la memoria de las
muestras. DASH dice dónde está el repositorio de Dash; pide clang.
"""

import argparse
import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from hace_mod import rompe

AQUI = Path(__file__).resolve().parent.parent
TICS = 4000

# Apunta los búferes que se piden y mira que cada acceso caiga entero en uno.
VIGILA = """
static struct { char *p; long n; } _vig[512];
static void _vig_mal(const char *q, long d, long n) { fprintf(stderr, "FUERA %s %ld %ld\\n", q, d, n); fflush(stdout); _Exit(99); }
static void _vig_mira(void *b, long d, long n) {
    int i;
    for (i = 0; i < 512; i++) if (_vig[i].p && (char *)b >= _vig[i].p && (char *)b <= _vig[i].p + _vig[i].n) {
        if ((char *)b + d < _vig[i].p || (char *)b + d + n > _vig[i].p + _vig[i].n) _vig_mal("de su sitio", d, n);
        return;
    }
    _vig_mal("de todo", d, n);
}
static void *_vig_apunta(void *p, long n) {
    int i;
    for (i = 0; i < 512; i++) if (!_vig[i].p || _vig[i].p == (char *)p) { _vig[i].p = p; _vig[i].n = n; return p; }
    _vig_mal("sin apuntar", 0, n);
    return p;
}
static void _vig_quita(void *p) {
    int i;
    for (i = 0; i < 512; i++) if (p && _vig[i].p == (char *)p) { _vig[i].p = 0; return; }
}
#define _vig_lee(f, b, n) ({ long _vig_n = (n); if (_vig_n > 0) _vig_mira((void *)(unsigned long)(b), 0, _vig_n); Read(f, b, _vig_n); })
"""


def construye(sale: Path, fuente: Path = AQUI / "pruebas/traza.dash", bufs: int = 5) -> None:
    """Compila ese programa, que pide al menos tantos búferes, con un clang de paso que le añade la vigilancia al C de Dash."""
    ancho = {"byte": 1, "word": 2, "long": 4}

    def con_vigilancia(c: str) -> str:
        c = c.replace("#include <stdio.h>", "#include <stdio.h>\n#include <stdlib.h>" + VIGILA, 1)
        for que in ("get", "set"):
            for tipo, n in ancho.items():
                c, veces = re.subn(rf"(static \w+ _dash_buffer_{que}_{tipo}\(APTR buffer, LONG offset[^)]*\) \{{\n)",
                                   rf"\1    _vig_mira(buffer, offset, {n});\n", c)
                if veces != 1 and f"_dash_buffer_{que}_{tipo}(" in c:
                    sys.exit(f"no sé vigilar buffer_{que}_{tipo}: Dash ha cambiado")
        c, veces = re.subn(r"\(LONG\)\(_DashP\)_dash_alloc_buffer\((.+)\);", r"(LONG)(_DashP)_vig_apunta(_dash_alloc_buffer(\1), \1);", c)
        if veces < int(os.environ.get("VIGILA_BUFERES", 0)):
            sys.exit("no encuentro dónde se piden los búferes: Dash ha cambiado")
        # Lo que se llena de una vez, lo que se lee del fichero y lo que se suelta.
        for busca, pone in ((r"(static void _dash_buffer_fill\(APTR buffer, LONG offset, LONG length, UBYTE value\) \{\n)",
                             r"\1    if (length > 0) _vig_mira(buffer, offset, length);\n"),
                            (r"(static void _dash_buffer_copy\([^)]*\) \{\n)",
                             r"\1    if (length > 0) { _vig_mira(dest, dest_offset, length); _vig_mira(src, src_offset, length); }\n"),
                            (r"(static void _dash_free_buffer\(APTR buffer\) \{\n)", r"\1    _vig_quita(buffer);\n"),
                            (r"\bRead\((?=\w*fichero)", "_vig_lee(")):
            c, veces = re.subn(busca, pone, c)
            if not veces and (nombre := re.search(r"_dash_\w+", busca)) and nombre[0] + "(" in c:
                sys.exit(f"no sé vigilar {busca}: Dash ha cambiado")
        return c

    if len(sys.argv) > 1 and sys.argv[1] == "--clang":
        for a in sys.argv[2:]:
            if a.endswith("prog.c"):
                Path(a).write_text(con_vigilancia(Path(a).read_text(errors="surrogateescape")), errors="surrogateescape")
        os.execv(os.environ["CLANG_DE_VERDAD"], ["clang", *sys.argv[2:]])
    sale.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        paso = Path(d) / "clang"
        paso.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).resolve()}" --clang "$@"\n')
        paso.chmod(0o755)
        subprocess.run([Path(os.environ["DASH"]) / "dash", "--linux", "--x64", "--gcc", fuente, "-o", sale],
                       check=True, stdout=subprocess.DEVNULL,
                       env=dict(os.environ, VIGILA_BUFERES=str(bufs), CLANG_DE_VERDAD=shutil.which("clang") or "", PATH=f"{d}:{os.environ['PATH']}"))


def prueba(programa: Path, ruta: Path, semilla: int):
    """Da el motivo si va mal, y si llegó a abrirse."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "roto"
        f.write_bytes(rompe(semilla, ruta.read_bytes()))
        try:
            r = subprocess.run([programa, f, str(TICS), *(["tarde"] if semilla & 1 else [])], capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            return f"{ruta.name} {semilla}: no acaba", False
        sale = r.stdout.decode("latin-1")
        if r.returncode not in (0, 5):
            return f"{ruta.name} {semilla}: código {r.returncode}: {r.stderr.decode('latin-1')[:600]}", False
        cabecera = re.search(r"^M (\d+) (\d+) (\d+) (\d+)", sale, re.M)
        if not cabecera:
            return ("" if sale.startswith("ERROR") else f"{ruta.name} {semilla}: sin salida"), False
        bytes_ = int(cabecera[4]) + 2
        for donde, palabras in re.findall(r"[nb](-?\d+),(-?\d+)", sale):
            donde, palabras = int(donde), int(palabras)
            if donde < 0 or donde & 1 or not 1 <= palabras <= 65535 or donde + palabras * 2 > bytes_:
                return f"{ruta.name} {semilla}: Paula leería {palabras} palabras desde {donde}, y hay {bytes_} bytes", True
        return "", True


def main() -> int:
    if sys.argv[1:2] == ["--clang"]:
        construye(Path())
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rutas", nargs="+", type=Path)
    ap.add_argument("--veces", type=int, default=50)
    ar = ap.parse_args()
    programa = AQUI / "build/traza_vigilada"
    construye(programa)
    casos = [(programa, r, s) for r in ar.rutas for s in range(ar.veces)]
    mal = abiertos = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) // 2)) as grupo:
        for motivo, abierto in grupo.map(lambda c: prueba(*c), casos):
            abiertos += abierto
            if motivo:
                mal += 1
                if mal <= 10:
                    print("  MAL " + motivo)
    print(f"{len(casos)} copias rotas, {abiertos} se abren y se tocan, {mal} mal")
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
