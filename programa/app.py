"""Estudio Overbuilt instalado como programa (Windows y Mac): sirve el estudio solo a este ordenador (web.py), baja Blender la primera vez
y renderiza con su gráfica usando el mismo conector que los PC de server2 (nodo.py). Lo lanza arranca.py con el Python que trae el instalador.
Se cierra solo a los 20 minutos de cerrar la ventana, si no queda nada renderizando."""
import atexit, hashlib, json, os, platform, re, shutil, signal, socket, subprocess, sys, tempfile, threading, time, urllib.request, webbrowser, zipfile
R = os.path.dirname(os.path.abspath(__file__)); os.environ['ESTUDIO_SOLO'] = '1'; os.environ['PYTHONUTF8'] = '1'
import estudio as ES
WIN = ES.WIN; MUDO = 'ESTUDIO_SIN_VENTANA' in os.environ; YO = hashlib.sha256(R.encode()).hexdigest()[:16]; VIVO = []
ABRE = urllib.request.build_opener(urllib.request.ProxyHandler({})); NODO = R + '/nodo'
V = '4.5.18'; BLENDER = {
    ('win32', 'amd64'): ('windows-x64.zip', 'a30713554b8fe83e92114d7792a75cbc5204333b6edd886852c82195572a6c34'),
    ('darwin', 'arm64'): ('macos-arm64.dmg', 'b3d17097e7ae8550183897d4a7455cabb96cfb4dfe9c377d7a9085d23c6cf507'),
    ('darwin', 'x86_64'): ('macos-x64.dmg', '3a63826aa6611f00cfbd1dd6d5861af3c59559a45a7c233c53777b10924dee35'),
    ('linux', 'x86_64'): ('linux-x64.tar.xz', '1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad')}


def mira(p):
    try: return json.loads(ABRE.open(f'http://127.0.0.1:{p}/api/solo', timeout=2).read()).get('solo') == YO
    except Exception: return False
def libre(p):
    with socket.socket() as s:
        try: s.bind(('127.0.0.1', p)); return True
        except OSError: return False
def puerto():  # siempre el mismo si se puede: el navegador recuerda ajustes por dirección
    try: P = [int(open(R + '/puerto.txt').read())]
    except Exception: P = []
    p = next((p for p in [*P, *range(8177, 8197)] if libre(p)), None)
    if not p: raise RuntimeError('No hay ningún puerto libre')
    open(R + '/puerto.txt', 'w').write(str(p)); return p


def ventana(p):
    u = f'http://127.0.0.1:{p}/'
    if MUDO: return
    if WIN:  # Edge en modo aplicación: ventana propia, sin pestañas
        for b in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'):
            e = os.path.join(os.environ.get(b, ''), 'Microsoft', 'Edge', 'Application', 'msedge.exe')
            if os.path.exists(e): subprocess.Popen([e, '--app=' + u, '--window-size=1440,900']); return
    if sys.platform == 'darwin' and subprocess.run(['open', u]).returncode == 0: return
    webbrowser.open(u)


def dice(txt, f=None, error=None): ES.guarda(R + '/blender.json', {'txt': txt, 'f': f, 'error': error})
def blender():
    otra = os.path.join(os.environ['LOCALAPPDATA'], 'EstudioOverbuilt', f'blender-{V}', 'blender.exe') if WIN else os.path.expanduser('~/.estudio-overbuilt/Blender.app/Contents/MacOS/Blender')  # el que bajó el conector de server2
    d = f'{R}/blender-{V}'; bl = d + ('/blender.exe' if WIN else '/Blender.app/Contents/MacOS/Blender' if sys.platform == 'darwin' else '/blender')
    for x in (bl, otra):
        if os.path.exists(x): return x
    a = BLENDER.get((sys.platform, platform.machine().lower()))
    if not a: raise RuntimeError(f'Blender no tiene versión para este procesador ({platform.machine()})')
    if shutil.disk_usage(R).free < 3e9: raise RuntimeError('Hacen falta 3 GB libres en el disco para el motor de render')
    z = f'{R}/b.{a[0]}'; u = f'https://download.blender.org/release/Blender4.5/blender-{V}-{a[0]}'; dice('Bajando Blender (400 MB, solo esta vez)', 0)
    h = subprocess.run(['curl', '-fsSLI', '--retry', '3', u], capture_output=True, text=True, **ES.SIN).stdout; tot = int((re.findall(r'(?i)content-length: *(\d+)', h) or [4e8])[-1])
    q = subprocess.Popen(['curl', '-fsSL', '--retry', '5', '-C', '-', '-o', z, u], **ES.SIN); VIVO.append(q)
    while q.poll() is None:
        time.sleep(1); n = os.path.getsize(z) if os.path.exists(z) else 0; dice(f'Bajando Blender ({n / 1e6:.0f} de {tot / 1e6:.0f} MB, solo esta vez)', min(1, n / tot))
    VIVO.remove(q)
    if q.returncode not in (0, 33, 36) or not os.path.exists(z): raise RuntimeError('No se ha podido bajar Blender. Comprueba internet')
    dice('Comprobando la descarga', None); s = hashlib.sha256()
    with open(z, 'rb') as f:
        while b := f.read(1 << 20): s.update(b)
    if s.hexdigest() != a[1]: os.remove(z); raise RuntimeError('Blender ha llegado dañado')
    dice('Preparando Blender', None); t = d + '.x'; shutil.rmtree(t, ignore_errors=True); os.makedirs(t)
    if z.endswith('.zip'): zipfile.ZipFile(z).extractall(t); t2 = f'{t}/{os.listdir(t)[0]}'
    elif z.endswith('.dmg'):
        m = tempfile.mkdtemp(); subprocess.run(['hdiutil', 'attach', '-quiet', '-nobrowse', '-mountpoint', m, z], check=True)
        try: subprocess.run(['cp', '-R', m + '/Blender.app', t + '/'], check=True)
        finally: subprocess.run(['hdiutil', 'detach', '-quiet', '-force', m])
        t2 = t
    else: subprocess.run(['tar', 'xf', z, '-C', t, '--strip-components=1'], check=True); t2 = t
    for v in range(20):  # el antivirus puede tenerlo cogido un momento
        try: os.rename(t2, d); break
        except PermissionError: time.sleep(1)
    else: raise RuntimeError('Windows no deja mover Blender a su sitio. Reinicia y vuelve a abrir el programa')
    shutil.rmtree(t, ignore_errors=True); os.remove(z); return bl


def mata(p):  # con todos sus hijos (Blender)
    if p.poll() is not None: return
    if WIN: subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True, **ES.SIN)
    else:
        try: os.killpg(p.pid, signal.SIGKILL)
        except OSError: p.kill()
    p.wait()
def fin():
    for p in VIVO[:]: mata(p)
def lanza(*a, **k):
    p = subprocess.Popen([sys.executable, *a], stdin=subprocess.DEVNULL, stdout=open(R + '/programa.log', 'a'), stderr=subprocess.STDOUT, **({'creationflags': 0x08000000} if WIN else {'start_new_session': True}), **k); VIVO.append(p); return p


def motor(p):  # prepara Blender y mantiene vivo el que renderiza
    for v in range(1000):
        try: bl = blender(); break
        except Exception as x: dice('', None, str(x) + '. Lo vuelvo a intentar en un minuto.'); time.sleep(60)
    os.makedirs(NODO, exist_ok=True); json.dump({'servidores': [f'http://127.0.0.1:{p}'], 'navs': [], 'bl': bl}, open(NODO + '/conector.json', 'w', encoding='utf-8')); dice('Mirando qué gráfica tienes', None); q = None; h = None
    while True:
        n = open(R + '/nodo.py', 'rb').read(); ocupado = any(ES.lee(f'{ES.TR}/{i}/estado.json').get('estado') == 'render' for i in os.listdir(ES.TR))
        if q is None or q.poll() is not None or n != h and not ocupado:
            if q: mata(q); VIVO.remove(q); time.sleep(2)
            open(NODO + '/nodo.py', 'wb').write(n); h = n; q = lanza(NODO + '/nodo.py', '--fondo', cwd=NODO)
        time.sleep(3)


def main():
    if sys.platform == 'darwin' and 'ESTUDIO_SUELTO' not in os.environ:  # el Mac no vuelve a lanzar una app que ya está en marcha: sigue por su cuenta y la app termina, así el icono siempre abre la ventana
        a = os.path.join(os.path.dirname(os.environ.get('ESTUDIO_PY', '')), 'arranca.py'); subprocess.Popen([sys.executable, a if os.path.exists(a) else R + '/app.py'], env={**os.environ, 'ESTUDIO_SUELTO': '1'}, cwd=R, stdin=subprocess.DEVNULL, stdout=open(R + '/arranque.log', 'w'), stderr=subprocess.STDOUT, start_new_session=True); return
    f = open(R + '/app.lock', 'a+')
    try:
        if WIN: import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:  # ya está abierto: solo enseña la ventana
        for v in range(40):
            try: p = int(open(R + '/puerto.txt').read())
            except Exception: p = 0
            if p and mira(p): return ventana(p)
            time.sleep(.5)
        raise RuntimeError('El programa ya está abierto, pero no contesta. Reinicia el ordenador y prueba otra vez')
    atexit.register(fin); signal.signal(signal.SIGTERM, lambda *a: sys.exit(0)); p = puerto(); open(R + '/programa.log', 'w').close(); dice('Preparando el motor de render')
    os.environ['PUERTO'] = str(p); w = lanza('-u', R + '/web.py', cwd=R)
    for v in range(120):
        if mira(p): break
        if w.poll() is not None: raise RuntimeError('No ha podido arrancar: ' + open(R + '/programa.log', errors='replace').read()[-300:])
        time.sleep(.25)
    ventana(p); threading.Thread(target=motor, args=(p,), daemon=True).start()
    while w.wait() == 3: VIVO.remove(w); time.sleep(.5); w = lanza('-u', R + '/web.py', cwd=R)  # se acaba de actualizar


if __name__ == '__main__': main()
