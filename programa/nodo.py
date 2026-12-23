"""Conector del Estudio Overbuilt: este PC coge de server2 los renders marcados para "Mi PC", los hace con su gráfica y los devuelve.
La primera vez: python nodo.py http://server2:8100 ruta/a/blender [navegador]  (lo hacen conector.cmd o conector.sh con el Python de Blender).
Eso guarda la configuración, registra estudio-overbuilt:// y lo deja trabajando sin ventana. Después lo abre la web: nodo.py --fondo estudio-overbuilt://conectar/<navegador>
De esa dirección solo se lee el código del navegador; el servidor sale siempre de lo guardado al instalarlo, para que otra web no pueda mandarlo a otro sitio."""
import hashlib, json, os, platform, queue, re, shutil, subprocess, sys, threading, time, urllib.error, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); WIN = os.name == 'nt'; YO = platform.node().split('.')[0] or 'PC'
CONF = D + '/conector.json'; FONDO = '--fondo' in sys.argv[1:2]; SIN = {'creationflags': 0x08000000} if WIN else {}  # sin ventana
if FONDO: sys.stdout = sys.stderr = open(D + '/conector.log', 'a', encoding='utf-8', buffering=1)
for x in (sys.stdout, sys.stderr): x.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
ABRE = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # red de casa: sin proxy
ESPERA = ['']
try: ID = open(D + '/id.txt').read().strip(); assert re.fullmatch('[0-9a-f]{12}', ID)
except Exception: ID = os.urandom(6).hex(); open(D + '/id.txt', 'w').write(ID)  # dos PC pueden llamarse igual


def conf(**k):
    try: c = json.load(open(CONF, encoding='utf-8'))
    except Exception: c = {}
    c.setdefault('servidores', []); c.setdefault('navs', [])
    if k:
        for q, v in k.items():
            if q == 'bl': c['bl'] = v
            elif v: c[q] = [v, *[x for x in c[q] if x != v]][:12]
        json.dump(c, open(CONF + '.x', 'w', encoding='utf-8')); os.replace(CONF + '.x', CONF)
    return c
def navegador(t): m = re.search('([0-9a-f]{12})/?$', t or ''); return m[1] if m else None
C = conf(); BASE = (C['servidores'] or [''])[0]; BL = C.get('bl', '')


def pide(ruta, datos=None, metodo=None, espera=60):
    d = json.dumps(datos).encode() if isinstance(datos, dict) else datos
    return ABRE.open(urllib.request.Request(BASE + ruta, d, {'X-Estudio': '1'}, method=metodo or ('POST' if d is not None else 'GET')), timeout=espera).read()
def nodo(**k): return json.loads(pide('/api/nodo', {'nombre': YO, 'yo': ID, 'navs': conf()['navs'], **k}, espera=20))
def trae(ruta, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst + '.x', 'wb') as f: f.write(pide(ruta, espera=300))
    os.replace(dst + '.x', dst)
def despierto(si):  # que el PC no se suspenda a medio render
    if WIN:
        import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001 if si else 0x80000000)
def dura(s): s = int(s); return f'{s // 3600} h {s % 3600 // 60} min' if s >= 3600 else f'{s // 60} min {s % 60} s' if s >= 60 else f'{s} s'


def grafica():
    c = r'''
import bpy,json
p=bpy.context.preferences.addons['cycles'].preferences;x=('CPU','CPU')
for t in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
    try: p.compute_device_type=t;p.get_devices()
    except Exception: continue
    d=[v.name for v in p.devices if v.type==t]
    if d and (t!='OPTIX' or 'RTX' in ' '.join(d)): x=(' + '.join(sorted(set(d))),t);break
print('DISP '+json.dumps(x))'''
    o = subprocess.run([BL, '-b', '--factory-startup', '--python-expr', c], **SIN, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout; m = re.search(r'^DISP (.*)$', o, re.M); return json.loads(m[1]) if m else ('desconocida', '')


def trabaja(j):
    i, E = j['id'], j['trabajo']; s = E['salida']; video = s['tipo'] == 'video'; t = f'{D}/trabajos/{i}'; shutil.rmtree(t, ignore_errors=True); os.makedirs(t + '/f')
    print(f"\n> {E.get('nombre', 'Render')}: {'vídeo' if video else 'foto'} {s['ancho']}x{s['alto']}, calidad {s['calidad']}")
    trae('/conector/render.py', D + '/render.py')
    for x in j['texturas']: os.path.exists(f'{D}/texturas/{x}') or trae('/conector/texturas/' + x, f'{D}/texturas/{x}')
    for m in {o['modelo'] for o in E['objetos'] if not o.get('luz')}:
        p = f'{D}/modelos/{m}.glb'
        if not os.path.exists(p): print('  Bajando modelo…'); trae(f'/api/f/modelos/{m}.glb', p)
        if hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16] != m: os.remove(p); raise RuntimeError('El modelo ha llegado dañado')
    for x in {f for o in E['objetos'] for d in o.get('mat', {}).values() for f in ((d.get('img') or {}).get('mapas') or {}).values()}:
        if not os.path.exists(f'{D}/imagenes/{x}'): trae('/api/f/imagenes/' + x, f'{D}/imagenes/{x}')
    json.dump(E, open(t + '/trabajo.json', 'w', encoding='utf-8'))
    for n in j['hechos']: open(f'{t}/f/{n:05d}.png', 'wb').close()  # esos fotogramas ya están en server2
    env = {**os.environ, 'PYTHONIOENCODING': 'utf-8'}; orden = ['caffeinate', '-i'] if sys.platform == 'darwin' else []
    p = subprocess.Popen([*orden, BL, '-b', '--factory-startup', '-P', D + '/render.py', '--', t], **SIN, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env=env)
    t0 = time.time(); est = {'txt': 'Preparando la gráfica' + ESPERA[0]}; vivo = [True]; envios = queue.Queue(); fallo = []; log = []; despierto(True)

    def late():
        while p.poll() is None:
            try:
                if not nodo(op='avanza', id=i, k={**est, 'gastado': j['gastado'] + time.time() - t0})['sigue']: vivo[0] = False; p.terminate(); time.sleep(2); p.poll() is None and p.kill(); return
            except Exception: pass
            time.sleep(1)
    def envia():
        while (x := envios.get()) is not None:
            for v in range(60):  # aguanta un corte de red de unos minutos
                try: pide(f'/api/nodo/{i}/{x}', open(f'{t}/{x}', 'rb').read(), 'PUT', 300); break
                except Exception as e: err = e; time.sleep(5) if vivo[0] else None
                if not vivo[0]: break
            else: fallo.append(f'No se ha podido enviar {x}: {err}')
    H = [threading.Thread(target=f, daemon=True) for f in (late, envia)]; [h.start() for h in H]
    a, b, total, tiempos, fin, n, todos = 0, 1, 1, [], False, len(j['hechos']), []; vis = 0
    for l in p.stdout:
        log = (log + [l.rstrip()])[-400:]
        if l.startswith('PROG '):
            x = json.loads(l[5:]); fin |= bool(x.get('fin'))
            if 'total' in x: total = est['total'] = x['total']
            if 'paso' in x: a, b = x['desde'], x['hasta']
            if 'hecho' in x: n += 1; todos.append(x['seg']); tiempos = (tiempos + [x['seg']])[-20:]; envios.put(f"f/{x['hecho']:05d}.png"); est.update(hechos=n, prog=n / total, resto=sum(tiempos) / len(tiempos) * (total - n), txt=f'Fotograma {n} de {total}')
        elif (m := re.search(r'Sample (\d+)/(\d+)', l)) and not video:
            g = a + (b - a) * int(m[1]) / int(m[2]); est.update(prog=g, txt='Trazando rayos', resto=(time.time() - t0) / g * (1 - g) if g > .03 else None)
        try: v = os.path.getmtime(t + '/vista.img')
        except OSError: v = 0
        if v != vis and envios.qsize() < 4: vis = v; envios.put('vista.img')
        print(f"\r  {est['txt']}  {est.get('prog', 0) * 100:.0f} %" + (f"  quedan {dura(est['resto'])}" if est.get('resto') else '') + ' ' * 12, end='')
    p.wait(); print(); seg = time.time() - t0
    if vivo[0] and fin and not video: envios.put('final.png')
    envios.put(None); H[1].join(); despierto(False)
    # lo rápido que es se mide con el fotograma del medio: si el PC se duerme a ratos, esas horas no cuentan
    if not vivo[0]: print('  Parado desde el estudio.')
    elif p.returncode or not fin or fallo:
        e = fallo or [x for x in log if re.search('rror|out of memory', x)][-3:] or ['Blender se ha cerrado sin terminar']; print('  Ha fallado:', e[-1]); nodo(op='fin', id=i, error=e)
    else: nodo(op='fin', id=i, gastado=j['gastado'] + seg, n=n - len(j['hechos']) if video else 1, puro=sorted(todos)[len(todos) // 2] * len(todos) if video and todos else seg); print(f'  Listo en {dura(seg)}. Ya está en el estudio.')
    shutil.rmtree(t, ignore_errors=True)


def registra():  # que el navegador sepa abrirlo: «¿Permitir abrir Estudio Overbuilt?»
    n, e = 'Estudio Overbuilt', 'estudio-overbuilt'; yo = os.path.abspath(__file__)
    if WIN:
        import winreg as w
        def pon(k, q, v):
            with w.CreateKey(w.HKEY_CURRENT_USER, 'Software\\Classes\\' + e + k) as h: w.SetValueEx(h, q, 0, w.REG_SZ, v)
        pon('', '', n); pon('', 'URL Protocol', ''); pon('\\Application', 'ApplicationName', n); pon('\\shell\\open', 'FriendlyAppName', n)
        pon('\\shell\\open\\command', '', f'conhost.exe --headless "{sys.executable}" "{yo}" --fondo "%1"')
    elif sys.platform == 'darwin':
        a = f'{D}/{n}.app'; s = f'''on lanza(u)
do shell script quoted form of "{sys.executable}" & " " & quoted form of "{yo}" & " --fondo " & quoted form of u & " >/dev/null 2>&1 &"
end lanza
on open location u
lanza(u)
end open location
on run
lanza("")
end run'''; shutil.rmtree(a, ignore_errors=True); subprocess.run(['osacompile', '-o', a, '-e', s], check=True, capture_output=True); p = a + '/Contents/Info.plist'
        for q in ('Add :CFBundleIdentifier string com.overbuilt.estudio', 'Set :CFBundleIdentifier com.overbuilt.estudio', 'Add :LSUIElement bool true', 'Add :NSLocalNetworkUsageDescription string Para recibir los renders de server2', 'Add :CFBundleURLTypes array', 'Add :CFBundleURLTypes:0:CFBundleURLName string ' + n, 'Add :CFBundleURLTypes:0:CFBundleURLSchemes array', f'Add :CFBundleURLTypes:0:CFBundleURLSchemes:0 string {e}'): subprocess.run(['/usr/libexec/PlistBuddy', '-c', q, p], capture_output=True)
        subprocess.run(['codesign', '--force', '-s', '-', a], capture_output=True); subprocess.run(['/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister', '-f', a], capture_output=True)
    else:
        f = os.path.expanduser('~/.local/share/applications'); os.makedirs(f, exist_ok=True)
        open(f'{f}/{e}.desktop', 'w').write(f'[Desktop Entry]\nType=Application\nName={n}\nNoDisplay=true\nExec={sys.executable if " " not in sys.executable else chr(34) + sys.executable + chr(34)} {yo if " " not in yo else chr(34) + yo + chr(34)} --fondo %u\nMimeType=x-scheme-handler/{e};\n')
        for q in (['update-desktop-database', f], ['xdg-mime', 'default', e + '.desktop', 'x-scheme-handler/' + e]):
            try: subprocess.run(q, capture_output=True)
            except OSError: pass


def quita():  # borra el conector entero de este ordenador
    e = 'estudio-overbuilt'
    if WIN:
        import winreg as w
        for k in ('\\shell\\open\\command', '\\shell\\open', '\\shell', '\\Application', ''):
            try: w.DeleteKey(w.HKEY_CURRENT_USER, 'Software\\Classes\\' + e + k)
            except OSError: pass
        subprocess.Popen(f'cmd /c ping -n 4 127.0.0.1 >nul & rmdir /s /q "{D}"', cwd=os.path.expanduser('~'), **SIN); return
    if sys.platform != 'darwin':
        try: os.remove(os.path.expanduser(f'~/.local/share/applications/{e}.desktop'))
        except OSError: pass
    shutil.rmtree(D, ignore_errors=True)


def aparte(*a):  # otro proceso, sin ventana y que sigue vivo al cerrar esta
    subprocess.Popen([sys.executable, os.path.abspath(__file__), '--fondo', *a], cwd=os.path.expanduser('~'), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **({'creationflags': 0x08000000 | 0x200} if WIN else {'start_new_session': True}))
def unico(espera):  # solo uno a la vez; el candado se suelta solo al morir el proceso
    global CANDADO
    CANDADO = open(D + '/candado', 'a+'); t = time.time()
    while True:
        try:
            CANDADO.seek(0)
            if WIN: import msvcrt; msvcrt.locking(CANDADO.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(CANDADO, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            if time.time() - t > espera: return False
            time.sleep(.3)
def otro():  # si no contesta, prueba con las demas direcciones guardadas (casa, Tailscale)
    global BASE
    for b in conf()['servidores']:
        try: ABRE.open(b + '/version.json', timeout=4).read(1); BASE = b; return
        except Exception: pass


def main():
    print('  Mirando qué gráfica tiene este PC…'); gpu, modo = grafica(); ESPERA[0] = ' (en Mac, la primera vez tarda unos minutos)' if modo == 'METAL' else ''; print(f"  {gpu}" + (f' ({modo})' if modo not in ('CPU', '') else '') + f'\n  Conectado como "{YO}". Elígelo en el estudio, en Render > Un PC.\n'); caido = False
    if modo in ('CPU', ''): print('  Ojo: no encuentro una gráfica compatible, irá con el procesador (mucho más lento).\n')
    while True:
        try:
            j = nodo(op='pide', gpu=gpu, modo=modo); caido and print('  Conectado otra vez.'); caido = False
        except Exception as e:
            caido or print('  No llego a server2, sigo intentándolo…'); caido = True; otro(); time.sleep(5); continue
        if j.get('cierra'): print('  Desconectado desde el estudio.'); j['cierra'] == 'quita' and quita(); return
        if not j.get('id'):
            if 'ESTUDIO_SOLO' not in os.environ and j.get('nodo') and j['nodo'] != hashlib.sha256(open(__file__, 'rb').read()).hexdigest():  # hay conector nuevo en server2
                print('  Actualizando el conector…')
                try: trae('/conector/nodo.py', os.path.abspath(__file__)); aparte('tras'); return
                except OSError: pass
            time.sleep(2); continue
        try: trabaja(j)
        except Exception as e:
            despierto(False); print('  Ha fallado:', e)
            try: nodo(op='fin', id=j['id'], error=[f'{YO}: {e}'])
            except Exception: pass


if __name__ == '__main__':
    if FONDO:
        a = sys.argv[2] if len(sys.argv) > 2 else ''; conf(navs=navegador(a))
        if unico(15 if a == 'tras' else 1):
            open(D + '/conector.log', 'w').close()
            try: main()
            except Exception as x: print('  Se ha parado:', repr(x)); raise
    else:
        conf(servidores=sys.argv[1].rstrip('/'), bl=sys.argv[2], navs=navegador(sys.argv[3] if len(sys.argv) > 3 else ''))
        try: registra()
        except Exception as x: print('  No he podido dejarlo listo para abrirse desde el navegador:', x)
        aparte('tras'); print('\n  Listo. Este ordenador ya está conectado y trabaja sin ventana: puedes cerrar esta.\n  La próxima vez, dale a Conectar en el estudio. Se desconecta desde ahí mismo.\n')
