"""Convierte un STEP y dice qué librerías ha necesitado; monta.py quita el resto de vtk, que son 300 MB."""
import os, sys
sys.path.insert(0, sys.argv[1]); sys.path.insert(1, sys.argv[2]); os.environ['ESTUDIO_PY'] = sys.argv[1]
import estudio as ES, shutil
c = ES.TM + '/x'; os.makedirs(c); shutil.copy(sys.argv[3], c + '/p00000'); ES.main(['convierte', 'tmp/x']); assert os.path.getsize(c + '/s.glb') > 500
if len(sys.argv) > 4:
    if os.name == 'nt': import psutil; L = [m.path for m in psutil.Process().memory_maps()]
    else: L = [l.split()[-1] for l in open('/proc/self/maps')] if sys.platform == 'linux' else []
    open(sys.argv[4], 'w', encoding='utf-8').write('\n'.join(sorted({os.path.basename(p).lower() for p in L})))
print('STEP bien')
