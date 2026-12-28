# Chipnotik for 68k Amigas

**A chip music player for classic Amigas, written in [Dash](https://github.com/FreeMEM/dash).**

*[Léelo en español](LEEME.md)*

It is the classic Amiga sibling of [Chipnotik](https://github.com/FreeMEM/chipnotik), which plays the music of 8 and 16-bit
computers and consoles on Linux.

## Status

Just started: there is nothing to download yet. It plays four-channel ProTracker, OctaMED and SoundFX modules and AHX and Future Composer tunes through Paula, with a MUI window (in Spanish
for now; it needs a 68020), from the Shell (`Chipnotik song.mod`) or through its ARexx port ([docs/AREXX.md](docs/AREXX.md), in Spanish).
So far it has only been tested on emulated Amigas. The steps are in [docs/PLAN.md](docs/PLAN.md) (in Spanish).

![The window](docs/ventana.png)

To build it, with [Dash](https://github.com/FreeMEM/dash): `dash chipnotik.dash -o build/Chipnotik`. It needs the MUI SDK, which Dash fetches with `tools/get_mui_sdk.sh`.

## What it will do

- Run on AmigaOS 3.x, from a 68020 up.
- Play the Amiga's own formats first, and the chips of other machines when the CPU can take it.
- Share the machine: it plays through `audio.device`, with the system running.
- Take orders through ARexx, so that a browser such as [Tachyon](https://github.com/FreeMEM/tachyon) can hand it a song.

It comes without songs: there are thousands on [Modland](https://modland.com) and [Aminet](https://aminet.net).

## License

[MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE), at your option.
