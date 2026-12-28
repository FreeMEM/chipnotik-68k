# Chipnotik para Amiga 68k

**Un reproductor de música de chip para el Amiga clásico, escrito en [Dash](https://github.com/FreeMEM/dash).**

*[Read it in English](README.md)*

Es el hermano para Amiga clásico de [Chipnotik](https://github.com/FreeMEM/chipnotik), que toca en Linux la música de los
ordenadores y consolas de 8 y 16 bits.

## Cómo va

Acaba de empezar: todavía no hay nada que descargar. Toca por Paula módulos de ProTracker, OctaMED y SoundFX de cuatro canales, y canciones de AHX y de Future Composer, con su ventana MUI (pide un
68020), desde el Shell (`Chipnotik cancion.mod`) o por su puerto ARexx ([docs/AREXX.md](docs/AREXX.md)). De momento solo se ha probado en
Amigas emulados. Los pasos están en [docs/PLAN.md](docs/PLAN.md).

![La ventana](docs/ventana.png)

Para compilarlo, con [Dash](https://github.com/FreeMEM/dash): `dash chipnotik.dash -o build/Chipnotik`. Hace falta el SDK de MUI, que baja `tools/get_mui_sdk.sh` de Dash.

## Qué hará

- Funcionar en AmigaOS 3.x, desde un 68020.
- Tocar primero los formatos del propio Amiga, y los chips de otras máquinas cuando la CPU llegue.
- Compartir la máquina: suena por `audio.device`, con el sistema en marcha.
- Dejarse mandar por ARexx, para que un navegador como [Tachyon](https://github.com/FreeMEM/tachyon) le pase una canción.

Viene sin canciones: hay miles en [Modland](https://modland.com) y en [Aminet](https://aminet.net).

## Licencia

[MIT](LICENSE-MIT) o [Apache 2.0](LICENSE-APACHE), a elegir.
