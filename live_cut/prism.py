# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Malla del cortador: las formas cerradas del sketch extruidas en un solo lado. USA BLENDER."""

from __future__ import annotations

import json
import math

import bmesh

from mathutils import Vector

from ..core import constants as C
from ..core import flare
from ..core.sketch import Sketch
from ..tools.finish.quad_topology import region_faces

MIN_DEPTH = 1e-4
PATCH_PROP = "kmp_patch"            # en el objeto sketch: la superficie curva (Multiple Planes) sobre la que se hizo
_patches = {}


def _edges(k, depth, sk):
    """(perfil de la boca, ancho de la boca, perfil del fondo, ancho del fondo) según las opciones del cortador."""
    if k is None:
        return [], 0.0, [], 0.0
    D = abs(depth)
    loops, _o = sk.loops()
    small = min([min(max(p[0] for p in l) - min(p[0] for p in l), max(p[1] for p in l) - min(p[1] for p in l)) for l in loops] or [D])
    fl, wf = flare.floor_profile(k.fchamfer_width if k.fchamfer_on else 0.0, k.fchamfer_segments,
                                 k.ffillet_width if k.ffillet_on else 0.0, k.ffillet_segments, limit=min(D * 0.45, small * 0.4))
    prof, w = flare.profile(k.chamfer_width if k.chamfer_on else 0.0, k.fillet_width if k.fillet_on else 0.0, k.fillet_segments,
                            k.arc_width if k.arc_on else 0.0, k.arc_segments, k.arc_profile, limit=(D - wf) * 0.9, chamfer_seg=k.chamfer_segments)
    return prof, w, fl, wf


def patch_of(ob):
    """La superficie curva guardada en el objeto sketch (o None si es plano). Se guarda en memoria para no releerla."""
    raw = ob.get(PATCH_PROP) if ob is not None else None
    if not raw:
        return None
    hit = _patches.get(ob.name)
    if hit is None or hit[0] != raw:
        from ..core.surface_math import Patch
        hit = _patches[ob.name] = (raw, Patch.from_dict(json.loads(raw)))
    return hit[1]


def _densify(pts, L):
    """Contorno 2D con tramos de largo <= L (así el cortador sigue la curva de la superficie)."""
    pts = [tuple(p) for p in pts]
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-12:
        pts = pts[:-1]
    tol = L * 1e-4
    pts = [p for i, p in enumerate(pts) if math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > tol] or pts
    out, n = [], len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        k = max(1, min(400, int(math.hypot(b[0] - a[0], b[1] - a[1]) / L) + 1))
        out += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
    return out


def _clean(pts, tol):
    pts = [tuple(p) for p in pts]
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < tol:
        pts = pts[:-1]
    return [p for i, p in enumerate(pts) if math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > tol] or pts


def _corners(pts, deg=25.0):
    """Índices de las esquinas (giro mayor que 'deg' grados)."""
    out, n = [], len(pts)
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        t = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
        t = abs((t + math.pi) % (2 * math.pi) - math.pi)
        if t > math.radians(deg):
            out.append(i)
    return out


def _resample(line, k):
    """Polilínea abierta -> k tramos iguales por longitud (k+1 puntos, con los extremos exactos)."""
    acc = [0.0]
    for i in range(1, len(line)):
        acc.append(acc[-1] + math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]))
    tot, out, j = acc[-1] or 1.0, [], 0
    for q in range(k + 1):
        t = tot * q / k
        while j < len(line) - 2 and acc[j + 1] < t:
            j += 1
        seg = (acc[j + 1] - acc[j]) or 1.0
        f = min(max((t - acc[j]) / seg, 0.0), 1.0)
        out.append((line[j][0] + (line[j + 1][0] - line[j][0]) * f, line[j][1] + (line[j + 1][1] - line[j][1]) * f))
    out[0], out[-1] = line[0], line[-1]
    return out


def _quad_sides(pts, L):
    """Forma de 4 esquinas (rectángulo, rombo, trapecio...): cada lado con tantos puntos como su lado opuesto, para que
    la tapa sea una cuadrícula de quads. Devuelve (contorno, índices de las 4 esquinas) o None."""
    pts = _clean(pts, L * 1e-4)
    cs = _corners(pts)
    if len(cs) != 4:
        return None
    sides = []
    for a in range(4):
        i, j = cs[a], cs[(a + 1) % 4]
        sides.append([pts[q % len(pts)] for q in range(i, j + (len(pts) if j <= i else 0) + 1)])
    lens = [sum(math.hypot(s_[q][0] - s_[q - 1][0], s_[q][1] - s_[q - 1][1]) for q in range(1, len(s_))) for s_ in sides]
    ka = max(1, int(math.ceil(max(lens[0], lens[2]) / L)))
    kb = max(1, int(math.ceil(max(lens[1], lens[3]) / L)))
    out, idx = [], []
    for a, side in enumerate(sides):
        idx.append(len(out))
        out += _resample(side, ka if a % 2 == 0 else kb)[:-1]
    return out, idx


def _even(pts):
    """Puntos en múltiplo de 6 (los anillos pasan de 3 tramos a 1 y el centro se cierra con quads): se parten los
    tramos más largos."""
    pts = list(pts)
    while len(pts) % 6:
        n = len(pts)
        i = max(range(n), key=lambda q: math.hypot(pts[(q + 1) % n][0] - pts[q][0], pts[(q + 1) % n][1] - pts[q][1]))
        a, b = pts[i], pts[(i + 1) % n]
        pts = pts[:i + 1] + [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)] + pts[i + 1:]
    return pts


def _cap_grid(bm, ring, cs):
    """Tapa de cuadrícula (Coons) para una forma de 4 lados: todo quads."""
    n = len(ring)
    side = [[ring[q % n] for q in range(cs[a], cs[(a + 1) % 4] + (n if cs[(a + 1) % 4] <= cs[a] else 0) + 1)] for a in range(4)]
    B, R, T, Lf = side[0], side[1], side[2][::-1], side[3][::-1]
    nu, nv = len(B) - 1, len(R) - 1
    if len(T) - 1 != nu or len(Lf) - 1 != nv:
        return False
    z = ring[0].co.z
    P00, P10, P01, P11 = B[0].co, B[-1].co, T[0].co, T[-1].co
    G = [[None] * (nv + 1) for _ in range(nu + 1)]
    for i in range(nu + 1):
        G[i][0], G[i][nv] = B[i], T[i]
    for j in range(nv + 1):
        G[0][j], G[nu][j] = Lf[j], R[j]
    for i in range(1, nu):
        u = i / nu
        for j in range(1, nv):
            v = j / nv
            c = ((1 - v) * B[i].co + v * T[i].co + (1 - u) * Lf[j].co + u * R[j].co
                 - ((1 - u) * (1 - v) * P00 + u * (1 - v) * P10 + (1 - u) * v * P01 + u * v * P11))
            G[i][j] = bm.verts.new((c.x, c.y, z))
    for i in range(nu):
        for j in range(nv):
            try:
                bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
            except ValueError:
                pass
    return True


def _seg_x(a, b, c, d):
    """Parámetro t en a-b donde corta a c-d (sin contar los extremos de a-b), o None."""
    rx, ry, sx, sy = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
    den = rx * sy - ry * sx
    if abs(den) < 1e-18:
        return None
    t = ((c[0] - a[0]) * sy - (c[1] - a[1]) * sx) / den
    u = ((c[0] - a[0]) * ry - (c[1] - a[1]) * rx) / den
    if 1e-6 < t < 1 - 1e-6 and -1e-9 <= u <= 1 + 1e-9:
        return t
    return None


def _face_edges(polys):
    seen, out = set(), []
    for pl in polys:
        for i in range(len(pl)):
            a, b = pl[i], pl[(i + 1) % len(pl)]
            key = tuple(sorted((tuple(round(x, 7) for x in a), tuple(round(x, 7) for x in b))))
            if key not in seen:
                seen.add(key)
                out.append((a, b))
    return out


def _with_crossings(pts, edges):
    """Contorno con un punto más donde cruza cada arista de las caras: así cada tramo queda dentro de una sola cara."""
    out, n = [], len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        out.append(a)
        ts = sorted(t for t in (_seg_x(a, b, c, d) for c, d in edges) if t is not None)
        last = 0.0
        for t in ts:
            if t - last > 1e-5:
                out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                last = t
    return out


def _ring_crossings(offs, edges, tol):
    """offs[j][i] = contorno i a la altura j (mismos puntos en todas las alturas). Añade, en todas las alturas a la vez,
    un punto donde la boca o el fondo cruzan una arista de las caras (exacto: ahí van las tapas) y donde lo hacen las
    alturas de en medio si no hay ya uno cerca. Cada tramo queda dentro de una cara y las paredes tienen los mismos
    puntos arriba y abajo (malla cerrada, sin puntos de más)."""
    out = [[None] * len(offs[0]) for _ in offs]
    last = len(offs) - 1
    for i in range(len(offs[0])):
        n = len(offs[0][i])
        r0 = offs[0][i]
        exact = [[] for _ in range(n)]
        mid = [[] for _ in range(n)]
        for j, rs in enumerate(offs):
            r = rs[i]
            for q in range(n):
                a, b = r[q], r[(q + 1) % n]
                ts = [t for t in (_seg_x(a, b, c, d) for c, d in edges) if t is not None]
                (exact if j in (0, last) else mid)[q] += ts
        extra = []
        for q in range(n):
            a, b = r0[q], r0[(q + 1) % n]
            seg = max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-12)
            keep = []
            sh = min(tol * 0.05 / seg, 1e-3)                  # un pelo al lado de la arista: el Boolean Exact no se
            for t in sorted(exact[q]):                        # encuentra arista contra arista (eso deja agujeritos)
                t = min(t + sh, 1.0 - 1e-6)
                if not keep or t - keep[-1] > 1e-4:
                    keep.append(t)
            for t in sorted(mid[q]):                          # alturas de en medio: solo si no hay un punto cerca
                if all(abs(t - k) * seg > tol for k in keep) and t * seg > tol and (1.0 - t) * seg > tol:
                    keep.append(t)
            extra.append(sorted(keep))
        for j, rs in enumerate(offs):
            r, pts = rs[i], []
            for q in range(n):
                a, b = r[q], r[(q + 1) % n]
                pts.append(a)
                pts += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in extra[q]]
            out[j][i] = pts
    return out


def _cap_facets(bm, rings, fpolys, tol):
    """Tapa con la MISMA topología que la superficie: un trozo (n-gon) por cada cara de la malla que toca la forma.
    Cada trozo está dentro de una cara plana: sigue la superficie sin puntos de más (malla limpia, fácil de editar)."""
    from mathutils.geometry import delaunay_2d_cdt
    polys = [[(v.co.x, v.co.y) for v in r] for r in rings]
    z = rings[0][0].co.z
    coords, faces, bverts = [], [], []
    for r in rings:
        b = len(coords)
        for v in r:
            coords.append(Vector((v.co.x, v.co.y)))
            bverts.append(v)
        faces.append(list(range(b, b + len(r))))
    for pl in fpolys:
        b = len(coords)
        coords += [Vector(p) for p in pl]
        faces.append(list(range(b, b + len(pl))))
    out, _e, ofaces, orig, _oe, _of = delaunay_2d_cdt(coords, [], faces, 4, tol)
    vs = [None] * len(out)

    def vert(i):
        if vs[i] is None:
            src = next((q for q in orig[i] if q < len(bverts)), None)
            vs[i] = bverts[src] if src is not None else bm.verts.new((out[i].x, out[i].y, z))
        return vs[i]
    made = 0
    for f in ofaces:
        pl = [out[i] for i in f]
        c = None
        for q in range(len(pl)):                                # un punto seguro dentro del trozo
            a, b2, d = pl[q - 1], pl[q], pl[(q + 1) % len(pl)]
            g = ((a.x + b2.x + d.x) / 3, (a.y + b2.y + d.y) / 3)
            if _inside(g, [[(p.x, p.y) for p in pl]]):
                c = g
                break
        if c is None or not _inside(c, polys):
            continue
        try:
            bm.faces.new([vert(i) for i in f])
            made += 1
        except ValueError:
            pass
    return made


def _inside(p, polys):
    """Par / impar: dentro del contorno exterior y fuera de los huecos."""
    x, y, c = p[0], p[1], False
    for pl in polys:
        n = len(pl)
        for i in range(n):
            (x1, y1), (x2, y2) = pl[i], pl[(i + 1) % n]
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                c = not c
    return c


def _seg_d2(p, a, b):
    ex, ey = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / max(ex * ex + ey * ey, 1e-30)))
    dx, dy = a[0] + ex * t - p[0], a[1] + ey * t - p[1]
    return dx * dx + dy * dy


def _cap(bm, rings, L):
    """Tapa limpia de una región (exterior + huecos) para la superficie curva: una red regular de triángulos casi
    iguales (Delaunay), con puntos dentro para que la tapa se curve con la superficie."""
    from mathutils.geometry import delaunay_2d_cdt
    polys = [[(v.co.x, v.co.y) for v in r] for r in rings]
    z = rings[0][0].co.z
    coords, edges, bverts = [], [], []
    for r in rings:
        b = len(coords)
        for v in r:
            coords.append(Vector((v.co.x, v.co.y)))
            bverts.append(v)
        edges += [(b + i, b + (i + 1) % len(r)) for i in range(len(r))]
    xs, ys = [p[0] for p in polys[0]], [p[1] for p in polys[0]]
    segs = [(pl[i], pl[(i + 1) % len(pl)]) for pl in polys for i in range(len(pl))]
    dy, lim = L * 0.866, (L * 0.55) ** 2
    row, y = 0, min(ys) + L * 0.5
    while y < max(ys) and len(coords) < 20000:              # red hexagonal: triángulos casi equiláteros
        x = min(xs) + (L * 0.5 if row % 2 else 0.0) + L * 0.25
        while x < max(xs):
            p = (x, y)
            if _inside(p, polys) and all(_seg_d2(p, a, b) > lim for a, b in segs):
                coords.append(Vector(p))
            x += L
        y += dy
        row += 1
    out, _e, faces, orig, _oe, _of = delaunay_2d_cdt(coords, edges, [], 0, L * 1e-4)
    vs = []
    for co, ids in zip(out, orig):
        src = next((i for i in ids if i < len(bverts)), None)
        vs.append(bverts[src] if src is not None else bm.verts.new((co.x, co.y, z)))
    for f in faces:
        c = (sum(out[i].x for i in f) / len(f), sum(out[i].y for i in f) / len(f))
        if _inside(c, polys):
            try:
                bm.faces.new([vs[i] for i in f])
            except ValueError:
                pass


def _inward(pts, L):
    """Normal hacia dentro de cada punto, suavizada en una ventana de largo ~L (no se pliega con puntos muy juntos)."""
    n = len(pts)
    sgn = 1.0 if flare.signed_area(pts) > 0 else -1.0
    seg = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        seg.append((-dy * sgn, dx * sgn))                       # sin normalizar: pesa por largo
    per = sum(math.hypot(*d) for d in seg) or 1.0
    w = max(1, min(n // 4, int(round(L / (per / n)))))
    out = []
    for i in range(n):
        x = sum(seg[(i + q) % n][0] for q in range(-w, w))
        y = sum(seg[(i + q) % n][1] for q in range(-w, w))
        ln = math.hypot(x, y) or 1.0
        out.append((x / ln, y / ln))
    return out


def _cap_rings(bm, ring, L):
    """Tapa en anillos concéntricos, todo quads: el contorno se mete hacia dentro paso a paso; cuando los puntos quedan
    muy juntos, 3 tramos pasan a 1 (con quads). El centro se cierra con quads alrededor de un punto."""
    pts = [(v.co.x, v.co.y) for v in ring]
    z = ring[0].co.z
    area0 = flare.signed_area(pts)
    prev, idx = list(ring), list(range(len(pts)))
    nrm = _inward(pts, L)
    k = 1
    while k < 200:
        full = [(p[0] + q[0] * k * L, p[1] + q[1] * k * L) for p, q in zip(pts, nrm)]
        a = flare.signed_area(full)
        per = sum(math.hypot(full[i][0] - full[i - 1][0], full[i][1] - full[i - 1][1]) for i in range(len(full)))
        if a * area0 <= 0 or abs(a) >= abs(area0) or abs(a) / max(per, 1e-30) < L * 0.3:
            break                                              # ya no cabe otro anillo
        red = len(idx) % 6 == 0 and len(idx) >= 12 and per / len(idx) < L * 0.4
        nidx = idx[::3] if red else idx
        if _crosses([[full[i] for i in nidx]]):
            break                                              # se cruzaría consigo mismo
        vs = [bm.verts.new((full[i][0], full[i][1], z)) for i in nidx]
        n, m = len(prev), len(vs)
        try:
            if red:                                            # 3 tramos de fuera -> 1 de dentro, con 3 quads
                for q in range(m):
                    p0, p1, p2, p3 = prev[3 * q], prev[3 * q + 1], prev[3 * q + 2], prev[(3 * q + 3) % n]
                    n0, n1 = vs[q], vs[(q + 1) % m]
                    c = (p1.co + p2.co + n0.co + n1.co) * 0.25
                    a_ = bm.verts.new((c.x, c.y, z))
                    bm.faces.new((p0, p1, a_, n0))
                    bm.faces.new((p1, p2, p3, a_))
                    bm.faces.new((n0, a_, p3, n1))
            else:
                for q in range(n):
                    bm.faces.new((prev[q], prev[(q + 1) % n], vs[(q + 1) % n], vs[q]))
        except ValueError:
            pass
        prev, idx = vs, nidx
        k += 1
    m = len(prev)
    if m % 2 == 0 and m >= 4:                                  # centro: quads alrededor de un punto
        c = sum((v.co for v in prev), Vector()) / m
        cv = bm.verts.new((c.x, c.y, z))
        for q in range(0, m, 2):
            try:
                bm.faces.new((cv, prev[q], prev[q + 1], prev[(q + 2) % m]))
            except ValueError:
                pass
    else:
        _cap(bm, [prev], L)


def _crosses(polys):
    """True si algún contorno se cruza consigo mismo o con otro (un despliegue que no cierra en una esfera)."""
    segs = [(pl[i], pl[(i + 1) % len(pl)], k, i, len(pl)) for k, pl in enumerate(polys) for i in range(len(pl))]

    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    boxes = [(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])) for a, b, *_r in segs]
    for x in range(len(segs)):
        a, b, k, i, n = segs[x]
        bx = boxes[x]
        for y in range(x + 1, len(segs)):
            c, d, k2, j, _n = segs[y]
            if k == k2 and (j == i + 1 or (i == 0 and j == n - 1)):
                continue                                       # vecinos: comparten un punto
            by = boxes[y]
            if by[0] > bx[2] or bx[0] > by[2] or by[1] > bx[3] or bx[1] > by[3]:
                continue
            if orient(a, b, c) * orient(a, b, d) < 0 and orient(c, d, a) * orient(c, d, b) < 0:
                return True
    return False


def _wrap(bm, patch, L, straight=False):
    """Pega el prisma (hecho en 2D + altura) a la superficie: cada punto va a su sitio en la superficie y la altura
    sigue la normal de allí. Antes se parten las caras grandes para que no corten en línea recta por dentro."""
    for _ in range(14 if L else 0):
        long = [e for e in bm.edges if (e.verts[0].co.xy - e.verts[1].co.xy).length > L * 2.2]
        if not long:
            break
        res = bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=False)
        new = [v for v in res["geom_inner"] + res["geom_split"] if isinstance(v, bmesh.types.BMVert)]
        touched = {f for v in new for f in v.link_faces if len(f.verts) > 3}
        bmesh.ops.triangulate(bm, faces=list(touched))     # solo las caras partidas: los quads de los anillos se quedan
    fixed = patch.frame[3] if straight else None               # Project: corta recto (como un taladro); Unfold: sigue la normal
    for v in bm.verts:
        x, y, z = v.co
        w, n = patch.to_world((x, y)), (fixed or patch.normal_at((x, y)))
        v.co = Vector((w[0] + n[0] * z, w[1] + n[1] * z, w[2] + n[2] * z))


def _solid_steps(k, front, back, sk):
    """Alturas de un SÓLIDO (Press solid): de u = -back (lado del sketch, o el otro lado) a u = front. Los biseles van hacia
    DENTRO en las dos puntas (aristas redondeadas o achaflanadas del sólido): en el inicio el perfil de la boca reflejado, en
    el final el del fondo. Devuelve [(o, u)]."""
    u_a, u_b = -back, front
    T = max(u_b - u_a, MIN_DEPTH)
    loops, _o = sk.loops()
    small = min([min(max(p[0] for p in l) - min(p[0] for p in l), max(p[1] for p in l) - min(p[1] for p in l)) for l in loops] or [T])
    if k is None:
        return [(0.0, u_a), (0.0, u_b)]
    fl, wf = flare.floor_profile(k.fchamfer_width if k.fchamfer_on else 0.0, k.fchamfer_segments,
                                 k.ffillet_width if k.ffillet_on else 0.0, k.ffillet_segments, limit=min(T * 0.45, small * 0.4))
    sp, _ws = flare.profile(k.chamfer_width if k.chamfer_on else 0.0, k.fillet_width if k.fillet_on else 0.0, k.fillet_segments,
                            k.arc_width if k.arc_on else 0.0, k.arc_segments, k.arc_profile,
                            limit=min((T - wf) * 0.9, small * 0.4), chamfer_seg=k.chamfer_segments)
    steps = [(-o, u_a + u) for o, u in sp] if sp else [(0.0, u_a)]      # la boca reflejada: el contorno se mete hacia dentro
    if fl:
        steps += [(0.0, u_b - wf)] + [(o, u_b - wf + u) for o, u in fl]
    else:
        steps += [(0.0, u_b)]
    return steps


def build_bm(sk, depth, k=None, patch=None, solid=None):
    """bmesh del prisma en coordenadas del plano del sketch (z = normal). depth > 0 va hacia dentro (-z); < 0 hacia fuera (+z).
    Sobresale un poco por el lado del plano para que el corte no quede justo sobre la superficie. Si hay borde (chamfer / fillet / arco)
    el prisma se ensancha en la boca como un embudo: el Boolean solo cambia el borde del corte, nunca otras aristas de la malla.
    solid (Press solid): None = cortador; un número = cuánto sale el sólido hacia el otro lado del plano (0 = un solo lado).
    Un sólido empieza justo en el plano (sin sobresalir) y sus biseles redondean sus propias aristas.
    None si no hay formas cerradas."""
    if abs(depth) < MIN_DEPTH:
        depth = MIN_DEPTH if depth >= 0 else -MIN_DEPTH
    loops, _o = sk.loops()
    groups = sk.loop_groups(loops)
    if not groups:
        return None
    eps = 1e-3 * max(sk.extent(), 1e-3) + 1e-4
    L, conv = None, None
    straight = patch is not None and patch.flat
    if patch is not None:                                       # superficie curva: contornos más finos y boca más alta
        pts = [p for o, hs in groups for r in [o] + list(hs) for p in r]
        size = max(max(p[0] for p in pts) - min(p[0] for p in pts), max(p[1] for p in pts) - min(p[1] for p in pts))
        L = max(min(patch.fine * 0.5, size / 12.0), size / 300.0)   # (entre caras la superficie hace esquina)
        eps = max(eps, patch.fine * 0.1)
        if not patch.flat:                                      # Unfold: el cortador se arma en la vista proyectada
            unf, patch = patch, patch.projected()
            conv = lambda p: patch.to_2d(unf.to_world(p))
    sgn = 1.0 if depth >= 0 else -1.0
    D = abs(depth)
    fpolys = patch.face_polys() if patch is not None else []
    facet = bool(fpolys)                                      # la tapa y las paredes copian las caras de la superficie
    fedges = _face_edges(fpolys) if facet else []
    if solid is not None:
        steps = _solid_steps(k, D, max(float(solid), 0.0), sk)
    else:
        prof, W, fl, Wf = _edges(k, depth, sk)
        steps = [(W, -eps)] + prof if prof else [(0.0, -eps)]
        if fl:
            steps += [(0.0, D - Wf)] + [(o, D - Wf + u) for o, u in fl]
        else:
            steps += [(0.0, D)]
    bm = bmesh.new()
    for outer, holes in groups:
        loops2 = [(list(r), True) for r in [outer]] + [(list(r), False) for r in holes]
        grid = None
        if facet:                                               # tapas con la topología de la superficie
            loops2 = [(_clean(r, L * 1e-4), o) for r, o in loops2]
            if conv is not None:
                loops2 = [([conv(p) for p in r], o) for r, o in loops2]
                if _crosses([r for r, _o in loops2]):
                    bm.free()
                    return None
        elif L:
            q4 = _quad_sides(outer, L) if not holes else None
            if q4 is not None:                                  # 4 lados: cuadrícula de quads
                loops2[0], grid = (q4[0], True), q4[1]
                loops2 = loops2[:1]
            else:
                loops2 = [(_densify(r, L), o) for r, o in loops2]
                if not holes:
                    c0 = _clean(outer, L * 1e-4)
                    if not _corners(c0):                        # forma redondeada: puntos repartidos por igual
                        per = sum(math.hypot(c0[i][0] - c0[i - 1][0], c0[i][1] - c0[i - 1][1]) for i in range(len(c0)))
                        nn = max(12, 6 * int(math.ceil(per / (6 * L * 0.5))))
                        loops2[0] = (_resample(c0 + [c0[0]], nn)[:-1], True)
                    else:
                        loops2[0] = (_even(loops2[0][0]), True)
            if conv is not None:
                loops2 = [([conv(p) for p in r], o) for r, o in loops2]
                if _crosses([r for r, _o in loops2]):
                    bm.free()
                    return None
        rings = []                                              # rings[j][i] = vértices del contorno i a la altura j
        offs = [[flare.offset_loop(pts, o, is_outer) for pts, is_outer in loops2] for o, _u in steps]
        if facet:                                               # un punto donde CUALQUIER altura cruza una arista de cara
            offs = _ring_crossings(offs, fedges, patch.fine * 0.08)
        for (o, u), rs in zip(steps, offs):
            z = -u * sgn
            rings.append([[bm.verts.new((x, y, z)) for x, y in r] for r in rs])
        for j in range(len(rings) - 1):                         # paredes entre alturas consecutivas
            for i in range(len(loops2)):
                a, b = rings[j][i], rings[j + 1][i]
                n = len(a)
                for q in range(n):
                    try:
                        bm.faces.new((a[q], a[(q + 1) % n], b[(q + 1) % n], b[q]))
                    except ValueError:
                        pass
        if facet:
            for rg in (rings[0], rings[-1]):
                if not _cap_facets(bm, rg, fpolys, patch.fine * 0.012):
                    _cap(bm, rg, L)
        elif L:                                                 # tapas (en una superficie curva: anillos o red regular)
            for rg in (rings[0], rings[-1]):
                if len(rg) == 1 and grid is not None and _cap_grid(bm, rg[0], grid):
                    pass
                elif len(rg) == 1:
                    _cap_rings(bm, rg[0], L)
                else:
                    _cap(bm, rg, L)
        else:
            region_faces(bm, rings[0], Vector((0, 0, 1)))
            region_faces(bm, rings[-1], Vector((0, 0, -1)))
    if patch is not None:
        _wrap(bm, patch, None if facet else L, straight)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bm.calc_volume(signed=True) < 0:                        # normales hacia dentro: el Boolean haría lo contrario
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    return bm


def rebuild(ob, sk=None):
    """Regenera la malla del cortador con su profundidad, a partir del sketch al que sigue (en la misma malla)."""
    src = ob.kmp_cut.source
    if sk is None:
        holder = src if src is not None and C.OBJ_PROP in src else ob
        sk = Sketch.from_json(holder[C.OBJ_PROP])
    elif src is None:
        ob[C.OBJ_PROP] = sk.to_json()
    bm = build_bm(sk, ob.kmp_cut.depth, ob.kmp_cut, patch_of(src))
    if bm is None:
        return False
    me = ob.data
    me.clear_geometry()
    bm.to_mesh(me)
    bm.free()
    me.update()
    return True


def update_cutters(source, sk=None):
    """El sketch 'source' cambió: todos los cortadores que lo siguen se vuelven a construir (y su Boolean se actualiza solo)."""
    import bpy
    n = 0
    for ob in bpy.data.objects:
        k = getattr(ob, "kmp_cut", None)
        if k is not None and k.is_cutter and k.source == source:
            if rebuild(ob, sk):
                n += 1
    try:                                                       # los sólidos de Press solid que siguen a este sketch
        from ..press_solid import build as solid_build
        n += solid_build.update_solids(source, sk)
    except Exception:
        import traceback
        traceback.print_exc()
    return n
