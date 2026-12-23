#!/usr/bin/env python3
"""Estudio Overbuilt en server2: cola de renders y biblioteca de modelos.

  estudio.py lista                      trabajos, GPU y disco (y arranca la cola si estaba parada)
  estudio.py nuevo escena.json          mete una escena en la cola; imprime su id
  estudio.py pausa|sigue|borra ID
  estudio.py destino ID server2|pc [PC]    quien lo renderiza: esta grafica o un PC con el conector (nodo.py)
  estudio.py biblioteca                 modelos y escenas guardadas
  estudio.py modelo CARPETA             junta los trozos subidos y guarda el modelo (CARPETA/meta.json)
  estudio.py anade archivo.glb NOMBRE   guarda un GLB ya preparado (mallas p0, p1...) desde el propio server
  estudio.py convierte CARPETA [OTRA...]  STEP -> GLB; las otras son las piezas de un ensamblaje partido (meta.json: nombre)
  estudio.py quitaescena NOMBRE         borra una escena guardada
  estudio.py quitamodelo ID             borra un modelo si no lo usa ninguna escena guardada ni render pendiente
  estudio.py desconecta PC [quita]       cierra el conector de ese PC (quita: y lo desinstala)
  estudio.py limpia tmp/CARPETA         borra una carpeta temporal
  estudio.py imagen CARPETA             guarda una imagen o textura propia (CARPETA/meta.json: grupo, mapa, ext, nombre, asp, mini)
  estudio.py quitatextura ID            la quita de la lista (las escenas que la usan siguen bien)
  estudio.py version                    version instalada y ultima en GitHub
  estudio.py actualiza                  instala la ultima version de GitHub
  estudio.py trozos RUTA                parte un archivo en trozos de 1 MB para bajarlo
  estudio.py trae [RAMA]                trae de GitHub (rama estudio-claude) los modelos y escenas que deja Claude
"""
import glob, hashlib, json, os, re, shutil, signal, subprocess, sys, threading, time, urllib.request
R = os.path.dirname(os.path.abspath(__file__)); TR = R + '/trabajos'; MO = R + '/modelos'; ES = R + '/escenas'; TM = R + '/tmp'; NO = R + '/nodos'; IM = R + '/imagenes'; GH = R + '/github'
BL = '/trabajo/blender/blender'; sys.path.insert(0, os.environ.get('ESTUDIO_PY') or R + '/py')
WIN = os.name == 'nt'; SIN = {'creationflags': 0x08000000} if WIN else {}; SOLO = 'ESTUDIO_SOLO' in os.environ  # SOLO: instalado como programa en un PC (app.py), sin server
if not WIN: import fcntl
for d in (TR, MO, ES, TM, NO, IM): os.makedirs(d, exist_ok=True)
# segundos en la GTX 1050: [fijo, por megapixel]. Tambien en app.js
T_FOTO = {'borrador': (8, 20), 'buena': (8, 51), 'maxima': (8, 155)}; T_VID = {'borrador': (.2, 4.7), 'buena': (.3, 11), 'maxima': (.3, 28)}


def lee(p, d=None):
    for v in range(40 if WIN else 1):  # en Windows, un archivo que se esta cambiando no se deja abrir un instante
        try: return json.load(open(p))
        except PermissionError: time.sleep(.02)
        except Exception: break
    return {} if d is None else d
def mueve(a, b):
    for v in range(100 if WIN else 1):
        try: return os.replace(a, b)
        except PermissionError as x: err = x; time.sleep(.02)
    raise err
def guarda(p, x):
    t = f'{p}.{os.getpid()}.{threading.get_ident()}'; f = open(t, 'w'); json.dump(x, f, ensure_ascii=False); f.close(); mueve(t, p)
def cambia(i, **k): e = lee(f'{TR}/{i}/estado.json'); e.update(k); guarda(f'{TR}/{i}/estado.json', e); return e
def idok(i):
    if not re.fullmatch(r'[0-9a-z-]{6,40}', i) or not os.path.isdir(f'{TR}/{i}'): sys.exit('id desconocido')
    return i
def dentro(p):
    p = os.path.realpath(os.path.join(R, p))
    if not p.startswith(os.path.realpath(R) + os.sep): sys.exit('ruta no permitida')
    return p


def cerrojo():
    f = open(R + '/cola.lock', 'a+')
    try:
        if WIN: import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError: return None
def app_viva():  # si la app de CasaOS esta en marcha, la cola es cosa suya
    try: return urllib.request.urlopen('http://172.17.0.1:8100/icono.png', timeout=2).status == 200
    except Exception: return False
def despierta():
    if SOLO: return  # la lleva web.py
    if 'MCP_TOKEN' in os.environ and app_viva(): return
    f = cerrojo()
    if f: f.close(); subprocess.Popen([sys.executable, __file__, 'cola'], stdin=subprocess.DEVNULL, stdout=open(R + '/cola.log', 'a'), stderr=subprocess.STDOUT, start_new_session=True)


def librerias():  # las de Blender se pierden si se recrea el contenedor
    if b'not found' in subprocess.run(['ldd', BL], capture_output=True).stdout:
        subprocess.run('apt-get update -q; apt-get install -y -q libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6', shell=True, stdout=subprocess.DEVNULL)


def procesa(i):
    d = f'{TR}/{i}'; E = lee(d + '/trabajo.json'); video = E['salida']['tipo'] == 'video'; e = lee(d + '/estado.json'); antes = e.get('gastado', 0); t0 = time.time(); librerias()
    subprocess.run(['pkill', '-f', 'render.htm[l]'])  # suelta la VRAM de la web de la cafetera
    p = subprocess.Popen(['nice', '-n', '5', BL, '-b', '--factory-startup', '-P', R + '/render.py', '--', d], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', start_new_session=True)
    def vigila():  # la pausa puede venir de otro contenedor, que no ve este proceso
        while p.poll() is None:
            if lee(d + '/estado.json', {'estado': 'render'} if os.path.isdir(d) else {}).get('estado') not in ('render', 'cola'):
                try: os.killpg(p.pid, signal.SIGKILL)
                except OSError: pass
            time.sleep(.4)
    cambia(i, estado='render', pid=p.pid, txt='Montando la escena', error=None); threading.Thread(target=vigila, daemon=True).start(); log = open(d + '/log.txt', 'w'); a, b = 0, 1; total = 1; ult = 0; tiempos = []; fin = False; prog = e.get('prog', 0)
    for l in p.stdout:
        log.write(l); log.flush(); k = {}
        if l.startswith('PROG '):
            x = json.loads(l[5:]); fin |= bool(x.get('fin'))
            if 'total' in x: total = x['total']; k = {'total': total, 'txt': 'Preparando la gráfica' if x['gpu'] else 'Sin GPU: va con la CPU'}
            if 'paso' in x: a, b = x['desde'], x['hasta']
            if 'hecho' in x: tiempos = (tiempos + [x['seg']])[-20:]; n = len(glob.glob(d + '/f/*.png')); prog = n / total; k = {'hechos': n, 'prog': prog, 'resto': sum(tiempos) / len(tiempos) * (total - n), 'txt': f'Fotograma {n} de {total}', 'vista': time.time()}
        elif time.time() - ult > 1:
            m = re.search(r'Sample (\d+)/(\d+)', l)
            if m:
                f = int(m[1]) / int(m[2])
                if video: k = {'sub': f}
                else: prog = a + (b - a) * f; g = time.time() - t0; k = {'prog': prog, 'txt': 'Trazando rayos', 'resto': g / prog * (1 - prog) if prog > .03 else None}
                if os.path.exists(d + '/vista.img'): k['vista'] = os.path.getmtime(d + '/vista.img')
        if k: ult = time.time(); cambia(i, gastado=antes + time.time() - t0, **k)
    p.wait(); e = lee(d + '/estado.json'); g = antes + time.time() - t0
    if not os.path.isdir(d) or e.get('estado') in ('pausa', 'borrado'): return
    if p.returncode or not fin: return cambia(i, estado='error', gastado=g, error=[x for x in open(d + '/log.txt').read().splitlines() if re.search('rror|out of memory', x)][-3:] or ['Blender se ha cerrado sin terminar'])
    remata(i, E, g)


def remata(i, E, g):  # todo dibujado: monta el video y lo da por hecho
    d = f'{TR}/{i}'; video = E['salida']['tipo'] == 'video'
    if video:
        import imageio_ffmpeg
        cambia(i, estado='montando', txt='Montando el vídeo', prog=1); fps = str(E['salida'].get('fps', 24)); alfa = E.get('entorno', {}).get('id') == 'recorte'; s = E['salida']; pon = ['-vf', 'scale=out_color_matrix=bt709']
        if alfa:  # sin fondo: un .mov transparente (ProRes 4444) para montar, y el .mp4 de siempre sobre un color liso
            c = E['entorno'].get('color') or '#ffffff'; pon = ['-filter_complex', f"color=c=0x{c[1:]}:s={s['ancho']}x{s['alto']}:r={fps}[f];[f][0:v]overlay=shortest=1:format=gbrp,scale=out_color_matrix=bt709"]
            q = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-framerate', fps, '-i', d + '/f/%05d.png', '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', '-alpha_bits', '16', '-vendor', 'apl0', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', d + '/final.mov'], capture_output=True, text=True, **SIN)
            if q.returncode: return cambia(i, estado='error', error=[q.stderr[-300:]])
            cambia(i, alfa=os.path.getsize(d + '/final.mov'))
        q = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-framerate', fps, '-i', d + '/f/%05d.png', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', *pon, '-movflags', '+faststart', d + '/final.mp4'], capture_output=True, text=True, **SIN)
        if q.returncode: return cambia(i, estado='error', error=[q.stderr[-300:]])
        shutil.rmtree(d + '/f')
    f = d + ('/final.mp4' if video else '/final.png'); cambia(i, estado='hecho', prog=1, resto=0, gastado=g, txt='Terminado', bytes=os.path.getsize(f), vista=time.time())


def cola():
    f = cerrojo()
    if not f: return
    for i in os.listdir(TR):  # tras un corte de luz, lo que estaba a medias vuelve a la cola
        e = lee(f'{TR}/{i}/estado.json')
        if e.get('estado') == 'montando' and e.get('destino') == 'pc': cambia(i, estado='montar')
        elif e.get('estado') in ('render', 'montando') and e.get('destino') != 'pc': cambia(i, estado='cola', txt='Reanudando')
    while True:
        T = {i: lee(f'{TR}/{i}/estado.json') for i in sorted(os.listdir(TR))}
        for i, e in T.items():  # un PC que deja de dar senales suelta el trabajo
            if e.get('destino') == 'pc' and e.get('estado') == 'render' and time.time() - e.get('latido', 0) > 45: cambia(i, estado='cola', txt=f"Se ha perdido {e.get('pc', 'el PC')}. Seguirá cuando vuelva", resto=None)
        c = [i for i, e in T.items() if e.get('estado') == 'montar'] or [i for i, e in T.items() if e.get('estado') == 'cola' and e.get('destino') != 'pc']
        if c:
            try: remata(c[0], lee(f'{TR}/{c[0]}/trabajo.json'), T[c[0]].get('gastado', 0)) if T[c[0]]['estado'] == 'montar' else procesa(c[0])
            except Exception as x: print(time.ctime(), c[0], repr(x), flush=True); os.path.isdir(f'{TR}/{c[0]}') and cambia(c[0], estado='error', error=[repr(x)])
        else: time.sleep(1)


def para(i, estado):
    e = cambia(i, estado=estado, txt='En pausa', resto=None)
    if e.get('pid') and e.get('destino') != 'pc':
        try:
            if i in open(f"/proc/{e['pid']}/cmdline").read(): os.killpg(e['pid'], signal.SIGKILL)
        except OSError: pass


def espero(para): return 'Esperando a ' + (lee(f'{NO}/{para}.json').get('nombre', 'tu PC') if para else 'un PC')
def cual(x): return x if re.fullmatch('[0-9a-f]{12}', str(x or '')) else None
def nodos(): return [{k: n.get(k) for k in ('nombre', 'gpu', 'modo', 'vel', 'id', 'ip', 'navs')} for n in (lee(p) for p in glob.glob(NO + '/*.json')) if time.time() - n.get('visto', 0) < 25]
def mete(glb, meta):
    s = hashlib.sha256(open(glb, 'rb').read()).hexdigest()[:16]; shutil.move(glb, f'{MO}/{s}.glb'); meta.update(id=s, bytes=os.path.getsize(f'{MO}/{s}.glb'), fecha=time.time()); guarda(f'{MO}/{s}.json', meta); return s
def junta(c, sal):
    with open(sal, 'wb') as o:
        for p in sorted(glob.glob(c + '/p*')): o.write(open(p, 'rb').read())


# ---- actualizaciones: el repo es privado, asi que cada server lee con su propia clave (deploy key de solo lectura)
REPO = 'alejomena-oss/alejo-proyectos'; HOSTK = 'github.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOMqqnkVzrm0SdG6UOoqKLsabgH5C9okWi0dh2l9GKJl\n'
def git(*a, binario=False, espera=120):
    env = {**os.environ, 'GIT_TERMINAL_PROMPT': '0', 'GIT_SSH_COMMAND': f'ssh -i {GH}/clave -o IdentitiesOnly=yes -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=yes -o UserKnownHostsFile={GH}/known_hosts'}
    q = subprocess.run(['git', '-c', 'safe.directory=*', '--git-dir', GH + '/repo', *a], capture_output=True, env=env, timeout=espera)
    if q.returncode: raise RuntimeError(q.stderr.decode(errors='replace').strip()[-300:])
    return q.stdout if binario else q.stdout.decode()
def num(v): return [int(x) for x in re.findall(r'\d+', str(v.get('num', '0')))]
def local(): return lee(R + '/web/version.json') or {'num': '0'}
def remota():  # ultima version en GitHub; None si este server aun no tiene permiso
    os.makedirs(GH, exist_ok=True); os.chmod(GH, 0o700)
    if not os.path.exists(GH + '/clave'): subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'estudio-overbuilt', '-f', GH + '/clave'], check=True)
    open(GH + '/known_hosts', 'w').write(HOSTK); org = os.environ.get('ESTUDIO_REPO', f'git@github.com:{REPO}.git')
    if not os.path.isdir(GH + '/repo/objects'):
        git('init', '-q', '--bare', GH + '/repo'); git('config', 'remote.origin.promisor', 'true'); git('config', 'remote.origin.partialclonefilter', 'blob:none')
    git('config', 'remote.origin.url', org)
    try: git('fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', '+refs/heads/main:refs/heads/main')
    except RuntimeError as x:
        if re.search('Permission denied|not found|publickey', str(x)): return None
        raise SystemExit('No llego a GitHub: ' + str(x).split('\n')[-1])
    return json.loads(git('show', 'main:estudio/web/version.json'))
# instalado como programa: se actualiza del repo publico, sin claves
PUB = os.environ.get('ESTUDIO_PUB', 'https://raw.githubusercontent.com/alejomena-oss/estudio-overbuilt/main/programa')
def baja_pub(n):
    q = subprocess.run(['curl', '-fsSL', '--retry', '3', '--max-time', '60', '-H', 'Cache-Control: no-cache', f'{PUB}/{n}'], capture_output=True, **SIN)
    if q.returncode: raise SystemExit('No llego a GitHub. Comprueba internet y prueba otra vez')
    return q.stdout
def publica(): return json.loads(baja_pub('version.json'))
def instala_solo(v):
    F = v['archivos']; assert all(re.fullmatch(r'(web/)?[\w-]+(\.[\w-]+)+', f) for f in F), 'version rara'
    D = {f: baja_pub(f) for f in F}; t = f'{TM}/v-{os.getpid()}'; os.makedirs(t + '/web')
    if hashlib.sha256(b''.join(D[f] for f in F)).hexdigest()[:12] != v['v']: raise SystemExit('GitHub aun esta publicando la version. Prueba otra vez en unos minutos')
    for f, b in D.items(): f.endswith('.py') and compile(b, f, 'exec'); open(f'{t}/{f}', 'wb').write(b)
    for f in sorted(F, key=lambda f: f == 'web.py'): mueve(f'{t}/{f}', f'{R}/{f}')
    guarda(R + '/web/version.json', v); shutil.rmtree(t)
def donde(f):  # nombre en version.json -> sitio en el repo
    n = f[:-4] if f.endswith('.txt') else f; return 'estudio/' + n if n.endswith('.py') or n in ('docker-compose.yml', 'inicio.sh') else 'estudio/web/' + n
def instala(v):
    q = [l.split() for l in git('ls-tree', '-r', 'main', 'estudio').splitlines()]; W = {donde(f) for f in v['archivos']}
    try: git('-c', 'fetch.negotiationAlgorithm=noop', 'fetch', '-q', 'origin', '--no-tags', '--no-write-fetch-head', '--filter=blob:none', *[x[2] for x in q if x[3] in W])  # todos de una vez
    except RuntimeError: pass  # si no, git los pide de uno en uno
    t = f'{TM}/v-{os.getpid()}'; os.makedirs(t + '/web'); D = {f: git('show', 'main:' + donde(f), binario=True) for f in v['archivos']}
    if hashlib.sha256(b''.join(D[f] for f in v['archivos'])).hexdigest()[:12] != v['v']: raise SystemExit('La version ha llegado incompleta. Prueba otra vez')
    for f, b in D.items():
        n = f[:-4] if f.endswith('.txt') else f
        if n.endswith('.py'): compile(b, n, 'exec')
        open(f'{t}/{n}' if n.endswith('.py') else f'{t}/web/{n}', 'wb').write(b)
    guarda(t + '/web/version.json', v); open(t + '/web/version.txt', 'w').write(v['v'])
    for p in glob.glob(t + '/web/*'): os.replace(p, R + '/web/' + os.path.basename(p))
    for p in sorted(glob.glob(t + '/*.py'), key=lambda p: p.endswith('web.py')): os.replace(p, R + '/' + os.path.basename(p))
    shutil.rmtree(t)


def main(a):
    o = a[0] if a else ''
    if o == 'cola': cola()
    elif o == 'lista':
        despierta(); L = []
        for i in os.listdir(TR):  # por fecha de creacion: el id lleva la hora local de quien lo creo y cada contenedor puede tener otra zona horaria
            e = lee(f'{TR}/{i}/estado.json'); e.pop('pid', None)
            if e and e.get('estado') != 'borrado': L.append({'id': i, **e})
        L = sorted(L, key=lambda t: t.get('creado', 0), reverse=True)[:30]
        g = [''] if SOLO else subprocess.run('nvidia-smi --query-gpu=utilization.gpu,temperature.gpu,memory.used,name --format=csv,noheader,nounits 2>/dev/null | head -1', shell=True, capture_output=True, text=True).stdout.strip().split(', '); u = shutil.disk_usage(R)
        print(json.dumps({'trabajos': L, 'nodos': nodos(), 'gpu': g, 'libre': u.free, 'hora': time.time()}, ensure_ascii=False))
    elif o == 'nuevo':
        E = lee(dentro(a[1])); s = E['salida']; assert E['objetos'] and s['tipo'] in ('foto', 'video') and 16 <= s['ancho'] <= 4096 and 16 <= s['alto'] <= 4096
        for x in E['objetos']:
            if not x.get('luz'): assert os.path.exists(f"{MO}/{re.fullmatch('[0-9a-f]{16}', x['modelo'])[0]}.glb"), 'falta el modelo ' + x['nombre']
        i = time.strftime('%y%m%d-%H%M%S-') + os.urandom(2).hex(); os.makedirs(f'{TR}/{i}'); guarda(f'{TR}/{i}/trabajo.json', E)
        guarda(f'{TR}/{i}/estado.json', {'estado': 'cola', 'nombre': E.get('nombre', 'Sin nombre')[:80], 'tipo': s['tipo'], 'ancho': s['ancho'], 'alto': s['alto'], 'calidad': s.get('calidad'), 'destino': 'pc' if s.get('destino') == 'pc' else 'server2', 'para': cual(s.get('pc')), 'prog': 0, 'txt': espero(cual(s.get('pc'))) if s.get('destino') == 'pc' else 'En cola', 'creado': time.time()}); despierta(); a[1].startswith('tmp/') and os.remove(dentro(a[1])); print(i)
    elif o == 'pausa': para(idok(a[1]), 'pausa')
    elif o == 'sigue': e = lee(f'{TR}/{idok(a[1])}/estado.json'); cambia(a[1], estado='cola', txt=espero(e.get('para')) if e.get('destino') == 'pc' else 'En cola', error=None); despierta()
    elif o == 'destino':
        i = idok(a[1]); assert a[2] in ('server2', 'pc'); q = cual(a[3]) if len(a) > 3 else None; para(i, 'pausa'); time.sleep(.6)
        cambia(i, destino=a[2], para=q, estado='cola', error=None, pc=None, pcid=None, txt=espero(q) if a[2] == 'pc' else 'En cola'); despierta()
    elif o == 'borra': i = idok(a[1]); para(i, 'borrado'); time.sleep(.3); shutil.rmtree(f'{TR}/{i}', ignore_errors=True)
    elif o == 'biblioteca':
        esc = [{'archivo': os.path.basename(p)[:-5], 'nombre': lee(p).get('nombre'), 'fecha': os.path.getmtime(p)} for p in sorted(glob.glob(ES + '/*.json'), key=os.path.getmtime, reverse=True)[:60]]
        tex = sorted((lee(p) for p in glob.glob(IM + '/*.json')), key=lambda m: -m.get('fecha', 0))[:80]
        print(json.dumps({'texturas': tex, 'modelos': sorted((lee(p) for p in glob.glob(MO + '/*.json')), key=lambda m: -m.get('fecha', 0))[:80], 'escenas': esc}, ensure_ascii=False))
    elif o == 'modelo': c = dentro(a[1]); junta(c, c + '/m.glb'); m = lee(c + '/meta.json'); print(mete(c + '/m.glb', m)); shutil.rmtree(c)
    elif o == 'anade': t = TM + '/a.glb'; shutil.copy(a[1], t); print(mete(t, {'nombre': a[2], 'piezas': json.loads(a[3]) if len(a) > 3 else [], 'dim': json.loads(a[4]) if len(a) > 4 else None}))
    elif o == 'imagen':
        c = dentro(a[1]); m = lee(c + '/meta.json'); assert re.fullmatch('[0-9a-f]{16}', m['grupo']) and m['mapa'] in ('color', 'normal', 'rug', 'metal') and m['ext'] in ('jpg', 'png'), 'imagen rara'
        junta(c, c + '/i'); n = hashlib.sha256(open(c + '/i', 'rb').read()).hexdigest()[:16] + '.' + m['ext']; os.replace(c + '/i', f'{IM}/{n}'); f = f"{IM}/{m['grupo']}.json"; t = lee(f); t.setdefault('mapas', {})[m['mapa']] = n
        t.update(id=m['grupo'], fecha=time.time(), **({k: m[k] for k in ('nombre', 'asp', 'mini')} if m['mapa'] == 'color' else {})); guarda(f, t); shutil.rmtree(c); print(n)
    elif o == 'quitatextura': f = f"{IM}/{re.fullmatch('[0-9a-f]{16}', a[1])[0]}.json"; os.path.exists(f) and os.remove(f)
    elif o == 'trae':  # Claude no puede mandar archivos grandes por el conector: los deja en una rama de GitHub y este server los lee con su clave
        rama = a[1] if len(a) > 1 else 'estudio-claude'; assert re.fullmatch(r'[\w.-]+', rama), 'rama rara'
        if remota() is None: sys.exit('Este server no tiene permiso para leer tu GitHub')
        git('fetch', '-q', '--depth', '1', 'origin', f'+refs/heads/{rama}:refs/heads/{rama}', espera=900); hecho = {'modelos': [], 'escenas': []}
        for l in git('ls-tree', '-r', rama, 'claude').splitlines():
            ruta = l.split('\t', 1)[1]; n = os.path.basename(ruta)
            if ruta.startswith('claude/modelos/') and n.endswith('.glb'):
                b = git('show', f'{rama}:{ruta}', binario=True, espera=900); s = hashlib.sha256(b).hexdigest()[:16]
                if not os.path.exists(f'{MO}/{s}.glb'):
                    try: meta = json.loads(git('show', f'{rama}:{ruta[:-4]}.json'))
                    except RuntimeError: meta = {}
                    t = f'{TM}/t-{os.getpid()}.glb'; open(t, 'wb').write(b); mete(t, {'nombre': str(meta.get('nombre') or n[:-4])[:80], 'piezas': meta.get('piezas', []), 'dim': meta.get('dim')})
                hecho['modelos'].append(s)
            elif ruta.startswith('claude/escenas/') and re.fullmatch(r'[\w.-]+\.json', n):
                E = json.loads(git('show', f'{rama}:{ruta}')); assert isinstance(E.get('objetos'), list) and 'salida' in E, 'escena rara: ' + n
                guarda(f'{ES}/{n}', E); hecho['escenas'].append(n[:-5])
        print(json.dumps(hecho, ensure_ascii=False))
    elif o == 'version':
        l = local(); v = publica() if SOLO else remota(); print(json.dumps({'local': l, 'ultima': v, 'hay': bool(v and num(v) > num(l)), 'clave': None if v or SOLO else open(GH + '/clave.pub').read().strip(), 'repo': REPO}, ensure_ascii=False))
    elif o == 'actualiza':
        v = publica() if SOLO else remota()
        if not v: sys.exit('Este server no tiene permiso para leer tu GitHub')
        if num(v) > num(local()): (instala_solo if SOLO else instala)(v)
        print(v['num'])
    elif o == 'convierte':
        c = dentro(a[1]); junta(c, c + '/m.step'); fuera = re.findall(r"DOCUMENT_FILE\s*\(\s*'((?:[^']|'')+)'", open(c + '/m.step', errors='replace').read()); tengo = set()
        for q in a[2:]: q = dentro(q); n = os.path.basename(lee(q + '/meta.json')['nombre']); n = next((f for f in fuera if f.lower() == n.lower()), n); junta(q, f'{c}/{n}'); tengo.add(n.lower())
        sal = os.dup(1); os.dup2(2, 1)  # OpenCascade escribe sus avisos en la salida
        from OCP.STEPCAFControl import STEPCAFControl_Reader
        from OCP.TDocStd import TDocStd_Document
        from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
        from OCP.XCAFDoc import XCAFDoc_DocumentTool
        from OCP.TDF import TDF_LabelSequence
        from OCP.BRepMesh import BRepMesh_IncrementalMesh
        from OCP.RWGltf import RWGltf_CafWriter
        from OCP.RWMesh import RWMesh_CoordinateSystem
        from OCP.TColStd import TColStd_IndexedDataMapOfStringString
        from OCP.Message import Message_ProgressRange
        from OCP.IFSelect import IFSelect_RetDone
        from OCP.Bnd import Bnd_Box
        from OCP.BRepBndLib import BRepBndLib
        doc = TDocStd_Document(TCollection_ExtendedString('x')); r = STEPCAFControl_Reader(); r.SetNameMode(True); r.SetColorMode(True)
        if r.ReadFile(c + '/m.step') != IFSelect_RetDone or not r.Transfer(doc): sys.exit('No se ha podido leer el STEP')
        falta = [f for f in fuera if os.path.basename(f).lower() not in tengo]
        st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); L = TDF_LabelSequence(); st.GetFreeShapes(L)
        for k in range(1, L.Length() + 1):
            s = st.GetShape_s(L.Value(k)); b = Bnd_Box(); BRepBndLib.Add_s(s, b); dg = b.SquareExtent() ** .5; BRepMesh_IncrementalMesh(s, max(dg / 4000, .005), False, .25, True)
        T = Bnd_Box(); [BRepBndLib.Add_s(st.GetShape_s(L.Value(k)), T) for k in range(1, L.Length() + 1)]
        if falta: sys.exit('es un ensamblaje sin piezas dentro. Selecciona a la vez este archivo y: ' + ', '.join(falta[:4]) + (f' y {len(falta) - 4} mas' if len(falta) > 4 else ''))
        if T.IsVoid(): sys.exit('el STEP no tiene ninguna pieza dentro')
        w = RWGltf_CafWriter(TCollection_AsciiString(c + '/s.glb'), True); t = w.ChangeCoordinateSystemConverter(); t.SetInputLengthUnit(.001); t.SetInputCoordinateSystem(RWMesh_CoordinateSystem.RWMesh_CoordinateSystem_Zup)
        w.Perform(doc, TColStd_IndexedDataMapOfStringString(), Message_ProgressRange()); sys.stdout.flush(); os.dup2(sal, 1); print(os.path.relpath(c + '/s.glb', os.path.realpath(R)).replace(os.sep, '/'))
    elif o == 'quitaescena': re.fullmatch(r'[\w-]+', a[1]) and os.path.exists(f'{ES}/{a[1]}.json') and os.remove(f'{ES}/{a[1]}.json')
    elif o == 'quitamodelo':
        i = re.fullmatch('[0-9a-f]{16}', a[1])[0]; usa = lambda p: any(x.get('modelo') == i for x in lee(p).get('objetos', []))
        for p in glob.glob(ES + '/*.json'):
            if usa(p): sys.exit(f"Lo usa la escena guardada «{lee(p).get('nombre')}». Borra antes esa escena")
        for d in glob.glob(TR + '/*/'):
            if lee(d + 'estado.json').get('estado') not in ('hecho', 'borrado') and usa(d + 'trabajo.json'): sys.exit('Lo usa un render sin terminar. Espera a que acabe o borralo')
        for x in ('glb', 'json'): os.path.exists(f'{MO}/{i}.{x}') and os.remove(f'{MO}/{i}.{x}')
    elif o == 'desconecta':
        f = f"{NO}/{cual(a[1])}.json"; n = lee(f)
        if n: n['cierra'] = 'quita' if a[2:] == ['quita'] else 'si'; guarda(f, n)
    elif o == 'limpia':
        c = dentro(a[1]); c.startswith(os.path.realpath(TM) + '/') and shutil.rmtree(c, ignore_errors=True)
    elif o == 'trozos':
        p = dentro(a[1]); s = hashlib.sha256(f'{p}{os.path.getmtime(p)}'.encode()).hexdigest()[:12]; d = f'{TM}/b-{s}'
        for v in glob.glob(TM + '/*'):
            if time.time() - os.path.getmtime(v) > 7200: shutil.rmtree(v, ignore_errors=True)
        if not os.path.isdir(d):
            os.makedirs(d + '.x', exist_ok=True); f = open(p, 'rb'); n = 0
            while b := f.read(1 << 20): open(f'{d}.x/{n}', 'wb').write(b); n += 1
            os.rename(d + '.x', d)
        print(json.dumps({'carpeta': os.path.relpath(d, R), 'n': len(os.listdir(d)), 'bytes': os.path.getsize(p)}))
    else: print(__doc__)


if __name__ == '__main__': main(sys.argv[1:])
