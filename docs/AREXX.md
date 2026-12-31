# Mandar a Chipnotik desde otro programa

Mientras está abierto, Chipnotik atiende en el puerto ARexx `CHIPNOTIK`, con ventana o sin ella. Solo hay una copia: si ya está abierto, `Chipnotik cancion.mod` le pasa la canción a la primera y se va; sin canción, le hace enseñar su ventana. `Chipnotik SINVENTANA` se queda abierto, callado, esperando órdenes.

Así que hay dos maneras de hacer que suene algo: ejecutar `Chipnotik "ruta de la canción"`, que vale esté abierto o no, o mandar `OPEN` al puerto.

## Órdenes

No importan las mayúsculas. El fichero puede ir entre comillas, y conviene que lleve la ruta entera: Chipnotik puede estar en otro cajón.

| Orden | Qué hace | `RESULT` |
|---|---|---|
| `OPEN fichero` | Deja la lista con esa sola canción y la toca. Si es un cajón, con todos los módulos que lleve dentro | El título |
| `ADD fichero` | La añade, o todas las del cajón, al final de la lista; si estaba vacía, la toca | Cuántas hay |
| `PLAY` | Sigue tras `PAUSE`; si estaba parado, toca la de ahora desde el principio | |
| `PAUSE` | Calla, sin perder el sitio ni soltar los canales de sonido | |
| `STOP` | Para, y suelta los canales para que suene otro programa. La lista se queda | |
| `NEXT`, `PREV` | La siguiente o la anterior | El título |
| `VOLUME n` | El volumen, de 0 a 64. Se recuerda para la próxima vez | |
| `GETVOLUME` | | El volumen, de 0 a 64 |
| `GETOUTPUT` | | Por dónde suena: `PAULA`, o `AHI`, la unidad y las muestras por segundo |
| `GETSTATE` | | `PLAYING`, `PAUSED` o `STOPPED` |
| `GETTITLE` | | El título de lo que suena, que puede estar vacío |
| `GETFILE` | | El fichero de la canción de ahora |
| `GETPOS` | | Cinco números: canción, cuántas hay, posición, cuántas posiciones y fila. Parado, los tres últimos son 0 |
| `GETERROR` | | Por qué falló la última orden que falló |
| `GETWEB` | | Lo último que ha dicho la pestaña de la web: por qué no se pudo bajar una canción, por ejemplo |
| `GETUPDATE` | | Si hay una versión nueva: `NONE`, `CHECKING`, `NEW` y su número, `LOADING` o `READY` y su número, y lo que diga su ventana |
| `VERSION` | | `Chipnotik` y su versión |
| `SHOW`, `HIDE` | Pone la ventana delante, o la esconde en un icono. RC 5 si no hay ventana | |
| `QUIT` | Acaba el programa | |

`RC` es 0 si fue bien, 5 si no había nada que hacer (`NEXT` en la última, `PAUSE` parado) y 10 si no se pudo. Un fichero que no existe o que no se puede tocar da 10 y no para lo que suena.

## Ejemplo

```rexx
/* Toca una canción y dice cuál es */
options results
address CHIPNOTIK
'OPEN "Work:Musica/una cancion.mod"'
if rc = 0 then say 'Suena' result
else do
    'GETERROR'
    say result
end
```

## Lo que no se cree

El puerto no se fía de lo que llega. Una orden de más de 300 letras, o con caracteres que no son texto, se rechaza. Los ficheros solo se abren para leerlos, y pasan las mismas comprobaciones que cualquiera. Si la ruta es de un disco que no está, falla, en vez de pedirlo en pantalla.

De un cajón entran los ficheros que se llaman `mod.algo` o `algo.mod`, también los de los cajones de dentro, hasta mil. Que lo sean de verdad se mira al ir a tocarlos.

Mientras la persona tiene abierto el diálogo de elegir fichero, Chipnotik no contesta: conviene poner un límite de tiempo.
