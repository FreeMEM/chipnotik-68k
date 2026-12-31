#!/bin/sh
# Hace build/Chipnotik.lha, lo que se baja: el cajón con el programa, sus iconos, el catálogo en inglés, los textos en los dos
# idiomas y las licencias; y al lado, build/Chipnotik.readme, para Aminet.
#
#     empaquetar/paquete.sh
#
# La versión es la de @version en chipnotik.dash. DASH dice dónde está el repositorio de Dash; pide su SDK de MUI y de AmiSSL
# (tools/get_mui_sdk.sh y tools/get_amissl.sh), rsvg-convert, Pillow y el lha de la herramienta de compilar (/opt/amiga/bin/lha).
set -e
cd "$(dirname "$0")/.."
: "${DASH:?falta la variable DASH: el repositorio de Dash}"
V=$(sed -n 's/^@version "Chipnotik \([0-9.]*\)"$/\1/p' chipnotik.dash)
[ -n "$V" ] || { echo "sin @version en chipnotik.dash" >&2; exit 1; }
B=build/paquete/Chipnotik
rm -rf build/paquete
mkdir -p "$B/Catalogs/english" "$B/Licenses"
"$DASH/dash" chipnotik.dash -o "$B/Chipnotik"
# Que el catálogo esté al día: ningún texto sin traducir, ni uno de más.
python3 "$DASH/tools/catalogo.py" cd chipnotik.dash -o build/paquete/Chipnotik.cd > /dev/null
cmp build/paquete/Chipnotik.cd catalogos/Chipnotik.cd || { echo "catalogos/ no está al día: tools/catalogo.py de Dash" >&2; exit 1; }
rm build/paquete/Chipnotik.cd
python3 "$DASH/tools/catalogo.py" catalog catalogos/english.ct -o "$B/Catalogs/english/Chipnotik.catalog"
for t in README LEEME; do
    # MultiView no lee UTF-8.
    sed "s/@VERSION@/$V/" "empaquetar/$t.txt" | iconv -f UTF-8 -t LATIN1 > "$B/$t"
done
{ sed "s/@VERSION@/$V/" empaquetar/paquete.txt; sed "1,3d; s/@VERSION@/$V/" empaquetar/README.txt; } > "$B/paquete.txt"
cp LICENSE-MIT LICENSE-APACHE "$B/Licenses/"
python3 empaquetar/iconos.py "$B"
python3 "$DASH/tools/paquete_aminet.py" "$B" -o build
/opt/amiga/bin/lha l build/Chipnotik.lha
