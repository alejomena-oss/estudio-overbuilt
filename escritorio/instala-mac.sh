#!/bin/bash
# Instala (o repara) Estudio Overbuilt en este Mac y comprueba que se abre.
#   curl -fsSL https://raw.githubusercontent.com/alejomena-oss/estudio-overbuilt/main/escritorio/instala-mac.sh | bash
todo(){
R=alejomena-oss/estudio-overbuilt; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT; [ "$(uname -m)" = arm64 ] && Z=Estudio-Overbuilt-Mac.zip || Z=Estudio-Overbuilt-Mac-Intel.zip; D="$HOME/Library/Application Support/EstudioOverbuilt"
va(){ curl -fs --noproxy '*' -m 2 "http://127.0.0.1:$(cat "$D/puerto.txt" 2>/dev/null || echo 8177)/api/solo" 2>/dev/null | grep -q '"solo"'; }
echo; echo "  ESTUDIO OVERBUILT: bajando (150 MB)"; curl -fL# --retry 3 -o "$T/app.zip" "https://github.com/$R/releases/latest/download/$Z" && ditto -xk "$T/app.zip" "$T/app" || { echo "  No se ha podido bajar. Prueba otra vez."; return 1; }
pkill -f "EstudioOverbuilt/motor/" ; pkill -f "EstudioOverbuilt/web.py"; pkill -f "EstudioOverbuilt/nodo/"; sleep 1
A=/Applications; [ -w $A ] || { A="$HOME/Applications"; mkdir -p "$A"; }; rm -rf "$A/Estudio Overbuilt.app"; ditto "$T/app/Estudio Overbuilt.app" "$A/Estudio Overbuilt.app"; P="$A/Estudio Overbuilt.app"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$P" 2>/dev/null
echo "  Instalado. Lo abro igual que con el icono (la primera vez tarda un poco)"; open "$P" 2>"$T/open.txt"; for i in $(seq 1 90); do va && { echo; echo "  RESULTADO: BIEN. Se abre desde el icono."; return 0; }; sleep 1; done
echo; echo "  RESULTADO: MAL, no se abre desde el icono. Copia todo esto y pasaselo a Claude:"; echo "----------"; sw_vers | tr '\n' ' '; uname -m; cat "$T/open.txt"; tail -8 "$D/lanza.log" "$D/arranque.log" "$D/programa.log" 2>&1; ls "$D"; codesign -dv "$P" 2>&1 | head -4; spctl -a -vv "$P" 2>&1 | head -3; log show --last 3m --style compact --predicate 'eventMessage CONTAINS[c] "com.overbuilt.programa" OR eventMessage CONTAINS[c] "Estudio Overbuilt"' 2>/dev/null | grep -i "error\|denied\|fail\|rosetta\|refus\|kill" | tail -8 | cut -c1-260; echo "----------"
echo "  Mientras tanto lo abro por otra via."; nohup "$P/Contents/MacOS/estudio" >/dev/null 2>&1 & sleep 25; va && echo "  Asi si se abre." || tail -5 "$D/lanza.log"
}
todo </dev/null
