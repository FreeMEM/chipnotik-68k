# Chipnotik para Amiga 68k

**Un reproductor de música de chip para el Amiga clásico, escrito en [Dash](https://github.com/FreeMEM/dash).**

*[Read it in English](README.md)*

Es el hermano para Amiga clásico de [Chipnotik](https://github.com/FreeMEM/chipnotik), que toca en Linux la música de los
ordenadores y consolas de 8 y 16 bits.

## Cómo va

Se baja de [Releases](https://github.com/FreeMEM/chipnotik-68k/releases). Toca por Paula módulos de ProTracker, OctaMED y SoundFX de cuatro
canales, y canciones de AHX y de Future Composer, con su ventana MUI (pide un 68020), desde el Shell (`Chipnotik cancion.mod`) o por su puerto ARexx
([docs/AREXX.md](docs/AREXX.md)). La ventana enseña la música según suena: un analizador de espectro y las ondas de los cuatro canales. Si hay AHI, puede sonar por la unidad que se elija en vez de por Paula. Con conexión a internet y AmiSSL 5, también busca las canciones de [chipnotik.freemem.space](https://chipnotik.freemem.space), las baja
de Modland y las toca. Se pueden tener favoritas y listas, con canciones de la web y del disco, y, si se tiene cuenta, son las mismas en los dos sitios.

**De momento solo se ha probado en Amigas emulados.** Si lo pruebas en uno de verdad, [cuenta cómo ha ido](https://github.com/FreeMEM/chipnotik-68k/issues). Lo hecho y lo
que viene está en [docs/PLAN.md](docs/PLAN.md).

![La ventana, en inglés, en un A1200 tal cual](docs/ventana.png)

![Con tarjeta gráfica](docs/rtg.png)

Para compilarlo, con [Dash](https://github.com/FreeMEM/dash) de su rama `main` (09d99855 o posterior): `dash chipnotik.dash -o build/Chipnotik`. Hacen falta los SDK de MUI y de AmiSSL, que bajan `tools/get_mui_sdk.sh` y `tools/get_amissl.sh` de Dash. El paquete lo hace `empaquetar/paquete.sh`.

## Qué le importa

- Compartir la máquina: suena por `audio.device`, con el sistema en marcha.
- No fiarse de lo que viene de fuera: solo se conecta por https y con el certificado comprobado, todo tiene un tope, lo que baja solo se lee como datos, y se prueba con miles de ficheros y respuestas estropeados.
- Dejarse mandar por ARexx, para que un navegador como [Tachyon](https://github.com/FreeMEM/tachyon) le pase una canción.
- Más adelante, los chips de otras máquinas, cuando la CPU llegue.

Viene sin canciones: hay miles en [Modland](https://modland.com) y en [Aminet](https://aminet.net), y son de quienes las hicieron.

## Licencia

[MIT](LICENSE-MIT) o [Apache 2.0](LICENSE-APACHE), a elegir.
