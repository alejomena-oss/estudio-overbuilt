"""Lo que abre el icono. Copia el programa a la carpeta de datos (o lo pone al día si el instalado es más nuevo) y lo lanza desde allí."""
import json, os, re, runpy, shutil, sys, traceback
A = os.path.dirname(os.path.abspath(__file__)); N = 'Estudio Overbuilt'; WIN = os.name == 'nt'
D = os.environ.get('ESTUDIO_DATOS') or (os.path.join(os.environ['LOCALAPPDATA'], 'EstudioOverbuiltApp') if WIN else os.path.expanduser('~/Library/Application Support/EstudioOverbuilt' if sys.platform == 'darwin' else '~/.local/share/estudio-overbuilt-app'))


def num(p):
    try: return [int(x) for x in re.findall(r'\d+', json.load(open(p + '/web/version.json', encoding='utf-8'))['num'])]
    except Exception: return []
def avisa(t):
    if 'ESTUDIO_SIN_VENTANA' in os.environ: return
    if WIN: import ctypes; ctypes.windll.user32.MessageBoxW(0, t, N, 0x10)
    elif sys.platform == 'darwin': import subprocess; subprocess.run(['osascript', '-e', 'on run a', '-e', f'display alert "{N}" message (item 1 of a)', '-e', 'end run', t])


try:
    os.makedirs(D, exist_ok=True); D = os.path.realpath(D)
    if sys.stdout is None or WIN: sys.stdout = sys.stderr = open(D + '/arranque.log', 'w', encoding='utf-8', buffering=1)
    P = A + '/programa'
    if num(P) > num(D) or not os.path.exists(D + '/app.py'): shutil.copytree(P, D, dirs_exist_ok=True)
    os.environ['ESTUDIO_PY'] = A + '/py'; sys.path.insert(0, D); sys.argv = [D + '/app.py']; runpy.run_path(D + '/app.py', run_name='__main__')
except SystemExit: raise
except BaseException as x: traceback.print_exc(); avisa(str(x)); sys.exit(1)
