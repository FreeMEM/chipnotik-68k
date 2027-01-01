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

## Cómo quedó el dibujo

Las barras de las frecuencias, siempre a la vista junto al título, y la pestaña "Dibujo", con ellas en grande y las ondas de los cuatro canales. Se quita y se pone en el menú.

- **Es lo que suena:** Paula no dice por dónde va leyendo, así que la interrupción apunta qué le manda a cada canal y cuándo. Con eso se leen las mismas muestras, se juntan los cuatro canales y se saca el espectro de 256 muestras, 62,5 Hz por barra en los graves. Un tono de 259 Hz enciende su barra y las de sus armónicos.
- La transformada va en enteros y da lo mismo que una de verdad (`pruebas/espectro.py`), y en ensamblador, lo mismo que en Dash (`pruebas/cuentas.dash`): 11 milésimas en un A1200, y 5 más leer los cuatro canales.
- **No le quita tiempo a la música:** lo hace el programa, y mide lo que tarda para no gastar más de un tercio de lo que haya, o la mitad con la pestaña abierta. Si otro programa necesita el procesador, dibuja menos veces.
- Pintar cada trozo con su llamada al sistema costaba 117 milésimas por dibujo en ese A1200. Compuesto en memoria a un bit por punto y volcado de una vez por color, 47 con la pestaña y 25 sin ella.
- Los colores se piden a la pantalla. Donde no los hay, los del Workbench.

## Cómo va el paso 4

Cada formato tiene su lector, y `musica/motor.dash` reparte. Lo que comparten está en `musica/comun.dash`; el motor de ProTracker se queda como estaba.

**OctaMED** (MMD0 a MMD3):

- Igual que Chipnotik, tic a tic, en 79 módulos de cuatro pistas: tempo, periodo, volumen, filtro y qué bytes suenan en cada nota. Con una cosa corregida en la copia con la que se compara: deslizar hacia una nota no la vuelve a empezar. El compilado para 68000 da lo mismo que en el PC en 6 de ellos.
- Suena como en openmpt123 (parecido de 0,80 a 0,94), y cuesta lo mismo que un módulo de ProTracker: un 12 % de un A500 y un 5 % de un A1200.
- 1975 copias rotas, con las direcciones de dentro cambiadas, sin tocar nada fuera de su sitio. Las que cuentan más patrones de los que caben en el fichero se rechazan: traducirlos todos eran minutos en un 68000.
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

## Cómo quedó la web

En la pestaña "Buscar" se busca, se elige por los filtros que manda la web y, con doble clic, la canción se baja de Modland, se queda en la lista y suena; al acabar, sigue con la siguiente. `red/` entiende lo que llega y no toca la máquina; `amiga/web.dash` pide y guarda.

- Lo bajado va a `PROGDIR:Modland`, o al cajón que se elija, con las carpetas de Modland: no se baja dos veces. Llega con un nombre provisional y solo se queda si es una canción que se sepa abrir. Los nombres que en el Amiga no pueden ser se cambian, y llevan detrás el número de la canción.
- Solo se enseñan canciones de Amiga de los formatos que toca. Entre una bajada de Modland y otra pasan al menos dos segundos.
- **Si Modland contesta 429 o 503**, se le deja en paz lo que pida (segundos, o una fecha frente a la que dice él mismo, porque la del Amiga puede estar mal), y como poco cinco minutos, el doble cada vez seguida hasta dos horas, más un rato al azar (`red/freno.dash`; las reglas son las de Linux). Mientras, no se llama ni a Modland ni a la web por una canción, se dice cuánto falta, se deja de bajar la lista entera y suena lo que ya esté en el disco. Se olvida al cerrar. Modland recibe en el nombre del programa la dirección de la web; nuestra web no, porque toma por un robot a quien la lleva.
- No se conecta a nada hasta que se abre la pestaña. Sin AmiSSL 5 o sin conexión, lo explica ahí mismo y lo demás sigue.
- Con las respuestas estropeadas, `pruebas/respuestas.py` (en el PC, vigilando cada acceso a memoria) y `pruebas/web.py` (en el emulador, por https contra una web y un Modland de mentira): cortadas, enormes, en trozos, redirigidas, con nombres que se salen del cajón, y con certificados falsos o de otro.
- La ventana es una pantalla de 256 líneas casi entera: no cabe una barra más.

- En un A1200 emulado a su velocidad, con memoria rápida, la primera conexión tarda 33 segundos con la web y 27 con Modland, casi todo en comprobar sus certificados (cuatro firmas de curva elíptica); después baja a unos 30 KB por segundo, y mientras toca, algo menos. La conexión se guarda abierta para la siguiente petición.

Lo que falta: los formatos que llevan ficheros al lado.

## Cómo quedó la biblioteca

La ventana empezó con cinco pestañas: "Tu música", "En la web", "Tus listas", "A la vista" y "Datos". No se distinguía la cola de las listas, había que aprenderse lo que decían la cursiva y los asteriscos, y la cuenta ocupaba el sitio de los botones. Ahora es como en los programas que usa todo el mundo:

- **Un sitio para todo lo de uno.** A la izquierda, la cola, las favoritas, lo bajado en este Amiga y cada lista, con su dibujo y, si cabe, cuántas lleva (si falta sitio se quita el número, no el nombre, que es lo que las distingue); a la derecha, sus canciones, siempre en la misma lista de MUI: con una para cada cosa, la ventana se recolocaba a la vista.
- **La cola se llama cola**, porque se vacía al salir y ARexx la cambia entera.
- **Cada cosa dice lo que hace:** "Añadir a favoritas" o "Quitar de favoritas", según toque; en "Añadir a una lista" llevan una marca las que ya la tienen; el botón de borrar pone "Borrar".
- **Los dibujos** (`amiga/dibujos.dash`) los pinta MUI dentro de los textos. Los quiere en un fichero, así que se escriben en `T:` al abrir: ni el paquete ni la actualización llevan nada nuevo. Cuestan unas siete décimas de segundo al arrancar en un 68020: una en escribirlos y seis en que MUI los cargue.
- **Tocar una lista** es tocarla entera, aunque alguna de sus canciones esté también en la cola. Antes se pasaba a la cola al acabar esa, y con Repetir no salía de la primera.
- **Lo que cuesta:** en un 68020 emulado, la ventana se abre en 4,3 segundos (la de cinco pestañas, en 3,6), y con la primera canción puesta y todo pintado contesta a los 5,8 (antes, a los 4,4). Casi todo es MUI, que tiene más piezas que preparar; lo demás se hace antes de abrirla, y las listas se leen después.
- **A dónde se va ese tiempo:** 3 segundos, a que MUI abra la ventana; 0,9, a cargar MUI; 1, a hacer las piezas (los menús, 0,4). Sin dibujos serían 0,6 menos, y sin los filtros de la web, que están hechos y escondidos hasta que llegan, 0,3 menos.

## Cómo quedaron las listas y la cuenta

Las favoritas y las que cada uno haga, con canciones de la web y con ficheros del disco. Están en la pestaña "Tu biblioteca"; la cuenta, en su ventana, desde el menú.

- **Viven en el disco** (`musica/listas.dash`, en `PROGDIR:Listas`, o donde diga `ENV:Chipnotik.listas`), así que valen sin cuenta y sin red. Cada fichero se escribe con otro nombre y se cambia de una vez: apagar a medias no lo deja cortado.
- **Con cuenta, son las mismas que en la web.** Aquí no se escribe ninguna contraseña: el programa enseña un código, se escribe en la web desde el móvil o desde otro ordenador, y la web le da una llave que se quita desde el perfil. La llave se guarda en `ENVARC:Chipnotik.cuenta`, solo se manda a la web que la dio, y nunca en una dirección ni en pantalla. En un Amiga no hay dónde esconderla: quien use el ordenador la puede leer.
- **Sin conexión** se ve la última copia, suena lo que esté bajado (lleva un disco delante) y lo que se cambie se apunta y se manda en orden cuando vuelve la red. Una lista se puede bajar entera, a una canción cada dos segundos.
- Si una lista desaparece de la web, se queda en el Amiga y se dice. Los ficheros del disco no suben, y se marcan con "solo aquí".
- `pruebas/listas.py` hace cambios al azar por los dos lados, con cortes, y al final tiene que haber lo mismo en los dos: 150 rondas sin una diferencia, también con los ficheros estropeados. `pruebas/web.py` lo maneja desde la ventana, contra una web de mentira. Con la web de verdad no se ha probado todavía.

**El volumen**, de 0 a 64, multiplica el de cada canal en la interrupción. Grabado del emulador, a 32 suena a la mitad (`pruebas/volumen.py`). Se recuerda en `ENVARC:Chipnotik.volumen`.

**Los datos** (`musica/datos.dash`), en la pestaña "Esta canción": formato, duración, tamaños y los nombres de los instrumentos, que es donde se ponían los saludos. Si la canción vino de la web y hay conexión, también lo que sabe la web. 1200 copias rotas sin leer nada fuera de su sitio.

**Las preferencias** (`amiga/ajustes.dash` y `amiga/preferencias.dash`), con Guardar, Usar y Cancelar: el filtro de agudos, seguir con la siguiente de la web, contar lo escuchado, el cajón de las canciones, el dibujo, abrirse como icono y avisar de las versiones nuevas. Van en tres pestañas: juntas no cabían en una pantalla de 256 líneas con AHI puesto. La pantalla y las letras las lleva MUI. Por Paula no hay separación estéreo que elegir: tiene dos canales a cada lado.

**Sonar por AHI** (`amiga/ahi.dash`, `musica/mezcla.dash`), pedido por Ferrán García para oírlo por los altavoces Bluetooth de Harald y BoingTooth, que se presentan como una unidad de AHI. En las preferencias se elige Paula, que sigue siendo lo normal, o la unidad 0, 1, 2 o 3, y se puede cambiar a media canción.

- El motor es el mismo. Una tarea aparte hace cada tic, mezcla los cuatro canales como los suena Paula y manda a AHI dos trozos de 46 milésimas, uno detrás de otro. Como la interrupción, no pide memoria.
- Al abrir se mide lo que tarda la mezcla y se elige el ritmo. Si aun así va tarde, baja solo; si no llega ni al más bajo, vuelve a Paula. En el emulador, sin contar lo que gaste AHI:

| Máquina | a 11025 | a 22050 | a 44100 | Se queda en |
|---|---|---|---|---|
| A1200 tal cual | 15 % | 30 % | 61 % | 11025 |
| A1200 con memoria rápida | 11 % | 23 % | 47 % | 22050 |
| CoffinOS | menos del 1 % | menos del 1 % | menos del 1 % | 44100 |

- Hasta la 0.7 costaba la mitad más: un 24 % y un 18 % a 11025. Ahora cada pasada hace los dos canales de un lado y los escribe ya en su sitio (`amiga/mezclas.dash`), y salen las mismas muestras. En ensamblador de 68020 ganaría algo más, pero Dash lo pide para el programa entero, que tiene que valer para un 68000.
- Una unidad puede abrirse y luego no aceptar sonido: en CoffinOS les pasa a la 0, la 1 y la 2, que no tienen salida elegida. Por eso se prueba antes con un trozo en silencio, y si no suena se dice y se sigue por Paula.
- Hay salidas que piden el sonido en bloques más largos que los 92 milésimas que se le dan. Entonces se comen los dos trozos de una vez, el resto del bloque sale callado y la canción va más despacio: al 67 % con bloques de 120 milésimas y al 47 % con los de 180. Así le sonaba a Ferrán García por Bluetooth con la 0.7. Ahora, si se llega tarde varias veces, los trozos pasan a durar el doble, hasta 371 milésimas, y a los pocos segundos va a su velocidad. La pausa y el volumen tardan entonces lo mismo en notarse. Lo mide `pruebas/margen.py` con un AHI de mentira (`pruebas/ahi_bloques.dash`), porque aquí no hay Bluetooth: que lo de Ferrán sea esto lo tiene que decir su Amiga.
- El filtro de agudos es de Paula: por AHI no se nota.
- **Probado** (`pruebas/ahi.py`, `pruebas/mezcla.dash`) en CoffinOS emulado, con AHI 4: suena, se cambia en marcha, y pausa, volumen y siguiente van. **Sin probar:** en una máquina de verdad, con Bluetooth, y en un 68020 con AHI puesto, que solo se ha medido la mezcla.

**Actualizarse solo** ([ACTUALIZAR.md](ACTUALIZAR.md), `amiga/actualiza.dash`), con la idea de Tachyon: una vez al día, si se usa la web, mira si hay una versión nueva, y con un botón la baja, la comprueba y la pone, dejando la de antes al lado.

- Sin una firma Ed25519 buena no se pone nada. La clave de verdad la crea quien publica (`empaquetar/firma.sh`); mientras no estuvo en `amiga/clave.dash`, hasta la 0.7, el programa no lo ofrecía.
- `pruebas/novedad.py` lo hace entero contra un GitHub de mentira: la buena se pone y arranca, y 16 malas (sin firma, firmada por otro, vieja, cambiada, cortada, enorme, desviada a otro servidor...) no tocan el disco. Solo se ha probado en el emulador. De GitHub de verdad se ha comprobado, desde el PC, que contesta como se espera.

**Un instalador** (`empaquetar/Instalar`), para el Installer del sistema. No hace falta: arrastrar el cajón vale igual. Dice lo que le falta a ese Amiga, pregunta dónde, pone al día el que haya sin tocar su música ni sus listas, y apunta el sitio en `ENVARC:Chipnotik.donde`.

- Al acabar puede proponer Hangar y otros programas, con las casillas sin marcar. Eso lo hace `Ofrece`, un programa de Hangar que va en el paquete desde la 0.8, con su licencia (GPL 3); `empaquetar/ofrece.sha256` dice cuál es.
- `pruebas/instalador.py` pulsa los botones de un Installer 44.10 de verdad, en AmigaOS 3.1 emulado: nuevo, encima de otro, sobre el mismo cajón, lanzado por Hangar, sin AmiSSL, en español y simulando. Sin probar con otros Installer ni en AmigaOS 3.2.

## Lo que viene

1. Canciones de más de cuatro canales, con la mezcla que ya usa AHI: XM, S3M, IT y los módulos de 6 y 8 canales. Hay que medir en qué procesadores llega.
2. La vista de los patrones mientras suenan.

**Las demos de Amiga**, estudiadas y sin hacer. La web tiene unas 10.000 de Amiga (OCS/ECS, AGA y PPC), y en la página de casi todas está el enlace para bajarla, de scene.org o de amigascne.org. El vídeo no sirve en un 68k, pero la lista sí: un tercer sitio en la ventana, "Demos", solo con las de Amiga, que con doble clic le pase la página a Tachyon por ARexx o, si no está abierto, enseñe la dirección. Bajarlas y ejecutarlas queda siempre para la persona: son programas de fuera, y en un Amiga no hay nada que los contenga. Haría falta que la web diera el enlace de descarga en la ficha (`d/ID`).

La conexión, con AmiSSL como hace Tachyon, y con estas reglas:

- Solo https y comprobando el certificado. Si no se puede comprobar, no se conecta y se explica.
- Nada de lo que llega es de fiar: cada respuesta y cada fichero tienen un tope de tamaño, y se comprueban líneas, números y longitudes.
- Los nombres de fuera no pueden llevar "..", ser rutas absolutas ni tener dos puntos (`SYS:` es una ruta) o caracteres de control. Solo se escribe dentro del cajón de la web, y nunca encima de otro fichero.
- Lo bajado se lee como datos. Los reproductores que son código 68k, si vienen de la web, no se ejecutan.
- A Tachyon se le pasan direcciones hechas con un número comprobado, nunca una orden con textos de fuera. El puerto ARexx tampoco se fía de lo que recibe.
- Ninguna clave en el repositorio, ni contraseñas guardadas por el programa.
- Se prueba con respuestas estropeadas, cortadas y enormes.

Sin decidir: si los reproductores que ya son código 68k (los "custom" de Modland) se ejecutan tal cual. En un Amiga es posible, pero el código viene de fuera y no hay protección de memoria.
