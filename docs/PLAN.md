# Plan

Meta: que un Amiga toque la música para la que se hizo, y que Tachyon le pase las canciones que se pulsen en una web.

1. **Un módulo suena.** *Hecho, en el emulador; falta oírlo en un Amiga de verdad.* `Chipnotik cancion.mod [REPITE] [MIDE]`, y Ctrl-C para parar. Lo que se sabe, más abajo.
2. **Que se deje mandar.** *Hecho, en el emulador.* El puerto ARexx `CHIPNOTIK`, con sus órdenes en [AREXX.md](AREXX.md), y una sola copia en marcha: la segunda le pasa los ficheros a la primera. Es lo que usará Tachyon.
3. **Ventana.** *Hecho, en el emulador.* Con MUI: la canción, el tiempo, los mandos y la lista, a la que se le sueltan ficheros o cajones. Donde no hay MUI o un 68020, sigue sirviendo desde el Shell.
4. **Más formatos de Amiga** que cuestan poca CPU, por cuántas canciones hay en el catálogo: OctaMED de cuatro canales, AHX, SoundFX y Future Composer. *Hechos, en el emulador.*
5. **Chips de otras máquinas** cuando la CPU llegue: AY (Spectrum, CPC, Atari ST, MSX) y SID. Medir en 68030, 68060 y PiStorm antes de prometer nada.

## Cómo quedó el paso 1

- **Igual que Chipnotik:** 159 módulos de cuatro canales (99 de verdad y 60 hechos al azar con todos los efectos), comparados tic a tic: tempo, periodo, volumen, nota y byte desde el que suena. Ninguno distinto, después de corregir en la copia con la que se compara dos cosas en las que Chipnotik se aparta de ProTracker (`CORRIGE`, en `pruebas/compara.py`). El motor compilado para 68000 da lo mismo que en el PC en 15 de ellos.
- **Máquina:** con música, a otro programa le queda un 13 % menos de procesador en un A500 emulado (68000, 512 KB de chip y 512 KB más), y un 5 o un 6 % menos en un A1200 sin memoria rápida (`pruebas/libre.dash`). Lo que dice MIDE es solo el cálculo, más o menos la mitad: falta entrar y salir de tres interrupciones por tic. Las muestras van enteras a memoria chip: si no caben, lo dice.
- **CoffinOS** (68040 con JIT, OS 3.2, MUI, tarjeta gráfica), en Amiberry y en FS-UAE: toca a su tiempo con el escritorio en marcha, y el cálculo no llega al 1 %. Oído en Amiberry, suena bien si el PC no está a tope; si lo está, se entrecorta. El motor da lo mismo que en el PC en 13 módulos.
- **Sonido:** grabado del emulador y comparado con openmpt123, suenan las mismas notas, en su lado y a su tiempo. De Amiberry no hay una grabación que valga: la forma de grabarlo mete cortes, también con otro reproductor.
- **Convivencia:** con los canales cogidos por otro, lo dice y sale. Al acabar o con Ctrl-C no falta memoria, y otro programa puede sonar después.
- **Ficheros rotos:** 1120 copias, sin una lectura ni una escritura fuera de su sitio.

Lo que no hace: módulos de 6 y 8 canales (Paula tiene cuatro; habría que mezclar), los sonidos sintéticos de Startrekker (avisa) y el portamento por semitonos (E3x), que tampoco está en Chipnotik. Y si el programa muriera por un error de ejecución mientras suena, la interrupción se quedaría puesta: hace falta que Dash deje registrar algo que se haga siempre al salir.

## Cómo quedó el paso 2

- 132 órdenes seguidas, buenas y malas, en un A500, un A1200 y un CoffinOS emulados: ficheros que no existen, que no son música, de discos que no están, órdenes vacías, enormes o con basura. Nada de eso para lo que suena ni gasta memoria. En un A500, una pregunta tarda unas 8 milésimas en contestarse.
- Un guion de ARexx de verdad, en CoffinOS.
- La pausa, grabada: calla del todo y sigue por donde iba.
- Con varios ficheros en la línea del Shell, los toca seguidos y se salta los que no puede.

Lo que falta: que Tachyon lo use.

## Cómo quedó el paso 3

- Manejada con ratón y teclado en AmigaOS 3.1 y 3.2 emulados (`pruebas/ventana.py`): botones, doble clic, atajos, menús, esconderla, arrastrar el icono de un disco, quitar la que suena, repetir y cerrar. En CoffinOS, los atajos y un menú.
- Lo que dura cada canción se mide mirando solo los saltos, la velocidad y el tempo, a ratos y mientras suena. Sale lo mismo que contando los tics del motor en 213 módulos (`pruebas/duracion.dash`).
- La ventana cuesta un 3 o un 4 % más de procesador en un A1200 emulado con memoria rápida, por el tiempo y la barra.
- MUI no devuelve 1448 bytes cada vez que se abre y se cierra. Le pasa igual a un programa que solo cree los mismos objetos.

Lo que falta:

- Mientras está abierto el diálogo de elegir fichero, el programa no atiende nada más: si acaba la canción, la siguiente espera a que se cierre. El diálogo da los ficheros de uno en uno. Las dos cosas son de Dash.
- La ventana solo está en español: antes de la primera versión para descargar, su catálogo en inglés y un icono.

## Cómo va el paso 4

Cada formato tiene su lector, y `musica/motor.dash` reparte. Lo que comparten está en `musica/comun.dash`; el motor de ProTracker se queda como estaba.

**OctaMED** (MMD0 a MMD3):

- Igual que Chipnotik, tic a tic, en 79 módulos de cuatro pistas: tempo, periodo, volumen, filtro y qué bytes suenan en cada nota. Con una cosa corregida en la copia con la que se compara: deslizar hacia una nota no la vuelve a empezar. El compilado para 68000 da lo mismo que en el PC en 6 de ellos.
- Suena como en openmpt123 (parecido de 0,80 a 0,94), y cuesta lo mismo que un módulo de ProTracker: un 12 % de un A500 y un 5 % de un A1200.
- 1975 copias rotas, con las direcciones de dentro cambiadas, sin tocar nada fuera de su sitio.
- No toca, y lo dice: los de más de cuatro canales (los de ocho del Amiga y los que mezclan) y los comprimidos (MMDC). Los sonidos hechos con su sintetizador callan, y avisa. Los hechos para el mezclador que caben en cuatro canales suenan, avisando de que puede no ser igual. Una muestra de más de 128 KB se corta ahí, que es lo que toca Paula de una vez.

**AHX** (y THX):

- No lleva muestras: cuatro ondas en memoria chip, 2,5 KB, que se reescriben mientras suenan. Las ondas pasadas por los filtros (hasta 400 KB en las canciones que los usan todos) las prepara el programa, no la interrupción: segundo y medio antes de empezar y el resto mientras suena, primero las que se piden. Hasta que una está, suena la del filtro más parecido. Las pesadas empiezan en 2,5 segundos en un A500 y en menos de 2 en un A1200.
- Igual que Chipnotik en 83 canciones, tic a tic: tempo, periodo, volumen y ocho bytes de cada onda. Chipnotik filtra con decimales y aquí con enteros, así que se compara con una copia suya que usa los mismos enteros. Con unos pocos filtros, que oscilan solos, la onda no puede ser idéntica a la de los decimales.
- El compilado para 68000 da lo mismo que en el PC en 6 canciones, y el filtro en ensamblador, lo mismo que en Dash. Grabado en un A500 emulado y comparado con Chipnotik voz a voz, por tercios de octava: de 0,94 a 0,99.
- Cuesta más que un módulo: entre un 35 y un 50 % de un A500 y un 16 % de un A1200. Mientras prepara ondas usa lo que quede libre, a medias con los demás programas: en un A500, entre 30 y 45 segundos en una de las más cargadas. Las hay a 100, 150 y 200 veces por segundo: si calcular se come el ordenador, la canción se para sola y lo dice.
- 1992 copias rotas sin tocar nada fuera de su sitio, también preparando las ondas mientras suena.
- De las que llevan varias canciones dentro toca solo la primera.

**SoundFX** (1.3 y 2.0):

- Su lector lo deja como un módulo de ProTracker, y lo toca el mismo motor con dos cosas distintas: el reloj, que no va por pulsos enteros, y que las notas pueden deslizarse más lejos.
- Igual que Chipnotik en 21 módulos, tic a tic, y en 4 de ellos el compilado para 68000. Los 21 son de 15 muestras: de 31 no hay ninguno con el que probar.
- Suena como en openmpt123 (de 0,73 a 0,94) y cuesta lo que un módulo de ProTracker. 1260 copias rotas sin tocar nada fuera de su sitio.

**Future Composer** (1.3 y 1.4):

- Igual que Chipnotik en 67 canciones, tic a tic: periodo, volumen, qué onda empieza, sus primeros bytes y lo que va detrás. En 6 de ellas, también el compilado para 68000.
- Las 47 ondas que la 1.3 llevaba dentro se dibujan al abrir.
- Grabado en un A500 emulado y comparado con Chipnotik en mono y por tercios de octava: 0,94 y 0,98. Cuesta un 20 % de un A500 y un 9 % de un A1200.
- 2010 copias rotas sin tocar nada fuera de su sitio.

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
