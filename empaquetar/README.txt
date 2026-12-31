Chipnotik @VERSION@
===================

A player for the music the Amiga was made for. It plays through Paula, with
the system running, and it can search and download songs from the web by
itself.

It plays four-channel ProTracker, Soundtracker, OctaMED (MMD0 to MMD3) and
SoundFX modules, and AHX and Future Composer (1.3 and 1.4) tunes.


WHAT IT NEEDS

- AmigaOS 3.0 or later. A 68000 is enough from the Shell.
- For its window: a 68020 and MUI 3.8 or later (tested with MUI 5).
- For the music on the web, besides the window: a TCP/IP stack (Roadshow,
  AmiTCP, Miami) and AmiSSL 5, which is on Aminet, in util/libs.
  Without them, everything else works.


INSTALLING

Drag the Chipnotik drawer wherever you like. That's all. To remove it, delete
the drawer. The only things it keeps elsewhere are which drawer you chose for
the songs from the web and whether you turned the visuals off, if you did, in
ENVARC:Chipnotik.cajon and ENVARC:Chipnotik.dibujo


USING IT

It speaks Spanish if Locale is set to Spanish, and English otherwise.

Double-click its icon. Drop songs or whole drawers on the window, or press
"Add...". Double-click a song in the list to play it.

Next to the title there is a spectrum analyser, and the "Visuals" tab shows a
big one, with the waves of the four channels. They are worked out from what
Paula is playing, with whatever time the processor has left: a slow Amiga draws
fewer times a second, and the music doesn't notice. "Visuals on or off", in the
menu, turns them off.

On the "On the web" tab there are tens of thousands of songs. Type part of a
title or a composer's name and press Return. Double-click a song and it is
downloaded and played, and when it ends, the next one follows. Downloads go
to the "Modland" drawer, next to the program; to choose another one, use
"Drawer for songs from the web..." in the menu.

The first connection takes a while, because checking that the other end is who
it says it is means a lot of sums. On an emulated A1200 it takes half a minute
to reach the web, and as long again for the first song. After that, a 100 KB
song takes about five seconds.

From the Shell:

    Chipnotik song.mod another.ahx Work:Modules REPEAT

NOWINDOW plays without a window. MEASURE tells how much work each song is.

Other programs can control it through its ARexx port, CHIPNOTIK. The
commands are OPEN, ADD, PLAY, PAUSE, STOP, NEXT, PREV, GETSTATE, GETTITLE,
GETFILE, GETPOS, GETERROR, GETWEB, VERSION, SHOW, HIDE and QUIT. They are
explained at https://github.com/FreeMEM/chipnotik-68k


WHAT IT SENDS, AND TO WHOM

Nothing until you open the "On the web" tab. From then on it talks to
chipnotik.freemem.space (the lists) and to modland.com (the songs), always
over https and always checking their certificate; if that can't be done, it
doesn't connect. It sends what you search for and, when you have listened to
a song from the web for half a minute, that song's number, so that it counts
as listened to. It sends no name, and it stores no password.

What it downloads is read as data. It never runs any of it.


WHAT IT CAN'T DO

- Modules with more than four channels: Paula has four.
- The synthetic sounds of Startrekker and OctaMED: it tells you so.
- AHX tunes with several songs inside: only the first one plays.


NOT TRIED ON A REAL AMIGA YET

It has been tested only on emulated Amigas: an A500 and an A1200, AmigaOS 3.1
and 3.2, and CoffinOS. It hasn't been tried on a real machine yet. If you do,
please tell how it went: https://github.com/FreeMEM/chipnotik-68k/issues


It comes without songs. Those on the web are at Modland, and belong to the
people who made them.

By FreeMEM. Written in Dash (https://dash.freemem.space). Free software, under
the MIT or Apache 2.0 license, whichever you prefer: they are in the
"Licenses" drawer. The code is at https://github.com/FreeMEM/chipnotik-68k
