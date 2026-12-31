#!/usr/bin/env python3
"""Hace módulos de prueba: al azar, con todos los efectos, o estropeando uno que ya existe.

    pruebas/hace_mod.py azar   semilla sale.mod [posiciones]
    pruebas/hace_mod.py rompe  semilla entra.mod sale.mod

Los del azar llevan notas de las tres octavas, las dieciséis afinaciones, bucles de todas las clases (también en el
principio), muestras vacías y cualquier efecto con cualquier valor. Los rotos cambian bytes sueltos, sobre todo de la
cabecera, y a veces cortan el fichero.
"""

import random
import struct
import sys

PERIODOS = [856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453, 428, 404, 381, 360, 339, 320, 302, 285, 269,
            254, 240, 226, 214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113]


def azar(semilla: int, posiciones: int = 6) -> bytes:
    r = random.Random(semilla)
    fichas, datos = b"", b""
    for i in range(31):
        n = 0 if i % 8 == 7 else r.choice([64, 200, 1000, 3000])   # en palabras
        bucle = r.choice(["no", "entero", "principio", "final"]) if n else "no"
        ini, largo = {"no": (0, 1), "entero": (0, n), "principio": (0, max(2, n // 3)),
                      "final": (n // 2, n - n // 2)}[bucle]
        onda = r.choice([16, 32, 64])
        datos += bytes(((k % onda) * 200 // onda - 100) & 255 for k in range(n * 2))
        fichas += f"muestra {i + 1}".encode().ljust(22, b"\0") + struct.pack(">HBBHH", n, i % 16, r.randrange(20, 65), ini, largo)
    patrones = b""
    for p in range(posiciones):
        for fila in range(64):
            for c in range(4):
                nota = r.choice(PERIODOS) if r.random() < 0.4 else 0
                ins = r.randrange(1, 32) if r.random() < 0.4 else 0
                e, x = (r.randrange(16), r.randrange(256)) if r.random() < 0.6 else (0, 0)
                # Los saltos y los tempos, de vez en cuando y sin dejar la canción en nada.
                if e == 11 or (e == 15 and x == 0) or (e == 13 and r.random() < 0.9):
                    e = 0
                if e == 15 and x < 32:
                    x = r.randrange(1, 12)
                if e == 14 and x >> 4 == 6 and r.random() < 0.7:
                    x = 0x60 | r.randrange(3)
                patrones += bytes([(ins & 240) | (nota >> 8), nota & 255, ((ins & 15) << 4) | e, x])
    orden = bytes(range(posiciones)).ljust(128, b"\0")
    return (f"azar {semilla}".encode().ljust(20, b"\0") + fichas + bytes([posiciones, 127]) + orden + b"M.K." + patrones
            + datos)


def rompe_med(r, b: bytearray) -> None:
    """Un OctaMED son direcciones que llevan a otras: se estropean unas cuantas de esas, y las cuentas de cada cosa."""
    def largo(donde):
        return int.from_bytes(b[donde:donde + 4], "big")

    cancion, patrones, muestras, amplia = (largo(x) for x in (8, 16, 24, 32))
    sitios = [8, 16, 24, 32, cancion + 508, cancion + 512, cancion + 516, amplia + 4, amplia + 20, amplia + 44, amplia + 48]
    sitios += [patrones + 4 * r.randrange(8) for _ in range(6)] + [muestras + 4 * r.randrange(16) for _ in range(6)]
    # Lo que mide un patrón o una muestra, y sus bucles largos.
    sitios += [largo(x) for x in sitios[10:] if x + 4 <= len(b)] + [largo(amplia + 4) + 18 * r.randrange(8) + x for x in (0, 4, 10, 14)]
    cuentas = [cancion + x for x in (504, 506, 520, 764, 766, 768, 786)] + [amplia + 8, amplia + 10, amplia + 24, amplia + 26]
    for _ in range(r.choice([0, 1, 2, 4])):
        donde = r.choice(sitios)
        if 4 <= donde < len(b) - 4:
            x = r.choice([0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, len(b) - r.randrange(64), r.randrange(len(b)), r.getrandbits(32)])
            b[donde:donde + 4] = (x & 0xFFFFFFFF).to_bytes(4, "big")
    for _ in range(r.choice([0, 0, 1, 2])):
        donde = r.choice(cuentas)
        if 4 <= donde < len(b) - 2:
            b[donde:donde + 2] = r.choice([0, 1, 255, 0x7FFF, 0xFFFF, r.getrandbits(16)]).to_bytes(2, "big")


def rompe_ahx(r, b: bytearray) -> None:
    """De un AHX se estropean las cuentas de la cabecera, la lista de posiciones y los programas de los instrumentos."""
    lista = 14 + b[13] * 2
    pistas = lista + ((b[6] & 15) << 8 | b[7]) * 8
    instrumentos = pistas + (b[11] + 1) * b[10] * 3
    for _ in range(r.choice([0, 0, 1, 2])):
        b[r.randrange(4, 14)] = r.choice([0, 1, 63, 64, 127, 128, 255, r.randrange(256)])
    for desde, hasta in ((lista, pistas), (instrumentos, len(b))):
        for _ in range(r.choice([0, 1, 10, 100])):
            if desde < hasta <= len(b):
                b[r.randrange(desde, hasta)] = r.choice([0, 1, 63, 64, 127, 128, 255, r.randrange(256)])


def rompe(semilla: int, d: bytes) -> bytes:
    r = random.Random(semilla)
    b = bytearray(d)
    if d[:4] in (b"FC14", b"SMOD"):
        # Las direcciones y los largos de la cabecera, los de las muestras, y las listas de órdenes.
        for _ in range(r.choice([0, 0, 1, 2, 4])):
            donde = 4 + 4 * r.randrange(9)
            x = r.choice([0, 1, 64, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, len(b) - r.randrange(64), r.randrange(len(b))])
            b[donde:donde + 4] = x.to_bytes(4, "big")
        for _ in range(r.choice([0, 1, 5, 40])):
            b[r.randrange(40, 180)] = r.choice([0, 1, 127, 128, 255, r.randrange(256)])
        for _ in range(r.choice([0, 10, 300, 3000])):
            b[r.randrange(180, len(b))] = r.choice([0, 255, r.randrange(224, 235), r.randrange(256)])
        return bytes(b[:r.randrange(170, len(b))] if r.random() < 0.3 else b)
    if d[60:64] == b"SONG":
        # Los largos de las muestras, el reloj, las fichas y la lista. La marca se deja.
        for _ in range(r.choice([0, 1, 4, 20])):
            donde = r.choice([r.randrange(60), r.randrange(64, 82), r.randrange(80, 660)])
            b[donde] = r.choice([0, 1, 127, 128, 255, r.randrange(256)])
        for _ in range(r.choice([0, 10, 300])):
            b[r.randrange(660, len(b))] = r.choice([0, 255, 253, r.randrange(256)])
        return bytes(b[:r.randrange(600, len(b))] if r.random() < 0.3 else b)
    if d[:3] == b"THX":
        rompe_ahx(r, b)
        if r.random() < 0.2:
            b = b[:r.randrange(4, len(b))]
        return bytes(b)
    if d[:3] == b"MMD":
        rompe_med(r, b)
    for _ in range(r.choice([1, 5, 40, 300])):
        donde = r.randrange(20, 1084) if r.random() < 0.6 else r.randrange(20, len(b))
        # La firma se deja casi siempre: sin ella no se abre, y no se prueba nada.
        if (1080 <= donde < 1084 or donde < 4) and r.random() < 0.95:
            continue
        b[donde] = r.choice([0, 1, 127, 128, 255, r.randrange(256)])
    if r.random() < 0.4:
        b = b[:r.randrange(1000, len(b))]
    return bytes(b)


if __name__ == "__main__":
    que, semilla = sys.argv[1], int(sys.argv[2])
    if que == "azar":
        open(sys.argv[3], "wb").write(azar(semilla, *(int(x) for x in sys.argv[4:5])))
    else:
        open(sys.argv[4], "wb").write(rompe(semilla, open(sys.argv[3], "rb").read()))
