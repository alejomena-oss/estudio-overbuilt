#!/bin/bash
# Instala Estudio Overbuilt en este Mac y lo prueba solo, con su gráfica:  importa piezas, saca un vídeo y una foto.
#   curl -fsSL https://raw.githubusercontent.com/alejomena-oss/estudio-overbuilt/main/escritorio/prueba-mac.sh | bash
todo(){  # en una función: así bash la lee entera antes de empezar
set -e; R=alejomena-oss/estudio-overbuilt; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; [ "$(uname -m)" = arm64 ] && Z=Estudio-Overbuilt-Mac.zip || Z=Estudio-Overbuilt-Mac-Intel.zip
echo; echo "  ESTUDIO OVERBUILT: instalar y probar"; echo; echo "  1/4 Bajo el programa (160 MB)"
curl -fL# --retry 3 -o "$T/app.zip" "https://github.com/$R/releases/latest/download/$Z"; ditto -xk "$T/app.zip" "$T/app"
A=/Applications; [ -w $A ] || { A="$HOME/Applications"; mkdir -p "$A"; }; rm -rf "$A/Estudio Overbuilt.app"; ditto "$T/app/Estudio Overbuilt.app" "$A/Estudio Overbuilt.app"; echo "  Instalado en $A"
echo "  2/4 Preparo la prueba (no deja nada instalado)"; curl -fsSL "https://github.com/$R/archive/refs/heads/main.tar.gz" | tar xz -C "$T"; mkdir "$T/uv"
curl -fsSL https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$T/uv" sh >/dev/null 2>&1; export UV_CACHE_DIR="$T/c" UV_PYTHON_INSTALL_DIR="$T/py" PLAYWRIGHT_BROWSERS_PATH="$T/nav" ESTUDIO_MODO= ESTUDIO_DATOS="$T/Datos de prueba" ESTUDIO_PRUEBA_VERSION=1
"$T/uv/uv" venv -q -p 3.12 "$T/v"; "$T/uv/uv" pip install -q -p "$T/v/bin/python" playwright; "$T/v/bin/playwright" install chromium >/dev/null 2>&1
echo "  3/4 Pruebo. La primera vez baja Blender (350 MB) y prepara la gráfica: puede tardar unos minutos"; L="$HOME/prueba-estudio.txt"; { sw_vers; sysctl -n machdep.cpu.brand_string; } > "$L"; cd "$T"
"$T/v/bin/python" "$T/estudio-overbuilt-main/escritorio/prueba.py" "$A/Estudio Overbuilt.app/Contents/MacOS/estudio" >> "$L" 2>&1 && B=1 || B=
mkdir -p "$HOME/Library/Application Support/EstudioOverbuilt"; for b in "$T/Datos de prueba"/blender-*; do [ -d "$b" ] && [ ! -e "$HOME/Library/Application Support/EstudioOverbuilt/$(basename "$b")" ] && mv "$b" "$HOME/Library/Application Support/EstudioOverbuilt/"; done  # no hay que volver a bajarlo
for f in final.png final.mp4; do [ -f "$T/$f" ] && cp "$T/$f" "$HOME/prueba-estudio-$f"; done
echo; grep -a "RESULTADO" "$L" || tail -5 "$L"; echo; if [ -n "$B" ]; then echo "  4/4 Todo bien. Te abro el video de la prueba y el programa."; open "$HOME/prueba-estudio-final.mp4"; open "$A/Estudio Overbuilt.app"; else echo "  4/4 Algo ha fallado. Pasale a Claude el archivo prueba-estudio.txt que te enseno."; open -R "$L"; fi
}
todo </dev/null
