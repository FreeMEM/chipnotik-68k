#!/bin/bash
# Firma una versión, para que quien ya tenga Chipnotik pueda actualizarse solo (docs/ACTUALIZAR.md). Lo ejecuta quien publica, en
# su ordenador: la llave es suya, y la contraseña solo la escribe él.
#
#     empaquetar/firma.sh            # después de empaquetar/paquete.sh
#
# La primera vez crea la llave en ~/llaves/chipnotik-amiga.pem (o donde diga LLAVE), y dice qué hay que poner en
# amiga/clave.dash. Después deja en build/publica/ los cuatro ficheros que se suben con el .lha. Sirve la misma llave para la
# versión de PowerPC.
set -euo pipefail
cd "$(dirname "$0")/.."
LLAVE=${LLAVE:-$HOME/llaves/chipnotik-amiga.pem}
hexa() { od -An -v -tx1 | tr -d ' \n'; }

if [[ ! -e $LLAVE ]]; then
    echo "Voy a crear la llave en $LLAVE."
    echo "Elige una contraseña larga y apúntala: no se puede recuperar. Te la pido tres veces: dos para crearla y una para leerla."
    mkdir -p "$(dirname "$LLAVE")" && chmod 700 "$(dirname "$LLAVE")"
    (umask 077 && openssl genpkey -algorithm ED25519 -aes-256-cbc -out "$LLAVE.a-medias")
    openssl pkey -in "$LLAVE.a-medias" -pubout -out "$LLAVE.pub"
    mv "$LLAVE.a-medias" "$LLAVE"
    echo "Llave creada. Guarda una copia de $LLAVE fuera de este ordenador: sin ella no se puede publicar ninguna versión que se ponga sola."
fi
PUBLICA=$(openssl pkey -pubin -in "$LLAVE.pub" -outform DER | tail -c 32 | hexa)
if ! grep -q "^const CLAVE_PUBLICA = \"$PUBLICA\"$" amiga/clave.dash; then
    echo "El código no lleva esta clave. En amiga/clave.dash tiene que poner:"
    echo "const CLAVE_PUBLICA = \"$PUBLICA\""
    echo "Después, empaquetar/paquete.sh y otra vez este."
    exit 1
fi

V=$(sed -n 's/^@version "Chipnotik \([0-9.]*\)"$/\1/p' chipnotik.dash)
P=build/paquete/Chipnotik
[[ -n $V && -f $P/Chipnotik ]] || { echo "Falta el paquete: empaquetar/paquete.sh" >&2; exit 1; }
grep -aqF "\$VER: Chipnotik $V " "$P/Chipnotik" || { echo "El programa del paquete no es la $V: empaquetar/paquete.sh" >&2; exit 1; }
grep -aqF "$PUBLICA" "$P/Chipnotik" || { echo "El programa del paquete no lleva la clave: empaquetar/paquete.sh" >&2; exit 1; }
S=build/publica
rm -rf "$S"
mkdir -p "$S"
gzip -9nc "$P/Chipnotik" > "$S/Chipnotik.gz"
cp "$P/Catalogs/english/Chipnotik.catalog" "$S/Chipnotik-english.catalog"
{
    echo "chipnotik m68k-amigaos $V"
    for f in Chipnotik.gz Chipnotik-english.catalog; do
        echo "$f $(stat -c %s "$S/$f") $(sha256sum "$S/$f" | cut -d' ' -f1)"
    done
} > "$S/Chipnotik.version"
echo "Escribe la contraseña de la llave para firmar la $V."
openssl pkeyutl -sign -rawin -inkey "$LLAVE" -in "$S/Chipnotik.version" -out "$S/firma"
openssl pkeyutl -verify -rawin -pubin -inkey "$LLAVE.pub" -in "$S/Chipnotik.version" -sigfile "$S/firma" > /dev/null
{ hexa < "$S/firma"; echo; } > "$S/Chipnotik.version.sig"
rm "$S/firma"
cat "$S/Chipnotik.version"
echo "Lista. Se suben con la versión v$V los cuatro ficheros de $PWD/$S."
