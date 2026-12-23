#!/usr/bin/env python3
"""Web del Estudio Overbuilt en server2 (app de CasaOS). Sirve la página y una API pequeña; el trabajo lo hace estudio.py.
Pensada para la red de casa: sin contraseña, así que no publicarla en internet (Funnel) tal cual."""
import glob, hashlib, json, mimetypes, os, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
import estudio as ES
R = os.path.dirname(os.path.abspath(__file__)); WEB = R + '/web'; LIB = R + '/lib'; PUERTO = int(os.environ.get('PUERTO', 8100))
CMD = {'lista', 'nuevo', 'pausa', 'sigue', 'borra', 'biblioteca', 'modelo', 'convierte', 'quitaescena', 'limpia', 'destino', 'imagen', 'quitatextura', 'quitamodelo', 'desconecta', 'version', 'actualiza'}
MAX = 1 << 30; CDN = 'https://cdn.jsdelivr.net/npm/three@0.170.0/'
CON = threading.Lock(); SOLO = ES.SOLO; ULT = [time.time()]  # SOLO: instalado como programa en un PC mimetypes.add_type('text/javascript', '.js'); mimetypes.add_type('image/webp', '.webp')


def puerta():  # la direccion con la que Docker disfraza a quien entra por el propio server: no dice quien es
    try: return {'.'.join(str(int(l.split()[2][i:i + 2], 16)) for i in (6, 4, 2, 0)) for l in open('/proc/net/route').readlines()[1:]} - {'0.0.0.0'}
    except OSError: return set()


def bajo(p, d): return p.startswith(os.path.realpath(d) + os.sep)


def nodo(m, ip=''):
    """Lo que dice y pide un PC con el conector: pide (dame trabajo), avanza (voy por aqui), fin."""
    n = str(m['nombre'])[:40]; v = f"{ES.NO}/{hashlib.sha256(n.encode()).hexdigest()[:12]}.json"; yo = m['yo'] if re.fullmatch('[0-9a-f]{12}', str(m.get('yo', ''))) else os.path.basename(v)[:12]; f = f'{ES.NO}/{yo}.json'; N = ES.lee(f)
    if not N and v != f and ES.lee(v).get('gpu') == m.get('gpu'): N = ES.lee(v); os.remove(v)  # conector antiguo: conserva lo rapido que era
    if time.time() - N.get('visto', 0) > 5 or m['op'] == 'pide': N.update(id=yo, ip=ip, navs=[str(x) for x in m.get('navs', [])][:12], nombre=n, gpu=str(m.get('gpu', N.get('gpu', '')))[:80], modo=str(m.get('modo', N.get('modo', '')))[:10], visto=time.time()); ES.guarda(f, N)
    if N.get('cierra'):
        if m['op'] == 'pide': os.path.exists(f) and os.remove(f); return {'cierra': N['cierra']}
        i = ES.idok(m['id']); e = ES.lee(f'{ES.TR}/{i}/estado.json'); e.get('pcid') == yo and e.get('estado') == 'render' and ES.cambia(i, estado='cola', txt=ES.espero(e.get('para')), resto=None); return {'sigue': False}
    if m['op'] == 'pide':
        for i in sorted(os.listdir(ES.TR)):
            e = ES.lee(f'{ES.TR}/{i}/estado.json')
            if e.get('estado') == 'cola' and e.get('destino') == 'pc' and e.get('para') in (None, yo):
                ES.cambia(i, estado='render', pc=n, pcid=yo, latido=time.time(), txt='Preparando la escena', error=None)
                return {'id': i, 'trabajo': ES.lee(f'{ES.TR}/{i}/trabajo.json'), 'hechos': [int(os.path.basename(p)[:-4]) for p in glob.glob(f'{ES.TR}/{i}/f/*.png')], 'gastado': e.get('gastado', 0), 'texturas': sorted(os.listdir(R + '/texturas'))}
        return {'nodo': hashlib.sha256(open(R + '/nodo.py', 'rb').read()).hexdigest()}
    i = ES.idok(m['id']); e = ES.lee(f'{ES.TR}/{i}/estado.json')
    if e.get('destino') != 'pc' or (e.get('pcid') or n) != yo and e.get('pc') != n or e.get('estado') not in ('render', 'cola'): return {'sigue': False}
    if m['op'] == 'avanza': ES.cambia(i, estado='render', latido=time.time(), **{k: v for k, v in m['k'].items() if k in ('hechos', 'prog', 'resto', 'txt', 'gastado', 'total', 'sub')}); return {'sigue': True}
    if m.get('error'): ES.cambia(i, estado='error', error=[str(x)[:300] for x in m['error']][:3]); return {'sigue': False}
    J = ES.lee(f'{ES.TR}/{i}/trabajo.json'); s = J['salida']; g = float(m['gastado']); video = s['tipo'] == 'video'
    if video: ES.cambia(i, estado='montar', txt='Montando el vídeo', prog=1, gastado=g)
    else: ES.remata(i, J, g)
    a, b = (ES.T_VID if video else ES.T_FOTO)[s['calidad']]; N['vels'] = ([N['vel']] if N.get('vel') and not N.get('vels') else N.get('vels', []))[-9:] + [round((a + b * s['ancho'] * s['alto'] / 1e6) * max(1, m.get('n', 1)) / max(.5, m.get('puro', g)), 2)]; N['vel'] = max(N['vels']); ES.guarda(f, N)  # la mejor de las ultimas: una escena pesada no hace lento al ordenador
    return {'sigue': False}


def renueva():  # si la cola corre con un estudio.py viejo, la cambia cuando no este renderizando
    for p in glob.glob('/proc/[0-9]*/cmdline'):
        try: c = open(p).read().split('\0'); t = os.stat(os.path.dirname(p)).st_mtime
        except OSError: continue
        if c[1:3] != [R + '/estudio.py', 'cola'] or t > os.path.getmtime(R + '/estudio.py'): continue
        if any(e.get('estado') in ('montar', 'montando') or e.get('estado') in ('render', 'cola') and e.get('destino') != 'pc' for e in (ES.lee(q) for q in glob.glob(ES.TR + '/*/estado.json'))): return
        os.kill(int(p.split('/')[2]), 15); time.sleep(.5); subprocess.run([sys.executable, R + '/estudio.py', 'lista'], stdout=subprocess.DEVNULL)


def vigila():  # si se actualiza el programa, la web se reinicia sola
    F = [R + '/web.py', R + '/estudio.py']; a = [os.path.getmtime(f) for f in F]
    while True:
        time.sleep(3)
        if SOLO and time.time() - ULT[0] > 1200 and not any(ES.lee(p).get('estado') in ('cola', 'render', 'montar', 'montando') for p in glob.glob(ES.TR + '/*/estado.json')): os._exit(0)  # ventana cerrada hace rato y nada a medias
        try: SOLO or renueva()
        except Exception as x: print('renueva', repr(x), flush=True)
        try:
            if [os.path.getmtime(f) for f in F] != a: time.sleep(3); SOLO and os._exit(3); os.execv(sys.executable, [sys.executable, '-u', R + '/web.py'])
        except FileNotFoundError: pass


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'; timeout = 120
    def log_message(s, *a): pass
    def da(s, c, b, t='text/plain; charset=utf-8'):
        b = b.encode() if isinstance(b, str) else b
        s.send_response(c); s.send_header('Content-Type', t); s.send_header('Content-Length', str(len(b))); s.send_header('Cache-Control', 'no-store'); s.end_headers()
        if s.command != 'HEAD': s.wfile.write(b)
    def casa(s):  # solo direcciones de la red propia: evita que otra web se haga pasar por esta
        h = (s.headers.get('Host') or '').rsplit(':', 1)[0].lower()
        return bool(re.fullmatch(r'\d+(\.\d+){3}|[\w-]+|[\w.-]+\.(local|lan|home|ts\.net)', h))
    def ruta(s, dirs):
        p = os.path.realpath(os.path.join(R, unquote(s.path.split('?')[0])[len('/api/f/'):]))
        return p if any(bajo(p, f'{R}/{d}') for d in dirs) else None

    def archivo(s, p, cache=False):
        if not p or not os.path.isfile(p): return s.da(404, 'No está')
        n = os.path.getsize(p); a, b = 0, n - 1; m = re.fullmatch(r'bytes=(\d*)-(\d*)', s.headers.get('Range', '')); parte = bool(m and (m[1] or m[2]) and n)
        if parte:
            if m[1]: a = int(m[1]); b = min(b, int(m[2])) if m[2] else b
            else: a = max(0, n - int(m[2]))
            if a > b: s.send_response(416); s.send_header('Content-Range', f'bytes */{n}'); s.send_header('Content-Length', '0'); return s.end_headers()
        s.send_response(206 if parte else 200); s.send_header('Content-Type', mimetypes.guess_type(p)[0] or 'application/octet-stream'); s.send_header('Content-Length', str(b - a + 1)); s.send_header('Accept-Ranges', 'bytes')
        s.send_header('Cache-Control', 'max-age=604800' if cache else 'no-cache')
        if parte: s.send_header('Content-Range', f'bytes {a}-{b}/{n}')
        s.end_headers()
        if s.command == 'HEAD': return
        with open(p, 'rb') as f:
            f.seek(a); q = b - a + 1
            while q > 0 and (t := f.read(min(q, 1 << 18))): s.wfile.write(t); q -= len(t)

    def do_GET(s):
        try:
            if not s.casa(): return s.da(403, 'Dirección no permitida')
            p = unquote(s.path.split('?')[0])
            if p == '/api/solo' and SOLO: ULT[0] = time.time(); return s.da(200, json.dumps({'solo': hashlib.sha256(R.encode()).hexdigest()[:16], **ES.lee(R + '/blender.json')}), 'application/json')
            if p.startswith('/api/f/'): return s.archivo(s.ruta(('modelos', 'trabajos', 'escenas', 'tmp', 'imagenes')))
            if p.startswith('/conector/'):
                n = p[10:]; b = 'http://' + s.headers['Host']; q = re.search(r'\?nav=([0-9a-f]{12})$', s.path)
                if n == 'render.py': return s.archivo(R + '/render.py')
                if n.startswith('texturas/'): return s.archivo(f'{R}/texturas/{os.path.basename(n)}')
                if n == 'nodo.py': return s.archivo(R + '/nodo.py')
                if n in ('Estudio-Overbuilt-PC.cmd', 'mac', 'linux'):
                    t = open(f"{WEB}/{'conector.cmd' if n.endswith('.cmd') else 'conector.sh'}", encoding='utf-8').read().replace('@BASE@', b).replace('@NAV@', q[1] if q else ''); return s.da(200, t.replace('\n', '\r\n') if n.endswith('.cmd') else t, 'application/octet-stream' if n.endswith('.cmd') else 'text/plain; charset=utf-8')
                return s.da(404, 'No está')
            if p in ('/', '/index.html'):
                h = open(WEB + '/index.html', encoding='utf-8').read().replace(CDN, '/lib/').replace('<meta charset="utf-8">', '<meta charset="utf-8"><meta name="estudio-local" content="1">' + '<meta name="estudio-solo" content="1">' * SOLO, 1); return s.da(200, h, 'text/html; charset=utf-8')
            b = LIB if p.startswith('/lib/') else WEB; q = os.path.realpath(b + (p[4:] if b == LIB else p)); s.archivo(q if bajo(q, b) else None, b == LIB)
        except ConnectionError: s.close_connection = True
    do_HEAD = do_GET

    def cuerpo(s, f=None):
        n = int(s.headers.get('Content-Length', 0))
        if not s.casa() or s.headers.get('X-Estudio') != '1' or not 0 <= n <= MAX: s.close_connection = True; s.da(403, 'No permitido'); return None
        if f is None: return s.rfile.read(n)
        with open(f + '.x', 'wb') as o:
            q = n
            while q > 0:
                t = s.rfile.read(min(q, 1 << 18))
                if not t: raise ConnectionResetError
                o.write(t); q -= len(t)
        ES.mueve(f + '.x', f); return b'ok'

    def do_PUT(s):
        p = s.ruta(('escenas', 'tmp')) if s.path.startswith('/api/f/') else None; m = re.fullmatch(r'/api/nodo/([0-9a-z-]{6,40})/(vista\.img|final\.png|f/\d{5}\.png)', s.path)
        if m and ES.lee(f'{ES.TR}/{m[1]}/estado.json').get('estado') in ('render', 'cola'): p = f'{ES.TR}/{m[1]}/{m[2]}'
        if not p: s.close_connection = True; return s.da(403, 'No permitido')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            if s.cuerpo(p):
                if m and m[2] == 'vista.img':
                    with CON: ES.cambia(m[1], vista=time.time())
                s.da(200, 'ok')
        except ConnectionError: s.close_connection = True

    def do_POST(s):
        b = s.cuerpo()
        if b is None: return
        if s.path == '/api/nodo':
            try:
                with CON: x = nodo(json.loads(b), s.client_address[0])
                return s.da(200, json.dumps(x), 'application/json')
            except (Exception, SystemExit) as x: return s.da(400, repr(x)[:200])
        if s.path == '/api/cierra' and SOLO: s.da(200, 'ok'); os._exit(0)
        try: a = json.loads(b); assert s.path == '/api/cmd' and a[0] in CMD and all(isinstance(x, str) and re.fullmatch(r'\w[\w./-]*', x) for x in a)
        except Exception: return s.da(400, 'Orden desconocida')
        ULT[0] = time.time()
        r = subprocess.run([sys.executable, R + '/estudio.py', *a], capture_output=True, text=True, **ES.SIN)
        if a[0] == 'lista' and r.returncode == 0:  # cual de los PC conectados es el que esta mirando la web
            j = json.loads(r.stdout); yo = s.client_address[0]; ok = yo not in puerta(); nav = s.headers.get('X-Nav') or '-'
            for q in j['nodos']: ip = q.pop('ip', None); q['aqui'] = SOLO or nav in (q.pop('navs', None) or []) or ok and ip == yo
            r.stdout = json.dumps(j, ensure_ascii=False)
        s.da(200 if r.returncode == 0 else 500, r.stdout if r.returncode == 0 else (r.stderr.strip().split('\n')[-1] or 'Error')[:240])


if __name__ == '__main__':
    if SOLO: threading.Thread(target=ES.cola, daemon=True).start()
    else: subprocess.Popen([sys.executable, R + '/estudio.py', 'lista'], stdout=subprocess.DEVNULL)
    threading.Thread(target=vigila, daemon=True).start(); print(f'Estudio Overbuilt en el puerto {PUERTO}', flush=True); ThreadingHTTPServer(('127.0.0.1' if SOLO else '0.0.0.0', PUERTO), H).serve_forever()
