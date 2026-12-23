"""Monta el instalador de este sistema en salida/. Lo lanza GitHub Actions: python escritorio/monta.py
Windows: .exe con Inno Setup, sin administrador. Mac: .dmg con la app para arrastrar a Aplicaciones."""
import glob, json, os, platform, plistlib, shutil, subprocess, sys, tarfile, urllib.request, io
A = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(A); WIN = os.name == 'nt'; MAC = sys.platform == 'darwin'
N = 'Estudio Overbuilt'; VER = json.load(open(RAIZ + '/programa/version.json', encoding='utf-8'))['num']; T = RAIZ + '/montaje'; S = RAIZ + '/salida'
run = lambda *a, **k: subprocess.run(a, check=True, **k)
shutil.rmtree(T, ignore_errors=True); os.makedirs(S, exist_ok=True)
C = f'{T}/{N}.app/Contents/Resources' if MAC else T + '/app'; os.makedirs(C)
shutil.copytree(RAIZ + '/programa', C + '/programa'); shutil.copy(A + '/arranca.py', C)
# Python propio, recortado
run('uv', 'python', 'install', '3.12', '--install-dir', T + '/uv', '--no-bin'); src = next(p for p in glob.glob(T + '/uv/cpython-3.12*') if not os.path.islink(p)); shutil.move(src, C + '/python')
P = C + '/python'; L = P + ('/Lib' if WIN else '/lib/python3.12'); PY = P + ('/python.exe' if WIN else '/bin/python3.12')
for x in ('test', 'idlelib', 'tkinter', 'turtledemo', 'ensurepip', 'site-packages', 'lib2to3'): shutil.rmtree(f'{L}/{x}', ignore_errors=True)
for x in ('include', 'tcl', 'share', 'libs', 'Scripts') if WIN else ('include', 'share', 'lib/pkgconfig', 'lib/tcl8.6', 'lib/tk8.6', 'lib/tcl9.0', 'lib/tk9.0'): shutil.rmtree(f'{P}/{x}', ignore_errors=True)
# STEP y vídeo; sin vtk, que no hace falta
run('uv', 'pip', 'install', '--python', PY, '--target', C + '/py', '--no-deps', '--only-binary', ':all:', 'cadquery-ocp==7.9.3.1.1', 'cadquery-ocp-proxy==7.9.3.1.1', 'vtk==9.6.2', 'imageio-ffmpeg==0.7.0' if MAC else 'imageio-ffmpeg==0.8.2')
# three.js
t = tarfile.open(fileobj=io.BytesIO(urllib.request.urlopen('https://registry.npmjs.org/three/-/three-0.170.0.tgz').read()))
for m in t.getmembers():
    n = m.name[len('package/'):]
    if m.isfile() and (n in ('build/three.module.min.js', 'LICENSE') or n.startswith('examples/jsm/')): d = f'{C}/programa/lib/{n}'; os.makedirs(os.path.dirname(d), exist_ok=True); open(d, 'wb').write(t.extractfile(m).read())
run(PY, '-c', "import sys;sys.path.insert(0,sys.argv[1]);from OCP.STEPCAFControl import STEPCAFControl_Reader;from OCP.RWGltf import RWGltf_CafWriter;import imageio_ffmpeg as f,subprocess;print(subprocess.run([f.get_ffmpeg_exe(),'-version'],capture_output=True,text=True).stdout[:40]);print('librerias bien')", C + '/py')
# de vtk solo se queda lo que se carga al convertir un STEP
def convierte(*x, **k): t = T + '/prog'; shutil.rmtree(t, ignore_errors=True); shutil.copytree(C + '/programa', t, ignore=shutil.ignore_patterns('lib')); return run(PY, A + '/carga.py', C + '/py', t, A + '/prueba/taco.step', *x, **k)
if WIN: run('uv', 'pip', 'install', '--python', PY, '--target', T + '/ps', 'psutil')
q = convierte(T + '/usa.txt', stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env={**os.environ, 'PYTHONPATH': T + '/ps', 'DYLD_PRINT_LIBRARIES': '1'}); U = set(open(T + '/usa.txt', encoding='utf-8').read().split('\n')) | {os.path.basename(l.strip().split(' ')[-1]).lower() for l in q.stderr.split('\n') if 'dylib' in l or '.so' in l}
B = [f for f in glob.glob(C + '/py/vtk*/**/*', recursive=True) if f.lower().endswith(('.dll', '.pyd', '.so', '.dylib'))]; usa = [f for f in B if os.path.basename(f).lower() in U]; print('vtk:', len(usa), 'de', len(B)); assert usa
for f in B:
    if f not in usa: os.remove(f)
convierte()
for d in glob.glob(C + '/**/__pycache__', recursive=True): shutil.rmtree(d, ignore_errors=True)
ico = C + '/programa/web/icono.png'
if WIN:
    from PIL import Image
    Image.open(ico).save(C + '/icono.ico', sizes=[(k, k) for k in (16, 24, 32, 48, 64, 128, 256)])
    iscc = shutil.which('iscc') or next(p for p in (r'C:\Program Files (x86)\Inno Setup 6\ISCC.exe', r'C:\Program Files\Inno Setup 6\ISCC.exe') if os.path.exists(p))
    run(iscc, '/Q', f'/DNumVer={VER}', f'/DOrigen={C}', f'/O{S}', A + '/instalador.iss')
elif MAC:
    K = os.path.dirname(C); os.makedirs(K + '/MacOS'); I = T + '/i.iconset'; os.makedirs(I)
    for k in (16, 32, 128, 256):
        for z, n in ((k, ''), (2 * k, '@2x')): run('sips', '-z', str(z), str(z), ico, '--out', f'{I}/icon_{k}x{k}{n}.png', stdout=subprocess.DEVNULL)
    run('iconutil', '-c', 'icns', I, '-o', C + '/icono.icns')
    plistlib.dump({'CFBundleName': N, 'CFBundleDisplayName': N, 'CFBundleIdentifier': 'com.overbuilt.programa', 'CFBundleExecutable': 'estudio', 'CFBundleIconFile': 'icono', 'CFBundlePackageType': 'APPL', 'CFBundleShortVersionString': VER, 'CFBundleVersion': VER, 'LSMinimumSystemVersion': '11.0', 'LSUIElement': True}, open(K + '/Info.plist', 'wb'))
    open(K + '/MacOS/estudio', 'w').write('#!/bin/bash\nR="$(cd "$(dirname "$0")/../Resources" && pwd)"\nexport PYTHONDONTWRITEBYTECODE=1\nexec "$R/python/bin/python3.12" "$R/arranca.py"\n'); os.chmod(K + '/MacOS/estudio', 0o755)
    app = f'{T}/{N}.app'; d = T + '/dmg'; os.makedirs(d); run('codesign', '--force', '--deep', '-s', '-', app); run('ditto', app, f'{d}/{N}.app'); os.symlink('/Applications', d + '/Aplicaciones')
    run('hdiutil', 'create', '-quiet', '-volname', N, '-srcfolder', d, '-ov', '-format', 'UDZO', f"{S}/Estudio-Overbuilt-Mac{'' if platform.machine() == 'arm64' else '-Intel'}.dmg")
for f in os.listdir(S): print(f, round(os.path.getsize(f'{S}/{f}') / 1e6), 'MB')
