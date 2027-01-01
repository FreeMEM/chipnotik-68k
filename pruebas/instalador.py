#!/usr/bin/env python3
"""empaquetar/Instalar, con el Installer de verdad y pulsando sus botones.

    pruebas/instalador.py --installer FICHERO [--fotos CARPETA] [--solo nueva encima mismo hangar falta normal simulada deverdad]

FICHERO es el programa Installer de un AmigaOS (se ha probado con el 44.10), que no se puede repartir. Instala lo que haya en
build/paquete/Chipnotik (empaquetar/paquete.sh antes), con un Ofrece de mentira que solo apunta con qué se le llama. Con el de
verdad, si va en el paquete, solo se mira que se abra y que se le pueda decir que no. Quiere las variables de pruebas/amiga.py.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import amiga
from ventana import pide

AQUI = Path(__file__).resolve().parent.parent
PAQUETE = AQUI / "build/paquete/Chipnotik"
# "Proceed", en las dos primeras páginas y en la de elegir el cajón.
SIGUE = "@ENCIMA 140 150"
DONDE = "@ENCIMA 100 134"
OFRECE = '''Main
    t = ""
    for i in (0..arg_count() - 1)
        t = t + "[" + arg(i) + "]"
    end
    Print file_write_text("SYS:ofrecido", t)
end
'''


def arbol(d: Path) -> dict:
    return {str(f.relative_to(d)): f.read_bytes() for f in d.rglob("*") if f.is_file() and f.suffix != ".uaem"}


def instala(ar, nombre, antes=(), pulsa=(SIGUE,), maquina="muisslrapido", nivel="NOVICE", musica=False, ofrece="falso"):
    """Lo que ha quedado en el disco: {ruta: bytes}."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        shutil.copytree(PAQUETE, d / "Baja/Chipnotik", ignore=shutil.ignore_patterns("paquete.txt"))
        shutil.copy(PAQUETE.parent / "Chipnotik.info", d / "Baja")
        if ofrece == "falso":
            shutil.copy(AQUI / "build/ofrece_falso", d / "Baja/Chipnotik/Ofrece")
        elif not ofrece:
            (d / "Baja/Chipnotik/Ofrece").unlink(missing_ok=True)
        shutil.copy(ar.installer, d / "Installer")
        # Un Workbench siempre tiene su Utilities; el sistema de pruebas, no.
        (d / "Utilities").mkdir()
        (d / "Utilities/algo").write_bytes(b"x")
        van = [d / "Baja", d / "Installer", d / "Utilities"]
        if musica:
            (d / "Musica/Chipnotik/Listas").mkdir(parents=True)
            (d / "Musica/Chipnotik/Listas/una").write_bytes(b"la mia")
            (d / "Musica/Chipnotik/Chipnotik").write_bytes(b"el de antes")
            van.append(d / "Musica")
        pasos = ["@ESPERA 200"]
        for p in pulsa:
            pasos += [p, "@ESPERA 150"]
        # En el sistema de pruebas no hay ENV:, que en uno de verdad la pone el arranque.
        con_env = [f"{AQUI / 'build/lanza'} C:Assign ENV: SYS:envarc", *pide("@ESPERA 50")] if maquina != "mui" else []
        ordenes = [*con_env, *pide(*antes, "@ESPERA 1"),
                   f"{AQUI / 'build/lanza'} Installer SCRIPT Baja/Chipnotik/Instalar APPNAME Chipnotik MINUSER {nivel} DEFUSER {nivel}",
                   *pide(*pasos, "@ESPERA 400")]
        amiga.corre(ordenes, van, maquina, tope=70, guarda=d / "disco",
                    foto=[(float(x), f"{ar.fotos}/inst-{nombre}-{x}.png") for x in range(6, 30, 2)] if ar.fotos else None)
        return arbol(d / "disco")


def comprueba(hay, cajon, ofrecido=True, donde=True):
    """El paquete entero en ese cajón, el sitio apuntado y Ofrece llamado como toca."""
    mal = []
    debe = {k: v for k, v in arbol(PAQUETE).items() if k not in ("paquete.txt", "Instalar", "Instalar.info", "Ofrece")}
    for k, v in debe.items():
        if hay.get(f"{cajon}/{k}") != v:
            mal.append(f"{cajon}/{k} {'no es el del paquete' if f'{cajon}/{k}' in hay else 'no está'}")
    ruta = f"SYS:{cajon}".encode()
    if donde and hay.get("envarc/Chipnotik.donde", b"").strip() != ruta:
        mal.append(f"apuntado {hay.get('envarc/Chipnotik.donde')}")
    if hay.get("ofrecido") != (b"[chipnotik][" + ruta + b"]" if ofrecido else None):
        mal.append(f"Ofrece {hay.get('ofrecido')}")
    if any("Chipnotik.aqui" in k for k in hay):
        mal.append("se ha quedado la señal")
    return mal


def nueva(ar):
    hay = instala(ar, "nueva")
    return comprueba(hay, "Utilities/Chipnotik") + ([] if "Utilities/Chipnotik.info" in hay else ["sin icono del cajón"])


def encima(ar):
    """Donde estaba el de antes, sin tocar sus listas."""
    hay = instala(ar, "encima", ["@FICHERO ENV:Chipnotik.donde SYS:Musica/Chipnotik"], musica=True)
    return comprueba(hay, "Musica/Chipnotik") + ([] if hay.get("Musica/Chipnotik/Listas/una") == b"la mia" else ["ha tocado las listas"])


def mismo(ar):
    """Sobre el cajón del que se instala: no se estropea."""
    return comprueba(instala(ar, "mismo", ["@FICHERO ENV:Chipnotik.donde SYS:Baja/Chipnotik"]), "Baja/Chipnotik")


def hangar(ar):
    """Lanzado por Hangar no se propone Hangar, y sin Ofrece en el paquete tampoco pasa nada."""
    return comprueba(instala(ar, "hangar", ["@FICHERO T:hangar_installer x"]), "Utilities/Chipnotik", ofrecido=False) \
        + comprueba(instala(ar, "sin_ofrece", ofrece=False), "Utilities/Chipnotik", ofrecido=False)


def falta(ar):
    """Sin AmiSSL avisa, y sin ENVARC: instala igual."""
    return comprueba(instala(ar, "falta", pulsa=(SIGUE, "@ENCIMA 280 150"), maquina="mui"), "Utilities/Chipnotik", donde=False)


def normal(ar):
    """Como sale con doble clic, que pregunta dónde; y en español."""
    return comprueba(instala(ar, "normal", ["@FICHERO ENV:Language spanish"], (SIGUE, SIGUE, DONDE), nivel="AVERAGE"), "Utilities/Chipnotik")


def simulada(ar):
    """Con "Pretend to Install" no toca nada ni propone nada."""
    hay = instala(ar, "simulada", pulsa=(SIGUE, "@ENCIMA 186 50", SIGUE, DONDE), nivel="AVERAGE")
    return [f"ha dejado {k}" for k in hay if k == "ofrecido" or "hipnotik" in k and not k.startswith("Baja/")]


def deverdad(ar):
    """El Ofrece del paquete se abre al acabar, y con "Not now" se va, lo apunta y no deja nada más."""
    if not (PAQUETE / "Ofrece").exists():
        return []
    hay = instala(ar, "deverdad", pulsa=(SIGUE, "@ESPERA 400", "@ESCRIBE n"), ofrece=True)
    sobra = [k for k in hay if "angar" in k or "rasfondo" in k or "achyon" in k]
    return comprueba(hay, "Utilities/Chipnotik", ofrecido=False) + ([] if b"hangar" in hay.get("envarc/DashOfrece", b"") else ["no se ha abierto o no se le ha dicho que no"]) \
        + [f"ha dejado {k}" for k in sobra]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--installer", type=Path, required=True)
    ap.add_argument("--fotos", type=Path)
    ap.add_argument("--solo", nargs="+", choices=["nueva", "encima", "mismo", "hangar", "falta", "normal", "simulada", "deverdad"])
    ar = ap.parse_args()
    dash = Path(os.environ["DASH"]) / "dash"
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "ofrece.dash").write_text(OFRECE)
        for f, s in ((Path(t) / "ofrece.dash", "ofrece_falso"), (AQUI / "pruebas/pide.dash", "pide"), (AQUI / "pruebas/lanza.dash", "lanza")):
            subprocess.run([dash, f, "-o", AQUI / "build" / s], check=True)
    n = 0
    for f in (nueva, encima, mismo, hangar, falta, normal, simulada, deverdad):
        if ar.solo and f.__name__ not in ar.solo:
            continue
        mal = f(ar)
        n += bool(mal)
        print(*([f"MAL {f.__name__}: {x}" for x in mal] or [f"bien {f.__name__}"]), sep="\n", flush=True)
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
