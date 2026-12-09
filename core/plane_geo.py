# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Plano nuevo desde aristas o desde un vértice. USA BLENDER para elegir; el cálculo es matemática pura.

Regla única para los dos botones: la geometría de referencia son las CARAS que tocan lo elegido (las de las aristas de
Pick Edge, o las que rodean el vértice de Pick Vertex). El plano se inclina 45 grados respecto a todas ellas; si no
todas pueden, se busca el equilibrio (mínimo error de 45 grados). En la arista de un cubo sale el plano que reparte
45 / 45 entre sus dos caras; en el vértice de una esfera, un plano a 45 grados de la superficie. Con infinitas
soluciones (un cono) se parte de la que mira a la cámara y Shift + rueda gira el plano. Sin caras (malla de solo
aristas) se usan las propias aristas contra el plano."""

from __future__ import annotations

import math

from mathutils import Vector

try:
    import numpy as np
except ImportError:                                  # Blender trae numpy; sin él simplemente no se elige nada
    np = None

from . import edit_geo
from .plane import Plane

PICK_PX = 14.0
MAX_VERTS = 400_000


def toward_camera(rv3d, p):
    """Vector unitario desde el punto p hacia el ojo de la vista."""
    inv = rv3d.view_matrix.inverted()
    v = (inv.translation - p) if rv3d.is_perspective else inv.col[2].to_3d()
    return v.normalized() if v.length > 1e-12 else Vector((0, 0, 1))


def _axes_for_normal(n):
    """Dos ejes dentro del plano de normal n (u lo más parecido al eje X del mundo)."""
    u = Vector((1, 0, 0)) - n * n.x
    if u.length < 1e-3:
        u = Vector((0, 1, 0)) - n * n.y
    u.normalize()
    return u, n.cross(u)


def _upright_axes(n):
    """Ejes del plano con la 'v' apuntando hacia arriba (Z del mundo) cuando se puede: el sketch sale derecho."""
    up = Vector((0, 0, 1))
    v = up - n * n.z
    if v.length < 1e-3:                               # plano horizontal: v hacia Y
        v = Vector((0, 1, 0)) - n * n.y
    v.normalize()
    return v.cross(n), v


def quad(plane, half):
    return [plane.to_world(q) for q in ((-half, -half), (half, -half), (half, half), (-half, half))]


def _screen(region, rv3d, world):
    """Píxeles (n,2) y visibilidad (n,) de puntos del mundo (n,3)."""
    m = np.array(rv3d.perspective_matrix, dtype=np.float64)
    h = np.hstack([world, np.ones((len(world), 1))]) @ m.T
    w = h[:, 3]
    ok = w > 1e-9
    w = np.where(ok, w, 1.0)
    px = np.stack([(h[:, 0] / w * 0.5 + 0.5) * region.width, (h[:, 1] / w * 0.5 + 0.5) * region.height], axis=1)
    return px, ok


def _object_data(context, ob):
    """Vértices en el mundo (n,3) y aristas (m,2) del objeto evaluado, o None."""
    try:
        me, mwm = edit_geo.mesh_data(context, ob)
        n, k = len(me.vertices), len(me.edges)
        if n == 0 or n > MAX_VERTS:
            return None
        co = np.empty(n * 3, dtype=np.float64)
        me.vertices.foreach_get("co", co)
        ed = np.empty(k * 2, dtype=np.int64)
        me.edges.foreach_get("vertices", ed)
        mw = np.array(mwm, dtype=np.float64)
        world = co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3]
        return world, ed.reshape(k, 2)
    except (RuntimeError, ReferenceError, AttributeError, TypeError, ValueError):
        return None


def is_visible(context, rv3d, p):
    """¿El punto p se ve desde la cámara (no lo tapa otra parte de la malla)? Así en una esfera no se eligen los de atrás."""
    try:
        toward = toward_camera(rv3d, p)
        if rv3d.is_perspective:
            dist = (rv3d.view_matrix.inverted().translation - p).length
        else:
            dist = max(rv3d.view_distance, 1.0) * 20.0
        eps = max(dist * 2e-4, 1e-5)
        hit = edit_geo.ray_cast(context, p + toward * eps, toward, distance=max(dist - eps, eps))
        return not hit[0]
    except (RuntimeError, ReferenceError, TypeError, ValueError, AttributeError):
        return True


def _candidates(mode, world, edges, px, vis, mv, ob):
    """Los pocos elementos de este objeto más cercanos al ratón: [(distancia en píxeles, tipo, objeto, mundo, aristas, i)]."""
    if mode == 'VERT':
        d = np.hypot(px[:, 0] - mv[0], px[:, 1] - mv[1])
        d[~vis] = 1e12
    elif len(edges):
        a, b = px[edges[:, 0]], px[edges[:, 1]]
        ab = b - a
        l2 = np.maximum((ab ** 2).sum(axis=1), 1e-12)
        t = np.clip(((mv - a) * ab).sum(axis=1) / l2, 0.0, 1.0)
        c = a + ab * t[:, None]
        d = np.hypot(c[:, 0] - mv[0], c[:, 1] - mv[1])
        d[~(vis[edges[:, 0]] & vis[edges[:, 1]])] = 1e12
    else:
        return []
    k = min(8, len(d))
    idx = np.argpartition(d, k - 1)[:k]
    return [(float(d[i]), mode, ob, world, edges, int(i)) for i in idx if d[i] < PICK_PX]


def adjacent_normals(context, ob, kind, index):
    """Normales (mundo, unitarias) de las caras que tocan la arista o el vértice elegido: la geometría de referencia
    contra la que el plano se inclina 45 grados. Lista vacía si no se pueden leer (malla sin caras)."""
    try:
        me, _mwm = edit_geo.mesh_data(context, ob)
        nf = len(me.polygons)
        if nf == 0:
            return []
        start, total = np.empty(nf, dtype=np.int64), np.empty(nf, dtype=np.int64)
        me.polygons.foreach_get("loop_start", start)
        me.polygons.foreach_get("loop_total", total)
        nl = len(me.loops)
        key = np.empty(nl, dtype=np.int64)
        me.loops.foreach_get("edge_index" if kind == "EDGE" else "vertex_index", key)
        faces = np.unique(np.repeat(np.arange(nf), total)[key == index])
        if len(faces) == 0:
            return []
        fn = np.empty(nf * 3, dtype=np.float64)
        me.polygons.foreach_get("normal", fn)
        fn = fn.reshape(nf, 3)[faces]
        mw = np.array(ob.matrix_world, dtype=np.float64)[:3, :3]
        w = fn @ np.linalg.inv(mw)                     # (M^-1)^T aplicada a la normal
        w /= np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-12)
        return [Vector(v) for v in w]
    except (RuntimeError, ReferenceError, AttributeError, TypeError, ValueError, np.linalg.LinAlgError):
        return []


def pick(context, region, rv3d, mouse, mode):
    """Arista ('EDGE') o vértice ('VERT') más cercano al ratón en pantalla y que se vea (no tapado).
    Devuelve {'kind','ob','a','b'} o {'kind','ob','p','dirs','reach'} (todo en el mundo), o None. Nunca lanza."""
    if np is None:
        return None
    mv = np.array(mouse, dtype=np.float64)
    cands = []
    for ob in context.visible_objects:
        if ob.type != 'MESH':
            continue
        data = _object_data(context, ob)
        if data is None:
            continue
        world, edges = data
        px, vis = _screen(region, rv3d, world)
        cands += _candidates(mode, world, edges, px, vis, mv, ob)
    for _d, kind, ob, world, edges, i in sorted(cands, key=lambda c: c[0]):
        if kind == "EDGE":
            a, b = Vector(world[edges[i, 0]]), Vector(world[edges[i, 1]])
            if is_visible(context, rv3d, (a + b) / 2) or is_visible(context, rv3d, a) or is_visible(context, rv3d, b):
                return {"kind": "EDGE", "ob": ob, "a": a, "b": b, "norms": adjacent_normals(context, ob, "EDGE", int(i))}
            continue
        p = Vector(world[i])
        if not is_visible(context, rv3d, p):
            continue
        dirs, reach = [], 0.0
        for e in edges[(edges[:, 0] == i) | (edges[:, 1] == i)]:
            o = int(e[1] if e[0] == i else e[0])
            d = Vector(world[o]) - p
            if d.length > 1e-9:
                dirs.append(d.normalized())
                reach = max(reach, d.length)
        return {"kind": "VERT", "ob": ob, "p": p, "dirs": dirs, "reach": reach or 1.0,
                "norms": adjacent_normals(context, ob, "VERT", int(i))}
    return None



TARGET = math.sin(math.radians(45.0))        # una arista a 45 grados del plano cumple |arista . normal| = sin 45
CONE_STEPS = 12                              # soluciones del cono (una sola arista): una cada 30 grados
_SPHERE = None


def _sphere_samples(n=1600):
    """Direcciones repartidas por la esfera (espiral de Fibonacci)."""
    global _SPHERE
    if _SPHERE is None:
        i = np.arange(n) + 0.5
        phi = np.arccos(1 - 2 * i / n)
        th = math.pi * (1 + 5 ** 0.5) * i
        _SPHERE = np.stack([np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)], axis=1)
    return _SPHERE


def _cost(d, n):
    """Error de 45 grados de las direcciones d (k,3) para uno o varios normales n (m,3): vector (m,)."""
    return ((np.abs(d @ n.T) - TARGET) ** 2).sum(axis=0)


def _refine(d, n, iters=40):
    """Gauss-Newton sobre la esfera: acerca la normal n al equilibrio de 45 grados."""
    for _ in range(iters):
        dn = d @ n
        r = np.abs(dn) - TARGET
        j = np.sign(dn)[:, None] * d
        j = j - np.outer(j @ n, n)                    # solo movimientos perpendiculares a n
        step = -np.linalg.pinv(j, rcond=1e-6) @ r
        n2 = n + step
        n2 /= max(np.linalg.norm(n2), 1e-12)
        if np.linalg.norm(n2 - n) < 1e-10:
            n = n2
            break
        n = n2
    return n


def solve_normals(dirs, toward):
    """Normales candidatas (np (3,)) ordenadas de mejor a peor, orientadas hacia la cámara.
    dirs: direcciones unitarias de las aristas; toward: vector hacia la cámara."""
    d = np.array([[v[0], v[1], v[2]] for v in dirs], dtype=np.float64)
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    t = np.array([toward[0], toward[1], toward[2]], dtype=np.float64)
    keep = []                                         # aristas paralelas cuentan una sola vez
    for v in d:
        if not any(abs(v @ w) > 1 - 1e-6 for w in keep):
            keep.append(v)
    d = np.array(keep)
    if len(d) > 1:                                    # casi paralelas (vértice de una esfera): cuentan como una sola
        mean = d[0] * 0 + sum(v * (1.0 if v @ d[0] >= 0 else -1.0) for v in d)
        mean /= max(np.linalg.norm(mean), 1e-12)
        if all(abs(v @ mean) > 0.966 for v in d):
            d = np.array([mean])
    if len(d) == 1:                                   # una referencia: cono de soluciones, la primera mira a la cámara
        u = d[0]
        r = t - u * (u @ t)
        if np.linalg.norm(r) < 1e-4:
            r = np.cross(u, [1.0, 0.0, 0.0] if abs(u[0]) < 0.9 else [0.0, 1.0, 0.0])
        r /= np.linalg.norm(r)
        w = np.cross(u, r)
        c = math.cos(math.radians(45.0))
        out = []
        for k in range(CONE_STEPS):
            a = 2 * math.pi * k / CONE_STEPS
            n = TARGET * u + c * (r * math.cos(a) + w * math.sin(a))
            out.append(n if n @ t >= 0 else -n)
        return out
    pool = _sphere_samples()
    best = pool[np.argsort(_cost(d, pool))[:40]]
    sols = []
    for n0 in best:
        n = _refine(d, n0.copy())
        if n @ t < 0:
            n = -n
        if not any(abs(n @ m) > 0.995 for m, _c in sols):
            sols.append((n, float(_cost(d, n[None, :])[0])))
    sols = sorted(sols, key=lambda mc: mc[1] + 1e-4 * (1 - mc[0] @ t))
    return [m for m, _c in sols]


def _edge_origin(edges):
    """Dónde va el plano: el vértice común de todas las aristas (abanico), o el centro de sus vértices."""
    if len(edges) == 1:                               # una sola arista: su punto medio, como en una cara
        return (edges[0]["a"] + edges[0]["b"]) * 0.5
    ends = [e["a"] for e in edges] + [e["b"] for e in edges]
    for cand in ends:
        if all((cand - e["a"]).length < 1e-6 or (cand - e["b"]).length < 1e-6 for e in edges):
            return cand.copy()
    uniq = []
    for p in ends:
        if not any((p - q).length < 1e-9 for q in uniq):
            uniq.append(p)
    return sum(uniq, Vector()) / len(uniq)


def build(kind, items, rv3d, spin=0, rigid=False):
    """Plano, marcas y medio tamaño del recuadro, o None.
    kind 'EDGE': items = aristas elegidas {'a','b'}. kind 'VERT': items = [vértice] con sus aristas ('dirs')."""
    if not items:
        return None
    seen = max(getattr(rv3d, "view_distance", 0.0), 1e-6) * 0.14      # tamaño mínimo: siempre se ve
    if kind == 'EDGE':
        origin = (items[0]["a"] + items[0]["b"]) * 0.5 if rigid else _edge_origin(items)   # rígido: centro de la arista
        dirs = [(e["b"] - e["a"]) for e in items if (e["b"] - e["a"]).length > 1e-12]
        faces = [n for e in items for n in e.get("norms", [])]
        reach = max([(origin - q).length for e in items for q in (e["a"], e["b"])] + [1e-6])
        pts = [e["a"] for e in items] + [e["b"] for e in items]
    else:
        v = items[0]
        origin, dirs, reach, pts = v["p"], list(v["dirs"]), v["reach"], [v["p"]]
        faces = list(v.get("norms", []))
    if rigid and faces:
        # Rígido: no depende de la cámara. Normal = promedio de las normales de las caras vecinas (sus propias normales),
        # así forma el mismo ángulo con todas (45° exactos en la arista de un cubo). Shift + rueda: lado contrario.
        n = Vector()
        for f in faces:
            n += Vector(f).normalized()
        if n.length > 1e-6:
            n.normalize()
            if spin % 2:
                n = -n
            u, vv = _upright_axes(n)
            marks = [("origin", origin.copy())] + [("vertex", q.copy()) for q in pts]
            return Plane(origin, u, vv), marks, max(reach * 1.2, seen, 1e-6)
    if kind == 'EDGE' and not rigid and len(items) == 1 and len(dirs) == 1:
        # Una sola arista: el plano normal, que contiene la arista y mira hacia la cámara (sin 45°).
        d = dirs[0].normalized()
        cam = Vector(toward_camera(rv3d, origin))
        n = cam - d * cam.dot(d)
        if n.length > 1e-6:
            n.normalize()
            u, vv = _upright_axes(n)
            marks = [("origin", origin.copy())] + [("vertex", q.copy()) for q in pts]
            return Plane(origin, u, vv), marks, max(reach * 1.2, seen, 1e-6)
    refs = faces or dirs                              # primero las caras vecinas; sin caras, las propias aristas
    if not refs:
        return None
    sols = solve_normals(refs, toward_camera(rv3d, origin))
    n = Vector(sols[spin % len(sols)])
    u, vv = _upright_axes(n)
    marks = [("origin", origin.copy())] + [("vertex", q.copy()) for q in pts]
    return Plane(origin, u, vv), marks, max(reach * 1.2, seen, 1e-6)
