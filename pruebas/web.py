#!/usr/bin/env python3
"""La pestaña de la web, en un Amiga emulado, contra una web y un Modland de mentira (pruebas/web_falsa.py), por https.

    pruebas/web.py Chipnotik [--solo conecta dicen_que_no llave_rara cambia ordena entera descansa vuelve_luego sin_llave sin_conexion buena mala rara cortada filtros listas nombres impostor impostor_modland sin_amissl sin_red] [--fotos CARPETA]

Se maneja la ventana con el ratón y se mira qué suena, qué dice, qué se le ha pedido a la web y qué ha quedado en el disco. Lo
que manda mal la de mentira no puede acabar ni sonando ni en el disco, y a quien no demuestra quién es no se le pide nada.
Quiere las variables de pruebas/amiga.py y DASH_EMU_SYS_MUISSL. No sale a internet.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from email.utils import formatdate
from pathlib import Path

import amiga
from hace_mod import azar
from ventana import ESCUCHAS, LA_WEB, PREFS, QUITA, SIGUE, TODAS as TOCA_TODAS, USA, linea, pide, sitio
from web_falsa import LLAVE, SECRETO, Servidor

AQUI = Path(__file__).resolve().parent.parent
# En la ventana recién abierta, en 640x256.
PESTANA, BUSCA, MAS = "@CLIC 197 99", "@CLIC 228 120", "@CLIC 349 120"
DATOS = "@CLIC 442 99"
# En la ventana de la cuenta, que sale centrada: sus sitios se cuentan desde ella.
CUENTA, CONECTA = ["@MENU 0 2", "@ESPERA 50"], "@ENCIMA 96 82"
# El primer desplegable, y su segunda y su primera línea.
GANADORAS, TODAS = [["@CLIC 271 142", "@ESPERA 30", f"@PANTALLA 250 {y}"] for y in (166, 153)]


def ABRE_LISTA(n):
    """Elige la lista que está en ese sitio, en la pestaña de la biblioteca; las favoritas son la 0."""
    return [f"@CLIC {sitio(n + (n > 0) + 1)}", "@ESPERA 50"]


FILAS = ["@DOBLE 60 166", "@DOBLE 60 179", "@DOBLE 60 192", "@DOBLE 60 205"]

ENTRA = [PESTANA, "@HASTA GETWEB 8 de 15 canciones"]


def corre(programa, web, archivo, pasos, maquina="muissl", fotos=None, nombre="", tope=75.0, repite=True, lleva=None):
    """Hace los pasos con la ventana abierta y tocando algo. Da lo que contestó y los ficheros que hay al final en el cajón de la web."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        (d / "uno.mod").write_bytes(azar(11, 6))
        orden = f"{programa} uno.mod" + (" REPITE" if repite else "")
        if web:
            # Lo de las versiones nuevas lo mira pruebas/novedad.py: aquí, que no le pregunte al GitHub de verdad.
            orden += f" WEB=localhost:{web.server_port} ARCHIVO=localhost:{archivo.server_port} NOVEDADES=localhost:1"
        # Lo que ya hay en el disco: ruta y contenido.
        for f, x in (lleva or {}).items():
            (d / f).parent.mkdir(parents=True, exist_ok=True)
            (d / f).write_bytes(x)
        van = [d / "uno.mod"] + [d / x for x in sorted({f.split("/")[0] for f in lleva or {}})]
        r = amiga.corre(pide("@PUERTO", "@VENTANA", "@ESPERA 100", *pasos, "QUIT"), van, maquina, tope=tope, fondo=[orden], guarda=d / "disco",
                        foto=[(float(x), f"{fotos}/web-{nombre}-{x}.png") for x in (30, 45, 60, 72, 84, 96, 110, 140) if x < tope - 25] if fotos else None)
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


def _a_modland(s):
    return [p for p in s.pedidos if p[1].startswith("/pub/")]


def _se_presenta(s, mal):
    """A Modland le dice dónde encontrarnos. A nuestra web no: tomaría por un robot a quien lleva una dirección."""
    for p in s.pedidos:
        if not re.fullmatch(r"Chipnotik/[\d.]+ \(AmigaOS 68k" + (r"; \+https://chipnotik\.freemem\.space" if p[1].startswith("/pub/") else "") + r"\)", p[2]):
            mal.append(f"para {p[1]} se presenta como {p[2]!r}")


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
    _se_presenta(s, mal)
    if s.conexiones > 4:
        mal.append(f"{s.conexiones} conexiones para {len(s.pedidos)} peticiones")
    return mal


def a_mi_gusto(programa, fotos):
    """Con las dos casillas quitadas en las preferencias, no sigue con la siguiente ni avisa de lo escuchado."""
    s = Servidor().empieza()
    pasos = [*PREFS, *LA_WEB, SIGUE, ESCUCHAS, USA, *ENTRA, FILAS[0], "@HASTA GETFILE primera.mod",
             "@HASTA GETSTATE STOPPED", "@ESPERA 200", "GETSTATE", "GETPOS", FILAS[1], "@HASTA GETFILE ñandú.mod", "@ESPERA 1650", "GETSTATE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="a_mi_gusto", tope=130, repite=False)
    mal = []
    espera(mal, c, ["STOPPED", r"^\d+ 2 ", "PLAYING"], sale)
    if len(de_la_web(hay)) != 2:
        mal.append(f"en el disco: {de_la_web(hay)}")
    if any("/oida/" in p[1] for p in s.pedidos):
        mal.append("avisa de lo escuchado")
    return mal


def _malas(programa, fotos, casos, nombre):
    s = Servidor().empieza()
    pasos = list(ENTRA)
    for titulo, dice, _ in casos:
        pasos += [*busca(titulo), "@HASTA GETWEB 1 de 1 canciones", FILAS[0], f"@HASTA GETWEB {dice}", "GETFILE", "GETSTATE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre=nombre, tope=130)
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


def filtros(programa, fotos):
    """Más canciones, y un filtro."""
    s = Servidor().empieza()
    pasos = [*ENTRA, MAS, "@HASTA GETWEB 15 de 15 canciones", *GANADORAS, "@HASTA GETWEB 2 de 2 canciones", *TODAS, "@HASTA GETWEB 8 de 15 canciones"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="filtros", tope=90)
    mal = []
    espera(mal, c, [], sale)
    return mal


def listas(programa, fotos):
    """Listas estropeadas: lo dice, y la siguiente búsqueda va bien."""
    s = Servidor().empieza()
    pasos = [*ENTRA]
    for t, dice in (("basura", "No hay ninguna"), ("enorme", "manda demasiado"), ("ninguna asi", "No hay ninguna"), ("cuelga", "no contesta"),
                    ("primera", "2 de 2 canciones"), ("otro formato", "1 de 1 canciones")):
        pasos += [*busca(t), f"@HASTA GETWEB {dice}"]
    pasos += [FILAS[0], "GETWEB", "GETFILE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="listas", tope=100)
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


def _con_cuenta(**como):
    s = Servidor().empieza()
    s.llaves.add(LLAVE)
    for k, v in como.items():
        setattr(s, k, v)
    return s, f"@CUENTA localhost:{s.server_port} {LLAVE}"


def _bien_mandado(s, mal):
    """La llave va donde tiene que ir, y a nadie más."""
    for metodo, camino, llave, cuerpo in s.con_llave:
        if any(x in camino + cuerpo for x in (LLAVE, SECRETO)):
            mal.append(f"la llave, a la vista: {camino} {cuerpo}")
        if llave and not camino.startswith("/api/escritorio/"):
            mal.append(f"manda la llave a {camino}")


def _lista(hay, n):
    return [x.split("\t")[0] for x in hay.get(f"Listas/{n}", b"").decode("latin-1").split("\n") if x]


def conecta(programa, fotos):
    """Con el código; la primera pregunta se corta. Lo que ya había hecho aquí sube, y lo de allí viene. Después se desconecta."""
    s = Servidor().empieza()
    s.cuando = "cae"
    lleva = {"Listas/indice": b"Chipnotik listas 1\ncuenta\t\n0\t\t0\t1\t-1\t\n1\t\t0\t2\t-1\tMia\n",
             "Listas/0": b"102\tC\tI\tProtracker\t\n", "Listas/1": b"103\tU\tA\tProtracker\t\n0\tuno\t\t\tDH0:uno.mod\n"}
    pasos = [*CUENTA, CONECTA, "@HASTA GETWEB Código: ABCD-2345", "@HASTA GETWEB Conectado a la cuenta de Ñu Pérez", "@HASTA GETWEB Canciones: 3",
             "@ESPERA 250", CONECTA, "@HASTA GETWEB Desconectado", "@ESPERA 100"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="conecta", tope=90, lleva=lleva)
    mal = []
    espera(mal, c, [], sale)
    _bien_mandado(s, mal)
    if sorted(s.favoritas) != [101, 102, 105] or ["Mia", [103]] not in s.listas.values():
        mal.append(f"en la web: {s.favoritas} {s.listas}")
    if s.llaves or any("cuenta" in x.lower() for x in hay):
        mal.append(f"tras desconectar: {s.llaves} {[x for x in hay if 'cuenta' in x.lower()]}")
    indice = hay.get("Listas/indice", b"").decode("latin-1")
    if "Mia" not in indice or "buenas" in indice or _lista(hay, 0) or _lista(hay, 1) != ["0"]:
        mal.append(f"se queda {indice!r} {_lista(hay, 0)} {_lista(hay, 1)}")
    return mal


def _no_conecta(programa, fotos, cuando, dice):
    s = Servidor().empieza()
    s.cuando = cuando
    pasos = [*CUENTA, CONECTA, "@HASTA GETWEB Código", f"@HASTA GETWEB {dice}", "@ESPERA 300", "GETSTATE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre=cuando, tope=70)
    mal = []
    espera(mal, c, ["PLAYING"], sale)
    if s.preguntas != 2 or any("cuenta" in x.lower() for x in hay):
        mal.append(f"pregunta {s.preguntas} veces, y deja {sorted(hay)}")
    return mal


def dicen_que_no(programa, fotos):
    return _no_conecta(programa, fotos, "no", "No se ha conectado")


def llave_rara(programa, fotos):
    return _no_conecta(programa, fotos, "raro", "no se entiende")


def cambia(programa, fotos):
    """Desde la lista de la web: hacer una favorita, y guardarla en una lista nueva."""
    s, cuenta = _con_cuenta()
    pasos = [cuenta, *ENTRA, "@CLIC 60 179", "@MENU 2 0", "@MENU 2 1", "@ESPERA 50", "@ESCRIBE Nueva", "@RAW 68", "@ESPERA 50", "@VACIO DH0:Listas/pendiente"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="cambia", tope=90)
    mal = []
    espera(mal, c, [], sale)
    _bien_mandado(s, mal)
    if s.favoritas != [101, 105, 102] or ["Nueva", [102]] not in s.listas.values():
        mal.append(f"en la web: {s.favoritas} {s.listas}")
    if _lista(hay, 0) != ["101", "105", "102"]:
        mal.append(f"aquí: {_lista(hay, 0)}")
    return mal


def ordena(programa, fotos):
    """En las listas: cambiar una canción de sitio, poner otro nombre, quitar una canción y borrar una lista."""
    s, cuenta = _con_cuenta()
    s.listas["laotra22"] = ["Para borrar", [103]]
    lleva = {"Listas/indice": "Chipnotik listas 1\ncuenta\tÑu Pérez\n0\t\t1\t2\t2\t\n1\tviejalista12\t1\t2\t2\tDe las buenas\n2\tlaotra22\t1\t1\t1\tPara borrar\n".encode("latin-1"),
             "Listas/0": b"101\tPrimera\tAna\tProtracker\t\n105\tSegunda\tBea\tSoundtracker\t\n", "Listas/1": b"102\tC\tI\tProtracker\t\n101\tPrimera\tAna\tProtracker\t\n",
             "Listas/2": b"103\tU\tA\tProtracker\t\n"}
    pasos = [cuenta, *ABRE_LISTA(0), f"@CLIC {linea(1)}", QUITA, "@ESPERA 50",
             *ABRE_LISTA(1), f"@CLIC {linea(1)}", "@MENU 2 5", "@MENU 3 4", "@ESPERA 50", "@ESCRIBE XX", "@RAW 68", "@ESPERA 50",
             *ABRE_LISTA(2), "@MENU 3 5", "@ESPERA 50", "@RAW 52", "@ESPERA 50", "@VACIO DH0:Listas/pendiente"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="ordena", tope=90, lleva=lleva)
    mal = []
    espera(mal, c, [], sale)
    _bien_mandado(s, mal)
    if s.favoritas != [105] or list(s.listas) != ["viejalista12"] or s.listas["viejalista12"][1] != [101, 102] or "XX" not in s.listas["viejalista12"][0]:
        mal.append(f"en la web: {s.favoritas} {s.listas}")
    if _lista(hay, 0) != ["105"] or _lista(hay, 1) != ["101", "102"] or "Listas/2" in hay:
        mal.append(f"aquí: {_lista(hay, 0)} {_lista(hay, 1)} {[x for x in hay if x.startswith('Listas')]}")
    return mal


def sin_llave(programa, fotos):
    """La han quitado desde el perfil: lo dice, la borra, y las listas siguen."""
    s, cuenta = _con_cuenta(llaves=set())
    lleva = {"Listas/indice": "Chipnotik listas 1\ncuenta\tÑu Pérez\n0\t\t1\t1\t0\t\n".encode("latin-1"), "Listas/0": b"102\tC\tI\tProtracker\t\n", "Listas/pendiente": b"1\t0\t102\t\n"}
    c, hay, sale = corre(programa, s, s, [cuenta, *ABRE_LISTA(0), "@HASTA GETWEB ya no está conectado", "GETSTATE"], fotos=fotos, nombre="sin_llave", tope=60, lleva=lleva)
    mal = []
    espera(mal, c, ["PLAYING"], sale)
    if "envarc/Chipnotik.cuenta" in hay or _lista(hay, 0) != ["102"] or _lista(hay, "pendiente") != ["1"]:
        mal.append(f"queda {[x for x in hay if 'cuenta' in x.lower()]} {_lista(hay, 0)} {_lista(hay, 'pendiente')}")
    return mal


def sin_conexion(programa, fotos):
    """Sin red se ven las listas, suena lo que esté bajado, y lo que se cambia queda apuntado; con red, se manda."""
    lleva = {"Listas/indice": "Chipnotik listas 1\ncuenta\tÑu Pérez\n0\t\t1\t2\t0\t\n1\tviejalista12\t1\t2\t2\tDe las buenas\n".encode("latin-1"),
             "Listas/0": b"101\tPrimera\tAna\tProtracker\t\n105\tSegunda\tBea\tSoundtracker\t\n", "Listas/1": b"102\tC\tI\tProtracker\t\n101\tPrimera\tAna\tProtracker\t\n",
             "Listas/bajadas": b"105\tDH0:Modland/segunda.mod\n", "Modland/segunda.mod": azar(105, 6), "envarc/Chipnotik.cuenta": b"localhost:1\n" + LLAVE.encode() + b"\n"}
    pasos = [*ABRE_LISTA(0), "@ESPERA 50", f"@DOBLE {linea(2)}", "@HASTA GETFILE segunda.mod", f"@DOBLE {linea(1)}", "@HASTA GETWEB no está en este Amiga", "GETFILE", f"@CLIC {linea(1)}", QUITA, "@ESPERA 50"]
    c, hay, sale = corre(programa, None, None, pasos, "mui", fotos=fotos, nombre="sin_conexion", tope=50, lleva=lleva)
    mal = []
    espera(mal, c, ["segunda.mod"], sale)
    if _lista(hay, 0) != ["105"] or hay.get("Listas/pendiente") != b"2\t0\t101\t\n":
        mal.append(f"queda {_lista(hay, 0)} {hay.get('Listas/pendiente')}")
        return mal
    s, cuenta = _con_cuenta()
    c, hay, sale = corre(programa, s, s, [cuenta, *ABRE_LISTA(0), "@HASTA GETWEB Canciones:", "@ESPERA 200"], fotos=fotos, nombre="vuelve", tope=60, lleva={k: v for k, v in hay.items() if k.startswith("Listas/")})
    espera(mal, c, [], sale)
    if s.favoritas != [105] or _lista(hay, "pendiente") or _lista(hay, 0) != ["105"]:
        mal.append(f"al volver: {s.favoritas} {_lista(hay, 'pendiente')} {_lista(hay, 0)}")
    return mal


def entera(programa, fotos):
    """Bajar una lista entera: la que ya está no se pide otra vez, van despacio, y no paran lo que suena. Y lo que la web sabe de una."""
    s, cuenta = _con_cuenta()
    s.favoritas = [101, 102, 105]
    pasos = [cuenta, *ABRE_LISTA(0), "@HASTA GETWEB Canciones: 3", "@ESPERA 50", "@MENU 3 3", "@HASTA GETWEB Bajadas 3 de 3", "GETFILE",
             f"@DOBLE {linea(2)}", "@HASTA GETFILE ñandú.mod", DATOS, "@ESPERA 200", "GETSTATE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="entera", tope=140)
    mal = []
    espera(mal, c, [r"^uno\.mod$", "PLAYING"], sale)
    _bien_mandado(s, mal)
    bajan = [p for p in s.pedidos if not p[1].startswith("/api/")]
    if len(bajan) != 3 or len(de_la_web(hay)) != 3 or len(_lista(hay, "bajadas")) != 3:
        mal.append(f"baja {[p[1] for p in bajan]}, y hay {de_la_web(hay)} {hay.get('Listas/bajadas')}")
    if any(b[0] - a[0] < 2 for a, b in zip(bajan, bajan[1:])):
        mal.append(f"baja demasiado deprisa: {[p[0] for p in bajan]}")
    if not any(p[1].startswith("/api/escritorio/i/102") for p in s.pedidos):
        mal.append("no pregunta los datos")
    return mal


ESPERAD = "Modland pide que esperemos"


def descansa(programa, fotos):
    """Modland pide veinte minutos mientras se baja una lista: no se le pide nada más, lo dice, y suena lo que ya está en el disco."""
    s, cuenta = _con_cuenta()
    s.favoritas = [101, 102, 105]
    # Con una fecha, y el Amiga en otro año: cuenta la del servidor.
    s.niega = [(503, {"Retry_After": formatdate(time.time() + 1200 + 60, usegmt=True)})]
    lleva = {"Listas/bajadas": b"105\tDH0:Modland/segunda.mod\n", "Modland/segunda.mod": azar(105, 6)}
    pasos = [cuenta, *ABRE_LISTA(0), "@HASTA GETWEB Canciones: 3", "@ESPERA 50", "@MENU 3 3", f"@HASTA GETWEB {ESPERAD}", "GETWEB", "@ESPERA 400",
             f"@DOBLE {linea(1)}", "@ESPERA 100", "GETWEB", "GETFILE", TOCA_TODAS, "@HASTA GETFILE segunda.mod", "@MENU 3 3", "@ESPERA 300", "GETWEB", "GETSTATE"]
    c, hay, sale = corre(programa, s, s, pasos, fotos=fotos, nombre="descansa", tope=110, lleva=lleva)
    mal = []
    dice = ESPERAD + r" (1[89]|2[0-4]) minutos$"
    espera(mal, c, [dice, dice, r"^uno\.mod$", dice, "PLAYING"], sale)
    if len(_a_modland(s)) != 1 or sum("/api/escritorio/c/" in p[1] for p in s.pedidos) != 1:
        mal.append(f"pide {[p[:2] for p in s.pedidos]}")
    if de_la_web(hay) != ["Modland/segunda.mod"]:
        mal.append(f"en el disco: {de_la_web(hay)}")
    _se_presenta(s, mal)
    return mal


def vuelve_luego(programa, fotos):
    """Con un descanso de diez segundos en vez de cinco minutos: al acabar se le vuelve a llamar, y si repite, se espera el doble."""
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        for x in ("amiga", "musica", "red", "chipnotik.dash"):
            (shutil.copytree if (AQUI / x).is_dir() else shutil.copy)(AQUI / x, d / x)
        f = d / "red/freno.dash"
        assert "FRENO_POCO = 300\n" in f.read_text()
        f.write_text(f.read_text().replace("FRENO_POCO = 300\n", "FRENO_POCO = 10\n"))
        subprocess.run([Path(os.environ["DASH"]) / "dash", d / "chipnotik.dash", "-o", d / "Chipnotik"], check=True)
        s = Servidor().empieza()
        s.niega = [(429, {}), (429, {"Retry_After": "1"})]
        otra = [FILAS[0], "@ESPERA 250"]
        pasos = [*ENTRA, FILAS[0], f"@HASTA GETWEB {ESPERAD}", *otra, "GETWEB", "@ESPERA 650", *otra, f"@HASTA GETWEB {ESPERAD}", "@ESPERA 400", *otra, "GETWEB",
                 "@ESPERA 800", FILAS[0], "@HASTA GETFILE primera.mod"]
        c, hay, sale = corre(d / "Chipnotik", s, s, pasos, fotos=fotos, nombre="vuelve_luego", tope=130)
    mal = []
    espera(mal, c, [ESPERAD, ESPERAD], sale)
    van = [p[0] for p in _a_modland(s)]
    if len(van) != 3 or van[1] - van[0] < 10 or van[2] - van[1] < 20:
        mal.append(f"llama a Modland a los {van} segundos")
    if de_la_web(hay) != ["Modland/Protracker/Ana/primera.mod"]:
        mal.append(f"en el disco: {de_la_web(hay)}")
    return mal


def main() -> int:
    pruebas = [conecta, dicen_que_no, llave_rara, cambia, ordena, entera, descansa, vuelve_luego, sin_llave, sin_conexion, buena, a_mi_gusto, mala, rara, cortada, filtros, listas, nombres, impostor, impostor_modland, sin_amissl, sin_red]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("programa")
    ap.add_argument("--fotos")
    ap.add_argument("--solo", nargs="*", default=[p.__name__ for p in pruebas])
    ar = ap.parse_args()
    # Solo si hace falta: puede haber otra prueba usándolo.
    fuente, pide_ya = AQUI / "pruebas/pide.dash", AQUI / "build/pide"
    if not pide_ya.exists() or pide_ya.stat().st_mtime < fuente.stat().st_mtime:
        subprocess.run([Path(os.environ["DASH"]) / "dash", fuente, "-o", pide_ya], check=True)
    fallos = 0
    for p in pruebas:
        if p.__name__ in ar.solo:
            mal = p(Path(ar.programa).resolve(), ar.fotos)
            print(f"{'MAL ' if mal else 'bien'} {p.__name__}", *("     " + x for x in mal), sep="\n", flush=True)
            fallos += bool(mal)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
