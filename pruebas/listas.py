#!/usr/bin/env python3
"""Las listas del disco y la web: cambios al azar por los dos lados, y al final tienen que quedar iguales sin perder nada.

    pruebas/listas.py [--rondas N] [--semilla N]

Lleva la cuenta de lo que tendría que haber, manda órdenes a pruebas/listas.dash (en el PC, vigilando la memoria), hace de web
con lo que quede por mandar, y compara. Cada vez que se le llama lee todo del disco: se prueba también que se guarda bien.
Después estropea los ficheros de todas las maneras, y mira que se abran igual. DASH dice dónde está el repositorio de Dash.
"""

import argparse
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from respuestas import estropea

AQUI = Path(__file__).resolve().parent.parent
FAVORITA, YA_NO, PON, QUITA, NUEVA, NOMBRE, ORDEN, BORRA = range(1, 9)
fallos = []
cuantas = 0


def mal(que):
    fallos.append(que)


class Amiga:
    def __init__(self, d):
        self.d = Path(d)

    def hace(self, *ordenes):
        global cuantas
        cuantas += 1
        f = self.d / "ordenes"
        f.write_bytes("".join("\t".join(map(str, o)) + "\n" for o in ordenes).encode("latin-1"))
        r = subprocess.run([AQUI / "build/listas", f"{self.d}/Listas/", f], capture_output=True, timeout=60)
        if r.returncode or r.stderr:
            mal(f"código {r.returncode}: {r.stderr.decode('latin-1')[:300]}")
        self.da, self.listas, self.apuntes, self.cuenta = [], [], [], None
        for x in r.stdout.decode("latin-1").split("\n"):
            p = x.split("\t")
            if x.startswith("= "):
                self.da.append(x[2:])
            elif p[0] == "cuenta":
                self.cuenta = p[1]
            elif p[0] == "lista":
                self.listas.append(dict(numero=int(p[1]), codigo=p[2], suya=p[3] in ("true", "1"), cuantas=int(p[4]), nombre=p[5], cosas=[]))
            elif p[0] == "cosa":
                self.listas[-1]["cosas"].append((int(p[1]), p[3]))
                self.listas[-1].setdefault("marcas", []).append((int(p[1]), p[4] in ("true", "1")))
            elif p[0] == "apunte":
                self.apuntes.append((int(p[1]), int(p[2]), int(p[3]), p[4]))
            elif p[0] == "asoma":
                mal(f"al asomarse: {p[1]}")
            elif p[0] == "fin" and p[1] in ("true", "1"):
                mal("dice que no ha podido escribir")
        if not self.listas or self.listas[0]["numero"] != 0:
            mal(f"sin favoritas: {r.stdout[:200]!r}")
        for g in self.listas:
            if g["cuantas"] != len(g["cosas"]) and g["codigo"] == "":
                mal(f"dice que lleva {g['cuantas']}: {g}")
        return self.da

    def por(self, numero):
        return next((g for g in self.listas if g["numero"] == numero), None)


class Web:
    def __init__(self):
        self.favoritas, self.listas, self.van = [], {}, 0

    def manda(self, a, g, orden):
        """Lo que haría la web de verdad con ese apunte. Da el código si es una lista nueva, y None si no está."""
        que, _, id, codigo = a
        if que == FAVORITA:
            if id not in self.favoritas:
                self.favoritas.insert(0, id)
            return ""
        if que == YA_NO:
            if id in self.favoritas:
                self.favoritas.remove(id)
            return ""
        if que == NUEVA:
            ya = next((k for k, v in self.listas.items() if v[0].upper() == g["nombre"].upper()), None)
            if ya is None:
                self.van += 1
                ya = f"c{self.van:011}"
                self.listas[ya] = [g["nombre"], []]
            return ya
        codigo = codigo if que == BORRA else g["codigo"]
        if codigo not in self.listas:
            return None
        l = self.listas[codigo]
        if que == PON and id not in l[1]:
            l[1].append(id)
        elif que == QUITA and id in l[1]:
            l[1].remove(id)
        elif que == NOMBRE:
            l[0] = g["nombre"]
        elif que == ORDEN:
            pide = [int(x) for x in orden.split(",") if x and int(x) in l[1]]
            i = iter(pide)
            l[1] = [next(i) if x in pide else x for x in l[1]]
        elif que == BORRA:
            del self.listas[codigo]
        return ""


def sincroniza(am, web):
    """Manda lo apuntado y trae lo que haya, como amiga/cuenta.dash."""
    am.hace()
    while am.apuntes:
        a = am.apuntes[0]
        g = am.por(a[1])
        if g is None and a[0] != BORRA:
            mal(f"apunte de una lista que no está: {a}")
            am.hace(("despacha",))
            continue
        orden = am.hace(("orden", a[1]))[0] if a[0] == ORDEN else ""
        r = web.manda(a, g, orden)
        antes = len(am.apuntes)
        if a[0] == NUEVA:
            am.hace(("mandando",), ("codigo", a[1], r), ("despacha",))
        elif r is None and a[0] != BORRA:
            am.hace(("mandando",), ("despacha",), ("noesta", a[1]))
        else:
            am.hace(("mandando",), ("despacha",))
        if len(am.apuntes) >= antes:
            mal(f"no se despacha {a}")
            return
    lineas = [("web", *(x for k, (t, l) in web.listas.items() for x in (k, t, len(l))))]
    lineas += [("cosas", k, *l) for k, (_, l) in web.listas.items()] + [("cosas", "", *web.favoritas)]
    am.hace(*lineas)
    suyas = {g["codigo"]: g for g in am.listas[1:] if g["suya"]}
    if set(suyas) != set(web.listas):
        mal(f"listas {sorted(suyas)} y en la web {sorted(web.listas)}")
    for k, (t, l) in web.listas.items():
        if k in suyas:
            if [i for i, _ in suyas[k]["cosas"] if i] != l:
                mal(f"{t}: {suyas[k]['cosas']} y en la web {l}")
            if not suyas[k]["nombre"].upper().startswith(t.upper()):
                mal(f"se llama {suyas[k]['nombre']} y en la web {t}")
    if [i for i, _ in am.listas[0]["cosas"] if i] != web.favoritas:
        mal(f"favoritas {am.listas[0]['cosas']} y en la web {web.favoritas}")
    nombres = [g["nombre"].upper() for g in am.listas[1:]]
    if len(set(nombres)) != len(nombres):
        mal(f"nombres repetidos: {nombres}")
    favoritas = {i for i, _ in am.listas[0]["cosas"]}
    for g in am.listas:
        for i, si in g.get("marcas", []):
            if i and si != (i in favoritas):
                mal(f"{i} sale como favorita: {si}")


def ronda(z, d):
    am, web = Amiga(d), Web()
    am.hace()
    conectado = False
    # Lo que tiene que haber del disco en cada lista, por su número.
    disco = {0: set()}
    for _ in range(z.randint(3, 7)):
        ordenes = []
        for _ in range(z.randint(1, 12)):
            cuantas = len(am.listas)
            cual = z.randrange(cuantas)
            x = (z.randint(1, 12), "t") if z.random() < 0.75 else (0, f"DH0:mu/{z.randint(1, 5)}.mod")
            o = z.choice([("mete", cual, *x)] * 6 + [("saca", cual, *x)] * 2 + [("abre", cual), ("mueve", z.randrange(8), z.choice((-1, 1))), ("mueve", z.randrange(8), z.choice((-1, 1))),
                          ("nueva", f"L{z.randint(1, 9)}"), ("nueva", f"L{z.randint(1, 9)}"), ("nombra", cual, f"L{z.randint(1, 9)}"), ("borra", cual),
                          ("varias", cual, *(f"DH0:mu/{z.randint(1, 5)}.mod" for _ in range(z.randint(0, 4))))])
            antes = {g["numero"]: g for g in am.listas}
            numero = am.listas[cual]["numero"]
            da = am.hace(o)[0]
            if o[0] == "mete" and x[0] == 0 and da == "1":
                disco[numero].add(x[1])
            elif o[0] == "varias":
                if int(da) != len(set(o[2:]) - disco[numero]):
                    mal(f"{o} mete {da}")
                disco[numero] |= set(o[2:])
            elif o[0] == "saca" and x[0] == 0:
                disco[numero].discard(x[1])
            elif o[0] == "borra" and cual:
                disco.pop(numero)
            elif o[0] == "nueva" and int(da) > 0:
                disco[am.listas[int(da)]["numero"]] = set()
            for g in am.listas:
                hay = {r for i, r in g["cosas"] if not i}
                if hay != disco.get(g["numero"], set()):
                    mal(f"tras {o}: del disco hay {hay} y tenía que haber {disco.get(g['numero'])}")
                if g["numero"] in antes and o[0] == "mueve" and sorted(g["cosas"]) != sorted(antes[g["numero"]]["cosas"]):
                    mal(f"al mover se pierde algo: {o}")
            # Preguntar en qué listas está una no abre ninguna, y dice lo mismo que mirarlas.
            tienen = " ".join(str(g["numero"]) for g in am.listas if any((i == x[0] if x[0] else r == x[1]) for i, r in g["cosas"]))
            dice = am.hace(("tiene", *x))[0].split()
            if dice[:2] not in (["false"] * 2, ["0"] * 2) or " ".join(dice[2:]) != tienen:
                mal(f"{x} está en {tienen!r} y dice {dice}")
            if not conectado and am.apuntes:
                mal(f"sin cuenta apunta {am.apuntes}")
        # Alguien toca lo mismo en la web, desde otro sitio.
        if conectado and z.random() < 0.6 and web.listas:
            k = z.choice(list(web.listas))
            z.choice([lambda: web.listas.pop(k), lambda: web.listas[k][1].append(77) if 77 not in web.listas[k][1] else None, lambda: web.listas[k][1].clear(),
                      lambda: web.favoritas.insert(0, 88) if 88 not in web.favoritas else None, lambda: web.listas.update(otra=["L3", [5, 6]]), lambda: web.listas[k].__setitem__(0, "L1")])()
        if not conectado and z.random() < 0.5:
            am.hace(("conecta", "Ana"))
            conectado = True
        if conectado and z.random() < 0.7:
            sincroniza(am, web)
            for n in list(disco):
                if am.por(n) is None:
                    if disco[n]:
                        mal(f"ha tirado una lista con cosas del disco: {disco[n]}")
                    del disco[n]
            for g in am.listas:
                disco.setdefault(g["numero"], set())
                if {r for i, r in g["cosas"] if not i} != disco[g["numero"]]:
                    mal(f"al ponerse al día pierde del disco: {g} {disco[g['numero']]}")
        if fallos:
            return
    if conectado:
        am.hace(("desconecta",))
        if any(i for g in am.listas for i, _ in g["cosas"] if g["numero"] == 0) or am.apuntes or am.cuenta:
            mal(f"al desconectar queda algo: {am.listas} {am.apuntes} {am.cuenta}")
        for n, r in disco.items():
            if r and (am.por(n) is None or {x for i, x in am.por(n)["cosas"] if not i} != r):
                mal(f"al desconectar se pierde del disco: {r}")


def rotos(z, d, veces):
    """Con los ficheros estropeados no se cae, y siempre hay unas favoritas."""
    am = Amiga(d)
    am.hace(("conecta", "Ana"), ("nueva", "Uno"), ("nueva", "Dos"), ("mete", 0, 5, "a"), ("mete", 1, 6, "b"), ("mete", 1, 0, "DH0:x.mod"), ("mete", 2, 7, "c"), ("bajada", 5, "DH0:cinco.mod"),
            ("bajada", 6, "DH0:seis.mod"))
    if am.hace(("bajada", 5, "DH0:cinco.mod")) != ["DH0:cinco.mod"]:
        mal(f"bajadas: {am.da}")
    bueno = {f.name: f.read_bytes() for f in (Path(d) / "Listas").iterdir()}
    for _ in range(veces):
        for n, b in bueno.items():
            (Path(d) / "Listas" / n).write_bytes(estropea(z, b) if z.random() < 0.6 else b)
        am.hace(("mete", 0, 9, "z"), ("nueva", "Tres"), ("mete", 1, 3, "y"), ("borra", 1), ("bajada", 9, "DH0:nueve.mod"))
        # Que no pueda ni escribir ni leer bien no es un fallo; que no acabe, sí.
        fallos[:] = [f for f in fallos if "dice que lleva" not in f]
    # Se fue la luz entre borrar el viejo y poner el nuevo.
    shutil.rmtree(Path(d) / "Listas")
    (Path(d) / "Listas").mkdir()
    for n, b in bueno.items():
        (Path(d) / "Listas" / (n + ".nuevo")).write_bytes(b)
    am.hace()
    if [g["nombre"] for g in am.listas] != ["", "Uno", "Dos"] or am.listas[1]["cosas"] != [(6, ""), (0, "DH0:x.mod")]:
        mal(f"a medio cambiar se pierde: {am.listas}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rondas", type=int, default=60)
    ap.add_argument("--semilla", type=int, default=1)
    ar = ap.parse_args()
    subprocess.run([Path(os.environ["DASH"]) / "dash", "--linux", "--x64", "--gcc", "--memcheck", AQUI / "pruebas/listas.dash", "-o", AQUI / "build/listas"],
                   check=True, stdout=subprocess.DEVNULL)
    van = 0
    for s in range(ar.semilla, ar.semilla + ar.rondas):
        with tempfile.TemporaryDirectory() as d:
            ronda(random.Random(s), d)
        van += 1
        if fallos:
            print(f"semilla {s}")
            break
    if not fallos:
        with tempfile.TemporaryDirectory() as d:
            rotos(random.Random(ar.semilla), d, ar.rondas)
    print(f"{van} rondas, {cuantas} veces abierto, {len(fallos)} mal")
    for m in fallos[:8]:
        print("  MAL " + m)
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
