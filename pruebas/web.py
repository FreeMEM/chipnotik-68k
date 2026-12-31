#!/usr/bin/env python3
"""La pestaña de la web, en un Amiga emulado, contra una web y un Modland de mentira (pruebas/web_falsa.py), por https.

    pruebas/web.py Chipnotik [--solo buena mala rara cortada listas nombres impostor impostor_modland sin_amissl sin_red] [--fotos CARPETA]

Se maneja la ventana con el ratón y se mira qué suena, qué dice, qué se le ha pedido a la web y qué ha quedado en el disco. Lo
que manda mal la de mentira no puede acabar ni sonando ni en el disco, y a quien no demuestra quién es no se le pide nada.
Quiere las variables de pruebas/amiga.py y DASH_EMU_SYS_MUISSL. No sale a internet.
"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import amiga
from hace_mod import azar
from ventana import pide
from web_falsa import Servidor

AQUI = Path(__file__).resolve().parent.parent
# En la ventana recién abierta, en 640x256.
PESTANA, BUSCA, MAS = "@CLIC 350 99", "@CLIC 200 120", "@CLIC 440 120"
# El primer desplegable, y su segunda y su primera línea.
GANADORAS, TODAS = [["@CLIC 252 142", "@ESPERA 30", f"@PANTALLA 250 {y}"] for y in (166, 153)]
FILAS = ["@DOBLE 60 166", "@DOBLE 60 179", "@DOBLE 60 192", "@DOBLE 60 205"]

ENTRA = [PESTANA, "@HASTA GETWEB 8 de 15 canciones"]


def corre(programa, web, archivo, pasos, maquina="muissl", fotos=None, nombre="", tope=75.0, repite=True):
    """Hace los pasos con la ventana abierta y tocando algo. Da lo que contestó y los ficheros que hay al final en el cajón de la web."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "uno.mod").write_bytes(azar(11, 6))
        orden = f"{programa} uno.mod" + (" REPITE" if repite else "")
        if web:
            orden += f" WEB=localhost:{web.server_port} ARCHIVO=localhost:{archivo.server_port}"
        r = amiga.corre(pide("@PUERTO", "@ESPERA 200", *pasos, "QUIT"), [d / "uno.mod"], maquina, tope=tope, fondo=[orden], guarda=d / "disco",
                        foto=[(float(x), f"{fotos}/web-{nombre}-{x}.png") for x in (9, 30, 45) if x < tope - 25] if fotos else None)
        hay = {str(f.relative_to(d / "disco")): f.read_bytes() for f in (d / "disco").rglob("*") if f.is_file() and not f.name.endswith(".uaem")}
        sale = "".join(x.output or "" for x in r)
        if any(x.timed_out for x in r):
            sale += "NO ACABA\n"
        return re.findall(r"^(\w+)[^\n]*? -> (-?\d+) \[(.*)\]", sale, re.M), hay, sale


def espera(mal, contesta, esperado, sale):
    """Cada respuesta tiene que casar con la suya."""
    c = [x[2] for x in contesta if x[0] != "QUIT"]
    if len(c) != len(esperado) or not contesta or contesta[-1][:2] != ("QUIT", "0"):
        mal.append(f"contestó {c}: {sale!r}")
    mal += [x for x in sale.splitlines() if x.endswith("-> false")]
    for x, e in zip(c, esperado):
        if not re.search(e, x):
            mal.append(f"{x!r}, y esperaba {e!r}")


def de_la_web(hay):
    return sorted(x for x in hay if x.startswith("Modland/"))


def busca(palabras):
    """Borra lo que hubiera y busca eso."""
    return [BUSCA, *["@RAW 65"] * 14, f"@ESCRIBE {palabras}", "@RAW 68"]


def buena(programa, fotos):
    """Entra, toca una corta, pasa sola a la siguiente, y al medio minuto avisa de esa y no de la otra."""
    s = Servidor().empieza()
    pasos = [*ENTRA, FILAS[0], "@HASTA GETFILE primera.mod", "@HASTA GETFILE Modland/Protracker/Íñigo/ñandú.mod", "@ESPERA 1650", "GETPOS"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="buena", tope=95, repite=False)
    mal = []
    espera(mal, c, [r"^3 3 "], sale)
    if de_la_web(hay) != ["Modland/Protracker/Ana/primera.mod", "Modland/Protracker/Íñigo/ñandú.mod"]:
        mal.append(f"en el disco: {de_la_web(hay)}")
    elif hay["Modland/Protracker/Íñigo/ñandú.mod"] != azar(102, 6):
        mal.append("no ha llegado igual")
    caminos = [p[1] for p in s.pedidos]
    if [p for p in caminos if "/oida/" in p] != ["/api/escritorio/oida/102"]:
        mal.append(f"oídas: {[p for p in caminos if '/oida/' in p]}")
    if any(not re.fullmatch(r"Chipnotik/[\d.]+ \(AmigaOS 68k\)", p[2]) for p in s.pedidos):
        mal.append(f"se presenta como {s.pedidos[0][2]!r}")
    if s.conexiones > 4:
        mal.append(f"{s.conexiones} conexiones para {len(s.pedidos)} peticiones")
    return mal


def _malas(programa, fotos, casos, nombre):
    s = Servidor().empieza()
    pasos = list(ENTRA)
    for titulo, dice, _ in casos:
        pasos += [*busca(titulo), "@HASTA GETWEB 1 de 1 canciones", FILAS[0], f"@HASTA GETWEB {dice}", "GETFILE", "GETSTATE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre=nombre, tope=95)
    mal = []
    espera(mal, c, [r"^uno\.mod$", "PLAYING"] * len(casos), sale)
    if de_la_web(hay):
        mal.append(f"en el disco: {de_la_web(hay)}")
    if any("oida" in p[1] for p in s.pedidos):
        mal.append("avisa de una que no ha sonado")
    pedidas = [p[1].rsplit("/", 1)[1] for p in s.pedidos if p[1].startswith("/pub/")]
    if pedidas != [f for _, _, f in casos if f]:
        mal.append(f"a Modland se le pide {pedidas}")
    return mal


def mala(programa, fotos):
    """Las que contestan mal: sigue sonando la de antes, dice algo y no queda nada en el disco."""
    return _malas(programa, fotos, [("escapa", "no se entiende", ""), ("enorme de", "manda demasiado", "enorme.mod"),
                                    ("no es musica", "que se sepa tocar", "pagina.mod")], "mala")


def rara(programa, fotos):
    return _malas(programa, fotos, [("no esta", "eso no está", "nada.mod"),
                                    ("redirige", "no se entiende", "redirige.mod"), ("en trozos", "no se entiende", "trozos.mod")], "rara")


def cortada(programa, fotos):
    return _malas(programa, fotos, [("se corta", "se ha cortado", "corta.mod")], "cortada")


def listas(programa, fotos):
    """Más canciones, un filtro, y listas estropeadas: lo dice, y la siguiente búsqueda va bien."""
    s = Servidor().empieza()
    pasos = [*ENTRA, MAS, "@HASTA GETWEB 15 de 15 canciones", *GANADORAS, "@HASTA GETWEB 2 de 2 canciones", *TODAS, "@HASTA GETWEB 8 de 15 canciones"]
    for t, dice in (("basura", "No hay ninguna"), ("enorme", "manda demasiado"), ("ninguna asi", "No hay ninguna"), ("cuelga", "no contesta"),
                    ("primera", "2 de 2 canciones"), ("otro formato", "1 de 1 canciones")):
        pasos += [*busca(t), f"@HASTA GETWEB {dice}"]
    pasos += [FILAS[0], "GETWEB", "GETFILE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="listas", tope=150)
    mal = []
    espera(mal, c, ["aún no sabe tocar las de Digital Mugician", r"^uno\.mod$"], sale)
    if de_la_web(hay):
        mal.append(f"en el disco: {de_la_web(hay)}")
    return mal


def nombres(programa, fotos):
    """Nombres que en el Amiga no pueden ser, y dos que allí son el mismo. Y en otro cajón, el que se haya elegido."""
    s = Servidor().empieza()
    pasos = ["@ENV Chipnotik.cajon DH0:Otro sitio", *ENTRA]
    van = (("largu", "verdad de-103.mod"), ("un icono", "Mal_info-909"), ("igual que", "PRIMERA.MOD"), ("primera", "primera-101.mod"))
    for t, fichero in van:
        pasos += [*busca(t), "@ESPERA 50", "@HASTA GETWEB canciones", FILAS[0], f"@HASTA GETFILE {fichero}"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="nombres", tope=95)
    mal = []
    espera(mal, c, [], sale)
    otro = sorted(x for x in hay if x.startswith("Otro sitio/"))
    if len(otro) != len(van) or de_la_web(hay):
        mal.append(f"en el disco: {otro} {de_la_web(hay)}")
    return mal


def impostor(programa, fotos):
    """La web no demuestra quién es: ni una petición."""
    s = Servidor(autoridad=False).empieza()
    c, hay, sale = corre(programa, s, s, [PESTANA, "@HASTA GETWEB localhost no demuestra quién es", "GETSTATE"], fotos=fotos, nombre="impostor", tope=60)
    mal = []
    espera(mal, c, ["PLAYING"], sale)
    if s.pedidos:
        mal.append(f"se le ha pedido {s.pedidos}")
    if s.conexiones != 1:
        mal.append(f"lo ha intentado {s.conexiones} veces")
    return mal


def impostor_modland(programa, fotos):
    """El certificado de Modland es bueno, pero de otro."""
    s, m = Servidor().empieza(), Servidor(nombre="otro.sitio").empieza()
    c, hay, sale = corre(programa, s, m, [*ENTRA, FILAS[0], "@HASTA GETWEB localhost no demuestra quién es", "GETFILE"],
                         fotos=fotos, nombre="modland", tope=65)
    mal = []
    espera(mal, c, [r"^uno\.mod$"], sale)
    if m.pedidos or not m.conexiones:
        mal.append(f"se le ha pedido {m.pedidos}, en {m.conexiones} conexiones")
    if de_la_web(hay):
        mal.append(f"en el disco: {de_la_web(hay)}")
    return mal


def _sin(programa, fotos, maquina, dice, nombre):
    pasos = [PESTANA, f"@HASTA GETWEB {dice}", "GETSTATE", "OPEN uno.mod", "GETSTATE"]
    c, hay, sale = corre(programa, None, None, pasos, maquina, fotos=fotos, nombre=nombre, tope=40)
    mal = []
    espera(mal, c, ["PLAYING", "azar 11", "PLAYING"], sale)
    return mal


def sin_amissl(programa, fotos):
    return _sin(programa, fotos, "muired", "AmiSSL 5: está en Aminet", "sin_amissl")


def sin_red(programa, fotos):
    return _sin(programa, fotos, "mui", "Roadshow, AmiTCP o Miami", "sin_red")


def main() -> int:
    pruebas = [buena, mala, rara, cortada, listas, nombres, impostor, impostor_modland, sin_amissl, sin_red]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa")
    ap.add_argument("--fotos")
    ap.add_argument("--solo", nargs="*", default=[p.__name__ for p in pruebas])
    ar = ap.parse_args()
    subprocess.run([Path(os.environ["DASH"]) / "dash", AQUI / "pruebas/pide.dash", "-o", AQUI / "build/pide"], check=True)
    fallos = 0
    for p in pruebas:
        if p.__name__ in ar.solo:
            mal = p(Path(ar.programa).resolve(), ar.fotos)
            print(f"{'MAL ' if mal else 'bien'} {p.__name__}", *("     " + x for x in mal), sep="\n", flush=True)
            fallos += bool(mal)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
