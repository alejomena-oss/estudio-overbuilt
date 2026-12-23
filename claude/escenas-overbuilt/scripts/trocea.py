"""Saca cada pieza de un modelo a su archivo, para moverlas por separado, y dice la «pos» que las deja montadas.
  python trocea.py modelo.glb carpeta/        necesita: pip install trimesh numpy networkx lxml scipy   (STEP: además cadquery-ocp)
Imprime los objetos listos para pegar en escena.json. La unidad es el conjunto entero: su lado mayor mide 1."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mallas import abre, base, glb
if len(sys.argv) != 3: sys.exit(__doc__)
L = abre(open(sys.argv[1], 'rb').read(), sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True)
if len(L) == 1: L = sorted(L[0].split(only_watertight=False), key=lambda m: -m.area) if L[0].body_count > 1 else L
o, d = base(L); k = 1 / max(d); O = []
for i, m in enumerate(L):
    b, t = base([m]); n = re.sub(r'[^\w-]+', '-', m.metadata.get('nombre', '')).strip('-').lower()[:30] or 'pieza'; f = f'{i:02d}-{n}.glb'; open(os.path.join(sys.argv[2], f), 'wb').write(glb([m])[0])
    O.append({'id': f'p{i:02d}', 'nombre': n, 'modelo': f, 'pos': [round(float(x), 5) for x in (b - o) * k]}); print(f'{f}: {" x ".join(f"{x * 1000:.1f}" for x in t)} mm', file=sys.stderr)
print(json.dumps({'k': round(float(k), 6), 'objetos': O}, ensure_ascii=False, indent=1)); print(f'{len(L)} piezas. Deja la «k»: sin ella, la primera pieza mediría 1 y las posiciones no cuadrarían.', file=sys.stderr)
