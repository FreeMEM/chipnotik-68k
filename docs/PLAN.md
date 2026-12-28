# Plan

Meta: que un Amiga toque la música para la que se hizo, y que Tachyon le pase las canciones que se pulsen en una web.

1. **Un módulo suena.** Protracker por Paula, desde la línea de órdenes: `Chipnotik cancion.mod`. Se compara nota a nota con lo que hace Chipnotik. Objetivo de máquina: 68020 con 2 MB; mirar si cabe en un 68000.
2. **Que se deje mandar.** Un puerto ARexx (abrir, parar, seguir, siguiente, qué suena) y una sola copia en marcha: si ya está abierto, la segunda le pasa el fichero. Es lo que usará Tachyon.
3. **Ventana.** Lista, tiempo, siguiente y anterior. MUI, como los demás programas de Dash.
4. **Más formatos de Amiga** que cuestan poca CPU: AHX, Future Composer, SoundFX, OctaMED de cuatro canales. El orden, por cuántas canciones hay en el catálogo.
5. **Chips de otras máquinas** cuando la CPU llegue: AY (Spectrum, CPC, Atari ST, MSX) y SID. Medir en 68030, 68060 y PiStorm antes de prometer nada.

Sin decidir: si los reproductores que ya son código 68k (los "custom" de Modland) se ejecutan tal cual. En un Amiga es posible, pero el código viene de fuera y no hay protección de memoria.
