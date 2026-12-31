#!/usr/bin/env python3
"""Actualizarse, en un Amiga emulado, contra un GitHub de mentira por https (docs/ACTUALIZAR.md).

    pruebas/novedad.py [--solo buena malas mirar sola] [--fotos CARPETA]

Hace dos programas con una clave de mentira, el de ahora y el siguiente, y pide la versión nueva desde el menú. Una buena se
tiene que poner, con la de antes al lado, y arrancar. Las malas (sin firma, con otra, de otro sistema, vieja, cambiada,
cortada, enorme, que manda a otra parte...) no pueden cambiar nada en el disco. Quiere las variables de pruebas/amiga.py,
DASH_EMU_SYS_MUISSL y el módulo cryptography. No sale a internet.
"""

import argparse
import gzip
import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import amiga
from hace_mod import azar
from ventana import pide
from web_falsa import Servidor, Web

AQUI = Path(__file__).resolve().parent.parent
BUENA, OTRA = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
MIA = re.search(r'^@version "Chipnotik ([\d.]+)"', (AQUI / "chipnotik.dash").read_text(), re.M)[1]
NUEVA = f"{MIA.split('.')[0]}.{int(MIA.split('.')[1]) + 1}"
CATALOGO = "Catalogs/english/Chipnotik.catalog"
PROGRAMA = "Chipnotik"
# El menú, y los botones de la ventana, en la pantalla de 640x256.
ABRE = ["@MENU 0 5", "@ESPERA 100"]
PON = ["@ENCIMA 60 86", "@ESPERA 40"]
SABE = "@HASTA GETUPDATE NEW"
DICE = r"GETUPDATE.* -> 0 \[(.*)\]"


def programas(d: Path):
    """El de ahora, con la clave de mentira dentro, y el mismo diciendo que es el siguiente."""
    for x in ("amiga", "musica", "red", "chipnotik.dash"):
        (shutil.copytree if (AQUI / x).is_dir() else shutil.copy)(AQUI / x, d / x)
    clave = d / "amiga/clave.dash"
    publica = BUENA.public_key().public_bytes_raw().hex()
    clave.write_text(re.sub(r'CLAVE_PUBLICA = ".*"', f'CLAVE_PUBLICA = "{publica}"', clave.read_text()))
    subprocess.run([Path(os.environ["DASH"]) / "dash", d / "chipnotik.dash", "-o", d / "ahora"], check=True)
    ahora = (d / "ahora").read_bytes()
    assert ahora.count(f"Chipnotik {MIA}".encode()) >= 1 and len(MIA) == len(NUEVA)
    return ahora, ahora.replace(f"Chipnotik {MIA}".encode(), f"Chipnotik {NUEVA}".encode())


def publica(programa, catalogo, version=NUEVA, sistema="m68k-amigaos", llave=BUENA, **cambia):
    """Los ficheros de una versión, como los hace empaquetar/firma.sh; `cambia`, los que no son lo que se firmó."""
    f = {"Chipnotik.gz": gzip.compress(programa, 9), "Chipnotik-english.catalog": catalogo}
    lista = f"chipnotik {sistema} {version}\n" + "".join(f"{n} {len(x)} {hashlib.sha256(x).hexdigest()}\n" for n, x in f.items())
    f["Chipnotik.version"] = lista.encode()
    f["Chipnotik.version.sig"] = llave.sign(lista.encode()).hex().encode() + b"\n"
    return f | {{"gz": "Chipnotik.gz", "lista": "Chipnotik.version", "firma": "Chipnotik.version.sig"}[k]: v for k, v in cambia.items()}


class GitHub(Web):
    def do_GET(self):
        s = self.server
        self.apunta()
        p = self.path.split("?")[0]
        casa = "/FreeMEM/chipnotik-68k/releases/"
        if p == casa + "latest":
            return self.manda(302, b"", Location=s.ultima)
        if p.startswith(casa + f"download/v{NUEVA}/"):
            n = p.rsplit("/", 1)[1]
            if n == "Chipnotik.version.sig":
                # Cada intento empieza por la firma.
                s.va = min(s.va + 1, len(s.tandas) - 1)
            van = s.tandas[s.va][1]
            if n not in van:
                return self.manda(404, b"no esta")
            return self.manda(302, b"", Location=van.get("manda", f"https://localhost:{s.server_port}/almacen/") + n + "?sp=r&sig=a%2Fb%3D" + "x" * 700)
        if p.startswith("/almacen/"):
            x = s.tandas[s.va][1][p.rsplit("/", 1)[1]]
            if x == "corta":
                self.send_response(200)
                self.send_header("Content-Length", "200000")
                self.end_headers()
                self.wfile.write(b"\x1f\x8b\x08" + b"x" * 40000)
                self.wfile.flush()
                return self.connection.shutdown(socket.SHUT_RDWR)
            return self.manda(200, x)
        super().do_GET()


def github(tandas, ultima=NUEVA):
    s = Servidor()
    s.RequestHandlerClass, s.tandas, s.va = GitHub, tandas, -1
    s.ultima = ultima if ultima.startswith("http") else f"https://github.com/FreeMEM/chipnotik-68k/releases/tag/v{ultima}"
    return s.empieza()


def corre(s, programa, catalogo, pasos, tope, fotos=None, nombre="", mas="", ajuste="", previo=None):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "Chipnotik").write_bytes(programa)
        (d / CATALOGO).parent.mkdir(parents=True)
        (d / CATALOGO).write_bytes(catalogo)
        (d / "uno.mod").write_bytes(azar(11, 6))
        van = [d / "Chipnotik", d / "Catalogs", d / "uno.mod"]
        if previo:
            (d / "Chipnotik.previo").write_bytes(previo)
            van.append(d / "Chipnotik.previo")
        ordenes = [*(pide(f"@ENV {ajuste}") if ajuste else []), f"{AQUI / 'build/lanza'} Chipnotik uno.mod REPITE NOVEDADES=localhost:{s.server_port}{mas}",
                   *pide("@PUERTO", "@VENTANA", "@ESPERA 50", *pasos, "QUIT")]
        r = amiga.corre(ordenes, van, "muisslrapido", tope=tope, guarda=d / "disco",
                        foto=[(float(x), f"{fotos}/nov-{nombre}-{x}.png") for x in (6, 8, 10)] if fotos else None)
        hay = {str(f.relative_to(d / "disco")): f.read_bytes() for f in (d / "disco").rglob("*") if f.is_file()}
        sale = "".join(x.output or "" for x in r)
        return sale + ("NO ACABA\n" if any(x.timed_out for x in r) else ""), hay


def igual(mal, hay, programa, catalogo, antes=None):
    if hay.get(PROGRAMA) != programa:
        mal.append(f"el programa que hay no es el que debería: {[(k, len(v)) for k, v in hay.items()]}")
    if hay.get(CATALOGO) != catalogo:
        mal.append("el catálogo que hay no es el que debería")
    if hay.get(PROGRAMA + ".previo") != antes:
        mal.append("el de antes no es lo que debería")
    mal += [f"sobra {f}" for f in hay if f.endswith(".new")]


def buena(ar, ahora, nueva, cat, cat2):
    """Se pone, queda la de antes, al abrirlo otra vez es la nueva, y al cerrarla se borra la de antes."""
    s = github([("buena", publica(nueva, cat2))])
    mal = []
    sale, hay = corre(s, ahora, cat, [*ABRE, SABE, *PON, "@HASTA GETUPDATE READY", "GETUPDATE", "VERSION"], 200, ar.fotos, "buena")
    if "[READY " not in sale or f"[Chipnotik {MIA}]" not in sale:
        mal.append(sale)
    igual(mal, hay, nueva, cat2, ahora)
    if not mal:
        sale, hay = corre(s, hay[PROGRAMA], cat2, ["VERSION", *ABRE, "@HASTA GETUPDATE NONE", "GETUPDATE"], 100, previo=ahora)
        igual(mal, hay, nueva, cat2)
        if f"[Chipnotik {NUEVA}]" not in sale or "is the latest" not in sale:
            mal.append("la nueva no va: " + sale)
    return mal


def malas(ar, ahora, nueva, cat, cat2):
    b = publica(nueva, cat2)
    tandas = [
        ("sin firma", {k: v for k, v in b.items() if not k.endswith(".sig")}), ("firma vacía", b | {"Chipnotik.version.sig": b""}),
        ("firmada por otro", publica(nueva, cat2, llave=OTRA)),
        ("lista cambiada", publica(nueva, cat2, lista=b["Chipnotik.version"].replace(b" m68k", b"  m68k"))),
        ("de otro sistema", publica(nueva, cat2, sistema="ppc-amigaos")), ("vieja", publica(ahora, cat2, version=MIA)),
        ("más nueva que la anunciada", publica(nueva, cat2, version="9.9")),
        ("programa cambiado", publica(nueva, cat2, gz=gzip.compress(nueva[:-4] + b"malo", 9))), ("programa cortado", b | {"Chipnotik.gz": "corta"}),
        ("un byte cambiado", b | {"Chipnotik.gz": b["Chipnotik.gz"][:9000] + bytes([b["Chipnotik.gz"][9000] ^ 1]) + b["Chipnotik.gz"][9001:]}),
        ("programa enorme", b | {"Chipnotik.gz": b["Chipnotik.gz"] + b"x" * 3000000}),
        ("firmado, y dice ser otra versión", publica(ahora, cat2)), ("firmado, y no es un programa", publica(b"hola " * 40000, cat2)),
        ("firmado, y el gzip está roto", None), ("a otro servidor", b | {"manda": "https://malo.example/"}),
        ("sin cifrar", b | {"manda": "http://localhost/almacen/"}),
    ]
    roto = bytearray(b["Chipnotik.gz"])
    roto[len(roto) // 2] ^= 0x55
    f = {"Chipnotik.gz": bytes(roto)}
    lista = f"chipnotik m68k-amigaos {NUEVA}\nChipnotik.gz {len(roto)} {hashlib.sha256(roto).hexdigest()}\n".encode()
    tandas = [(n, x or f | {"Chipnotik.version": lista, "Chipnotik.version.sig": BUENA.sign(lista).hex().encode()}) for n, x in tandas]
    mal = []
    # De cinco en cinco, que cada una son dos conexiones.
    for i in range(0, len(tandas), 5):
        estas = tandas[i:i + 5]
        s = github(estas)
        pasos = [*ABRE, SABE]
        for _ in estas:
            pasos += [*PON, "@HASTA GETUPDATE NEW", "GETUPDATE"]
        sale, hay = corre(s, ahora, cat, [*pasos, "GETSTATE"], 240, ar.fotos, f"malas{i}")
        dice = re.findall(DICE, sale)
        if len(dice) != len(estas) or "[PLAYING]" not in sale:
            mal.append(sale)
        for (n, _), t in zip(estas, dice):
            print(f"  {n}: {t}")
            if "Nothing has been changed" not in t:
                mal.append(f"{n}: {t}")
        igual(mal, hay, ahora, cat)
    return mal


def mirar(ar, ahora, nueva, cat, cat2):
    """Lo que contesta al preguntar cuál es la última: la misma, una vieja y direcciones raras."""
    mal = []
    casa = "https://github.com/FreeMEM/chipnotik-68k/releases/tag/v"
    for u, e in ((MIA, "is the latest"), ("0.1", "is the latest"), ("https://malo.example/v9.9", "makes no sense"), (casa + "9.9/../../..", "makes no sense")):
        s = github([], u)
        sale, hay = corre(s, ahora, cat, [*ABRE, "@HASTA GETUPDATE NONE", "GETUPDATE"], 100)
        dice = "".join(re.findall(DICE, sale))
        print(f"  {u}: {dice}")
        if e not in dice:
            mal.append(f"{u}: {sale}")
        igual(mal, hay, ahora, cat)
    return mal


def sola(ar, ahora, nueva, cat, cat2):
    """Al usar la web pregunta sola, una vez, y lo dice sin abrir nada. Apagado, no pregunta."""
    mal = []
    for apagado in (False, True):
        s, web = github([("buena", publica(nueva, cat2))]), Servidor().empieza()
        pasos = ["@CLIC 160 99", "@ESPERA 300" if apagado else SABE, "@ESPERA 250", "GETUPDATE", f"@HAY New version"]
        sale, hay = corre(s, ahora, cat, pasos, 100, ar.fotos, "sola", f" WEB=localhost:{web.server_port}", "Chipnotik.novedades no" if apagado else "")
        veces = sum(p[1].endswith("/latest") for p in s.pedidos)
        if not any("/canciones" in p[1] for p in web.pedidos) or veces != (not apagado) or len(s.pedidos) != veces or "@HAY New version -> false" not in sale:
            mal.append(f"apagado {apagado}, preguntó {veces}: {sale}")
        igual(mal, hay, ahora, cat)
    return mal


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo", nargs="*", choices=["buena", "malas", "mirar", "sola"])
    ap.add_argument("--fotos")
    ar = ap.parse_args()
    for h in ("pide", "lanza"):
        subprocess.run([Path(os.environ["DASH"]) / "dash", AQUI / f"pruebas/{h}.dash", "-o", AQUI / f"build/{h}"], check=True)
    subprocess.run([sys.executable, Path(os.environ["DASH"]) / "tools/catalogo.py", "catalog", AQUI / "catalogos/english.ct", "-o", AQUI / "build/novedad.catalog"],
                   check=True, stdout=subprocess.DEVNULL)
    cat = (AQUI / "build/novedad.catalog").read_bytes()
    with tempfile.TemporaryDirectory() as d:
        ahora, nueva = programas(Path(d))
    peor = 0
    for f in (buena, malas, mirar, sola):
        if not ar.solo or f.__name__ in ar.solo:
            mal = f(ar, ahora, nueva, cat, cat[:-1] + bytes([cat[-1] ^ 1]))
            print(*([f"MAL {f.__name__}: {m}" for m in mal] or [f"bien {f.__name__}"]), sep="\n", flush=True)
            peor |= bool(mal)
    return peor


if __name__ == "__main__":
    sys.exit(main())
