#!/bin/sh
# Hace build/Chipnotik.lha, lo que se baja: el cajón con el programa, sus iconos, el catálogo en inglés, los textos en los dos
# idiomas, las licencias y el instalador; y al lado, build/Chipnotik.readme, para Aminet.
#
#     [OFRECE=fichero] empaquetar/paquete.sh [prueba 0.9]
#
# OFRECE es el programa que propone Hangar al acabar el instalador. Tiene que ser el que dice empaquetar/ofrece.sha256, que sale del
# código que se cita en los textos del paquete; va con su licencia, que no es la de Chipnotik.
#
# Con "prueba" y el número que tendrá, hace build/Chipnotik-prueba.lha, para enseñarlo antes de publicarlo: va en un cajón con
# ese nombre, al lado del bueno, y en Acerca de dice que es de prueba y de qué commit sale.
#
# La versión es la de @version en chipnotik.dash. DASH dice dónde está el repositorio de Dash; pide su SDK de MUI y de AmiSSL
# (tools/get_mui_sdk.sh y tools/get_amissl.sh), rsvg-convert, Pillow y el lha de la herramienta de compilar (/opt/amiga/bin/lha).
set -e
cd "$(dirname "$0")/.."
: "${DASH:?falta la variable DASH: el repositorio de Dash}"
V=$(sed -n 's/^@version "Chipnotik \([0-9.]*\)"$/\1/p' chipnotik.dash)
[ -n "$V" ] || { echo "sin @version en chipnotik.dash" >&2; exit 1; }
N=Chipnotik
FUENTE=chipnotik.dash
if [ "$1" = prueba ]; then
    [ -n "$2" ] || { echo "falta el número: empaquetar/paquete.sh prueba 0.9" >&2; exit 1; }
    [ -z "$(git status --porcelain)" ] || { echo "hay cambios sin guardar: no se sabría de dónde sale" >&2; exit 1; }
    V="$2"
    N=Chipnotik-prueba
    FUENTE=chipnotik-prueba.dash
    trap 'rm -f "$FUENTE"' EXIT
    sed "s/^@version .*/@version \"Chipnotik $V de prueba, $(git rev-parse --short HEAD)\"/" chipnotik.dash > "$FUENTE"
fi
B=build/paquete/$N
rm -rf build/paquete
mkdir -p "$B/Catalogs/english" "$B/Licenses"
"$DASH/dash" "$FUENTE" -o "$B/Chipnotik"
# Que el catálogo esté al día: ningún texto sin traducir, ni uno de más.
python3 "$DASH/tools/catalogo.py" cd chipnotik.dash -o build/paquete/Chipnotik.cd > /dev/null
cmp build/paquete/Chipnotik.cd catalogos/Chipnotik.cd || { echo "catalogos/ no está al día: tools/catalogo.py de Dash" >&2; exit 1; }
rm build/paquete/Chipnotik.cd
python3 "$DASH/tools/catalogo.py" catalog catalogos/english.ct -o "$B/Catalogs/english/Chipnotik.catalog"
# Lo de las versiones nuevas solo se cuenta si el programa lleva la clave para comprobarlas (amiga/clave.dash).
if grep -q '^const CLAVE_PUBLICA = ""$' amiga/clave.dash; then
    CUENTA='/^@SI_LLEVA_CLAVE$/,/^@FIN$/d'
else
    CUENTA='/^@SI_LLEVA_CLAVE$/d; /^@FIN$/d'
fi
# Y lo de Ofrece, solo si va.
if [ -n "$OFRECE" ] && [ "$N" = Chipnotik ]; then
    [ "$(sha256sum < "$OFRECE" | cut -d' ' -f1)" = "$(cut -d' ' -f1 empaquetar/ofrece.sha256)" ] || { echo "$OFRECE no es el de empaquetar/ofrece.sha256" >&2; exit 1; }
    CUENTA="$CUENTA; /^@SI_LLEVA_OFRECE\$/d; /^@FIN_OFRECE\$/d"
else
    CUENTA="$CUENTA; /^@SI_LLEVA_OFRECE\$/,/^@FIN_OFRECE\$/d"
fi
for t in README LEEME; do
    # MultiView no lee UTF-8.
    sed "s/@VERSION@/$V/; $CUENTA" "empaquetar/$t.txt" | iconv -f UTF-8 -t LATIN1 > "$B/$t"
done
{ sed "s/@VERSION@/$V/" empaquetar/paquete.txt | sed "s/drawer Chipnotik$/drawer $N/; s|Chipnotik/Chipnotik|$N/Chipnotik|"; sed "1,3d; s/@VERSION@/$V/; $CUENTA" empaquetar/README.txt; } > "$B/paquete.txt"
cp LICENSE-MIT LICENSE-APACHE "$B/Licenses/"
# El instalador pone el cajón "Chipnotik": el de prueba, que tiene que quedar al lado del bueno, no lo lleva.
if [ "$N" = Chipnotik ]; then
    iconv -f UTF-8 -t LATIN1 empaquetar/Instalar > "$B/Instalar"
    # El programa que propone Hangar al acabar es de Hangar, y no está en este repositorio. Sin él, el instalador no propone nada.
    if [ -n "$OFRECE" ]; then
        cp "$OFRECE" "$B/Ofrece"
        iconv -f UTF-8 -t LATIN1 empaquetar/LICENCIA-OFRECE > "$B/Licenses/GPL-3-Ofrece"
    fi
fi
python3 empaquetar/iconos.py "$B"
python3 "$DASH/tools/paquete_aminet.py" "$B" -o build
/opt/amiga/bin/lha l "build/$N.lha"
