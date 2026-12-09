# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Topología limpia en quads: anillos cosidos vértice con vértice y conexión de esquinas, sin vértices de más. USA BLENDER."""

from __future__ import annotations

import bmesh
import math
from mathutils import Vector, geometry


def edge_between(bm, a, b):
    """Arista entre dos vértices (None si ya existía)."""
    try:
        return bm.edges.new((a, b))
    except ValueError:                       # la arista ya existía
        return bm.edges.get((a, b))


def plane_basis(n):
    """Dos ejes perpendiculares dentro de un plano."""
    n = Vector(n).normalized()
    a = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
    u = (a - n * a.dot(n)).normalized()
    return u, n.cross(u)


def area2(vs, u, v):
    pts = [(c.co.dot(u), c.co.dot(v)) for c in vs]
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def ccw_ring(vs, n):
    """El anillo recorrido en sentido antihorario respecto a la normal n."""
    u, v = plane_basis(n)
    return list(vs) if area2(vs, u, v) >= 0 else list(reversed(vs))


def make_face(bm, vs):
    """Crea una cara si todavía no existe."""
    if len(set(vs)) < 3:
        return None
    try:
        return bm.faces.new(vs)
    except ValueError:                        # esa cara ya existe
        return None


def stitch_rings(bm, A, B, n, center=None):
    """Cose dos anillos concéntricos con quads (y triángulos solo donde los conteos no coinciden).
    No crea vértices nuevos: cada quad une dos vértices de A con dos de B. center: punto desde el que se miden los
    ángulos (por defecto el centro de A; en un trozo de región conviene el centro del hueco)."""
    u, v = plane_basis(n)
    g = center if center is not None else sum((x.co for x in A), Vector()) / len(A)
    ang = lambda c: math.atan2((c.co - g).dot(v), (c.co - g).dot(u))
    a, b = len(A), len(B)
    rel = lambda c: (ang(c) - ang(A[0])) % (2 * math.pi)
    j0 = min(range(b), key=lambda j: min(rel(B[j]), 2 * math.pi - rel(B[j])))
    B = [B[(j0 + k) % b] for k in range(b)]
    fa = [rel(x) for x in A] + [2 * math.pi]
    base = rel(B[0])
    fb = [(rel(x) - base) % (2 * math.pi) for x in B] + [2 * math.pi]
    tol = 0.35 * 2 * math.pi / max(a, b)
    out, ia, ib = [], 0, 0
    while ia < a or ib < b:
        na = fa[ia + 1] if ia < a else 99.0
        nb = fb[ib + 1] if ib < b else 99.0
        A0, A1, B0, B1 = A[ia % a], A[(ia + 1) % a], B[ib % b], B[(ib + 1) % b]
        if ia < a and ib < b and abs(na - nb) <= tol:
            out.append(make_face(bm, [A0, A1, B1, B0]))
            ia, ib = ia + 1, ib + 1
        elif ib >= b or (ia < a and na < nb):
            out.append(make_face(bm, [A0, A1, B0]))
            ia += 1
        else:
            out.append(make_face(bm, [A0, B1, B0]))
            ib += 1
    return [f for f in out if f is not None]


def join_to_quads(bm, faces):
    """Último recurso: triángulos a quads con los mismos 40° de cara y de forma que usa 'Tris to Quads'."""
    tris = [f for f in faces if f is not None and f.is_valid and len(f.verts) == 3]
    if not tris:
        return
    try:
        bmesh.ops.join_triangles(bm, faces=tris, angle_face_threshold=math.radians(40),
                                 angle_shape_threshold=math.radians(40))
    except (TypeError, ValueError, RuntimeError):
        pass


def region_faces(bm, rings, n):
    """Caras de una región con 0, 1 o varios huecos. 1 hueco = anillo de quads; sin hueco = un solo n-gon."""
    rings = [ccw_ring(r, n) for r in rings]
    if len(rings) == 1:
        f = make_face(bm, rings[0])
        return [f] if f is not None else []
    if len(rings) == 2:
        from .hole_split import sharp_corners, sector_faces
        corners = sharp_corners(rings[0], n)
        if len(corners) >= 3:                       # contorno con esquinas (rectángulo, polígono...): como Face Cut, radios
            g = sum((x.co for x in rings[1]), Vector()) / len(rings[1])
            fs = sector_faces(bm, rings[0], rings[1], n, g, corners)
            if fs:
                return fs
        return stitch_rings(bm, rings[0], rings[1], n)  # contorno curvo (círculo en círculo): anillo de quads
    from .hole_split import split_faces             # varios huecos: partir entre huecos y coser cada trozo en quads
    try:
        parts = split_faces(bm, rings[0], rings[1:], n)
    except Exception:
        parts = None
    if parts:
        return parts
    u, v = plane_basis(n)                           # último recurso: triangular (sin triángulos de aguja) y unir a quads
    flat = [x for r in rings for x in r]
    tris = geometry.tessellate_polygon([[Vector((x.co.dot(u), x.co.dot(v), 0.0)) for x in r] for r in rings])
    out = [make_face(bm, [flat[i], flat[j], flat[k]]) for i, j, k in tris]
    out = [f for f in out if f is not None]
    try:                                            # gira aristas para evitar triángulos de aguja
        res = bmesh.ops.beauty_fill(bm, faces=out, edges=list({e for f in out for e in f.edges}))
        out = [f for f in out if f.is_valid] + [g for g in res.get("geom", []) if isinstance(g, bmesh.types.BMFace)]
    except (TypeError, ValueError, RuntimeError):
        pass
    join_to_quads(bm, out)
    return [f for f in out if f is not None and f.is_valid]


def connect_to_face(bm, P, O, n, quads=False):
    """Une el contorno de una cara (P) con un anillo interior (O). Cada esquina se conecta con el vértice de O que
    mira hacia ella. Por defecto cada sector queda como una sola cara limpia (sin vértices nuevos, como un
    sketch bien hecho a mano). Con quads=True los sectores se llenan solo de quads subdividiendo el lado de la
    cara en tantos tramos como aristas tiene el arco. Devuelve las caras nuevas o None si no es posible."""
    O = ccw_ring(O, n)
    P = ccw_ring(P, n)
    N, M = len(P), len(O)
    if N < 3 or M < 3:
        return None
    u, v = plane_basis(n)
    g = sum((x.co for x in O), Vector()) / M
    ang = lambda c: math.atan2((c.co - g).dot(v), (c.co - g).dot(u))
    dif = lambda x, y: abs((x - y + math.pi) % (2 * math.pi) - math.pi)
    aO = [ang(x) for x in O]
    # Vértice que mira a cada esquina; si la esquina cae justo entre dos, siempre se elige el siguiente
    # en sentido antihorario, así el resultado es simétrico.
    t = [min(range(M), key=lambda j: (round(dif(ang(P[i]), aO[j]), 6), 0 if (aO[j] - ang(P[i])) % (2 * math.pi) <= math.pi else 1))
         for i in range(N)]
    for i in range(N - 1):                       # evita sectores de arco 0: nunca dos esquinas en el mismo vértice
        if (t[i + 1] - t[i]) % M == 0:
            t[i + 1] = (t[i + 1] + 1) % M
    arcs = [(t[(i + 1) % N] - t[i]) % M for i in range(N)]
    if sum(arcs) != M:
        return None
    out = []
    for i in range(N):
        a, ta = arcs[i], t[i]
        ca, cb = P[i], P[(i + 1) % N]
        hs = [O[(ta + k) % M] for k in range(a + 1)]           # del vértice de ca al de cb
        if quads and a >= 2:
            side, cur, start = [ca], bm.edges.get((ca, cb)), ca
            for k in range(1, a):
                if cur is None:
                    break
                _ne, nv = bmesh.utils.edge_split(cur, start, 1.0 / (a - k + 1))
                side.append(nv)
                cur, start = bm.edges.get((nv, cb)), nv
            side.append(cb)
            if len(side) == a + 1:
                out += [make_face(bm, [side[j], side[j + 1], hs[j + 1], hs[j]]) for j in range(a)]
                continue
        out.append(make_face(bm, [ca, cb] + hs[::-1]))
    return [f for f in out if f is not None]
