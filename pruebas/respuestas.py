#!/usr/bin/env python3
"""Lo que contesta la web, estropeado de todas las maneras: que red/ no se lo crea.

    pruebas/respuestas.py [--veces N]

Inventa cabeceras, listas, filtros, nombres de fichero, datos de canciones, y códigos, llaves y listas de una cuenta, buenos y rotos, y se los da a pruebas/respuestas.dash en el PC,
compilado vigilando cada acceso a la memoria (como pruebas/aguanta.py). Lo que entiende de una cabecera se compara con lo que
entiende esto de aquí; y de lo demás se mira que no se pase de sus topes ni salga un nombre que se escape de su cajón. DASH
dice dónde está el repositorio de Dash; pide clang.
"""

import argparse
import datetime
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote_to_bytes

import aguanta

AQUI = Path(__file__).resolve().parent.parent
BUENAS = [
    b"HTTP/1.1 200 OK\r\nServer: nginx\r\nContent-Type: text/plain; charset=utf-8\r\nContent-Length: 2100\r\nConnection: keep-alive\r\n\r\n10001\t50\n",
    b"HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n",
    b"HTTP/1.1 200 OK\r\ncontent-length:26327\r\n\r\n" + bytes(range(256)),
    b"HTTP/1.1 301 Moved Permanently\r\nLocation: http://otro.sitio/\r\nContent-Length: 5\r\n\r\nhola!",
    b"HTTP/1.1 302 Found\r\nLocation: https://github.com/FreeMEM/chipnotik-68k/releases/tag/v0.6\r\nContent-Length: 0\r\nConnection: keep-alive\r\n\r\n",
]
RARAS = [b"HTTP/1.1 429 Too Many Requests\r\nDate: Fri, 01 Jan 2027 12:00:00 GMT\r\nRetry-After: Fri, 01 Jan 2027 12:20:00 GMT\r\nTransfer-Encoding: chunked\r\n\r\n",
         b"HTTP/1.0 503 Service Unavailable\r\nRetry-After: 1200\r\nContent-Encoding: gzip\r\n\r\nx", b"HTTP/1.1 503 x\r\nContent-Length: no\r\n\r\n",
    b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n5\r\nhola!\r\n0\r\n\r\n",
    b"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\nContent-Length: 10\r\n\r\n",
    b"HTTP/1.1 200 OK\r\nContent-Length: -1\r\n\r\n", b"HTTP/1.1 200 OK\r\nContent-Length: 4294967297\r\n\r\n",
    b"HTTP/1.1 200 OK\r\nContent-Length: 0x10\r\n\r\n", b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nContent-Length: 6\r\n\r\n",
    b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nContent-Length: 5\r\n\r\n", b"HTTP/1.1 200 OK\r\n\r\n", b"HTTP/1.1 2000 OK\r\nContent-Length: 5\r\n\r\n",
    b"HTTP/2 200\r\nContent-Length: 5\r\n\r\n", b"SSH-2.0-OpenSSH_9.9\r\n", b"<html>\r\n\r\n</html>", b"", b"HTTP/", b"HTTP/1.1 200", b"\r\n\r\n\r\n\r\n",
    b"HTTP/1.1 200 OK\r\nX: " + b"a" * 9000 + b"\r\n\r\n", b"HTTP/1.1 200 OK\r\n" + b"X: y\r\n" * 3000 + b"\r\n", b"HTTP/1.1 200 OK\r\n:\r\n: \r\nContent-Length: 5\r\n\r\n",
    b"HTTP/1.1 200 OK\nContent-Length: 5\n\n", b"HTTP/1.1 200\r\nContent-Length: 5\r\n\r\n", b"HTTP/1.1 200 OK\r\nContent-Length:\r\n\r\n",
]
LISTAS = ["10001\t50\n348809\t0\tDee (UK)\tProtracker\tAmiga\t\t1\n12\tCañón\tÑu\tAHX\tAmiga\tOtra\n".encode(),
          b"99999999999\t50\n-1\ta\tb\tc\n0\ta\tb\tc\n5\n\t\t\t\t\n7\t\x1b[31m\x9bmalo\tb\tc\n8\t" + b"x" * 5000 + b"\tb\tc\n",
          b"5\n" + b"9\tt\ta\tf\n" * 900, b"", b"\n\n\n", b"\xff\xfe\xc3\n1\t\xc3\t\xe2\x82\t\xf0\x9f\n"]
FILTROS = ["=maquina\tMáquina\n\tTodas\namiga\tAmiga\t99.046\n=orden\tOrden\npuesto\tPor puesto\n\tPor título\n".encode(),
           b"=a&b=c\tMala\nx\ty\n=\tVacia\nx\ty\nx\ty\n", b"=a\tA\n" * 50, b"=a\tA\n" + b"x\tnombre\n" * 500, b"x\ty\n=z\tZ\nraro&=%\traro\n" + b"v" * 90 + b"\tlargo\n"]
CARPETAS = [b"Protracker/0men", b"../..", b"SYS:", b"a//b", b"/a", b"a/", b"", b".", b"..", b"a/./b", b"a\x01b", b"RAM:Env-Archive", b"x.info", b" ", b"a/ /b",
            "Protracker/Canción".encode(), b"\xff\xff", b"a" * 40 + b"/" + b"b" * 260, b"a/b/c/d/e/f/g/h/i", b"Future Composer 1.3/" + b"n" * 29 + b" x", b"\xc2\xa0", b"T:",
            b"z" * 25 + b".info123"]
FICHEROS = [b"gr@@ve-snu$.mod", b"../s/startup-sequence", b"s:user-startup", b"disk.info", b"Disk.INFO", b"*", b"NIL:", b"a.mod", b"a" * 60 + b".mmd1", b"a" * 60, b".mod",
            b"sin tipo", b"tipo.larguisimo", b"\"comillas\".mod", b"`orden`.mod", b"", b"..", b"\x7f.mod", "señor.ahx".encode(), b" a.mod ", b"x" * 27 + b".info", b"." * 40,
            b"a" * 24 + b".info.mod", b"mod.con delante y muy largo el nombre"]
# Las que en el Amiga pueden llamarse igual, se llaman igual.
SE_QUEDAN = {f"T\nA\nProtracker\n{c}\n{f}\n".encode(): f"{c}/{f}" for c, f in (("Protracker/0men", "gr@@ve-snu$.mod"), ("Protracker/Íñigo", "ñandú.mod"),
             ("Future Composer 1.3/- unknown", "a & b.fc13"), ("OctaMED MMD1/X", "a" * 25 + ".mmd1"))}
SERVIDORES = [b"chipnotik.freemem.space", b"localhost:4433", b"a:0", b"a:99999", b"a b", b"a/b", b"a\r\nX: y", b":443", b"", b"a:443:5", b"A.B:1", b"x" * 200, b"a@b", b"a:-5"]

LLAVE = b"nexgrm93dyygg8wp6tkcrwreprgn9y82zjzv4fbz"
CODIGOS = [b"5Z29-YBBU\t" + LLAVE + b"\t1200\t3\t/conectar\n", b"5Z29-YBBU\t" + LLAVE + b"\t99999999999\t0\t/conectar", b"5z29-ybbu\t" + LLAVE + b"\t1200\t3\n",
           b"\x1b[31-YBBU\t" + LLAVE + b"\t1200\t3\n", b"5Z29-YBBU\tcorto\t1200\t3\n", b"5Z29-YBBU\t" + LLAVE + b"\r\nX: y\t1200\t3\n", b"5Z29YBBUX\t" + LLAVE + b"\t1\t1\n", b"", b"\t\t\t\t\n"]
MIRAS = [b"espera\n", "llave\t{}\tÑu Pérez\n".format(LLAVE.decode()).encode(), b"llave\t" + LLAVE + b"\n", b"llave\t" + LLAVE[:19] + b"\tAna\n", b"llave\t" + LLAVE * 3 + b"\tAna\n",
         b"llave\t" + LLAVE[:20] + b" " + LLAVE[20:] + b"\tAna\n", b"espera\totra cosa\n", b"Espera\n", b"", b"llave\t" + LLAVE + b"\t\x1bc" + b"n" * 900 + b"\n"]

YOS = ["Ñu Pérez\nabc123\tMis cosas\t12\nzz-9\tDe viaje\t0\n".encode(), b"Ana\n", b"", b"\n", b"\nabc\tSin nombre\t3\n", b"Ana\n../x\tMala\t1\n\tVacia\t1\na b\tMala\t1\n",
       b"Ana\nabc\tUna\t1\nabc\tOtra vez\t2\n", b"\x1b[31mAna\nabc\t\x9b\x1bO[4]\t-5\n", b"Ana\n" + b"".join(b"l%d\tx\t99999999999\n" % i for i in range(900)), b"Ana\r\nabc\tUna\t1\r\n",
       b"Ana\n" + b"q" * 300 + b"\tx\t1\n", b"Ana\nabc\tsin cuantas\n"]
NUEVAS = [b"abc123\n", b"abc123", b"", b"../..\n", b"a b\n", b"abc\r\nX: y\n", b"z" * 200, b"\x1bO\n", b"ABC\n"]
DATOS = ["Titulo\nAna\n+\tAño\t1992\n+\tEn la party\tThe Party, 2.º puesto\n".encode(), b"+\t\x1bO[00000004]\t\x1bI[6:22]\n+\ta\r\tb\r\n", b"+\ta\tb\n" * 300, b"+\tuno\n+\n\n\t\t\n-\ta\tb\n",
         b"+\t" + b"n" * 900 + b"\t" + b"v" * 5000 + b"\n", b"", b"+\t\xff\xfe\t\xc3\n"]
CLAVE = rb"[a-z0-9_-]{1,20}"
ULTIMA, HEX = b"https://github.com/FreeMEM/chipnotik-68k/releases/tag/v", b"0123456789abcdef"
DIRECCIONES = [ULTIMA + b"0.6", ULTIMA + b"10.20.300", ULTIMA + b"0.6/../../otro", ULTIMA + b"0.06", ULTIMA + b"1", ULTIMA + b"0.6.1.2", ULTIMA, ULTIMA + b"1000.1",
    b"http" + ULTIMA[5:] + b"0.6", ULTIMA.replace(b"FreeMEM", b"Otro") + b"0.6", ULTIMA.replace(b".com", b".com.malo.net") + b"0.6",
    b"https://release-assets.githubusercontent.com/github-production/15?sp=r&sig=a%2Fb", b"http://release-assets.githubusercontent.com/x", b"https://.githubusercontent.com/x",
    b"https://malogithubusercontent.com/x", b"https://a.githubusercontent.com:444/x", b"https://yo@a.githubusercontent.com/x", b"https://malo.net/.githubusercontent.com/x",
    b"https://malo.net?.githubusercontent.com/x", b"https://a.githubusercontent.com", b"https://A.GitHubUserContent.com/x", b"https://localhost:4433/x", b"https://localhost:44330/x",
    HEX * 8, HEX * 8 + b"\n", HEX * 8 + b"\r\n", HEX * 8 + b"\n\n", HEX.upper() * 8, HEX * 7, b""]
VERSIONES = [b"0.7\n0.7.0", b"0.7\n0.6", b"0.10\n0.9.9", b"1.0\n0.99", b"0.7\n", b"0.7\n0.7.1", b"0.07\n0.6", b"a\nb", b"999.999.999\n1.1", b"0.7 de prueba\n0.6", b"1.2.3.4\n1.2", b"-1.2\n0.1"]
PUBLICADOS = [b"0.7\nchipnotik m68k-amigaos 0.7\nChipnotik.gz 209896 " + HEX * 4 + b"\nChipnotik-english.catalog 9430 " + HEX * 4 + b"\n",
    b"0.7\nchipnotik m68k-amigaos 0.7.0\nChipnotik.gz 1 " + HEX * 4 + b"\n", b"0.8\nchipnotik m68k-amigaos 0.7\nChipnotik.gz 1 " + HEX * 4 + b"\n",
    b"0.7\nchipnotik ppc-amigaos 0.7\nChipnotik.gz 1 " + HEX * 4 + b"\n", b"0.7\nchipnotik m68k-amigaos 0.7\nS:Startup-Sequence 1 " + HEX * 4 + b"\n",
    b"0.7\nchipnotik m68k-amigaos 0.7\n../Chipnotik.gz 1 " + HEX * 4 + b"\n", b"0.7\nchipnotik m68k-amigaos 0.7\nChipnotik.gz 1 " + HEX * 4,
    b"0.7\nchipnotik m68k-amigaos 0.7\nChipnotik.gz 1 " + HEX * 4 + b"\nCHIPNOTIK.GZ 2 " + HEX * 4 + b"\n", b"0.7\nchipnotik m68k-amigaos 0.7\n",
    b"0.7\nchipnotik m68k-amigaos 0.7\n" + b"".join(b"f%d 1 " % i + HEX * 4 + b"\n" for i in range(9)), b"0.7\nchipnotik m68k-amigaos 0.7\nChipnotik.gz 01 " + HEX * 4 + b"\n",
    b"0.7\nchipnotik m68k-amigaos 0.7\nChipnotik.gz 0 " + HEX * 4 + b"\n", b"0.7\nchipnotik m68k-amigaos 0.7\nChipnotik.gz 1 " + HEX * 4 + b"\n\n", b"", b"0.7\n"]
HORA = b"Fri, 01 Jan 2027 12:00:00 GMT"
ESPERAS = [b"120\n" + HORA, b"0", b"", b"-5", b"299", b"301", b"7201", b"86400", b"86401", b"999999999", b"9999999999999999", b" 60", b"60 ", b"1e3", b"0x10",
    b"Fri, 01 Jan 2027 12:20:00 GMT\n" + HORA, b"Fri, 01 Jan 2027 11:59:59 GMT\n" + HORA, b"Sat, 02 Jan 2027 00:10:00 GMT\n" + b"Fri, 01 Jan 2027 23:50:00 GMT",
    b"Mon, 01 Mar 2027 00:10:00 GMT\nSun, 28 Feb 2027 23:55:00 GMT", b"Wed, 01 Mar 2028 00:10:00 GMT\nMon, 28 Feb 2028 23:55:00 GMT", b"Sun, 29 Feb 2027 00:00:00 GMT\n" + HORA,
    b"Sat, 01 Jan 2028 00:00:30 GMT\nFri, 31 Dec 2027 23:50:00 GMT", b"Fri, 31 Dec 2099 23:59:59 GMT\n" + HORA, b"Fri, 31 Dec 1999 23:59:59 GMT\n" + HORA, b"Fri, 01 Jan 2027 12:20:00 GMT",
    b"Fri, 01 Jan 2027 12:20:00 GMT\nSun, 01 Jan 1978 00:00:00 GMT", b"Fri, 01 Jan 2027 24:00:00 GMT\n" + HORA, b"Fri, 01 Jan 2027 12:60:00 GMT\n" + HORA, b"Fri, 00 Jan 2027 12:20:00 GMT\n" + HORA,
    b"Fri, 01 Foo 2027 12:20:00 GMT\n" + HORA, b"Fri Jan  1 12:20:00 2027\n" + HORA, b"Friday, 01-Jan-27 12:20:00 GMT\n" + HORA, b"Fri, 01 Jan 2027 12:20:00 CET\n" + HORA]
VERSION = rb"(?:0|[1-9]\d{0,2})(?:\.(?:0|[1-9]\d{0,2})){1,2}"


def entiende(d: bytes):
    """Lo mismo que red/http.dash, escrito de otra manera."""
    if len(d) < 5:
        return 0
    if d[:5] != b"HTTP/":
        return -1
    fin = d[:8192].find(b"\r\n\r\n")
    if fin < 0:
        return -1 if len(d) >= 8192 else 0
    lineas = d[:fin].split(b"\n")
    m = re.match(rb"HTTP/1\.. (\d\d\d)(?![^\x00-\x20])", d[:fin + 2], re.S)
    if not m or int(m[1]) < 100:
        return -1
    largo, sigue, desvio, espera, hora = -1, False, b"", b"", b""
    luego = m[1] in (b"429", b"503")
    for x in lineas[1:]:
        nombre, dos, valor = x.partition(b":")
        if not dos or not nombre or len(nombre) > 17:
            continue
        crudo = valor.lstrip(b" ").rstrip(bytes(range(33)))
        nombre, valor = limpio(nombre), limpio(valor)
        if nombre == b"retry-after":
            espera = valor
        elif nombre == b"date":
            hora = valor
        elif luego:
            pass
        elif nombre == b"content-length":
            if not re.fullmatch(rb"\d{1,9}", valor) or largo not in (-1, int(valor)):
                return -1
            largo = int(valor)
        elif nombre == b"transfer-encoding" or (nombre == b"content-encoding" and valor != b"identity"):
            return -1
        elif nombre == b"connection":
            sigue = valor == b"keep-alive"
        elif nombre == b"location":
            desvio = crudo if re.fullmatch(rb"[!-~]{0,2000}", crudo) else b""
    if int(m[1]) == 200 and largo < 0:
        return -1
    return fin + 4, int(m[1]), largo, sigue, pide(espera, hora), desvio.decode()


def fecha(b: bytes):
    m = re.fullmatch(rb".{3}, (\d\d) ([a-z]{3}) (20\d\d) (\d\d):(\d\d):(\d\d) gmt", b, re.S)
    try:
        mes = "jan feb mar apr may jun jul aug sep oct nov dec".split().index(m[2].decode()) + 1
        return datetime.datetime(int(m[3]), mes, int(m[1]), int(m[4]), int(m[5]), int(m[6]))
    except (TypeError, ValueError):
        return None


def pide(espera: bytes, hora: bytes) -> int:
    """Lo mismo que freno_pide() de red/freno.dash: segundos, o una fecha frente a la que dice el mismo servidor."""
    if re.fullmatch(rb"[0-9]+", espera):
        return min(int(espera), 86400)
    a, b = fecha(espera), fecha(hora)
    return min(max(int((a - b).total_seconds()), 0), 86400) if a and b else 0


def limpio(b: bytes) -> bytes:
    return b.replace(b"\0", b" ").strip(b" \t\r\n\v\f").lower()


def estropea(z: random.Random, d: bytes) -> bytes:
    b = bytearray(d)
    for _ in range(z.randint(1, 6)):
        k = z.randrange(6)
        en = z.randrange(len(b) + 1)
        if k == 0 and b:
            b[en % len(b)] = z.randrange(256)
        elif k == 1:
            del b[en:]
        elif k == 2:
            b[en:en] = bytes(z.choice(b"\0\t\r\n :/.=%-0129azAZ\xc3\xff\x1b") for _ in range(z.randint(1, 8)))
        elif k == 3:
            a = z.randrange(len(b) + 1)
            b[en:en] = b[min(a, en):max(a, en)][:3000]
        elif k == 4:
            del b[en:en + z.randint(1, 20)]
        elif b:
            b[en % len(b)] ^= 1 << z.randrange(8)
    return bytes(b)


def ruta_mala(r: str) -> str:
    """Por qué no se puede escribir en ese sitio, o ""."""
    if r == "":
        return ""
    for p in r.split("/"):
        if p.strip() == "" or p in (".", ".."):
            return "un trozo vacío"
        if len(p) > 30:
            return "un trozo de más de 30 letras"
        if re.search(r'[\x00-\x1f\x7f-\xa0:*"?\'`]', p):
            return "un carácter que no debería"
        if p.lower().endswith(".info"):
            return "un icono"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--veces", type=int, default=4000)
    ar = ap.parse_args()
    programa = AQUI / "build/respuestas"
    aguanta.construye(programa, AQUI / "pruebas/respuestas.dash", 2)
    z = random.Random(1)
    fichas = [b"Titulo\nAutor\nProtracker\n" + c + b"\n" + f + b"\notro.mod\n" for c in CARPETAS for f in FICHEROS]
    fichas += SE_QUEDAN
    casos = [(b"C", d) for d in BUENAS + RARAS] + [(b"L", d) for d in LISTAS] + [(b"F", d) for d in FILTROS] + [(b"T", d) for d in fichas] \
        + [(b"S", d) for d in SERVIDORES] + [(b"K", d) for d in CODIGOS] + [(b"M", d) for d in MIRAS] \
        + [(b"Y", d) for d in YOS] + [(b"N", d) for d in NUEVAS] + [(b"D", d) for d in DATOS] \
        + [(b"V", d) for d in DIRECCIONES] + [(b"O", d) for d in VERSIONES] + [(b"G", d) for d in PUBLICADOS] + [(b"E", d) for d in ESPERAS] + [(b"C", BUENAS[0][:n]) for n in range(len(BUENAS[0]))]
    for _ in range(ar.veces):
        que, de = z.choice([(b"C", BUENAS + RARAS), (b"L", LISTAS), (b"F", FILTROS), (b"T", fichas), (b"S", SERVIDORES), (b"K", CODIGOS), (b"M", MIRAS), (b"Y", YOS), (b"N", NUEVAS), (b"D", DATOS), (b"V", DIRECCIONES), (b"O", VERSIONES), (b"G", PUBLICADOS), (b"E", ESPERAS)])
        casos.append((que, estropea(z, z.choice(de))))
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "casos"
        f.write_bytes(b"".join(q + len(x).to_bytes(4, "big") + x for q, x in casos))
        r = subprocess.run([programa, f], capture_output=True, timeout=300)
    sale = r.stdout.decode("latin-1").split("\n")
    if r.returncode:
        print(f"MAL: código {r.returncode}: {r.stderr.decode('latin-1')[:500]}")
        return 1
    mal, van, i = [], 0, 0
    for que, x in casos:
        q = que.decode()
        if not sale[i].startswith(q + " "):
            mal.append(f"{q} {x[:80]!r}: contestó {sale[i][:80]!r}")
            break
        van += 1
        cab = sale[i]
        i += 1
        suyas = []
        while i < len(sale) and sale[i][:2] in ("l ", "f ", "v ", "n ", "e ", "y ", "d ", "g "):
            suyas.append(sale[i])
            i += 1
        if q == "C":
            e = entiende(x)
            p = cab.split()
            mio = int(p[1]) if int(p[1]) <= 0 else (int(p[1]), int(p[2]), int(p[3]), p[4].lower() in ("true", "1"), int(p[5]), cab.split("[", 1)[1][:-1])
            if mio != e:
                mal.append(f"{x[:200]!r}: {mio} y no {e}")
        elif q == "L":
            if len(suyas) != int(cab.split()[1]) or len(suyas) > 200 or int(cab.split()[2]) > 999999999:
                mal.append(f"lista: {cab}")
            mal += [f"lista: {s!r}" for s in suyas if not re.fullmatch(r"l [1-9]\d{0,8}(\t[ -~\xa0-\xff]{0,80}){3}\t(true|false|0|1)", s)]
        elif q == "F":
            if int(cab.split()[1]) > 8 or len(suyas) > 8 * 202:
                mal.append(f"filtros: {cab}")
            mal += [f"filtros: {s!r}" for s in suyas if not re.fullmatch(r"f [a-z0-9_-]{1,20}\t[ -~\xa0-\xff]{0,80}\t(\d+)\t\1|v [A-Za-z0-9%._~-]{0,120}\t[ -~\xa0-\xff]{0,80}", s)]
        elif q == "T":
            rutas = [s[2:] for s in suyas if s.startswith("n ")]
            mal += [f"{x!r}: {r!r}: {ruta_mala(r)}" for r in rutas if ruta_mala(r)]
            if x in SE_QUEDAN and rutas[0] != SE_QUEDAN[x]:
                mal.append(f"{x!r}: {rutas[0]!r} y no {SE_QUEDAN[x]!r}")
            if rutas[1] and "-123456" not in rutas[1]:
                mal.append(f"{x!r}: {rutas[1]!r}, sin su número")
            l = [y.removesuffix(b"\r") for y in x.replace(b"\0", b" ").split(b"\n")]
            if len(l) >= 5 and unquote_to_bytes(suyas[2][2:]) != l[3] + b"/" + l[4]:
                mal.append(f"{x!r}: se pide {suyas[2]!r}")
        elif q == "S":
            m = re.fullmatch(r"S \[([a-z0-9.-]{0,100})\] (-?\d+)", cab)
            if not m or (m[1] and not 1 <= int(m[2]) <= 65535):
                mal.append(f"servidor {x!r}: {cab}")
        elif q == "K":
            p = x.replace(b"\0", b" ").split(b"\n")[0].removesuffix(b"\r").split(b"\t")
            vale = len(p) >= 4 and re.fullmatch(rb"[A-Z0-9]{4}-[A-Z0-9]{4}", p[0]) and re.fullmatch(rb"[A-Za-z0-9]{20,80}", p[1])
            m = re.fullmatch(r"K \[(.*)\] \[(.*)\] (\d+) (\d+)", cab)
            if not m or (m[1], m[2]) != ((p[0].decode(), p[1].decode()) if vale else ("", "")) or (vale and not (60 <= int(m[3]) <= 3600 and 3 <= int(m[4]) <= 60)):
                mal.append(f"código {x!r}: {cab}")
        elif q == "M":
            p = x.replace(b"\0", b" ").split(b"\n")[0].removesuffix(b"\r").split(b"\t")
            hay = len(p) >= 3 and p[0] == b"llave" and re.fullmatch(rb"[A-Za-z0-9]{20,80}", p[1])
            m = re.fullmatch(r"M (-?\d) \[(.*)\] \[([ -~\xa0-\xff]{0,80})\]", cab)
            if not m or (m[1], m[2]) != (("1", p[1].decode()) if hay else ("0", "") if p == [b"espera"] else ("-1", "")):
                mal.append(f"mira {x!r}: {cab}")
        elif q == "Y":
            m = re.fullmatch(r"Y (\w+) (\d+) (\d+) (\d+) \[([ -~\xa0-\xff]{0,80})\]", cab)
            if not m or not int(m[2]) == int(m[3]) == int(m[4]) == len(suyas) <= 200 or (m[1].lower() in ("true", "1")) != (m[5] != ""):
                mal.append(f"cuenta {x[:80]!r}: {cab}")
            mal += [f"cuenta: {s!r}" for s in suyas if not re.fullmatch(r"y [a-z0-9_-]{1,20}\t[ -~\xa0-\xff]{0,80}\t\d{1,9}", s)]
            if len({s.split("\t")[0] for s in suyas}) != len(suyas):
                mal.append(f"cuenta {x[:80]!r}: una lista dos veces")
        elif q == "N":
            p = x.replace(b"\0", b" ").split(b"\n")[0].removesuffix(b"\r")
            if cab != f"N [{p.decode() if re.fullmatch(CLAVE, p) else ''}]":
                mal.append(f"lista nueva {x!r}: {cab}")
        elif q == "D":
            if cab != f"D {len(suyas)} {2 * len(suyas)}" or len(suyas) > 40:
                mal.append(f"datos: {cab}")
            mal += [f"datos: {s!r}" for s in suyas if not re.fullmatch(r"d [ -~\xa0-\xff]{0,80}\t[ -~\xa0-\xff]{0,200}", s)]
        elif q == "V":
            t = x.replace(b"\0", b" ").decode("latin-1")
            v = re.fullmatch(re.escape(ULTIMA.decode()) + f"({VERSION.decode()})", t)
            # Las direcciones llegan ya sin espacios ni letras raras: aquí solo se mira a quién se llamaría.
            a = re.match(r"https://([A-Za-z0-9.-]{1,77}\.githubusercontent\.com)(/.*)", t, re.S)
            e = f"V [{v[1] if v else ''}] {int(bool(a))} [{a[1].lower() if a else ''}|443|{a[2] if a else ''}] {int(t.startswith('https://localhost:4433/'))} [{t[:128] if re.fullmatch('[0-9a-f]{128}' + chr(10) + '?', t) else ''}]"
            while i < len(sale) and cab.count("\n") < e.count("\n"):
                cab += "\n" + sale[i]
                i += 1
            if cab.replace("true", "1").replace("false", "0") != e:
                mal.append(f"dirección {x!r}: {cab!r} y no {e!r}")
        elif q == "O":
            p = (x.replace(b"\0", b" ").split(b"\n") + [b""])[:2]
            n = [tuple(int(k) for k in (y + b".0").split(b".")[:3]) if re.fullmatch(VERSION, y) else None for y in p]
            c = 0 if None in n else (n[0] > n[1]) - (n[0] < n[1])
            if cab != f"O {c} {-c}":
                mal.append(f"versiones {x!r}: {cab}")
        elif q == "E":
            p = (x.replace(b"\0", b" ").lower().split(b"\n") + [b""])[:2]
            n = pide(*p)
            if cab != f"E {n} " + " ".join(str(max(n, min(300 * 2 ** k, 7200))) for k in (0, 1, 4, 5, 1000)):
                mal.append(f"espera {x!r}: {cab}, y pide {n}")
        elif q == "G":
            v, _, l = x.replace(b"\0", b" ").partition(b"\n")
            m = re.fullmatch(rb"chipnotik m68k-amigaos (" + VERSION + rb")\n((?:[A-Za-z][A-Za-z0-9._-]{0,39} [1-9]\d{0,8} [0-9a-f]{64}\n){1,8})", l)
            f = m[2].decode().splitlines() if m else []
            igual = m and re.fullmatch(VERSION, v) and (v + b".0").split(b".")[:3] == (m[1] + b".0").split(b".")[:3]
            f = f if igual and len({y.split()[0].lower() for y in f}) == len(f) else []
            e = f"G {int(bool(f))} {len(f)} {int(any(y.startswith('Chipnotik.gz ') for y in f))}"
            if cab.replace("true", "1").replace("false", "0") != e or [s[2:] for s in suyas] != f:
                mal.append(f"publicado {x!r}: {cab} y no {e}")
    # Unas cuantas de las que se sabe lo que tienen que dar.
    print(f"{van} respuestas, {len(mal)} mal")
    for m in mal[:12]:
        print("  MAL " + m)
    return 1 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
