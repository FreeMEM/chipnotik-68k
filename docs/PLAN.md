# Plan

Meta: que un Amiga toque la música para la que se hizo, y que Tachyon le pase las canciones que se pulsen en una web.

1. **Un módulo suena.** *Hecho, en el emulador; falta oírlo en un Amiga de verdad.* `Chipnotik cancion.mod [REPITE] [MIDE]`, y Ctrl-C para parar. Lo que se sabe, más abajo.
2. **Que se deje mandar.** Un puerto ARexx (abrir, parar, seguir, siguiente, qué suena) y una sola copia en marcha: si ya está abierto, la segunda le pasa el fichero. Es lo que usará Tachyon.
3. **Ventana.** Lista, tiempo, siguiente y anterior. MUI, como los demás programas de Dash.
4. **Más formatos de Amiga** que cuestan poca CPU: AHX, Future Composer, SoundFX, OctaMED de cuatro canales. El orden, por cuántas canciones hay en el catálogo.
5. **Chips de otras máquinas** cuando la CPU llegue: AY (Spectrum, CPC, Atari ST, MSX) y SID. Medir en 68030, 68060 y PiStorm antes de prometer nada.

## Cómo quedó el paso 1

- **Igual que Chipnotik:** 159 módulos de cuatro canales (99 de verdad y 60 hechos al azar con todos los efectos), comparados tic a tic: tempo, periodo, volumen, nota y byte desde el que suena. Ninguno distinto, después de corregir en la copia con la que se compara dos cosas en las que Chipnotik se aparta de ProTracker (`CORRIGE`, en `pruebas/compara.py`). El motor compilado para 68000 da lo mismo que en el PC en 15 de ellos.
- **Máquina:** con música, a otro programa le queda un 14 o un 15 % menos de procesador en un A500 emulado (68000, 512 KB de chip y 512 KB más), y un 6 o un 7 % menos en un A1200 sin memoria rápida (`pruebas/libre.dash`). Lo que dice MIDE es solo el cálculo, más o menos la mitad: falta entrar y salir de tres interrupciones por tic. Las muestras van enteras a memoria chip: si no caben, lo dice.
- **CoffinOS** (68040 con JIT, OS 3.2, MUI, tarjeta gráfica), en Amiberry y en FS-UAE: toca a su tiempo con el escritorio en marcha, y el cálculo no llega al 1 %. Oído en Amiberry, suena bien si el PC no está a tope; si lo está, se entrecorta. El motor da lo mismo que en el PC en 13 módulos.
- **Sonido:** grabado del emulador y comparado con openmpt123, suenan las mismas notas, en su lado y a su tiempo. De Amiberry no hay una grabación que valga: la forma de grabarlo mete cortes, también con otro reproductor.
- **Convivencia:** con los canales cogidos por otro, lo dice y sale. Al acabar o con Ctrl-C no falta memoria, y otro programa puede sonar después.
- **Ficheros rotos:** 1120 copias, sin una lectura ni una escritura fuera de su sitio.

Lo que no hace: módulos de 6 y 8 canales (Paula tiene cuatro; habría que mezclar), los sonidos sintéticos de Startrekker (avisa) y el portamento por semitonos (E3x), que tampoco está en Chipnotik. Y si el programa muriera por un error de ejecución mientras suena, la interrupción se quedaría puesta: hace falta que Dash deje registrar algo que se haga siempre al salir.

## La web, igual que en el Chipnotik de escritorio

Después de la ventana. La dirección es un ajuste, no va en el código, y la entrada de la web todavía puede cambiar.

6. **Dos sitios en la misma ventana**, "Tu música" y "En la web", con la misma lista, el mismo buscador y los mismos mandos. En la web se elige entre canciones y demos; los filtros los manda ella, no se escriben aquí.
7. **Pulsar y que suene.** La canción se baja a "de la web", dentro de la carpeta de música y con las carpetas de Modland, así que no se baja dos veces. Si pide ficheros de al lado (muestras, instrumentos), se bajan y se vuelve a intentar. A Modland se le pide poco y con pausas. Al acabar una, la siguiente.
8. **Las demos, en vídeo**: se le pasan a Tachyon. Si no está, se dice y se ofrece la página.
9. Lo que la CPU o Paula no aguantan se dice en la lista, no al pulsar.

La conexión, con AmiSSL como hace Tachyon, y con estas reglas:

- Solo https y comprobando el certificado. Si no se puede comprobar, no se conecta y se explica.
- Nada de lo que llega es de fiar: cada respuesta y cada fichero tienen un tope de tamaño, y se comprueban líneas, números y longitudes.
- Los nombres de fuera no pueden llevar "..", ser rutas absolutas ni tener dos puntos (`SYS:` es una ruta) o caracteres de control. Solo se escribe dentro de "de la web", y nunca encima de otro fichero.
- Lo bajado se lee como datos. Los reproductores que son código 68k, si vienen de la web, no se ejecutan.
- A Tachyon se le pasan direcciones hechas con un número comprobado, nunca una orden con textos de fuera. El puerto ARexx tampoco se fía de lo que recibe.
- Ninguna clave en el repositorio, ni contraseñas guardadas por el programa.
- Se prueba con respuestas estropeadas, cortadas y enormes.

Sin decidir: si los reproductores que ya son código 68k (los "custom" de Modland) se ejecutan tal cual. En un Amiga es posible, pero el código viene de fuera y no hay protección de memoria.
