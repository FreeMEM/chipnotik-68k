#!/usr/bin/env python3
"""Una web de Chipnotik y un archivo de Modland de mentira, por https, para las pruebas: contestan bien o mal, a la carta.

    pruebas/web_falsa.py PUERTO [CARPETA]

También hace de cuenta: da un código, dice que sí a la tercera (o lo que mande `cuando`: "si", "no", "nunca", "raro" o "cae"), y
guarda las favoritas y las listas en `favoritas` y `listas`. Las llaves que valen, en `llaves`.

El certificado es para localhost y lo firma la autoridad de las pruebas de Dash (~/.cache/dash-amissl/testca), que el sistema
emulado da por buena. Lo que se pide queda apuntado en `pedidos`. Las canciones salen de hace_mod.py, o de los ficheros de
CARPETA con el nombre que tengan.
"""

import http.server
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from hace_mod import azar
from mando import corta

CA = Path(os.environ.get("DASH_AMISSL_DIR", Path.home() / ".cache/dash-amissl")) / "testca"

# Número, título, autor, formato, carpeta y fichero. Las del 900 en adelante contestan mal.
CANCIONES = [
    # Dura dos segundos: detrás viene la siguiente.
    (101, "Primera", "Ana", "Protracker", "Protracker/Ana", "primera.mod"),
    (102, "Con acentos: ñandú", "Íñigo", "Protracker", "Protracker/Íñigo", "ñandú.mod"),
    (103, "Un nombre larguísimo", "Ana", "Protracker", "Protracker/Ana", "un nombre de verdad demasiado largo.mod"),
    (104, "De otro formato", "Bea", "Digital Mugician", "Digital Mugician/Bea", "otra.dmu"),
    (105, "Segunda", "Bea", "Soundtracker", "Soundtracker/Bea", "segunda.mod"),
    (106, "Igual que la primera", "Ana", "Protracker", "Protracker/Ana", "PRIMERA.MOD"),
    (901, "Se escapa", "Mal", "Protracker", "../../S", "Startup-Sequence"),
    (902, "Disco", "Mal", "Protracker", "Protracker/Mal", "a\tb.mod"),
    (903, "Se corta", "Mal", "Protracker", "Protracker/Mal", "corta.mod"),
    (904, "Enorme de verdad", "Mal", "Protracker", "Protracker/Mal", "enorme.mod"),
    (905, "No es musica", "Mal", "Protracker", "Protracker/Mal", "pagina.mod"),
    (906, "No esta", "Mal", "Protracker", "Protracker/Mal", "nada.mod"),
    (907, "Redirige", "Mal", "Protracker", "Protracker/Mal", "redirige.mod"),
    (908, "En trozos", "Mal", "Protracker", "Protracker/Mal", "trozos.mod"),
    (909, "Un icono", "Mal", "Protracker", "Protracker/Mal", "Mal.info"),
]
LLAVE, SECRETO = "llavedeprueba23456789abcdefghjkmnpqrstuv", "secretodeprueba23456789abcdefghjkmnpqrst"
FILTROS = """=maquina\tMáquina
\tTodas
amiga\tAmiga\t99.046
=puesto\tEn parties
\tDa igual
1\tGanadoras
=orden\tOrden
puesto\tPor puesto
\tPor título
"""


class Web(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def manda(self, estado, cuerpo, **cab):
        self.send_response(estado)
        self.send_header("Content-Length", str(len(cuerpo)))
        for k, v in cab.items():
            self.send_header(k.replace("_", "-"), v)
        if self.headers.get("Connection", "").lower() == "keep-alive":
            self.send_header("Connection", "keep-alive")
            self.close_connection = False
        self.end_headers()
        self.wfile.write(cuerpo)

    def apunta(self, cuerpo=""):
        s = self.server
        s.pedidos.append((round(time.time() - s.desde, 1), self.path, self.headers.get("User-Agent", ""), id(self.connection)))
        s.con_llave.append((self.command, self.path, self.headers.get("Authorization", "").removeprefix("Bearer "), cuerpo))

    def quien(self):
        return self.headers.get("Authorization", "").removeprefix("Bearer ") in self.server.llaves

    def do_POST(self):
        s = self.server
        cuerpo = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4096)).decode()
        self.apunta(cuerpo)
        if self.headers.get("Content-Type") != "application/x-www-form-urlencoded":
            return self.manda(400, b"")
        u = urlsplit(self.path)
        p = unquote(u.path).removeprefix("/api/escritorio/").split("/")
        d = {k: v[0] for k, v in parse_qs(cuerpo).items()}
        if p == ["conecta"]:
            s.preguntas = 0
            return self.manda(200, f"ABCD-2345\t{SECRETO}\t{s.vale}\t3\t/conectar\n".encode())
        if p == ["conecta", "mira"]:
            s.preguntas += 1
            if self.headers.get("Authorization") != "Bearer " + SECRETO or (s.cuando == "no" and s.preguntas == 2):
                return self.manda(404, b"")
            if s.cuando == "raro" and s.preguntas == 2:
                return self.manda(200, b"llave\t../../S\r\nX: y\tMalo\n")
            if s.cuando == "cae" and s.preguntas == 1:
                self.connection.shutdown(socket.SHUT_RDWR)
                return
            if s.preguntas < 3 or s.cuando in ("nunca", "no", "raro"):
                return self.manda(200, b"espera\n")
            s.llaves.add(LLAVE)
            return self.manda(200, f"llave\t{LLAVE}\tÑu Pérez\n".encode())
        if p == ["sal"]:
            s.llaves.discard(self.headers.get("Authorization", "").removeprefix("Bearer "))
            return self.manda(200, b"adios\n")
        if not self.quien():
            return self.manda(401, "Esta llave ya no vale\n".encode())
        if p[0] == "favorita" and s.fallan:
            return self.manda(500, b"")
        if p[0] == "favorita":
            pon = parse_qs(u.query).get("pon") == ["1"]
            (s.favoritas.append if pon else s.favoritas.remove)(int(p[1])) if pon != (int(p[1]) in s.favoritas) else None
            return self.manda(200, b"true\n" if pon else b"false\n")
        if p == ["lista"]:
            codigo = next((k for k, v in s.listas.items() if d.get("unica") == "1" and v[0].lower() == d["titulo"].lower()), None)
            if codigo is None:
                if len(s.listas) >= s.caben:
                    return self.manda(422, b"")
                codigo = f"nueva{len(s.listas)}"
                s.listas[codigo] = [d["titulo"], []]
            return self.manda(200, codigo.encode() + b"\n")
        if p[0] == "lista" and p[1] in s.listas:
            dentro = s.listas[p[1]][1]
            if p[2] == "nombre":
                s.listas[p[1]][0] = d["titulo"]
                return self.manda(200, b"hecho\n")
            if p[2] == "borra":
                del s.listas[p[1]]
                return self.manda(200, b"hecho\n")
            if p[2] == "orden":
                pide = [int(x) for x in d["orden"].split(",") if int(x) in dentro]
                van = iter(pide)
                dentro[:] = [next(van) if x in pide else x for x in dentro]
                return self.manda(200, b"hecho\n")
            if p[2] == "pon" and len(dentro) >= 3:
                return self.manda(422, b"")
            if (p[2] == "pon") != (int(p[3]) in dentro):
                (dentro.append if p[2] == "pon" else dentro.remove)(int(p[3]))
            return self.manda(200, b"hecho\n")
        self.manda(404, b"")

    def mias(self, q):
        s = self.server
        lista = q.get("lista", "")
        if lista and lista not in s.listas:
            return self.manda(404, b"")
        l = [next(c for c in CANCIONES if c[0] == n) for n in (s.listas[lista][1] if lista else s.favoritas)]
        self.pagina(l, q)

    def do_GET(self):
        s = self.server
        self.apunta()
        u = urlsplit(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        p = unquote(u.path)
        if p == "/api/escritorio/filtros/canciones":
            return self.manda(200, FILTROS.encode(), Content_Type="text/plain; charset=utf-8")
        if p in ("/api/escritorio/yo", "/api/escritorio/mias") and not self.quien():
            return self.manda(401, "Esta llave ya no vale\n".encode())
        if p.startswith("/api/escritorio/i/"):
            c = next((c for c in CANCIONES if str(c[0]) == p.split("/")[-1]), None)
            if not c:
                return self.manda(404, b"")
            return self.manda(200, f"+\tTítulo\t{c[1]}\n+\tAutor\t{c[2]}\n+\tGuardada en\tModland\n=pagina\t/c/{c[0]}\n".encode())
        if p == "/api/escritorio/yo":
            return self.manda(200, ("Ñu Pérez\n" + "".join(f"{k}\t{v[0]}\t{len(v[1])}\n" for k, v in s.listas.items())).encode())
        if p == "/api/escritorio/mias":
            return self.mias(q)
        if p == "/api/escritorio/canciones":
            return self.lista(q)
        if p.startswith("/api/escritorio/c/"):
            c = next((x for x in CANCIONES if str(x[0]) == p.rsplit("/", 1)[1]), None)
            return self.manda(200, "\n".join([*c[1:4], *c[4:], "otro.mod", ""]).encode()) if c else self.manda(404, b"")
        if p.startswith("/api/escritorio/oida/"):
            return self.manda(200, b"1\n")
        if p.startswith("/pub/modules/"):
            return self.cancion(p[len("/pub/modules/"):])
        self.manda(404, b"no esta")

    def lista(self, q):
        busca = q.get("q", "")
        if busca == "cuelga":
            self.connection.shutdown(socket.SHUT_RDWR)
            return
        if busca == "basura":
            return self.manda(200, bytes(range(256)) * 40)
        if busca == "enorme":
            return self.manda(200, b"9\t9\tx\ty\n" * 200000)
        l = [c for c in CANCIONES if busca.lower() in c[1].lower()]
        if q.get("orden") == "":
            l.sort(key=lambda c: c[1])
        if q.get("puesto") == "1":
            l = l[:2]
        self.pagina(l, q)

    def pagina(self, l, q):
        por = 8
        favoritas = self.server.favoritas if self.quien() else []
        de = (int(q.get("p", 1)) - 1) * por
        t = f"{len(l)}\t{por}\n" + "".join("\t".join([str(c[0]), c[1], c[2], c[3], "Amiga", "", "1" if c[0] in favoritas else ""]) + "\n" for c in l[de:de + por])
        self.manda(200, t.encode())

    def cancion(self, ruta):
        if self.server.niega:
            estado, cab = self.server.niega.pop(0)
            return self.manda(estado, b"<html>Luego</html>", **cab)
        c = self.server.carpeta
        if c and (c / Path(ruta).name).is_file():
            return self.manda(200, (c / Path(ruta).name).read_bytes())
        n = next((x[0] for x in CANCIONES if f"{x[4]}/{x[5]}" == ruta), 0)
        d = corta() if n == 101 else azar(n, 6)
        if n == 903:
            self.send_response(200)
            self.send_header("Content-Length", str(len(d)))
            self.end_headers()
            self.wfile.write(d[:5000])
            self.wfile.flush()
            self.connection.shutdown(socket.SHUT_RDWR)
        elif n == 904:
            self.send_response(200)
            self.send_header("Content-Length", "900000000")
            self.end_headers()
        elif n == 905:
            self.manda(200, b"<html><body>Pagina de error</body></html>" * 100)
        elif n == 907:
            self.manda(301, b"", Location="http://127.0.0.1:1/otra.mod")
        elif n == 908:
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            self.wfile.write(b"4\r\nM.K.\r\n0\r\n\r\n")
        elif n in (0, 906):
            self.manda(404, b"<html>404</html>")
        else:
            self.manda(200, d)

    def log_message(self, *_):
        pass


def certificado(d: Path, nombre: str = "localhost", autoridad: bool = True) -> Path:
    """Un certificado para ese nombre, firmado por la autoridad de las pruebas o por él mismo."""
    r = lambda *a: subprocess.run(["openssl", *a], check=True, capture_output=True)
    todo = d / f"{nombre}-{autoridad}.pem"
    (d / "ext").write_text(f"subjectAltName=DNS:{nombre}\n")
    r("req", "-newkey", "rsa:2048", "-nodes", "-subj", f"/CN={nombre}", "-keyout", d / "k", "-out", d / "csr")
    firma = ["-CA", CA / "ca.pem", "-CAkey", CA / "ca.key", "-set_serial", str(time.time_ns())] if autoridad else ["-signkey", d / "k"]
    r("x509", "-req", "-in", d / "csr", *firma, "-days", "30", "-extfile", d / "ext", "-out", d / "crt")
    todo.write_text((d / "k").read_text() + (d / "crt").read_text())
    return todo


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, puerto: int = 0, carpeta: Path | None = None, nombre: str = "localhost", autoridad: bool = True):
        super().__init__(("127.0.0.1", puerto), Web)
        self.pedidos, self.carpeta, self.desde = [], carpeta, time.time()
        self.conexiones = 0
        # Lo mismo, con la llave que traía y lo que mandaba: método, dirección, llave y cuerpo.
        self.con_llave = []
        self.cuando, self.preguntas, self.vale, self.fallan = "si", 0, 1200, False
        self.llaves, self.favoritas, self.listas = set(), [101, 105], {"viejalista12": ["De las buenas", [102, 101]]}
        self.caben = 200
        # Lo que contesta Modland a las próximas canciones en vez de darlas: estado y cabeceras.
        self.niega = []
        self.contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        with tempfile.TemporaryDirectory() as d:
            self.contexto.load_cert_chain(certificado(Path(d), nombre, autoridad))

    def empieza(self):
        threading.Thread(target=self.serve_forever, daemon=True).start()
        return self

    def finish_request(self, pide, de):
        # La negociación, en el hilo de cada uno: una que falla no para a los demás.
        self.conexiones += 1
        with self.contexto.wrap_socket(pide, server_side=True) as c:
            super().finish_request(c, de)

    def handle_error(self, *_):
        pass


if __name__ == "__main__":
    s = Servidor(int(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
    print("https://localhost:" + sys.argv[1])
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print(*s.pedidos, sep="\n")
