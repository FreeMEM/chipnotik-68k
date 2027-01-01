#!/usr/bin/env python3
"""Toca módulos estropeados con el programa de verdad, en un Amiga emulado, y mira que siga en pie.

    pruebas/rotos.py Chipnotik cancion... [--copias N] [--maquina a1200 a500fast mui]

Reparte N copias rotas (pruebas/hace_mod.py) entre las canciones, las abre de una en una por ARexx y deja sonar cada una un
momento, dos vueltas. Cada OPEN tiene que tocarla o decir por qué no, sin tardar, y la segunda vuelta no puede gastar memoria.
Al final Chipnotik tiene que tocar una sana, soltar los canales y cerrarse. En "mui", con su ventana. Si alguna escribe donde no debe lo ve pruebas/aguanta.py, en el PC: esto
es para lo que solo pasa en el Amiga, como una dirección impar en un 68000. Pide DASH y las variables de pruebas/amiga.py.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import amiga
from hace_mod import azar, rompe
from mando import pide

AQUI = Path(__file__).resolve().parent.parent
CANALES = str(AQUI / "build/canales")
# Milésimas para abrir una. La sana que más tarda de las que se usan se queda en la cuarta parte.
TOPE = {"a500fast": 12000}
TOPE_NORMAL = 5000


def prueba(programa: Path, maquina: str, canciones: list[Path], copias: int, d: Path, salida: Path | None) -> list[str]:
    (d / "sana.mod").write_bytes(azar(11))
    rotas = []
    for i in range(copias):
        de = canciones[i % len(canciones)]
        rotas.append(d / f"r{i}{de.suffix}")
        rotas[-1].write_bytes(rompe(i, de.read_bytes()))
    pedidas = [o for r in rotas for o in (f"OPEN {r.name}", "@ESPERA 25", "GETERROR", "GETPOS")]
    pedidas += ["OPEN sana.mod", "@ESPERA 30", "GETSTATE", "STOP", "@ESPERA 20", "@LIBRE"]
    vuelta = pide(maquina, *pedidas)
    fondo = [str(programa) + ("" if maquina.startswith("mui") else " SINVENTANA")]
    # Con ventana, se espera a que esté: el tope es para abrir una canción, no el programa.
    ordenes = [*pide(maquina, "@PUERTO", *(["@VENTANA"] if maquina.startswith("mui") else [])), *vuelta, *vuelta, *pide(maquina, "QUIT", "@ESPERA 30"), CANALES]
    r = amiga.corre(ordenes, [d / "sana.mod", *rotas], maquina, tope=60 + 6 * copias, fondo=fondo)
    mal = [f"no acaba: se quedó en la orden {i}" for i, x in enumerate(r) if x.timed_out][:1]
    s = "".join(x.output or "" for x in r)
    if salida:
        salida.write_text(s)
    # Lo que hacía el programa cuando no contestó, si pasó. "espera 00000100" es que esperaba al disco: con el PC muy cargado, alguna
    # vez el emulador tarda más de 20 segundos en darle un fichero. Se repite, y si no vuelve a salir en el mismo, era eso.
    mal += re.findall(r"^ATASCO .*|^PILA .*", s, re.M)
    abiertas = dict(re.findall(r"^OPEN (r\d+\.\w+) -> (-?\d+) ", s, re.M))
    motivos = re.findall(r"^OPEN (r\d+\.\w+) -> 10 .*\nGETERROR -> 0 \[(.*)\]", s, re.M)
    for x in rotas:
        if abiertas.get(x.name) not in ("0", "10"):
            mal.append(f"{x.name}: {abiertas.get(x.name, 'sin respuesta')}")
    mal += [f"{nombre}: no dice por qué" for nombre, motivo in motivos if not motivo.startswith(nombre + ": ")]
    tardan = sorted(((int(ms), nombre) for nombre, ms in re.findall(r"^OPEN (r\d+\.\w+) -> .* (\d+)$", s, re.M)), reverse=True)
    mal += [f"{nombre}: tarda {ms} ms en abrirse" for ms, nombre in tardan if ms > TOPE.get(maquina, TOPE_NORMAL)]
    if len(re.findall(r"^GETPOS -> 0 ", s, re.M)) != 2 * copias:
        mal.append("no siempre contesta por dónde va")
    if s.count("GETSTATE -> 0 [PLAYING]") != 2:
        mal.append("la sana ya no suena")
    if not s.endswith("canales libres\n"):
        mal.append(f"no suelta los canales: {s[-80:]!r}")
    libre = [int(x) for x in re.findall(r"^libre (\d+)$", s, re.M)]
    # Con ventana, MUI se guarda unos cientos de bytes por su cuenta.
    if len(libre) != 2 or libre[0] - libre[1] > (4096 if maquina.startswith("mui") else 0):
        mal.append(f"falta memoria: {libre}")
    print(f"  {maquina}: {copias} copias, tocó {list(abiertas.values()).count('0')} y rechazó {list(abiertas.values()).count('10')}; la que más, "
          f"{tardan[0][0] if tardan else 0} ms; memoria {libre}")
    return mal


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa", type=Path)
    ap.add_argument("canciones", type=Path, nargs="+")
    ap.add_argument("--copias", type=int, default=60)
    ap.add_argument("--maquina", nargs="+", default=["a1200", "a500fast"])
    ap.add_argument("--salida", type=Path, help="guarda aquí todo lo que contesta")
    ar = ap.parse_args()
    for x in ("pide", "canales"):
        subprocess.run([f"{os.environ['DASH']}/dash", str(AQUI / f"pruebas/{x}.dash"), "-o", str(AQUI / f"build/{x}")], check=True)
    malas = 0
    for m in ar.maquina:
        with tempfile.TemporaryDirectory() as d:
            mal = prueba(ar.programa.resolve(), m, ar.canciones, ar.copias, Path(d), ar.salida)
        print("MAL " if mal else "bien", m, *(f"\n     {x}" for x in mal))
        malas += bool(mal)
    return 1 if malas else 0


if __name__ == "__main__":
    sys.exit(main())
