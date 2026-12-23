"""Prueba el programa ya instalado como lo haría una persona: lo abre, importa una escena con STL y STEP, y saca foto y vídeo.
  python escritorio/prueba.py ORDEN...   (ORDEN: lo que lanza el programa)"""
import json, os, subprocess, sys, tempfile, time, urllib.request, zipfile
from playwright.sync_api import sync_playwright
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.environ.get('ESTUDIO_DATOS') or os.path.join(tempfile.gettempdir(), 'Datos de Íñigo'); P = {}
env = {**os.environ, 'ESTUDIO_DATOS': D, 'ESTUDIO_SIN_VENTANA': '1', 'ESTUDIO_MODO': os.environ.get('ESTUDIO_MODO', 'CPU'), 'PYTHONUTF8': '1'}
def abre(): return subprocess.Popen(sys.argv[1:], env=env)
def hasta(f, s, cada=1):
    t = time.time()
    while time.time() - t < s:
        try:
            if x := f(): return x
        except Exception: pass
        time.sleep(cada)
A = abre(); U = 'http://127.0.0.1:' + (hasta(lambda: open(D + '/puerto.txt').read(), 180) or 'x')
pide = lambda r, d=None: urllib.request.urlopen(urllib.request.Request(U + r, d, {'X-Estudio': '1'}), timeout=60).read()
cmd = lambda *a: pide('/api/cmd', json.dumps(a).encode()).decode()
P['arranca'] = bool(hasta(lambda: json.loads(pide('/api/solo')), 60)); print('arranca', P)
P['una sola vez'] = abre().wait(60) == 0
Z = os.path.join(tempfile.gettempdir(), 'prueba.zip'); E = RAIZ + '/escritorio/prueba'
with zipfile.ZipFile(Z, 'w') as z:
    for f in ('cubo.stl', 'taco.step'): z.write(f'{E}/{f}', 'modelos/' + f)
    z.writestr('escena.json', json.dumps({'nombre': 'Prueba ñandú', 'entorno': {'id': 'mesa'}, 'objetos': [{'id': 'a', 'modelo': 'cubo.stl', 'nombre': 'Cubo', 'mat': {'*': {'tipo': 'acero'}}}, {'id': 'b', 'modelo': 'taco.step', 'nombre': 'Taco', 'pos': [1.2, 0, 0], 'mat': {'*': {'tipo': 'impresion'}}}, {'id': 'l', 'luz': {'tipo': 'suave'}, 'pos': [2, 3, 2]}],
        'salida': {'tipo': 'video', 'res': 720, 'calidad': 'borrador', 'fps': 24, 'modo': 'claves', 'claves': [{'camara': {'pos': [1.6, 1.15, 3], 'mira': [.5, .4, 0]}}, {'seg': .2, 'camara': {'pos': [2, 1.15, 3], 'mira': [.5, .4, 0]}}]}}))
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader']); v = b.new_page(viewport={'width': 1440, 'height': 900}); v.set_default_timeout(60000); v.on('pageerror', lambda e: print('ERROR', str(e)[:300])); v.goto(U); v.wait_for_function('window.EST&&EST.OBJ.size>=0'); v.wait_for_timeout(3000)
        v.set_input_files('#escarch', Z); P['importa STL y STEP'] = bool(hasta(lambda: v.evaluate('EST.OBJ.size') == 3, 120)); print(v.inner_text('#msg'), P)
        v.click('[data-t=ren]'); v.wait_for_timeout(2500); print('panel:', v.inner_text('#pc').replace('\n', ' | ')); v.screenshot(path='panel1.png')
        P['blender'] = bool(hasta(lambda: json.loads(cmd('lista'))['nodos'], 900, 3)); v.wait_for_timeout(5000); print('panel:', v.inner_text('#pc').replace('\n', ' | ')); v.screenshot(path='panel2.png')
        v.click('#go'); L = lambda: json.loads(cmd('lista'))['trabajos']; hecho = lambda n: len([j for j in L() if j['estado'] == 'hecho']) == n
        P['video'] = bool(hasta(lambda: hecho(1) or any(j['estado'] == 'error' for j in L()), 600, 3)) and hecho(1); print(P, L()[0].get('error'))
        v.click('[data-t=ren]'); v.click('#tipo [data-s=foto]'); v.click('#go'); P['foto'] = bool(hasta(lambda: hecho(2) or any(j['estado'] == 'error' for j in L()), 900, 3)) and hecho(2); v.wait_for_timeout(4000); v.screenshot(path='panel3.png')
        for j in L():
            f = 'final.' + ('mp4' if j['tipo'] == 'video' else 'png'); x = pide(f"/api/f/trabajos/{j['id']}/{f}"); open(f, 'wb').write(x); print(f, len(x))
        b.close()
    if 'ESTUDIO_PRUEBA_VERSION' in os.environ: P['mira GitHub'] = 'ultima' in json.loads(cmd('version')); print(cmd('version')[:300])
    pide('/api/cierra', b'x')
except Exception as x:
    if 'Remote' not in repr(x) and 'reset' not in repr(x).lower() and '10054' not in repr(x): print('FALLO', repr(x)[:900]); P['sin fallos'] = False
def vivo():
    try: pide('/api/solo'); return True
    except Exception: return False
P['se cierra'] = A.wait(60) is not None and bool(hasta(lambda: not vivo(), 30))
for f in ('arranque.log', 'programa.log', 'nodo/conector.log'):
    try: print('---', f); print(open(f'{D}/{f}', encoding='utf-8', errors='replace').read()[-1200:])
    except OSError as x: print(x)
print('RESULTADO', sys.platform, 'BIEN' if all(P.values()) else 'MAL', P); sys.exit(not all(P.values()))
