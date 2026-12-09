# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Regiones con VARIOS huecos (p. ej. una biela con dos agujeros) en topología limpia. USA BLENDER.

Antes se triangulaba todo de una vez y salían triángulos larguísimos de un agujero al otro.
Ahora se parte la región con cortes rectos ENTRE los huecos (perpendiculares a la línea que los une), así cada trozo
queda con UN solo hueco, y cada trozo se llena como Face Cut en Modo Edición: radios desde sus esquinas al hueco y
cada sector una sola cara limpia (sin vértices nuevos ni abanicos de triángulos).
Si los huecos no se pueden separar con cortes rectos (se solapan, o un corte toca la forma más de dos veces)
devuelve None y se usa el método de antes."""

from __future__ import annotations

import bmesh
from mathutils import Vector

from .quad_topology import ccw_ring, plane_basis


def _axis(holes, u, v):
    """Dirección principal de los centros de los huecos (en 2D)."""
    cs = [(sum(x.co.dot(u) for x in h) / len(h), sum(x.co.dot(v) for x in h) / len(h)) for h in holes]
    mx, my = sum(c[0] for c in cs) / len(cs), sum(c[1] for c in cs) / len(cs)
    sxx = sum((c[0] - mx) ** 2 for c in cs)
    syy = sum((c[1] - my) ** 2 for c in cs)
    sxy = sum((c[0] - mx) * (c[1] - my) for c in cs)
    import math
    a = 0.5 * math.atan2(2 * sxy, sxx - syy)
    return Vector((math.cos(a), math.sin(a)))


def sharp_corners(ring, n, deg=25.0):
    """Índices de las esquinas de verdad (donde el contorno gira más de 'deg' grados)."""
    import math
    u, v = plane_basis(n)
    m = len(ring)
    out = []
    for i in range(m):
        p0, p1, p2 = ring[i - 1].co, ring[i].co, ring[(i + 1) % m].co
        d1 = Vector(((p1 - p0).dot(u), (p1 - p0).dot(v)))
        d2 = Vector(((p2 - p1).dot(u), (p2 - p1).dot(v)))
        l1, l2 = d1.dot(d1) ** 0.5, d2.dot(d2) ** 0.5
        if l1 < 1e-12 or l2 < 1e-12:
            continue
        c = max(-1.0, min(1.0, d1.dot(d2) / (l1 * l2)))
        if math.degrees(math.acos(c)) > deg:
            out.append(i)
    return out


def sector_faces(bm, ring, hole, n, g, corners, minimum=4):
    """Como Face Cut en Modo Edición: cada esquina del contorno se une con UNA arista al vértice del hueco que la mira,
    y cada sector queda como una sola cara limpia (sin vértices nuevos, sin abanicos de triángulos).
    Si hay pocas esquinas se añaden 'radios' en los vértices del contorno más alejados (en ángulo) de los que ya hay."""
    import math
    u, v = plane_basis(n)
    ang = lambda c: math.atan2((c - g).dot(v), (c - g).dot(u))            # noqa: E731
    dif = lambda x, y: abs((x - y + math.pi) % (2 * math.pi) - math.pi)    # noqa: E731
    R, H = list(ring), list(hole)
    N, M = len(R), len(H)
    cs = sorted(set(corners))
    while len(cs) < min(minimum, N):                   # radios extra donde más falten
        taken = [ang(R[i].co) for i in cs]
        best = max((i for i in range(N) if i not in cs),
                   key=lambda i: min((dif(ang(R[i].co), t) for t in taken), default=math.pi))
        cs = sorted(cs + [best])
    aH = [ang(x.co) for x in H]
    t = [min(range(M), key=lambda j: dif(ang(R[i].co), aH[j])) for i in cs]
    k = len(cs)
    for i in range(k - 1):                             # nunca dos radios al mismo vértice del hueco
        if (t[i + 1] - t[i]) % M == 0:
            t[i + 1] = (t[i + 1] + 1) % M
    arcs = [(t[(i + 1) % k] - t[i]) % M for i in range(k)]
    if sum(arcs) != M or any(a == 0 for a in arcs):
        return None
    out = []
    for i in range(k):
        i0, i1 = cs[i], cs[(i + 1) % k]
        side = [R[(i0 + j) % N] for j in range(((i1 - i0) % N or N) + 1)]
        hs = [H[(t[i] + j) % M] for j in range(arcs[i] + 1)]
        try:
            out.append(bm.faces.new(side + hs[::-1]))
        except ValueError:
            return None
    return out


def split_faces(bm, outer, holes, n):
    """Caras de la región (outer con sus holes) partida entre huecos. None si no se puede."""
    if len(holes) < 2:
        return None
    u, v = plane_basis(n)
    d = _axis(holes, u, v)
    P = lambda x: x.co.dot(u) * d.x + x.co.dot(v) * d.y          # noqa: E731  posición a lo largo del eje
    spans = sorted(((min(P(x) for x in h), max(P(x) for x in h), h) for h in holes), key=lambda s: s[0])
    cuts = []
    for (a0, a1, _ha), (b0, b1, _hb) in zip(spans, spans[1:]):
        if b0 <= a1:                                   # se solapan a lo largo del eje: no hay corte recto limpio
            return None
        cuts.append((a1 + b0) / 2)
    O = ccw_ring(outer, n)
    eps = 1e-7 * (max(P(x) for x in O) - min(P(x) for x in O) + 1.0)
    for s in cuts:                                     # ningún vértice justo sobre un corte
        if any(abs(P(x) - s) < eps for x in O):
            return None
    for s in cuts:                                     # cada corte debe tocar el contorno exactamente 2 veces
        hits = [i for i in range(len(O)) if (P(O[i]) - s) * (P(O[(i + 1) % len(O)]) - s) < 0]
        if len(hits) != 2:
            return None
    ring = list(O)
    cut_verts = set()
    for s in cuts:                                     # partir las aristas del contorno donde las cruza el corte
        i = 0
        while i < len(ring):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            pa, pb = P(a) - s, P(b) - s
            if pa * pb < 0:
                e = bm.edges.get((a, b))
                fac = pa / (pa - pb)
                if e is not None:
                    _ne, nv = bmesh.utils.edge_split(e, a, fac)
                else:
                    nv = bm.verts.new(a.co.lerp(b.co, fac))
                nv.co = a.co.lerp(b.co, fac)
                cut_verts.add(nv)
                ring.insert(i + 1, nv)
                i += 1
            i += 1
    bounds = [-float("inf")] + cuts + [float("inf")]
    out = []
    for k, (lo, hi, h) in enumerate(spans):
        lo_s, hi_s = bounds[k] - eps, bounds[k + 1] + eps
        inside = [lo_s <= P(x) <= hi_s for x in ring]
        if all(inside):
            sel = ring
        else:
            st = next(i for i in range(len(ring)) if inside[i] and not inside[i - 1])
            sel = [ring[(st + j) % len(ring)] for j in range(len(ring)) if inside[(st + j) % len(ring)]]
        if len(sel) < 3:
            return None
        g = sum((x.co for x in h), Vector()) / len(h)   # cada trozo como en Face Cut: radios desde sus esquinas al hueco
        sel = ccw_ring(sel, n)
        cut_ids = [i for i, x in enumerate(sel) if x in cut_verts]
        fs = sector_faces(bm, sel, ccw_ring(h, n), n, g, sorted(set(cut_ids + sharp_corners(sel, n))))
        if fs is None:
            return None
        out += fs
    return out
