"""Vista rápida de una escena con el motor del programa (Blender 4.5, con el procesador).
  python vista.py escena.zip salida.png [ancho]      foto, o una viñeta por cada posición si es un vídeo con claves
Necesita Python 3.11 con: bpy==4.5.18 trimesh pillow networkx lxml scipy   (STEP: además cadquery-ocp)"""
import copy, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, zipfile
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
from PIL import Image
from comprueba import apunta, revisa
from mallas import abre, glb


def prepara(ruta, T):
    Z = zipfile.ZipFile(ruta); js = min((n for n in Z.namelist() if re.search(r'(^|/)escena\.json$', n) and '__MACOSX' not in n), key=len); pre = js[:-11]; J = json.loads(Z.read(js)); hay = set(Z.namelist())
    lee = lambda c, n: next((Z.read(pre + p) for p in (c + n, n, f'{c}{n}.glb') if pre + p in hay), None)
    for d in ('modelos', 'imagenes'): os.makedirs(f'{T}/{d}')
    shutil.copy(A + '/render.py', T); M = {}
    for o in J['objetos']:
        o.setdefault('mat', {})
        if o.get('luz'): continue
        n = str(o['modelo'])
        if n not in M:
            b = lee('modelos/', n); assert b, f'{n} no va en el zip'
            if re.fullmatch('[0-9a-f]{16}', n): L = abre(b, 'x.glb'); from mallas import base; d = base(L)[1]
            else: b, d = glb(abre(b, n))
            i = hashlib.sha256(b).hexdigest()[:16]; open(f'{T}/modelos/{i}.glb', 'wb').write(b); M[n] = i, [float(x) for x in d]
        o['modelo'], o['_d'] = M[n]
    pri = next(o for o in J['objetos'] if not o.get('luz')); J['k'] = k = J.get('k') or 1 / max(pri['_d'])
    def pose(q, b=None):
        q.setdefault('pos', list(b['pos']) if b else [0, 0, 0]); q.setdefault('rot', list(b['rot']) if b else [0, 0, 0, 1]); u = 1 if (b or q).get('luz') else k
        if isinstance(q.get('esc'), (int, float)): q['esc'] = [q['esc'] * u] * 3
        q.setdefault('esc', list(b['esc']) if b else [u] * 3); return q
    S = J.setdefault('salida', {}); K = S.get('claves') or []; C = {'pos': [1.6, 1.15, 3], 'mira': [0, .42, 0], 'lente': 50, 'desenfoque': 0, **(J.get('camara') or (K[0].get('camara') if K else None) or {})}; J['camara'] = C
    for n, o in enumerate(J['objetos']):
        o.setdefault('id', f'o{n}'); g = o.get('luz'); giro = 'rot' in o; pose(o)
        if g: o['luz'] = g = {'tipo': 'suave', 'color': '#ffffff', 'fuerza': 1, 'suave': .3, 'sigue': not K, **g}
        if g and g['sigue'] and not giro: o['rot'] = apunta(o['pos'], [pri['pos'][0], pri['pos'][1] + pri['_d'][1] * k / 2, pri['pos'][2]])
        for m in o['mat'].values():
            if not m.get('img'): continue
            i = m['img']; i.setdefault('modo', 'frente'); i.setdefault('giro', 0)
            for q, f in i['mapas'].items():
                b = lee('imagenes/', f); assert b, f'{f} no va en el zip'
                if f.lower().endswith('.svg'): import cairosvg; b = cairosvg.svg2png(b, output_width=2048)
                im = Image.open(io.BytesIO(b)); n = hashlib.sha256(b).hexdigest()[:16] + '.png'; im.convert('RGBA').save(f'{T}/imagenes/{n}'); i['mapas'][q] = n
                if q == 'color': i['asp'] = im.width / im.height
            if i.get('tam') is None: i['tam'] = max(o['_d']) * .4; i.setdefault('mx', 0); i.setdefault('my', o['_d'][1] / 2)
    P = []
    if S.get('tipo') == 'video' and S.get('modo') == 'claves':
        for c in K:
            j = copy.deepcopy(J); j['camara'] = {**C, **c.get('camara', {})}
            for o in j['objetos']: q = pose(copy.deepcopy((c.get('objetos') or {}).get(o['id'], {})), o); o.update(q)
            P.append(j)
    return P or [J]


def main(ruta, sal, ancho=640):
    mal, _ = revisa(ruta)
    if mal: sys.exit('Arregla antes esto:\n' + '\n'.join(mal))
    T = tempfile.mkdtemp(); P = prepara(ruta, T); a, b = map(float, str(P[0]['salida'].get('formato', '16:9')).split(':')); I = []
    if len(P) > 1: ancho = min(ancho, 480)
    w = int(ancho * min(1, a / b)) // 2 * 2; h = int(w * b / a) // 2 * 2
    for n, j in enumerate(P):
        for o in j['objetos']: o.pop('_d', None)
        j['salida'] = {'tipo': 'foto', 'ancho': w, 'alto': h, 'calidad': 'borrador'}; t = f'{T}/t{n}'; os.makedirs(t); json.dump(j, open(t + '/trabajo.json', 'w'))
        q = subprocess.run([sys.executable, '-c', f"import sys,runpy;sys.argv=['x','--',{t!r}];runpy.run_path({T + '/render.py'!r},run_name='__main__')"], capture_output=True, text=True, env={**os.environ, 'ESTUDIO_MODO': os.environ.get('ESTUDIO_MODO', 'CPU')})
        if not os.path.exists(t + '/final.png'): sys.exit('El motor ha fallado:\n' + (q.stderr or q.stdout)[-1500:])
        I.append(Image.open(t + '/final.png').convert('RGBA')); print(f'{n + 1} de {len(P)}', flush=True)
    c = min(len(I), 2 if w >= h else 4); H = Image.new('RGB', (c * w, -(-len(I) // c) * h), '#888')
    for n, i in enumerate(I): H.paste(i, (n % c * w, n // c * h), i)
    H.save(sal); shutil.rmtree(T, ignore_errors=True); print(sal)


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2], *map(int, sys.argv[3:4]))
