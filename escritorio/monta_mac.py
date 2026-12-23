"""Monta la app de Mac desde Linux (GitHub casi nunca tiene Macs libres):  python escritorio/monta_mac.py arm64|x86_64
Deja salida/Estudio-Overbuilt-Mac[-Intel].zip. No se puede ejecutar aquí: para probarla, prueba-mac.sh en un Mac."""
import glob, io, json, os, plistlib, shutil, struct, subprocess, sys, tarfile, urllib.request
from PIL import Image
ARQ = sys.argv[1]; AP = {'arm64': 'aarch64', 'x86_64': 'x86_64'}[ARQ]; A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(A); N = 'Estudio Overbuilt'
VER = json.load(open(RAIZ + '/programa/version.json', encoding='utf-8'))['num']; T = f'{RAIZ}/montaje-{ARQ}'; S = RAIZ + '/salida'; K = f'{T}/{N}.app/Contents'; C = K + '/Resources'
run = lambda *a, **k: subprocess.run(a, check=True, **k); shutil.rmtree(T, ignore_errors=True); os.makedirs(C); os.makedirs(K + '/MacOS'); os.makedirs(S, exist_ok=True)
shutil.copytree(RAIZ + '/programa', C + '/programa'); shutil.copy(A + '/arranca.py', C)
run('uv', 'python', 'install', f'cpython-3.12-macos-{AP}-none', '--install-dir', T + '/uv', '--no-bin'); P = C + '/python'; shutil.move(next(p for p in glob.glob(T + '/uv/cpython-3.12*') if not os.path.islink(p)), P)
for x in ('test', 'idlelib', 'tkinter', 'turtledemo', 'ensurepip', 'site-packages', 'lib2to3'): shutil.rmtree(f'{P}/lib/python3.12/{x}', ignore_errors=True)
for x in ('include', 'share', 'lib/pkgconfig', *(os.path.relpath(p, P) for p in glob.glob(P + '/lib/t*[0-9]') + glob.glob(P + '/lib/itcl*') + glob.glob(P + '/lib/thread*'))): shutil.rmtree(f'{P}/{x}', ignore_errors=True)
Y = C + '/py'; run('uv', 'pip', 'install', '-q', '--python-platform', f'{AP}-apple-darwin', '--python-version', '3.12', '--target', Y, '--no-deps', '--only-binary', ':all:', 'cadquery-ocp==7.9.3.1.1', 'cadquery-ocp-proxy==7.9.3.1.1', 'vtk==9.6.2', 'imageio-ffmpeg==0.7.0')
t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen('https://registry.npmjs.org/three/-/three-0.170.0.tgz').read()))
for m in t.getmembers():
    n = m.name[len('package/'):]
    if m.isfile() and (n in ('build/three.module.min.js', 'LICENSE') or n.startswith('examples/jsm/')): d = f'{C}/programa/lib/{n}'; os.makedirs(os.path.dirname(d), exist_ok=True); open(d, 'wb').write(t.extractfile(m).read())


def usa(f):  # librerías que pide un Mach-O
    b = open(f, 'rb').read(1 << 16); assert b[:4] == b'\xcf\xfa\xed\xfe', f'{f} no es de 64 bits'; n, p, L = struct.unpack('<I', b[16:20])[0], 32, []
    for _ in range(n):
        c, z = struct.unpack('<II', b[p:p + 8])
        if c & 0x7fffffff in (0xc, 0x18, 0x1f, 0x23): o = struct.unpack('<I', b[p + 8:p + 12])[0]; L.append(os.path.basename(b[p + o:p + z].split(b'\0')[0].decode()))
        p += z
    return L


F = [f for f in glob.glob(Y + '/**/*', recursive=True, include_hidden=True) if f.endswith(('.so', '.dylib'))]; q = [f for f in F if '/vtkmodules/' not in f]; U = set()  # muchas van en carpetas ocultas (.dylibs)
while q:
    f = q.pop()
    if f not in U: U.add(f); L = set(usa(f)); q += [g for g in F if os.path.basename(g) in L]
V = [f for f in F if '/vtkmodules/' in f]; print('vtk:', len([f for f in V if f in U]), 'de', len(V)); assert any(f in U for f in V)
for f in V: f in U or os.remove(f)
i = Image.open(C + '/programa/web/icono.png'); i.resize((1024, 1024), Image.LANCZOS).save(C + '/icono.icns')
plistlib.dump({'CFBundleName': N, 'CFBundleDisplayName': N, 'CFBundleIdentifier': 'com.overbuilt.programa', 'CFBundleExecutable': 'estudio', 'CFBundleIconFile': 'icono', 'CFBundlePackageType': 'APPL', 'CFBundleShortVersionString': VER, 'CFBundleVersion': VER, 'LSMinimumSystemVersion': '11.0', 'LSUIElement': True, 'LSArchitecturePriority': [ARQ], 'LSRequiresNativeExecution': True}, open(K + '/Info.plist', 'wb'))
# el ejecutable es un programa nativo de verdad: con un guion, macOS no sabe para qué procesador es y puede no abrirlo desde el icono
open(T + '/estudio.c', 'w').write('''#include <mach-o/dyld.h>
#include <libgen.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(void) {
  char p[PATH_MAX], r[PATH_MAX], d[PATH_MAX], g[PATH_MAX + 64]; uint32_t n = sizeof p;
  if (_NSGetExecutablePath(p, &n) || !realpath(p, r)) return 1;
  snprintf(d, sizeof d, "%s", dirname(r)); snprintf(g, sizeof g, "%s/../Resources/lanza.sh", d);
  execl("/bin/bash", "bash", g, (char *)0); perror("bash"); return 1;
}
'''); run(sys.executable, '-m', 'ziglang', 'cc', '-target', f'{AP}-macos.11.0', '-Os', '-s', '-o', K + '/MacOS/estudio', T + '/estudio.c'); assert usa(K + '/MacOS/estudio')
# la app se copia a su carpeta de datos y trabaja desde ahí: así da igual desde dónde se abra
open(C + '/lanza.sh', 'w').write(f'''#!/bin/bash
R="$(cd "$(dirname "$0")" && pwd)"; D="${{ESTUDIO_DATOS:-$HOME/Library/Application Support/EstudioOverbuilt}}"; mkdir -p "$D"; echo "$(date) abre $R, $(uname -m)" >> "$D/lanza.log"; exec 2>> "$D/lanza.log"; M="$D/motor"; export PYTHONDONTWRITEBYTECODE=1
if [ "$(uname -m)" != "{ARQ}" ]; then osascript -e 'display alert "Estudio Overbuilt" message "Esta versión es para otro tipo de Mac. Baja la {'Intel' if ARQ == 'arm64' else 'normal, la de chip Apple'}."'; exit 1; fi
if [ "$(cat "$M/version" 2>/dev/null)" != "{VER}-{ARQ}" ]; then
  osascript -e 'display notification "Preparando la primera vez. Tarda un poco." with title "Estudio Overbuilt"' >/dev/null 2>&1; mkdir -p "$D"; rm -rf "$M" "$M.x"; ditto --noqtn "$R" "$M.x" && printf '%s' "{VER}-{ARQ}" > "$M.x/version" && mv "$M.x" "$M" || {{ osascript -e 'display alert "Estudio Overbuilt" message "No se ha podido preparar. Mira que haya 3 GB libres."'; exit 1; }}
fi
exec "$M/python/bin/python3.12" "$M/arranca.py"
'''); os.chmod(C + '/lanza.sh', 0o755); os.chmod(K + '/MacOS/estudio', 0o755)
Z = f"{S}/Estudio-Overbuilt-Mac{'' if ARQ == 'arm64' else '-Intel'}.zip"; os.path.exists(Z) and os.remove(Z); run('zip', '-qry9', Z, f'{N}.app', cwd=T); print(os.path.basename(Z), round(os.path.getsize(Z) / 1e6), 'MB')
