#!/usr/bin/env python3
"""Compara lo que suena en el Amiga emulado (pruebas/amiga.py --graba) con lo que hace openmpt123 del mismo módulo, o con
otro WAV a 48000 Hz: para los AHX, el que hace a_wav.pacto de Chipnotik.

    pruebas/sonido.py grabado.wav cancion.mod|otro.wav [segundos]

Alinea las dos y dice, para cada lado, cuánto se parecen sus espectros cada 23 milésimas (1 es idéntico) y cuánto se va
el compás a lo largo de la canción. Y para las ondas hechas al vuelo, que se suman según en qué punto pille a cada una, lo
mismo en mono y por tercios de octava. Pide numpy y openmpt123.
"""

import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

HZ = 48000


def abre(ruta):
    with wave.open(str(ruta)) as w:
        assert w.getframerate() == HZ and w.getnchannels() == 2, f"{ruta}: {w.getframerate()} Hz, {w.getnchannels()} canales"
        ancho = w.getsampwidth()
        d = np.frombuffer(w.readframes(w.getnframes()), dtype={2: np.int16, 4: np.int32}[ancho])
    return d.reshape(-1, 2).astype(np.float64) / 2 ** (8 * ancho - 1)


def openmpt(modulo):
    with tempfile.TemporaryDirectory() as t:
        copia = Path(t) / "m.mod"
        copia.write_bytes(Path(modulo).read_bytes())
        # Estéreo del Amiga, sin interpolar y como un A1200.
        subprocess.run(["openmpt123", "--quiet", "--render", "--samplerate", str(HZ), "--stereo", "200", "--filter", "1",
                        "--ramping", "0", "--no-float", "--output-type", "wav", copia], check=True, stdout=subprocess.DEVNULL)
        return abre(next(Path(t).glob("*.wav")))


def espectro(x):
    n = 2048
    v = np.hanning(n)
    t = np.array([np.abs(np.fft.rfft(x[i:i + n] * v)) for i in range(0, len(x) - n, 1104)])
    # De 80 Hz a 6 kHz, en decibelios con un suelo: lo que se oye, sin los zumbidos de más arriba.
    t = t[:, int(80 * n / HZ):int(6000 * n / HZ)]
    return np.log10(t + t.max() * 1e-3 + 1e-9)


def por_tercios(a, b):
    """Cuánto se parecen, en mono, la fuerza de cada tercio de octava y cómo cambia con el tiempo."""
    n = 4096
    f = np.fft.rfftfreq(n, 1 / HZ)
    cortes = [80 * 2 ** (k / 3) for k in range(20)]
    bandas = [(f >= p) & (f < q) for p, q in zip(cortes, cortes[1:]) if ((f >= p) & (f < q)).any()]

    def fuerza(x):
        t = np.array([np.abs(np.fft.rfft(x[i:i + n] * np.hanning(n))) ** 2 for i in range(0, len(x) - n, 480)])
        t = np.stack([t[:, b].mean(axis=1) for b in bandas], axis=1)
        return np.log10(t + t.max() * 1e-5)

    a, b = fuerza(a.sum(axis=1)), fuerza(b.sum(axis=1))
    m = min(len(a), len(b)) - 20
    return max(np.corrcoef(a[max(0, d):][:m].ravel(), b[max(0, -d):][:m].ravel())[0, 1] for d in range(-15, 16))


def desfase(a, b, margen):
    """Cuántos instantes hay que quitar de a para que cuadre con b."""
    n = 1 << int(np.ceil(np.log2(len(a) + len(b))))
    c = np.fft.irfft(np.fft.rfft(a, n) * np.conj(np.fft.rfft(b, n)), n)
    c = np.concatenate([c[-margen:], c[:margen]])
    return int(np.argmax(c)) - margen


def main():
    mio, suyo = abre(sys.argv[1]), (abre if sys.argv[2].endswith(".wav") else openmpt)(sys.argv[2])
    if np.abs(mio).max() == 0:
        print("la grabación está en silencio")
        return 1
    empieza = int(np.argmax(np.abs(mio).max(axis=1) > np.abs(mio).max() * 0.02))
    sobra = int(np.argmax(np.abs(suyo).max(axis=1) > np.abs(suyo).max() * 0.02))
    mio, suyo = mio[max(0, empieza - 4800):], suyo[max(0, sobra - 4800):]
    d = desfase(mio[:HZ * 10].sum(axis=1), suyo[:HZ * 10].sum(axis=1), HZ // 2)
    mio, suyo = (mio[d:], suyo) if d >= 0 else (mio, suyo[-d:])
    n = min(len(mio), len(suyo), int(float(sys.argv[3]) * HZ) if len(sys.argv) > 3 else 10 ** 9)
    # A trozos de dos segundos, cada uno alineado por su cuenta: el reloj del emulador no es exacto.
    trozo, margen = HZ * 2, HZ // 10
    va, iguales, cruzados = [], ([], []), ([], [])
    callan, solos = [0, 0], [0, 0]
    for i in range(0, n - trozo - margen, trozo):
        b = suyo[i:i + trozo]
        d = desfase(mio[i:i + trozo].sum(axis=1), b.sum(axis=1), margen)
        a = mio[max(0, i + d):i + d + trozo]
        if len(a) < trozo:
            continue
        va.append(d * 1000 / HZ)
        for lado in (0, 1):
            # Un lado callado solo tiene el ruido de redondear.
            if min(np.abs(a[:, lado]).max(), np.abs(b[:, lado]).max()) < 0.01:
                callan[lado] += np.abs(a[:, lado]).max() < 0.01 and np.abs(b[:, lado]).max() < 0.01
                solos[lado] += max(np.abs(a[:, lado]).max(), np.abs(b[:, lado]).max()) >= 0.01
                continue
            suena = espectro(a[:, lado])
            for otro, lista in ((lado, iguales[lado]), (1 - lado, cruzados[lado])):
                lista += [np.corrcoef(x, y)[0, 1] for x, y in zip(suena, espectro(b[:, otro])) if y.std() > 0.05 and x.std() > 0]
    print(f"{len(va) * 2} segundos comparados")
    for lado, nombre in enumerate(("izquierda", "derecha")):
        if callan[lado] or solos[lado]:
            print(f"  {nombre}: {callan[lado] * 2} segundos en silencio en las dos, y {solos[lado] * 2} solo en una")
        if not iguales[lado]:
            continue
        print(f"  {nombre}: parecido {np.mean(iguales[lado]):.3f} (el 5 % peor, por debajo de "
              f"{np.quantile(iguales[lado], 0.05):.3f}); con el lado contrario, {np.mean(cruzados[lado]):.3f}")
    print(f"  en mono y por tercios de octava: {por_tercios(mio, suyo):.3f}")
    print("  compás, en milésimas de segundo: " + " ".join(f"{x:.0f}" for x in va))
    return 0


if __name__ == "__main__":
    sys.exit(main())
