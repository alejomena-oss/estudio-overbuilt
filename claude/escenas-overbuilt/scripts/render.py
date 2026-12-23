# Estudio Overbuilt: monta una escena JSON en Blender y la renderiza con Cycles en la GPU.
# Uso: blender -b --factory-startup -P render.py -- carpeta_del_trabajo
# La escena viene en coordenadas de three.js (Y arriba); aqui se pasa a Blender (Z arriba).
import bpy, json, math, os, re, sys, time
from mathutils import Vector, Quaternion, Matrix
RAIZ = os.path.dirname(os.path.abspath(__file__))
T = sys.argv[sys.argv.index('--') + 1]
E = json.load(open(T + '/trabajo.json'))
S = E['salida']; ENT = E.get('entorno', {}); D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; col = sc.collection


def avisa(**k): print('PROG ' + json.dumps(k), flush=True)
def V(p): return Vector((p[0], -p[2], p[1]))
def Q(q): return Quaternion((q[3], q[0], -q[2], q[1]))
def rgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


# ------------------------------------------------------------ materiales
MAT = {  # tipo: (metal, rugosidad, color, barniz)
    'acero': (1, .08, '#d3d0cb', 0), 'cepillado': (1, .27, '#c9c8c6', 0), 'aluminio': (1, .32, '#dcdddd', 0), 'anodizado': (1, .34, '#c0281c', 0),
    'laton': (1, .16, '#e3bd70', 0), 'cobre': (1, .18, '#e09a78', 0), 'fundicion': (.85, .5, '#3a3a3b', 0), 'pintura': (0, .38, '#c0281c', 1), 'mate': (0, .62, '#30343a', 0),
    'propia': (0, .5, '#ffffff', 0), 'plastico': (0, .34, '#17181a', 0), 'impresion': (0, .42, '#e8662a', 0), 'goma': (0, .78, '#141414', 0), 'carbono': (.2, .35, '#0d0e10', 1), 'vidrio': (0, 0, '#ffffff', 0),
    'nieve': (0, .55, '#eef3fa', 0), 'madera': (0, .42, '#9a6b42', 0), 'ceramica': (0, .16, '#e9e5dc', .5), 'luz': (0, 1, '#ffd9a0', 0)}


class N:  # ayudante para nodos
    def __init__(s, nombre, mundo=None):
        s.m = mundo or D.materials.new(nombre); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
    def n(s, tipo, ent=None, **p):
        x = s.t.nodes.new('ShaderNode' + tipo)
        for k, v in p.items(): setattr(x, k, v)
        for k, v in (ent or {}).items():
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x.inputs[k])
            else: x.inputs[k].default_value = v
        return x
    def sal(s, sh): s.t.links.new(sh, s.n('OutputMaterial').inputs[0]); return s.m


def principled(m, metal, rug, color, barniz=0, **x):
    return m.n('BsdfPrincipled', {'Base Color': color, 'Metallic': metal, 'Roughness': rug, 'Coat Weight': barniz, 'Coat Roughness': .03, **x})


def rampa(m, f, pts):
    r = m.n('ValToRGB', {0: f}); e = r.color_ramp.elements
    while len(e) < len(pts): e.new(.5)
    for q, (p, c) in zip(e, pts): q.position = p; q.color = c if len(c) == 4 else (*c, 1)
    return r.outputs[0]


def grano_nieve(m, pos, k=1):  # nieve: relieve a tres escalas; en metros de escena
    a = m.n('TexNoise', {'Vector': pos, 'Scale': 14 * k, 'Detail': 6, 'Roughness': .62}).outputs[0]; b = m.n('TexNoise', {'Vector': pos, 'Scale': 240 * k, 'Detail': 3}).outputs[0]
    n = m.n('Bump', {'Height': a, 'Strength': .35, 'Distance': .02 / k}).outputs[0]; n = m.n('Bump', {'Height': b, 'Strength': .28, 'Distance': .0022 / k, 'Normal': n}).outputs[0]
    v = m.n('TexVoronoi', {'Vector': pos, 'Scale': 420 * k}).outputs['Color']; g = m.n('MapRange', {0: m.n('SeparateXYZ', {0: v}).outputs[0], 1: .93, 2: .97, 3: 0, 4: 1}).outputs[0]  # cristales sueltos que brillan
    return {'Normal': n, 'Coat Weight': m.n('Math', {0: g, 1: .6}, operation='MULTIPLY').outputs[0], 'Coat Roughness': .12, 'Coat Normal': m.n('VectorMath', {0: m.n('VectorMath', {0: v, 1: (.5, .5, 0)}, operation='SUBTRACT').outputs[0]}, operation='NORMALIZE').outputs[0], 'Subsurface Weight': .35, 'Subsurface Radius': (.5, .75, 1.), 'Subsurface Scale': .02 / k}


def con_imagen(m, g, co, c, metal, rug):
    # Imagen propia sobre el material, igual que en app.js: 'envolver' la repite por los tres ejes; una cara ('frente', 'arriba'...) la pone una vez, como pegatina.
    M = lambda op, a, b=0., **k: m.n('Math', {0: a, 1: b}, operation=op, **k).outputs[0]
    s = m.n('SeparateXYZ', {0: co}).outputs; x, y, z = s[0], s[2], M('MULTIPLY', s[1], -1.)  # a ejes de three.js
    n0 = m.n('TexCoord').outputs['Normal']; s = m.n('SeparateXYZ', {0: n0}).outputs; nx, ny, nz = s[0], s[2], M('MULTIPLY', s[1], -1.)
    neg = lambda v: M('MULTIPLY', v, -1.); sg = lambda v: M('SIGN', v)
    if any(not os.path.exists(f'{RAIZ}/imagenes/{f}') for f in g['mapas'].values()): print('Error: falta una de tus imagenes. Si es en tu PC, cierra el conector y abrelo otra vez', flush=True); os._exit(1)
    mapas = {q: D.images.load(f'{RAIZ}/imagenes/{f}', check_existing=True) for q, f in g['mapas'].items()}
    for q, i in mapas.items(): i.colorspace_settings.name = 'sRGB' if q == 'color' else 'Non-Color'
    w = g['tam']; h = w / g.get('asp', 1); a = math.radians(g.get('giro', 0)); ca, sa = math.cos(a), math.sin(a); cu, cv = g.get('mx', 0), g.get('my', 0); envuelve = g['modo'] == 'envolver'
    def uv(u, v):
        u, v = M('SUBTRACT', u, float(cu)), M('SUBTRACT', v, float(cv)); U = M('ADD', M('MULTIPLY', u, ca), M('MULTIPLY', v, sa)); W = M('SUBTRACT', M('MULTIPLY', v, ca), M('MULTIPLY', u, sa))
        return M('ADD', M('DIVIDE', U, w), .5), M('ADD', M('DIVIDE', W, h), .5)
    def tex(q, u, v): return m.n('TexImage', {0: m.n('CombineXYZ', {0: u, 1: v}).outputs[0]}, image=mapas[q], extension='REPEAT' if envuelve else 'CLIP').outputs
    V3 = {'x': (1, 0, 0), 'y': (0, 0, 1), 'z': (0, -1, 0)}  # ejes de three.js en Blender
    if envuelve: caras = [(M('MULTIPLY', neg(z), sg(nx)), y, M('ABSOLUTE', nx), ('z', -1, nx), 'y'), (x, M('MULTIPLY', neg(z), sg(ny)), M('ABSOLUTE', ny), ('x', 1, None), ('z', -1, ny)), (M('MULTIPLY', x, sg(nz)), y, M('ABSOLUTE', nz), ('x', 1, nz), 'y')]
    else:
        u, v, n = {'frente': (x, y, nz), 'atras': (neg(x), y, neg(nz)), 'derecha': (neg(z), y, nx), 'izquierda': (z, y, neg(nx)), 'arriba': (x, neg(z), ny), 'abajo': (x, z, neg(ny))}[g['modo']]; caras = [(u, v, n, None, None)]; hondo = {'frente': z, 'atras': neg(z), 'derecha': x, 'izquierda': neg(x), 'arriba': y, 'abajo': neg(y)}[g['modo']]
    if envuelve:
        P = [M('POWER', q[2], 8.) for q in caras]; T = M('ADD', M('ADD', P[0], P[1]), P[2]); P = [M('DIVIDE', p, T) for p in P]
        UV = [uv(q[0], q[1]) for q in caras]
        def mezcla(q):
            r = None
            for (u, v), p in zip(UV, P):
                e = m.n('VectorMath', {0: tex(q, u, v)[0], 'Scale': p}, operation='SCALE').outputs[0]; r = e if r is None else m.n('VectorMath', {0: r, 1: e}, operation='ADD').outputs[0]
            return r
        col = mezcla('color')
        if g.get('tinta'): col = m.n('VectorMath', {0: col, 1: tuple(c[:3]) if not isinstance(c, bpy.types.NodeSocket) else c}, operation='MULTIPLY').outputs[0]
        if 'rug' in mapas: rug = m.n('SeparateXYZ', {0: mezcla('rug')}).outputs[1]
        if 'metal' in mapas: metal = m.n('SeparateXYZ', {0: mezcla('metal')}).outputs[2]
        nn = None
        if 'normal' in mapas:
            d = n0
            for (u, v), p, q in zip(UV, P, caras):
                t = m.n('SeparateXYZ', {0: tex('normal', u, v)[0]}).outputs
                tx, ty = M('SUBTRACT', t[0], .5), M('SUBTRACT', t[1], .5); tx, ty = M('SUBTRACT', M('MULTIPLY', tx, ca), M('MULTIPLY', ty, sa)), M('ADD', M('MULTIPLY', tx, sa), M('MULTIPLY', ty, ca))  # gira con la imagen
                for comp, eje in ((tx, q[3]), (ty, q[4])):
                    eje, sig, por = eje if isinstance(eje, tuple) else (eje, 1, None); f = M('MULTIPLY', M('MULTIPLY', comp, 2. * sig), p)
                    if por is not None: f = M('MULTIPLY', f, sg(por))
                    d = m.n('VectorMath', {0: d, 1: m.n('VectorMath', {0: V3[eje], 'Scale': f}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]
            nn = m.n('VectorMath', {0: m.n('VectorTransform', {0: d}, vector_type='NORMAL', convert_from='OBJECT', convert_to='WORLD').outputs[0]}, operation='NORMALIZE').outputs[0]
        return col, metal, rug, nn, None
    u, v = uv(caras[0][0], caras[0][1]); t = tex('color', u, v); k = M('MULTIPLY', t[1], M('GREATER_THAN', caras[0][2], .2))
    if c is None: return t[0], None, None, None, M('MULTIPLY', k, M('GREATER_THAN', hondo, g['prof'])) if 'prof' in g else k  # sobre vidrio u original: solo la mitad de delante, que el fondo se ve a traves
    col = m.n('MixRGB', {0: k, 1: c, 2: t[0]}).outputs[0]; return col, M('MULTIPLY', M('SUBTRACT', 1., k), metal), M('ADD', M('MULTIPLY', M('SUBTRACT', 1., k), rug), M('MULTIPLY', k, .4)), None, None


def encima(m, base, img, co):  # pegatina opaca sobre un material cualquiera
    t, _, _, _, k = con_imagen(m, img, co, None, 0, 0); return m.n('MixShader', {0: k, 1: base, 2: principled(m, 0, .4, t).outputs[0]}).outputs[0]


def original_con_pegatina(mt, d, ancla, cache={}):
    k = (mt.name if mt else '', ancla.name, json.dumps(d['img'], sort_keys=True))
    if k in cache: return cache[k]
    m = N.__new__(N); m.m = mt.copy() if mt else D.materials.new('original'); m.m.use_nodes = True; m.t = m.m.node_tree
    s = next(n for n in m.t.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output).inputs[0]; m.t.links.new(encima(m, s.links[0].from_socket, d['img'], m.n('TexCoord', object=ancla).outputs['Object']), s); cache[k] = m.m; return m.m


def material(d, ancla, esc, cache={}):
    tipo = d['tipo']; metal, rug, c0, bar = MAT[tipo]; c = rgb(d.get('color') or c0); rug = d.get('rug', rug)
    img = d.get('img'); k = (tipo, c, rug, ancla.name, json.dumps(img, sort_keys=True))
    if k in cache: return cache[k]
    m = N(f'{tipo}'); co = m.n('TexCoord', object=ancla).outputs['Object']
    pos = m.n('Mapping', {'Vector': co, 'Scale': (esc, esc, esc)}).outputs[0]; x = {}
    if tipo == 'cepillado':
        r = m.n('TexNoise', {'Vector': m.n('Mapping', {'Vector': pos, 'Scale': (4, 260, 260)}).outputs[0], 'Scale': 1, 'Detail': 2})
        x['Normal'] = m.n('Bump', {'Height': r.outputs[0], 'Strength': .05, 'Distance': .01}).outputs[0]; x['Anisotropic'] = .5
    elif tipo in ('fundicion', 'goma'):
        r = m.n('TexNoise', {'Vector': pos, 'Scale': 90, 'Detail': 3}); x['Normal'] = m.n('Bump', {'Height': r.outputs[0], 'Strength': .18, 'Distance': .006}).outputs[0]
    elif tipo == 'impresion':
        w = m.n('TexWave', {'Vector': pos, 'Scale': 28}, bands_direction='Z'); x['Normal'] = m.n('Bump', {'Height': w.outputs[0], 'Strength': .3, 'Distance': .003}).outputs[0]
    elif tipo == 'carbono':
        sep = m.n('SeparateXYZ', {0: m.n('Mapping', {'Vector': pos, 'Scale': (45, 45, 45)}).outputs[0]})
        s1 = m.n('Math', {0: sep.outputs[0], 1: sep.outputs[1]}, operation='ADD'); s2 = m.n('Math', {0: s1.outputs[0], 1: sep.outputs[2]}, operation='ADD')
        h = m.n('Math', {0: s2.outputs[0], 1: 1.0}, operation='PINGPONG'); c = rampa(m, h.outputs[0], [(.3, (.006, .006, .007)), (.7, (.05, .052, .058))])
    elif tipo == 'madera':
        v = m.n('Mapping', {'Vector': pos, 'Scale': (1.2, 9, 9)}).outputs[0]; r = m.n('TexNoise', {'Vector': v, 'Scale': 2.2, 'Detail': 8, 'Distortion': .6})
        c = rampa(m, r.outputs[0], [(.3, tuple(a * .35 for a in c[:3])), (.65, c)])
    elif tipo == 'nieve': x = grano_nieve(m, pos); bar = x.pop('Coat Weight'); x['Coat Roughness'] = .12
    elif tipo == 'vidrio': x.update({'Transmission Weight': 1, 'IOR': 1.45})
    elif tipo == 'luz':
        cache[k] = m.sal(m.n('Emission', {'Color': c, 'Strength': 8 * d.get('fuerza', 1)}).outputs[0]); return cache[k]
    elif tipo == 'pintura':
        r = m.n('TexNoise', {'Vector': pos, 'Scale': 900, 'Detail': 0}); x['Specular IOR Level'] = .6
        x['Normal'] = m.n('Bump', {'Height': r.outputs[0], 'Strength': .02, 'Distance': .001}).outputs[0]
    if img and tipo == 'vidrio' and img['modo'] != 'envolver': cache[k] = m.sal(encima(m, principled(m, metal, rug, c, bar, **x).outputs[0], img, co)); return cache[k]
    if img: c, metal, rug, nn, _ = con_imagen(m, img, co, c, metal, rug); x.update({'Normal': nn} if nn else {})
    cache[k] = m.sal(principled(m, metal, rug, c, bar, **x).outputs[0]); return cache[k]


# ------------------------------------------------------------ escenarios
def malla(nombre, v, f, mat=None, suave=False):
    me = D.meshes.new(nombre); me.from_pydata(v, [], f); o = D.objects.new(nombre, me); col.objects.link(o)
    if mat: me.materials.append(mat)
    if suave: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return o


giro = D.objects.new('luces', None); col.objects.link(giro); LUZ = ENT.get('luz', 1)
def area(p, a, w, h, pot, c=(1, 1, 1), ver=False):
    l = D.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = w; l.size_y = h; l.energy = pot * LUZ; l.color = c
    o = D.objects.new('a', l); o.location = p; o.rotation_euler = (Vector(a) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.parent = giro; o.visible_camera = ver; col.objects.link(o); return o


def tiras(p, w=.45):  # reflejos verticales para que el metal tenga forma
    area((-2.3, -4.1, 1.3), (0, 0, .5), w, 3.2, p); area((1.5, -4.6, 1.5), (0, 0, .5), w * .5, 3.2, p * .5)


def mundo(c, f=1):
    w = D.worlds.new('w'); sc.world = w; m = N('', w); m.t.links.new(m.n('Background', {0: (*c, 1), 1: f * LUZ}).outputs[0], m.n('OutputWorld').inputs[0]); return m


def ciclorama(mat, R=16, r=5, alto=16):
    per = [(0, 0), (R - r, 0)] + [(R - r + r * math.sin(a * math.pi / 32), r - r * math.cos(a * math.pi / 32)) for a in range(1, 17)] + [(R, alto)]; n = 96
    v = [(p[0] * math.cos(2 * math.pi * i / n), p[0] * math.sin(2 * math.pi * i / n), p[1]) for p in per for i in range(n)]
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(per) - 1) for i in range(n)]
    return malla('fondo', v, f, mat, True)


def pared_fantasma(m, sh):  # se ve de frente; por detras deja pasar la camara
    g = m.n('NewGeometry').outputs['Backfacing']; c = m.n('LightPath').outputs['Is Camera Ray']
    f = m.n('Math', {0: g, 1: c}, operation='MULTIPLY').outputs[0]
    return m.n('MixShader', {0: f, 1: sh, 2: m.n('BsdfTransparent').outputs[0]}).outputs[0]


def imagen(n, color=False):
    i = D.images.load(f'{RAIZ}/texturas/{n}.jpg', check_existing=True); i.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; return i


def suelo_hormigon(m, tono, rug, mojado=0):
    co = m.n('TexCoord').outputs['Object']; a = m.n('TexNoise', {'Vector': co, 'Scale': .55, 'Detail': 9, 'Roughness': .62}).outputs[0]; b = m.n('TexNoise', {'Vector': co, 'Scale': 38, 'Detail': 4}).outputs[0]
    c = rampa(m, a, [(.28, tuple(t * .55 for t in tono)), (.72, tono)]); r = m.n('MapRange', {0: a, 1: .3, 2: .7, 3: max(.04, rug - .14 - mojado), 4: rug + .1}).outputs[0]
    return principled(m, 0, r, c, Normal=m.n('Bump', {'Height': b, 'Strength': .12, 'Distance': .01}).outputs[0]).outputs[0]


def asfalto(m, mojado):
    co = m.n('TexCoord').outputs['Object']; g = m.n('TexVoronoi', {'Vector': co, 'Scale': 130}).outputs[0]; a = m.n('TexNoise', {'Vector': co, 'Scale': .35, 'Detail': 8}).outputs[0]
    c = rampa(m, a, [(.3, (.016, .016, .018)), (.7, (.042, .041, .04))]); r = m.n('MapRange', {0: a, 1: .42, 2: .6, 3: .82 - mojado, 4: .8}).outputs[0]
    return principled(m, 0, r, c, Normal=m.n('Bump', {'Height': g, 'Strength': .28 if not mojado else .1, 'Distance': .006}).outputs[0]).outputs[0]


def plano(x, y, m): return malla('suelo', [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [(0, 1, 2, 3)], m)


def cielo(elev, disco, fuerza, nubes=0, alto=200, polvo=None):
    w = D.worlds.new('w'); sc.world = w; m = N('', w)
    s = m.n('TexSky', sky_type='NISHITA', sun_elevation=math.radians(elev), sun_rotation=math.radians(-55) - G, sun_size=math.radians(disco), altitude=alto, air_density=1, dust_density=polvo if polvo is not None else 1.6 if elev < 15 else .8)
    c = s.outputs[0]
    if nubes > .01:  # techo de nubes visto en perspectiva: más juntas hacia el horizonte
        d = m.n('TexCoord').outputs['Generated']; q = m.n('SeparateXYZ', {0: d}).outputs; h = m.n('Math', {0: m.n('Math', {0: q[2], 1: 0.}, operation='MAXIMUM').outputs[0], 1: .1}, operation='ADD').outputs[0]
        uv = m.n('CombineXYZ', {0: m.n('Math', {0: q[0], 1: h}, operation='DIVIDE').outputs[0], 1: m.n('Math', {0: q[1], 1: h}, operation='DIVIDE').outputs[0]}).outputs[0]; uv = m.n('Mapping', {'Vector': uv, 'Scale': (.55, .95, 1), 'Rotation': (0, 0, .5), 'Location': (3.1, 1.7, 0)}).outputs[0]
        f = m.n('TexNoise', {'Vector': uv, 'Scale': 1.15, 'Detail': 12, 'Roughness': .58, 'Distortion': .35}).outputs[0]; k = m.n('MapRange', {0: f, 1: .66 - .3 * nubes, 2: .86 - .3 * nubes, 3: 0, 4: 1}, interpolation_type='SMOOTHSTEP').outputs[0]
        k = m.n('Math', {0: k, 1: m.n('MapRange', {0: q[2], 1: 0, 2: .12, 3: 0, 4: .92}).outputs[0]}, operation='MULTIPLY').outputs[0]
        w0 = math.sin(math.radians(elev))
        l = m.n('MapRange', {0: f, 1: .5, 2: .95 - .2 * nubes, 3: 1.15, 4: .62}).outputs[0]; col0 = tuple(a * (3.4 + 9 * w0) for a in (1, .9 + .09 * min(1, w0 * 2.5), .8 + .2 * min(1, w0 * 2.5)))
        c = m.n('MixRGB', {0: k, 1: c, 2: m.n('VectorMath', {0: col0, 'Scale': l}, operation='SCALE').outputs[0]}).outputs[0]
    m.t.links.new(m.n('Background', {0: c, 1: fuerza * LUZ}).outputs[0], m.n('OutputWorld').inputs[0])


G = math.radians(ENT.get('giro', 0)); eid = ENT.get('id', 'estudio'); color = ENT.get('color')
if eid == 'estudio':
    m = N('fondo'); ciclorama(m.sal(principled(m, 0, .55, rgb(color or '#d9d7d2')).outputs[0])); mundo((.75, .8, .9), .35)
    area((-3.2, -2.6, 3.6), (0, 0, .4), 2.6, 2.6, 190, (1, .97, .93)); area((3.6, -1.2, 2.4), (0, 0, .4), 1.2, 3, 70, (.9, .95, 1)); area((.6, 3.2, 3.4), (0, 0, .5), 3, 1, 120); area((0, 0, 5.4), (0, 0, 0), 4, 4, 150); tiras(34)
elif eid == 'oscuro':
    m = N('fondo'); ciclorama(m.sal(principled(m, 0, .3, rgb(color or '#101113')).outputs[0])); mundo((.5, .6, .8), .02)
    area((-2.7, .9, 1.7), (0, 0, .5), .35, 4, 130, (.92, .96, 1)); area((2.8, 1.1, 1.8), (0, 0, .5), .35, 4, 130, (1, .95, .88)); area((0, .4, 3.6), (0, 0, .2), 3.4, .5, 75); area((-1.4, -4, 2.2), (0, 0, .4), 1.6, 1.6, 34); tiras(16, .28)
elif eid == 'mesa':
    f = .55; m = N('mesa'); co = m.n('Mapping', {'Vector': m.n('TexCoord').outputs['Object'], 'Scale': (1 / 6.6, 1 / 4.2, 1), 'Location': (.5, .42, 0)}).outputs[0]
    t = lambda n, c=False: m.n('TexImage', {0: co}, image=imagen(n, c)).outputs[0]
    plano(5, 3.1, m.sal(principled(m, 0, m.n('SeparateColor', {0: t('rough')}).outputs[1], t('mesa', True), Normal=m.n('NormalMap', {'Color': t('normal')}).outputs[0]).outputs[0]))
    m = N('pared'); w = malla('pared', [(-9, 3.1, -3), (9, 3.1, -3), (9, 3.1, 8), (-9, 3.1, 8)], [(0, 1, 2, 3)], m.sal(pared_fantasma(m, principled(m, 0, .9, rgb(color or '#a3aaa4')).outputs[0])))
    mundo((.8, .87, 1), .38); A = lambda p, w, h, pw, c: area([q * f for q in p], (0, 0, .4), w * f, h * f, pw * f * f, c)
    A((-4.2, -.6, 2.6), 1.5, 3.2, 120, (1, .95, .88)); A((-3.3, 2.6, 3), 1.2, 2.6, 80, (1, .93, .84)); A((4.5, -2.5, 2.2), .7, 2.6, 28, (.8, .88, 1))
    d = Vector((6, 3.8, -4.6)).normalized(); l = D.lights.new('sol', 'SUN'); l.energy = 7 * LUZ; l.angle = .024; l.color = (1, .84, .64); o = D.objects.new('sol', l); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); o.parent = giro; col.objects.link(o)
    z = -d; x = Vector((0, 0, 1)).cross(z).normalized(); y = z.cross(x); c0 = Vector((0, .3, .35)) - d * 7 * f; neg = N('neg'); neg = neg.sal(principled(neg, 0, 1, (.02, .02, .02, 1)).outputs[0])
    for x0, x1, y0, y1 in ((-9, -2.1, -4, 9), (2.6, 9, -4, 9), (-2.2, 2.7, 5.2, 9), (-2.2, 2.7, 2.3, 2.46), (-2.2, 2.7, -4, -2), (.15, .33, -2.1, 5.3), (-2.2, 2.7, .42, .58)):
        q = malla('ventana', [c0 + (x * a + y * b) * f for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)], neg); q.visible_camera = False; q.visible_glossy = False; q.parent = giro
elif eid == 'taller':
    m = N('suelo'); plano(14, 14, m.sal(suelo_hormigon(m, (.27, .265, .255), .36)))
    m = N('pared'); co = m.n('Mapping', {'Vector': m.n('TexCoord').outputs['Object'], 'Rotation': (math.pi / 2, 0, 0)}).outputs[0]; c = rgb(color or '#5a5f63')
    b = m.n('TexBrick', {'Vector': co, 'Color1': c, 'Color2': tuple(q * .78 for q in c[:3]) + (1,), 'Mortar': tuple(q * .45 for q in c[:3]) + (1,), 'Scale': 1.15, 'Mortar Size': .012})
    sh = principled(m, 0, .62, b.outputs[0], Normal=m.n('Bump', {'Height': b.outputs[1], 'Strength': .5, 'Distance': -.02}).outputs[0]).outputs[0]
    malla('pared', [(-14, 4.2, 0), (14, 4.2, 0), (14, 4.2, 9), (-14, 4.2, 9)], [(0, 1, 2, 3)], m.sal(pared_fantasma(m, sh))); mundo((.6, .7, .9), .06)
    for i, xx in enumerate((-2.4, 0, 2.4)): area((xx, .2, 3.5), (xx, .2, 0), .16, 4.6, 125, (.9, .96, 1), True)
    area((-4.5, 2.8, 1.8), (0, 0, .5), 1, 1.6, 150, (1, .62, .3)); area((3.6, -3.4, 2.2), (0, 0, .4), 1.6, 1.6, 110, (.85, .92, 1)); tiras(40)
elif eid in ('dia', 'atardecer'):
    m = N('suelo'); plano(900, 900, m.sal(asfalto(m, .5 if eid == 'atardecer' else 0))); e = float(ENT.get('sol') if ENT.get('sol') is not None else 42 if eid == 'dia' else 7); cielo(e, .6 if e > 15 else 1.2, .095 + .205 * max(0, min(1, (25 - e) / 18)), ENT.get('nubes') or 0)
elif eid == 'nieve':
    m = N('suelo'); plano(900, 900, m.sal(principled(m, 0, .55, rgb('#eef3fa'), **{**grano_nieve(m, m.n('TexCoord').outputs['Object'])}).outputs[0])); e = float(ENT.get('sol') if ENT.get('sol') is not None else 24); cielo(e, .6 if e > 15 else 1.2, .07 + .15 * max(0, min(1, (25 - e) / 18)), ENT.get('nubes') if ENT.get('nubes') is not None else .4, 1800, .35)
else:  # recorte: fondo transparente con sombra
    sc.render.film_transparent = True; mundo((.8, .86, 1), .5)
    if ENT.get('sombra', True): m = N('s'); plano(30, 30, m.sal(principled(m, 0, .6, (.8, .8, .8, 1)).outputs[0])).is_shadow_catcher = True
    area((-3.2, -2.6, 3.6), (0, 0, .4), 2.6, 2.6, 190, (1, .97, .93)); area((3.6, -1.2, 2.4), (0, 0, .4), 1.2, 3, 80, (.9, .95, 1)); area((.6, 3.2, 3.4), (0, 0, .5), 3, 1, 130); tiras(34)
giro.rotation_euler[2] = G

# ------------------------------------------------------------ modelos y luces propias
OBJ = {}; plantilla = {}; ANC = {}; MOV = {m['id']: m for m in E.get('movs') or []}
C3 = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # de three.js a Blender


def rigida(p, q, c):  # gira alrededor de c y luego desplaza; en metros del modelo y ejes de three.js
    return Matrix.Translation(Vector(p) + Vector(c)) @ Quaternion((q[3], *q[:3])).to_matrix().to_4x4() @ Matrix.Translation(-Vector(c))


def pose_mov(m, t):  # igual que poseMov() en app.js
    t -= m.get('espera') or 0; Z = {'pos': [0, 0, 0], 'rot': [0, 0, 0, 1]}
    if m['tipo'] == 'giro':
        a = 2 * math.pi * max(0, t) / m['vuelta'] * (-1 if m.get('sentido') == -1 else 1); q = Quaternion(Vector(m['eje']).normalized(), a); return Z['pos'], [q.x, q.y, q.z, q.w]
    K = m.get('claves') or [Z]
    if len(K) < 2 or t <= 0: return K[0]['pos'], K[0]['rot']
    D = [max(.001, k.get('seg') or 1) for k in K[1:]]; T = sum(D); rep = m.get('rep', 'vaiven')
    if rep == 'una': t = min(t, T)
    elif rep == 'vaiven': t %= 2 * T; t = 2 * T - t if t > T else t
    else: D.append(max(.001, K[0].get('seg') or D[-1])); K = [*K, K[0]]; t %= T + D[-1]
    i = 0
    while i < len(D) - 1 and t > D[i]: t -= D[i]; i += 1
    u = min(1, t / D[i]); u = u * u * (3 - 2 * u) if m.get('suave', True) else u; a, b = K[i], K[i + 1]; q = Quaternion((a['rot'][3], *a['rot'][:3])).slerp(Quaternion((b['rot'][3], *b['rot'][:3])), u)
    return [x + (y - x) * u for x, y in zip(a['pos'], b['pos'])], [q.x, q.y, q.z, q.w]


def matriz_mov(i, t, visto=()):  # la suya, montada en la del movimiento con el que va
    m = MOV.get(i)
    if not m or i in visto: return Matrix.Identity(4)
    return matriz_mov(m.get('con'), t, (*visto, i)) @ rigida(*pose_mov(m, t), m.get('piv') or [0, 0, 0])


def pon_movs(t, fr=None):
    for a, i, fija in ANC.values():
        if fr is not None and fr > 1 and not i: continue
        p, q, _ = (C3 @ matriz_mov(i, t) @ fija @ C3.inverted()).decompose(); a.location = p; a.rotation_quaternion = q if q.dot(a.rotation_quaternion) >= 0 else -q
        if fr is not None: a.keyframe_insert('location', frame=fr); a.keyframe_insert('rotation_quaternion', frame=fr)


def ancla_de(o, n, raiz):  # las piezas que se mueven cuelgan de un ancla propia, que tambien lleva sus texturas
    i = next((m['id'] for m in MOV.values() if m['objeto'] == o['id'] and (m['piezas'] == '*' or n in m['piezas'])), None); f = (o.get('piezas') or {}).get(n)
    if not i and not f: return raiz
    k = (o['id'], i, n if f else '')
    if k not in ANC: a = D.objects.new('anc', None); col.objects.link(a); a.parent = raiz; a.rotation_mode = 'QUATERNION'; ANC[k] = (a, i, rigida(f['pos'], f['rot'], f['piv']) if f else Matrix.Identity(4))
    return ANC[k][0]


FONDO = D.collections.new('fondo_luces')
for q in D.objects:
    if q.type == 'MESH': FONDO.objects.link(q)
for q in FONDO.collection_objects: q.light_linking.link_state = 'EXCLUDE'  # paredes y ventanas no tapan el sol que ponga el


def luz_propia(o):  # apunta hacia -Y de three.js, que en Blender es el -Z de las luces
    g = o['luz']; sol = g['tipo'] == 'directa'; s = g.get('suave', .3); l = D.lights.new('mia', 'SUN' if sol else 'AREA'); l.color = rgb(g['color'])[:3]
    if sol: l.energy = 4 * g['fuerza']; l.angle = math.radians(.5 + 25 * s * s)
    else: l.shape = 'DISK'; l.size = .15 + 3 * s; l.energy = 90 * g['fuerza']
    q = D.objects.new('mia_' + o['id'], l); col.objects.link(q); q.rotation_mode = 'QUATERNION'; q.visible_camera = False
    if sol: q.light_linking.blocker_collection = FONDO
    return q


for o in E['objetos']:
    if o.get('visible') is False: continue
    if o.get('luz'): OBJ[o['id']] = luz_propia(o); continue
    raiz = D.objects.new('obj_' + o['id'], None); col.objects.link(raiz); raiz.rotation_mode = 'QUATERNION'
    if o['modelo'] not in plantilla:
        antes = set(D.objects); bpy.ops.import_scene.gltf(filepath=f"{RAIZ}/modelos/{o['modelo']}.glb"); nuevos = [q for q in D.objects if q not in antes]
        bpy.context.view_layer.update(); plantilla[o['modelo']] = [(q.name.split('.')[0], q.data, q.matrix_world.copy(), [s.material for s in q.material_slots]) for q in nuevos if q.type == 'MESH']
        for q in nuevos: D.objects.remove(q)
    esc = sum(o['esc']) / 3; mats = o.get('mat', {})
    for n, me, mw, ms in plantilla[o['modelo']]:
        q = D.objects.new(n, me); col.objects.link(q); anc = ancla_de(o, n, raiz); q.parent = anc; q.matrix_local = mw; d = mats.get(n) or mats.get('*')
        if d and d['tipo'] == 'oculto': q.hide_render = True
        elif d and d['tipo'] == 'original' and d.get('img'):
            if not me.materials: me.materials.append(None)
            for i, s in enumerate(q.material_slots): s.link = 'OBJECT'; s.material = original_con_pegatina(me.materials[i], d, anc)
        elif d and d['tipo'] != 'original':
            if not me.materials: me.materials.append(None)
            for i in range(len(q.material_slots)): q.material_slots[i].link = 'OBJECT'; q.material_slots[i].material = material(d, anc, esc)
    OBJ[o['id']] = raiz

# ------------------------------------------------------------ camara y animacion
cd = D.cameras.new('cam'); cam = D.objects.new('cam', cd); col.objects.link(cam); sc.camera = cam; cam.rotation_mode = 'QUATERNION'; cd.sensor_width = 36; cd.sensor_height = 36; cd.clip_start = .005; cd.clip_end = 5000


def pon_cam(c, fr=None):
    p, a = V(c['pos']), V(c['mira']); cam.location = p; q = (a - p).to_track_quat('-Z', 'Y'); cam.rotation_quaternion = q if q.dot(cam.rotation_quaternion) >= 0 else -q; cd.lens = c.get('lente', 50)
    b = c.get('desenfoque', 0); cd.dof.use_dof = b > .01
    if b > .01:
        cd.dof.focus_distance = (V(c.get('foco') or c['mira']) - p).length; cd.dof.aperture_blades = 8; cd.dof.aperture_fstop = cd.lens / 1000 / (2 * .02 * b * cd.dof.focus_distance)
    if fr is not None:
        for r in ('location', 'rotation_quaternion'): cam.keyframe_insert(r, frame=fr)
        cd.keyframe_insert('lens', frame=fr)
        if b > .01: cd.dof.keyframe_insert('focus_distance', frame=fr); cd.dof.keyframe_insert('aperture_fstop', frame=fr)


def pon_obj(i, p, fr=None):
    o = OBJ.get(i)
    if not o: return
    o.location = V(p['pos']); q = Q(p['rot']); o.rotation_quaternion = q if q.dot(o.rotation_quaternion) >= 0 else -q; e = p['esc']; o.scale = (e[0], e[2], e[1])
    if fr is not None:
        for r in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(r, frame=fr)


def hermite(ts, P, t):  # pasa por todas las claves con velocidad continua; arranca y frena suave
    n = len(ts); i = max(0, min(n - 2, next((j - 1 for j in range(1, n) if t <= ts[j]), n - 2))); h = ts[i + 1] - ts[i]; u = max(0, min(1, (t - ts[i]) / h))
    m = lambda j: [0] * len(P[0]) if j in (0, n - 1) else [(b - a) / (ts[j + 1] - ts[j - 1]) for a, b in zip(P[j - 1], P[j + 1])]
    a, b, ma, mb = P[i], P[i + 1], m(i), m(i + 1); u2, u3 = u * u, u * u * u
    return [(2 * u3 - 3 * u2 + 1) * a[k] + (u3 - 2 * u2 + u) * h * ma[k] + (3 * u2 - 2 * u3) * b[k] + (u3 - u2) * h * mb[k] for k in range(len(a))]


base = {o['id']: o for o in E['objetos']}
for i, o in base.items(): pon_obj(i, o)
pon_cam(E['camara']); pon_movs(E.get('instante') or 0); total = 1; video = S['tipo'] == 'video'
if video:
    fps = S.get('fps', 24); K = S.get('claves', []); claves = S.get('modo') == 'claves' and len(K) > 1
    if claves:
        ts = [0]
        for k in K[1:]: ts.append(ts[-1] + max(.1, k.get('seg', 3)))
        dur = ts[-1]
    else: dur = S.get('seg', 8)
    total = max(2, round(dur * fps)); lista = lambda f: [f(k) for k in K]
    if claves:
        rots = {}
        for i in base:
            r = []
            for k in K:
                q = list(k['objetos'].get(i, base[i])['rot']); r.append([-x for x in q] if r and sum(a * b for a, b in zip(r[-1], q)) < 0 else q)
            rots[i] = r
    for f in range(total):
        ANC and pon_movs(f / fps, f + 1)
        if S.get('modo') == 'quieta': continue
        if claves:
            t = dur * f / (total - 1); H = lambda P: hermite(ts, P, t); c = {'pos': H(lista(lambda k: k['camara']['pos'])), 'mira': H(lista(lambda k: k['camara']['mira']))}
            for n in ('lente', 'desenfoque'): c[n] = H(lista(lambda k: [k['camara'].get(n, 50 if n == 'lente' else 0)]))[0]
            if all(k['camara'].get('foco') for k in K): c['foco'] = H(lista(lambda k: k['camara']['foco']))
            pon_cam(c, f + 1)
            for i in base: g = lambda n: H(lista(lambda k: k['objetos'].get(i, base[i])[n])); pon_obj(i, {'pos': g('pos'), 'rot': H(rots[i]), 'esc': g('esc')}, f + 1)
        else:
            a = 2 * math.pi * f / total * (-1 if S.get('sentido') == -1 else 1); c = dict(E['camara']); m = c['mira']; dx, dz = c['pos'][0] - m[0], c['pos'][2] - m[2]
            c['pos'] = [m[0] + dx * math.cos(a) + dz * math.sin(a), c['pos'][1], m[2] - dx * math.sin(a) + dz * math.cos(a)]; pon_cam(c, f + 1)
    for ac in D.actions:
        for fc in ac.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    sc.frame_start = 1; sc.frame_end = total; sc.render.fps = fps; sc.render.use_motion_blur = bool(S.get('estela')); sc.render.motion_blur_shutter = .5

# ------------------------------------------------------------ render
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; pr = bpy.context.preferences.addons['cycles'].preferences; usa = []
modo = os.environ.get('ESTUDIO_MODO')
for t in [modo] if modo else ['OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI']:  # el mejor que tenga este PC; OPTIX, HIP y METAL usan los nucleos RT si los hay
    try: pr.compute_device_type = t; pr.get_devices()
    except Exception: continue
    usa = [d for d in pr.devices if d.type == t]
    if usa and (modo or t != 'OPTIX' or 'RTX' in ' '.join(d.name for d in usa)): break  # medido: sin nucleos RT, CUDA va mejor que OPTIX
    usa = []
usa = [d for d in usa if not re.search(r'(Radeon(\(TM\))?|Vega \d+) Graphics|UHD|Iris', d.name)] or usa  # sin la integrada si hay otra
for d in pr.devices: d.use = d in usa
if t == 'HIP' and hasattr(pr, 'use_hiprt'): pr.use_hiprt = True
if t == 'METAL' and hasattr(pr, 'metalrt') and S['tipo'] == 'video' and S.get('estela'): pr.metalrt = 'OFF'  # medido en un M4: con estela, sus nucleos RT tardan el doble que sin ellos; sin estela, la mitad
gpu = bool(usa); disp = ' + '.join(sorted({d.name for d in usa})) if gpu else 'CPU'
cy.device = 'GPU' if gpu else 'CPU'; r.resolution_x = S['ancho']; r.resolution_y = S['alto']; r.resolution_percentage = 100; r.use_persistent_data = True
cy.max_bounces = 8; cy.diffuse_bounces = 3; cy.glossy_bounces = 5; cy.transmission_bounces = 8; cy.transparent_max_bounces = 8; cy.sample_clamp_indirect = 8; cy.blur_glossy = .6; cy.caustics_reflective = False; cy.caustics_refractive = False
cy.use_auto_tile = True; cy.tile_size = 2048; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_prefilter = 'FAST' if video else 'ACCURATE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_use_gpu = os.environ.get('ESTUDIO_OIDN', '1') == '1'
q = S.get('calidad', 'buena'); NM = {'borrador': (24, 48), 'buena': (72, 224), 'maxima': (192, 800)}[q][0 if video else 1]; cy.use_adaptive_sampling = True; cy.adaptive_threshold = {'borrador': .06, 'buena': .02, 'maxima': .008}[q]; cy.adaptive_min_samples = 16
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = ENT.get('exposicion', 0); r.use_file_extension = False
alfa = r.film_transparent; im = r.image_settings


def vista(ruta):  # copia ligera para ver en directo
    i = D.images.load(ruta); k = min(1, 1280 / max(i.size)); i.scale(max(1, int(i.size[0] * k)), max(1, int(i.size[1] * k))); i.file_format = 'JPEG' if not alfa else 'PNG'; i.filepath_raw = T + '/v.tmp'; i.save(quality=82) if not alfa else i.save(); os.replace(T + '/v.tmp', T + '/vista.img'); D.images.remove(i)


avisa(total=total, gpu=gpu, muestras=NM, disp=disp, modo=t if gpu else 'CPU')
if video:
    os.makedirs(T + '/f', exist_ok=True); im.file_format = 'PNG'; im.color_mode = 'RGBA' if alfa else 'RGB'; im.compression = 10; cy.samples = NM; cy.use_animated_seed = True
    for f in range(1, total + 1):
        p = f'{T}/f/{f:05d}.png'
        if os.path.exists(p): continue
        t0 = time.time(); sc.frame_set(f); r.filepath = p + '.tmp'; bpy.ops.render.render(write_still=True); os.replace(p + '.tmp', p); vista(p); avisa(hecho=f, seg=time.time() - t0)
else:
    im.file_format = 'PNG'; im.color_mode = 'RGBA' if alfa else 'RGB'; im.color_depth = '8'; pasos = [n for n in (NM // 16, NM // 4) if n >= 4] + [NM]; suma = sum(pasos); va = 0
    for n in pasos:
        cy.samples = n; r.filepath = T + '/r.tmp'; avisa(paso=n, desde=va / suma, hasta=(va + n) / suma); bpy.ops.render.render(write_still=True); va += n; vista(T + '/r.tmp')
        if n == NM: os.replace(T + '/r.tmp', T + '/final.png')
avisa(fin=True)
