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

Drag the Chipnotik drawer wherever you like. That's all. Or double-click
Instalar, which does it for you, tells you if anything is missing, and brings an
older Chipnotik up to date without touching your music or your lists.
@SI_LLEVA_OFRECE

When it ends, on a 68020 or better, it opens Ofrece, a small program that offers
Hangar and other free programs by the same author. Nothing is ticked: if you
don't want any, say no and that's it. If you do, it downloads them from
hangar.freemem.space and checks their signature before installing them. It does
not open if it is Hangar that is installing Chipnotik, nor if you drag the
drawer.
@FIN_OFRECE

To remove it, delete the drawer. Elsewhere it only keeps your choices, in
ENVARC:, in files whose names start with "Chipnotik.": the volume, the drawer
for the web, whether you turned the visuals off, where it was installed and, if
you connect your account, its key.


USING IT

It speaks Spanish if Locale is set to Spanish, and English otherwise.

Double-click its icon. Drop songs or whole drawers on the window, or press
"Add". Double-click a song to play it.

On "Your library", what you choose on the left is shown on the right:

  Queue            what is going to play. It is emptied when you quit.
  Favourites       the ones with a heart.
  On this Amiga    the ones you have downloaded from the web.
  and below them, your lists.

Double-click one of those places, or press "All", to play all its songs in a
row. Those with a disk are already on this Amiga; the others are downloaded when
you play them. The heart puts the selected song in your favourites or takes it
out, and "+ List" puts it in the list you say or takes it out. While a list is
being shown, what you drop on the window goes to that list; otherwise, to the
queue.

Favourites and lists hold songs from the web and from your own disk. They are
kept in the "Listas" drawer, next to the program, and need neither a connection
nor an account. The "List" menu can download a whole one.

Next to the title there is a spectrum analyser, and the "Visuals" tab shows a
big one, with the waves of the four channels. They are worked out from what
Paula is playing, with whatever time the processor has left: a slow Amiga draws
fewer times a second, and the music doesn't notice. "Draw what is playing", in
the "Music" menu, turns them off.

On the "Search" tab there are tens of thousands of songs. Type part of a
title or a composer's name and press Return. Double-click a song and it is
downloaded and played, and when it ends, the next one follows. Downloads go
to the "Modland" drawer, next to the program; the preferences change it.

If you have an account at chipnotik.freemem.space, choose "Your account..." in
the menu and press "Connect...": a code appears, to be typed on the web from
your phone or another computer. From then on the lists here and those on the web
are the same. What you change offline is sent when the connection is back.

"This song" shows what is known about the song that is playing: its format, how
long it is, and the names of its instruments, which is where people used to
leave their greetings.

The volume is next to the buttons, and also on Amiga and the + and - keys.

"Preferences...", in the menu, sets what to do with the Amiga's treble filter,
whether the next song from the web follows, whether what you listen to counts
there, where songs are kept, whether what is playing is drawn, and whether the
program opens as an icon. The screen, fonts and colours are set in MUI.

If you have AHI (version 4 or later), that is also where you choose the output:
Paula or one of the four AHI units, with the channels more or less apart. It
plays through whatever the AHI preferences say for that unit. That means mixing
the channels with the processor: the program measures yours and picks 44100,
22050 or 11025 samples per second. A 68020 may reach 22050 if it has fast
memory, and 11025 if not: it sounds duller than Paula. If the unit does not
play, it says so and carries on through Paula.

Some outputs, such as Bluetooth speakers, ask for the sound in longer pieces. If
that happens, Chipnotik notices in the first seconds and sends them longer, so
that the song goes at its own speed; pausing and the volume then take up to
three quarters of a second to be heard.

The first connection takes a while, because checking that the other end is who
it says it is means a lot of sums. On an emulated A1200 it takes half a minute
to reach the web, and as long again for the first song. After that, a 100 KB
song takes about five seconds.

From the Shell:

    Chipnotik song.mod another.ahx Work:Modules REPEAT

NOWINDOW plays without a window. MEASURE tells how much work each song is.

Other programs can control it through its ARexx port, CHIPNOTIK. The
commands are OPEN, ADD, PLAY, PAUSE, STOP, NEXT, PREV, VOLUME, GETVOLUME,
GETOUTPUT, GETSTATE, GETTITLE, GETFILE, GETPOS, GETERROR, GETWEB, GETUPDATE,
VERSION, SHOW, HIDE and QUIT. They are explained at
https://github.com/FreeMEM/chipnotik-68k


WHAT IT SENDS, AND TO WHOM

Nothing until you open the "Search" tab or connect your account. From then
on it talks to chipnotik.freemem.space (the lists) and to modland.com (the
songs), always over https and always checking their certificate; if that can't
be done, it doesn't connect. It sends what you search for and, when you have
listened to a song from the web for half a minute, that song's number, so that
it counts as listened to; the preferences can turn that off. It sends no name.

Modland belongs to everyone: songs are asked for one at a time, with a rest in
between. If it answers that this is too much, Chipnotik waits for as long as it
says, five minutes at least, and tells you how long is left. What is already on
your disk keeps playing.

With your account connected it also sends your favourites and your lists, but
not the songs on your own disk. You never type your password here: what is
kept is a key that is only good for this, in ENVARC:Chipnotik.cuenta. Whoever
uses your Amiga can read it. "Disconnect" removes it, and so does your profile
on the web.

The songs and lists it downloads are read as data. It never runs any of them.
@SI_LLEVA_CLAVE

NEW VERSIONS

Once a day, and only if you have used the web, it asks GitHub whether there is
a new version, and tells you if so. Nothing is downloaded until you ask for it
in "New version...", in the menu. It only goes in if it is signed with the key
of whoever makes Chipnotik, and the old one stays next to it, as
"Chipnotik.previo", until the new one has been opened and closes well. The
preferences can turn this off.
@FIN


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
@SI_LLEVA_OFRECE

Ofrece belongs to Hangar and has its own license, the GNU GPL, version 3 or
later: it is in "Licenses/GPL-3-Ofrece". Its code is src/ofrece.dash, at
https://github.com/FreeMEM/hangar (commit f7c7dc2).
@FIN_OFRECE
