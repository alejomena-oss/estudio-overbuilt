"""Revisa una escena antes de entregarla. No necesita instalar nada.
  python comprueba.py escena.zip
  python comprueba.py --apunta 2,3,1 hacia 0,0.5,0      rot de un foco en 2,3,1 para que alumbre a 0,0.5,0"""
import json, math, re, sys, zipfile
MAT = {'original', 'acero', 'cepillado', 'aluminio', 'anodizado', 'laton', 'cobre', 'fundicion', 'pintura', 'mate', 'plastico', 'impresion', 'goma', 'carbono', 'vidrio', 'madera', 'ceramica', 'propia', 'luz', 'oculto'}
ENT = {'estudio', 'oscuro', 'mesa', 'taller', 'dia', 'atardecer', 'recorte'}; MODOS = {'envolver', 'frente', 'atras', 'izquierda', 'derecha', 'arriba', 'abajo'}
EXT = ('.stl', '.step', '.stp', '.obj', '.3mf', '.ply', '.glb'); IMG = ('.png', '.jpg', '.jpeg', '.webp', '.svg')
CAMPOS = {'raiz': {'nombre', 'k', 'entorno', 'objetos', 'camara', 'salida', 'v', 'estudio'}, 'entorno': {'id', 'color', 'giro', 'luz', 'exposicion', 'sombra'}, 'objeto': {'id', 'nombre', 'modelo', 'pos', 'rot', 'esc', 'visible', 'mat', 'luz'},
          'luz': {'tipo', 'color', 'fuerza', 'suave', 'sigue'}, 'material': {'tipo', 'color', 'rug', 'img', 'fuerza'}, 'img': {'id', 'modo', 'mapas', 'tam', 'mx', 'my', 'giro', 'tinta', 'asp', 'prof'}, 'camara': {'pos', 'mira', 'lente', 'desenfoque', 'foco'},
          'salida': {'destino', 'pc', 'tipo', 'formato', 'res', 'ancho', 'alto', 'calidad', 'fps', 'modo', 'seg', 'sentido', 'estela', 'claves'}, 'clave': {'seg', 'camara', 'objetos'}, 'pose': {'pos', 'rot', 'esc'}}


def apunta(p, a):  # giro minimo que lleva -Y a la dirección p -> a
    d = [y - x for x, y in zip(p, a)]; n = math.dist(p, a); x, y, z = (v / n for v in d); w = 1 - y
    if w < 1e-9: return [1, 0, 0, 0]
    q = [-z, 0, x, w]; n = math.hypot(*q); return [round(v / n, 6) for v in q]  # (-Y) x d = (-z, 0, x)


def revisa(ruta):
    mal, ojo = [], []
    try: Z = zipfile.ZipFile(ruta); N = Z.namelist()
    except zipfile.BadZipFile: return ['no es un zip'], []
    js = sorted((n for n in N if re.search(r'(^|/)escena\.json$', n) and '__MACOSX' not in n), key=len)
    if not js: return ['falta escena.json'], []
    pre = js[0][:-11]; F = {n[len(pre):]: n for n in N if n.startswith(pre) and not n.endswith('/')}
    try: J = json.loads(Z.read(js[0]).decode('utf-8'))
    except ValueError as x: return [f'escena.json no se puede leer: {x}'], []
    def campos(d, k, donde):
        if not isinstance(d, dict): mal.append(f'{donde}: tiene que ser un objeto {{}}'); return False
        for x in set(d) - CAMPOS[k]: ojo.append(f'{donde}: «{x}» no existe y se ignora')
        return True
    def vec(v, n, donde):
        if v is None: return
        if not (isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)): mal.append(f'{donde}: tienen que ser {n} números'); return
        if n == 4 and abs(math.hypot(*v) - 1) > .01: mal.append(f'{donde}: el cuaternión no mide 1 (mide {math.hypot(*v):.3f}). ¿Son grados?')
    def color(c, donde):
        if c is not None and not re.fullmatch(r'#[0-9a-fA-F]{6}', str(c)): mal.append(f'{donde}: color {c!r}, tiene que ser #rrggbb')
    def pose(d, donde):
        vec(d.get('pos'), 3, donde + '.pos'); vec(d.get('rot'), 4, donde + '.rot'); e = d.get('esc')
        if isinstance(e, (int, float)):
            if e <= 0: mal.append(donde + '.esc: tiene que ser mayor que 0')
        elif e is not None: vec(e, 3, donde + '.esc'); isinstance(e, list) and J.get('k') is None and ojo.append(f'{donde}.esc: una lista es la escala final, no multiplica al tamaño real. Usa un número')
    def cam(c, donde):
        if not campos(c, 'camara', donde): return
        for x in ('pos', 'mira', 'foco'): vec(c.get(x), 3, f'{donde}.{x}')
        if c.get('pos') and c.get('pos') == c.get('mira'): mal.append(f'{donde}: pos y mira son el mismo punto')
        if isinstance(c.get('pos'), list) and len(c['pos']) == 3 and c['pos'][1] < 0: ojo.append(f'{donde}: la cámara está por debajo del suelo')
        if not 8 <= c.get('lente', 50) <= 300: ojo.append(f'{donde}: lente de {c["lente"]} mm, raro')
    def hay(n, carpeta, ext, donde):
        if re.fullmatch(r'[0-9a-f]{16}(\.(png|jpg))?', n) and carpeta + n not in F and f'{carpeta}{n}.glb' not in F: ojo.append(f'{donde}: {n} no va en el zip; solo funcionará si ya está en su biblioteca'); return
        if carpeta + n not in F and n not in F and f'{carpeta}{n}.glb' not in F: mal.append(f'{donde}: falta {carpeta}{n} dentro del zip'); return
        if '.' in n and not n.lower().endswith(ext): mal.append(f'{donde}: no abre archivos como {n}')
    campos(J, 'raiz', 'escena'); O = J.get('objetos')
    if not isinstance(O, list) or not O: return mal + ['no hay objetos'], ojo
    if J.get('k') is not None and sum(bool(o.get('modelo')) for o in O if isinstance(o, dict)) < 2 and not any(re.fullmatch('[0-9a-f]{16}', str(o.get('modelo', ''))) for o in O): ojo.append('k se calcula sola; mejor quitarla')
    if J.get('entorno') and campos(J['entorno'], 'entorno', 'entorno'): color(J['entorno'].get('color'), 'entorno'); J['entorno'].get('id', 'estudio') in ENT or mal.append(f"entorno: no existe «{J['entorno']['id']}». Hay: {', '.join(sorted(ENT))}")
    ids = [o.get('id') for o in O if isinstance(o, dict)]
    for i in {i for i in ids if i and ids.count(i) > 1}: mal.append(f'el id «{i}» está repetido')
    S = J.get('salida') or {}; video = S.get('tipo') == 'video' and S.get('modo') == 'claves'
    for n, o in enumerate(O):
        d = f"objeto {o.get('id') or n}" if isinstance(o, dict) else f'objeto {n}'
        if not campos(o, 'objeto', d): continue
        pose(o, d)
        if o.get('luz'):
            if campos(o['luz'], 'luz', d + '.luz'): color(o['luz'].get('color'), d); o['luz'].get('tipo', 'suave') in ('suave', 'directa') or mal.append(d + ': el foco es «suave» o «directa»')
            if not o.get('rot') and o['luz'].get('sigue') is not True and video: ojo.append(d + ': foco sin rot en un vídeo con claves; alumbrará hacia abajo')
            continue
        if not o.get('modelo'): mal.append(d + ': le falta «modelo»'); continue
        hay(str(o['modelo']), 'modelos/', EXT, d)
        for q, m in (o.get('mat') or {}).items():
            e = f'{d}.mat.{q}'
            if q != '*' and not re.fullmatch(r'p\d+', q): mal.append(f'{e}: la pieza es «*» o p0, p1…')
            if not campos(m, 'material', e): continue
            if m.get('tipo') not in MAT: mal.append(f"{e}: no existe el material «{m.get('tipo')}»")
            color(m.get('color'), e); g = m.get('img')
            if g and campos(g, 'img', e + '.img'):
                g.get('modo', 'frente') in MODOS or mal.append(f"{e}.img: modo «{g.get('modo')}» no existe")
                if not (g.get('mapas') or {}).get('color'): mal.append(e + '.img: falta mapas.color')
                for f in (g.get('mapas') or {}).values(): hay(str(f), 'imagenes/', IMG, e + '.img')
                if g.get('tam', .01) > 5: ojo.append(f'{e}.img: tam {g["tam"]} son metros, no milímetros')
    if J.get('camara'): cam(J['camara'], 'camara')
    if S and campos(S, 'salida', 'salida'):
        S.get('tipo', 'foto') in ('foto', 'video') or mal.append('salida.tipo: foto o video'); S.get('calidad', 'buena') in ('borrador', 'buena', 'maxima') or mal.append('salida.calidad: borrador, buena o maxima')
        re.fullmatch(r'\d+(\.\d+)?:\d+(\.\d+)?', str(S.get('formato', '16:9'))) or mal.append('salida.formato: algo como 16:9'); S.get('modo', 'giro') in ('giro', 'claves') or mal.append('salida.modo: giro o claves')
        K = S.get('claves') or []
        if video and len(K) < 2: mal.append('un recorrido necesita al menos 2 claves')
        for n, c in enumerate(K, 1):
            if not campos(c, 'clave', f'clave {n}'): continue
            cam(c['camara'], f'clave {n}.camara') if c.get('camara') else ojo.append(f'clave {n}: sin cámara, usa la general')
            if n > 1 and not c.get('seg', 3) >= .1: mal.append(f'clave {n}: seg tiene que ser 0,1 o más')
            for i, q in (c.get('objetos') or {}).items():
                if i not in ids: mal.append(f'clave {n}: no hay ningún objeto con id «{i}»')
                elif campos(q, 'pose', f'clave {n}.{i}'): pose(q, f'clave {n}.{i}')
            for i in (K[n - 2].get('objetos') or {}) if n > 1 else ():
                if i not in (c.get('objetos') or {}): ojo.append(f'clave {n}: «{i}» vuelve a su sitio base. Si tenía que quedarse, repítelo')
    usados = {str(o.get('modelo')) for o in O} | {str(f) for o in O for m in (o.get('mat') or {}).values() if isinstance(m, dict) for f in ((m.get('img') or {}).get('mapas') or {}).values()}
    for f in F:
        b = f.split('/')[-1]
        if f.startswith(('modelos/', 'imagenes/')) and not b.endswith('.json') and b not in usados and b.rsplit('.', 1)[0] not in usados: ojo.append(f'{f} no lo usa nadie')
    return mal, ojo


if __name__ == '__main__':
    if len(sys.argv) == 5 and sys.argv[1] == '--apunta': print(apunta(*[[float(x) for x in sys.argv[i].split(',')] for i in (2, 4)])); sys.exit()
    if len(sys.argv) != 2: sys.exit(__doc__)
    mal, ojo = revisa(sys.argv[1])
    for x in mal: print('MAL ', x)
    for x in ojo: print('OJO ', x)
    print('No entregues: hay', len(mal), 'errores' if len(mal) > 1 else 'error') if mal else print('Bien para entregar'); sys.exit(bool(mal))
