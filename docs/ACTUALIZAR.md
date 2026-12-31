# Actualizarse solo

Cómo sabe Chipnotik que hay una versión nueva, cómo la comprueba y cómo se publica. Vale para la de 68k y para la de PowerPC, que usan el mismo formato y la misma llave. La idea viene de Tachyon.

**La regla: sin una firma buena no se instala nada.** Quien robe la cuenta de GitHub puede cambiar los ficheros, pero no firmarlos.

## Qué lleva cada versión publicada

Además del `.lha` de siempre, en 68k:

| Fichero | Qué es |
|---|---|
| `Chipnotik.version` | La lista firmada: qué versión es y qué ficheros lleva |
| `Chipnotik.version.sig` | Su firma Ed25519, en 128 cifras hexadecimales |
| `Chipnotik.gz` | El programa solo, comprimido con gzip |
| `Chipnotik-english.catalog` | El catálogo en inglés, tal cual |

Los hace `empaquetar/firma.sh`.

En la de PowerPC, cada sistema tiene su lista: `Chipnotik-amigaos4.version` y `Chipnotik-morphos.version`, con su `.sig`. El nombre de la lista lo fija cada programa; lo que manda es lo que dice su primera línea.

## La lista firmada

Texto ASCII, con cada línea acabada en LF, sin líneas vacías y sin pasar de 2048 bytes:

```
chipnotik m68k-amigaos 0.7
Chipnotik.gz 209896 3f1c…64 cifras…
Chipnotik-english.catalog 9430 a07b…64 cifras…
```

- **Primera línea:** `chipnotik`, el sistema y la versión, separados por un espacio. El sistema es `m68k-amigaos`, `ppc-amigaos` o `ppc-morphos`, y cada programa solo acepta el suyo: así una lista buena de uno no le vale a otro. La versión son dos o tres números de hasta tres cifras, con puntos y sin ceros delante. Al comparar, lo que falta es 0: 0.7 es igual que 0.7.0.
- **Las demás, de una a ocho:** nombre, tamaño en bytes y SHA-256 en minúsculas, del fichero tal como se baja.
- **El nombre** lleva solo letras, números, punto, guion y guion bajo, empieza por letra y no pasa de 40. Con eso no hay "/", ":" ni "..".
- Una línea que no cumpla invalida la lista entera.
- **La firma** es de los bytes de la lista, tal cual. Su fichero son 128 cifras hexadecimales en minúsculas y, como mucho, un LF detrás. Cualquier otra cosa no vale.
- Solo se bajan los ficheros que el programa ya espera. Si hay otros bien escritos, no se tocan: una versión futura podrá llevar más. Si falta el programa, no vale.

## Qué hace el programa

1. **Mirar.** Pide `https://github.com/FreeMEM/chipnotik-68k/releases/latest`, que contesta con un desvío a `…/releases/tag/v0.7`. No se sigue: de ahí solo se lee el número, y la dirección tiene que ser exactamente esa. Es una petición corta y sin JSON.
2. **Avisar,** si el número es mayor que el suyo. No se baja nada hasta que la persona lo pide.
3. **Bajar la lista y su firma,** de `…/releases/download/v0.7/`. GitHub desvía cada descarga a otro servidor suyo. Se sigue un solo desvío, siempre por https y solo a un nombre acabado en `.githubusercontent.com`.
4. **Comprobar,** por este orden: la firma sobre los bytes de la lista, el programa y el sistema, y que la versión sea la anunciada y mayor que la que hay. Sin lo último, bastaría con volver a ofrecer una versión vieja y firmada que tuviera un fallo.
5. **Bajar cada fichero** a memoria, sin pasar del tamaño que dice la lista (ni del tope que ponga cada programa: 2 MB aquí), y comprobar tamaño y SHA-256.
6. **Abrir el gzip** y comprobar su CRC y su tamaño, que es un ejecutable de Amiga y que su `$VER` dice Chipnotik y esa versión.
7. **Ponerlo.** Se escribe como `Chipnotik.new`, el de antes pasa a `Chipnotik.previo` y el nuevo toma su nombre. Si algo falla, vuelve el de antes. El de antes se borra cuando el nuevo se ha abierto y se cierra bien. No se llama `.old` ni `.antes` porque Hangar guarda así lo que pisa, y al quitar el programa lo volvería a poner. Lo último es el catálogo. El nuevo se usa al volver a abrir el programa: nada se ejecuta solo.

## Cuándo mira

- Solo si ya se ha usado la web en esa sesión: quien no abra esa pestaña no sale a internet por esto. En un 68020, además, cada conexión nueva cuesta medio minuto.
- Una vez al día como mucho.
- Se apaga en las preferencias. Desde el menú se puede mirar cuando se quiera.
- Sin red o sin AmiSSL no dice nada, salvo que se pida desde el menú.

GitHub ve la dirección IP y el nombre y la versión del programa, como con cualquier descarga. No se manda nada más.

## Con Hangar

Hangar sabe la versión de lo instalado por el `$VER` del ejecutable. Como el nuevo lleva el suyo y se queda con el mismo nombre y en el mismo cajón, da igual por cuál de los dos se actualice: el otro ve lo que hay.

## La llave

- La crea su dueño, en su ordenador, con `empaquetar/firma.sh`, que la guarda en `~/llaves/chipnotik-amiga.pem` cifrada con una contraseña. No pasa por el repositorio ni por ningún servidor.
- En el código va solo la clave pública (`amiga/clave.dash`). Mientras esté vacía, el programa no se actualiza ni lo ofrece.
- Hace falta copia fuera de ese ordenador. Si se pierde, los que ya tengan el programa tendrán que bajar la siguiente versión a mano.
- Para cambiarla, se publica una versión firmada con la vieja que lleve dentro la pública nueva. Quien se salte esa versión ya no podrá actualizarse solo, porque GitHub solo enseña la última: tendrá que bajar una a mano.
- Las pruebas usan otra, de mentira, que se crea cada vez.
