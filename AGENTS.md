# Chipnotik para Amiga 68k — guía para agentes

Reproductor de música de chip para AmigaOS 3.x, en Dash. Hermano de [Chipnotik](https://github.com/FreeMEM/chipnotik) (Pacto) y de [chipnotik-ppc](https://github.com/FreeMEM/chipnotik-ppc).

## Reglas

- En español: código, comentarios, documentos y commits. Cada fichero cuenta en su cabecera lo que hace.
- Antes de escribir Dash: `docs/SINTAXIS.md` y `AGENTS.md` del repositorio de [Dash](https://github.com/FreeMEM/dash).
- Lo que le falte a Dash se añade a Dash. Nada de rodeos con `@native` si debería estar en el lenguaje.
- De otros reproductores se toman datos y documentación, nunca código, y se cita la fuente. Los formatos ya están resueltos en `musica/` de Chipnotik y los chips en `maquinas/`: son la referencia para comparar.
- Los ficheros que se abren no son de fiar: se comprueba todo índice y toda longitud, y se prueba con copias estropeadas. Aquí un fallo cuelga el ordenador entero.
- La música suena con el sistema en marcha: los canales se piden a `audio.device` y al salir se devuelve todo.
- Se prueba sin ventana y sin sonido en FS-UAE con `tools/emu_run.py` de Dash. Un compilado que no se ha ejecutado no está probado, y lo que solo se ha visto en el emulador se dice así.
- Lo que se llama desde `paula_fase` corre en una interrupción: nada de textos, listas, memoria ni llamadas al sistema. Una función que recibe un `Canal` no cambia variables globales. Lo vigila `pruebas/interrupcion.py`.

## Qué hay

- `chipnotik.dash`: el programa: argumentos y el bucle, que duerme hasta que llega algo.
- `musica/motor.dash`: mira el formato y reparte. `musica/comun.dash`: los cuatro canales y lo que se sabe de la canción abierta; es lo único que miran los de `amiga/`. `musica/protracker.dash`: lector y motor. `musica/med.dash`: lector de OctaMED, que lo deja traducido en `musica/filas.dash`, su motor. `musica/ahx.dash`: lector y motor de AHX. `musica/soundfx.dash`: lector de SoundFX, que lo deja como un módulo de ProTracker. `musica/fc.dash`: lector y motor de Future Composer. `musica/espectro.dash`: qué frecuencias hay en un trozo de sonido. `musica/lista.dash`: qué se toca y por cuál va. `musica/cajones.dash`: busca módulos en un cajón. `musica/ordenes.dash`: lee las órdenes que llegan. `musica/listas.dash`: las favoritas y las listas, en el disco, y lo que falta por mandar a la web. `musica/datos.dash`: lo que se puede contar de un fichero. Ninguno toca la máquina.
- `red/`: `http.dash`, `lectura.dash` y `nombres.dash` entienden lo que llega de fuera, sin tocar la máquina; `sitio.dash` hace las peticiones, por https y de una en una.
- `musica/textos.dash`: los textos que se ven van con `tr(número, "texto")`: del 1 los de `musica/`, del 70 el Shell y ARexx, del 120 la ventana, del 200 la web y la cuenta, del 300 las listas y más de la ventana, del 350 las preferencias, del 380 la versión nueva. Al cambiar uno, `tools/catalogo.py` de Dash rehace `catalogos/Chipnotik.cd` y `catalogos/english.ct`, y hay que traducirlo. Un texto que cambia de sentido, o que gana una parte (una pestaña más), lleva número nuevo: con el catálogo de la versión anterior se perdería.
- `empaquetar/`: `paquete.sh` hace el `.lha` y su `.readme`, y con `prueba 0.7` uno para enseñar antes de publicar, que no se confunde con el bueno; `iconos.py`, los iconos; `firma.sh` firma lo que se publica, y lo ejecuta el dueño de la llave.
- `amiga/paula.dash`: los canales, el reloj de la CIA-B y la interrupción. `amiga/ondas.dash`: el filtro de las ondas de AHX, en ensamblador. `amiga/salida.dash`: por dónde suena, Paula o AHI. `amiga/ahi.dash`: la tarea que mezcla y alimenta a AHI; vale para ella lo mismo que para la interrupción. `musica/mezcla.dash` y `amiga/mezclas.dash`: la mezcla, en Dash y en ensamblador. `amiga/tocador.dash`: carga cada canción y pasa a la siguiente. `amiga/mando.dash`: el puerto ARexx (`docs/AREXX.md`) y la segunda copia. `amiga/mete.dash`: ficheros y cajones, a la lista. `amiga/ventana.dash`: la ventana MUI; no guarda estado, pinta lo que haya cambiado en la lista y el tocador. `amiga/visor.dash`: dibuja las barras y las ondas de lo que suena, con lo que sobre de procesador. `amiga/cuentas.dash`: esas cuentas, en ensamblador. `amiga/web.dash`: busca en la web, baja y avisa de lo escuchado; tampoco pinta. `amiga/cuenta.dash`: la cuenta de la web: el código, la llave y poner iguales las listas de aquí y las de allí, con la conexión de `web.dash`. `amiga/letrero.dash`: ese código, en grande. `amiga/ajustes.dash`: lo elegido en las preferencias, en `ENV:`; `amiga/preferencias.dash`: su ventana. `amiga/actualiza.dash`: baja, comprueba y pone una versión nueva (`docs/ACTUALIZAR.md`); `amiga/clave.dash`: la clave pública; `amiga/nueva.dash`: su ventana; `red/novedad.dash`: entiende lo publicado. `amiga/aviso.dash`: lo que hay que decir, que va al Shell o a la ventana: fuera del principal, nada de `Print`. `amiga/exec.dash`: las llamadas a exec que faltan en Dash.

## Pruebas

Quieren `DASH`, `CHIPNOTIK` y `PACTO` (los dos repositorios y el compilador de Pacto) y las variables del emulador de Dash (`DASH_KICKSTART`, `DASH_KICKSTART_A500`, `DASH_EMU_SYS`; para CoffinOS, `DASH_KICKSTART_32` y `DASH_EMU_DISK_COFFIN`). Los módulos los pone cada uno; `pruebas/hace_mod.py` los hace al azar. La primera vez, una sola `compara.py`, que compila; después se pueden repartir.

- `pruebas/compara.py CARPETA`: el motor, tic a tic contra el de Chipnotik. Con `--amiga`, el compilado para 68000 contra el del PC.
- `pruebas/aguanta.py cancion.mod`: copias rotas, vigilando cada acceso a memoria, en el PC. `pruebas/rotos.py build/Chipnotik cancion... [--maquina a1200 a500fast mui]`: copias rotas con el programa de verdad, en el emulador.
- `pruebas/interrupcion.py`: que nada de la interrupción pida memoria. Con `chipnotik.dash ahi_tarea`, lo mismo con la tarea de AHI.
- `pruebas/ahi.py build/Chipnotik cancion.mod otra.mod`: suena por AHI en CoffinOS, cambia de salida en marcha y mira la memoria. `pruebas/mezcla.dash`: la mezcla en ensamblador contra la de Dash, y lo que cuesta. `pruebas/ahi.dash`: qué unidades de AHI suenan.
- `pruebas/convive.py build/Chipnotik corta.mod`: canales cogidos por otro y memoria devuelta.
- `pruebas/ordenes.dash`: la lista y las órdenes, en el PC. `pruebas/mando.py build/Chipnotik [a1200 a500fast coffin]`: el puerto ARexx y las dos copias. `pruebas/pausa.py build/Chipnotik cancion.mod`: graba una pausa y la compara.
- `pruebas/ventana.py build/Chipnotik [mui mui32] [--solo mandos|menus|preferencias|memoria|icono]`: maneja la ventana con ratón y teclado (`DASH_EMU_SYS_MUI`, `DASH_EMU_SYS_32_MUI`). `pruebas/duracion.dash`: lo que dura una canción, contra el motor, en el PC.
- `pruebas/amiga.py [--maquina a500|mui|mui32|coffin|coffin-fsuae] [--graba x.wav] --fichero x.mod "build/Chipnotik x.mod MIDE"`: correr algo en el emulador y grabar lo que suena. `pruebas/sonido.py x.wav x.mod` lo compara con openmpt123, o con otro WAV.
- `pruebas/respuestas.py`: respuestas de la web estropeadas, en el PC. `pruebas/web.py build/Chipnotik [--solo …]`: la pestaña de la web en el emulador, contra `pruebas/web_falsa.py`, sin salir a internet (`DASH_EMU_SYS_MUISSL`, que necesita un `ENVARC:`: en `S:Startup-Extra`, `C:MakeDir SYS:envarc` y `C:Assign ENVARC: SYS:envarc`). Cada una tarda entre uno y dos minutos: de tres en tres como mucho. Contra la web de verdad, sin llegar al medio minuto de una canción: cuenta como escuchada.
- `pruebas/novedad.py [--solo buena malas mirar sola]`: actualizarse, contra un GitHub de mentira (pide el módulo cryptography).
- `pruebas/instalador.py --installer FICHERO`: el guion `empaquetar/Instalar`, con el Installer de un AmigaOS, que no se puede repartir.
- `pruebas/listas.py [--rondas N]`: las listas del disco contra una web simulada, con cambios al azar por los dos lados, en el PC. `pruebas/datos.py cancion...`: los datos de un fichero, y de copias rotas, en el PC. `pruebas/volumen.py build/Chipnotik`: graba y mide el volumen (con numpy).
- `pruebas/paquete.py build/Chipnotik.lha`: descomprime el paquete en un Workbench 3.2 y lanza el programa por su icono (con `pruebas/bancada.dash`).
- `pruebas/ondas.dash`: en el Amiga, que ese ensamblador dé lo mismo que Dash.
- `pruebas/espectro.py`: las cuentas del dibujo contra una transformada de Fourier de verdad, en el PC (con numpy). `pruebas/cuentas.dash`: en el Amiga, que el ensamblador dé lo mismo que Dash. `pruebas/visor.py build/Chipnotik [mui mui32]`: toca un tono y mira en capturas que se enciendan sus barras y se mueva su canal (con numpy y Pillow).
- `pruebas/libre.dash`: lo que le queda libre al procesador; con Chipnotik de fondo y sin él, dice lo que cuesta de verdad.
