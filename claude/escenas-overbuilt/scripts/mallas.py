"""Abre un modelo igual que lo hace el programa al importarlo: en metros, Y arriba, centrado y apoyado en el suelo, mallas p0, p1…"""
import io, os, tempfile
import numpy as np, trimesh


def step(datos):
    from OCP.STEPControl import STEPControl_Reader
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.StlAPI import StlAPI_Writer
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID
    d = tempfile.mkdtemp(); open(d + '/a.step', 'wb').write(datos); r = STEPControl_Reader(); r.ReadFile(d + '/a.step'); r.TransferRoots(); s = r.OneShape(); L = []; e = TopExp_Explorer(s, TopAbs_SOLID)
    while e.More(): L.append(e.Current()); e.Next()
    M = []
    for n, q in enumerate(L or [s]): BRepMesh_IncrementalMesh(q, .1, False, .3, True); w = StlAPI_Writer(); w.Write(q, f'{d}/{n}.stl'); M.append(trimesh.load(f'{d}/{n}.stl', force='mesh'))
    return M


def abre(datos, nombre):
    """Lista de mallas ya en metros y con Y arriba, en su sitio original."""
    x = nombre.lower().rsplit('.', 1)[-1]
    if x in ('step', 'stp'): L = step(datos)
    else:
        s = trimesh.load(io.BytesIO(datos), file_type=x); s = s if isinstance(s, trimesh.Scene) else trimesh.Scene(s); L = []
        for n in s.graph.nodes_geometry:
            T, g = s.graph[n]; m = s.geometry[g].copy()
            if isinstance(m, trimesh.Trimesh): m.apply_transform(T); m.metadata['nombre'] = str(n); L.append(m)
    if not L: raise ValueError(f'{nombre} no tiene ninguna malla')
    if x != 'glb':  # milímetros y Z arriba
        for m in L: m.apply_transform(np.array([[.001, 0, 0, 0], [0, 0, .001, 0], [0, -.001, 0, 0], [0, 0, 0, 1.]]))
    return L


def base(L):  # centro de la base, y tamaño
    b = np.array([m.bounds for m in L]); a, c = b[:, 0].min(0), b[:, 1].max(0); return np.array([(a[0] + c[0]) / 2, a[1], (a[2] + c[2]) / 2]), c - a


def glb(L):
    o, d = base(L); s = trimesh.Scene()
    for i, m in enumerate(L): m = m.copy(); m.apply_translation(-o); m.vertex_normals; s.add_geometry(m, node_name=f'p{i}', geom_name=f'p{i}')
    return s.export(file_type='glb', include_normals=True), d
