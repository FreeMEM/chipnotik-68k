# Chipnotik for 68k Amigas

**A chip music player for classic Amigas, written in [Dash](https://github.com/FreeMEM/dash).**

*[Léelo en español](LEEME.md)*

It is the classic Amiga sibling of [Chipnotik](https://github.com/FreeMEM/chipnotik), which plays the music of 8 and 16-bit
computers and consoles on Linux.

## Status

It can be downloaded from [Releases](https://github.com/FreeMEM/chipnotik-68k/releases). It plays four-channel ProTracker, OctaMED and
SoundFX modules and AHX and Future Composer tunes through Paula, with a MUI window (it needs a 68020), from the Shell (`Chipnotik song.mod`) or through
its ARexx port ([docs/AREXX.md](docs/AREXX.md), in Spanish). The window shows the music as it plays: a spectrum analyser and the
waves of the four channels. If AHI is installed, it can play through the unit you choose instead of Paula. With a TCP/IP stack and AmiSSL 5 it also searches the songs at
[chipnotik.freemem.space](https://chipnotik.freemem.space), downloads them from Modland and plays them. You can keep favourites and lists, with songs from the web and from your own disk, and, if you have an account there, they are the same on both sides.

**So far it has only been tested on emulated Amigas.** If you try it on a real one, please [tell us how it went](https://github.com/FreeMEM/chipnotik-68k/issues).
What is done and what comes next is in [docs/PLAN.md](docs/PLAN.md) (in Spanish).

![The window, on a plain A1200](docs/ventana.png)

![With a graphics card, in Spanish](docs/rtg.png)

To build it, with [Dash](https://github.com/FreeMEM/dash) from its `main` branch (09d99855 or later): `dash chipnotik.dash -o build/Chipnotik`. It needs the MUI and AmiSSL SDKs, which Dash fetches with `tools/get_mui_sdk.sh` and `tools/get_amissl.sh`. `empaquetar/paquete.sh` makes the archive.

## What it cares about

- Sharing the machine: it plays through `audio.device`, with the system running.
- Not trusting what comes from outside: it connects only over https with a verified certificate, everything has a size limit, downloads are only ever read as data, and it is tested with thousands of broken files and answers.
- Taking orders through ARexx, so that a browser such as [Tachyon](https://github.com/FreeMEM/tachyon) can hand it a song.
- Later, the chips of other machines, when the CPU can take it.

It comes without songs: there are thousands on [Modland](https://modland.com) and [Aminet](https://aminet.net), and they belong to the people who made them.

## License

[MIT](LICENSE-MIT) or [Apache 2.0](LICENSE-APACHE), at your option.
