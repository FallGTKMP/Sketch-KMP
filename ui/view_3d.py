# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibujo en el espacio 3D: plano, sketch (rojo libre / blanco anclado), relleno de áreas y vista previa."""

from __future__ import annotations

import gpu

from .gpu_draw import draw_batch, draw_point, fill, flat, is_this_view, lines3d, outline, strip
from .theme import FREE, INK, PREV, SELC
from ..core import plane_geo, session


def _dashed(segs, unit):
    """Convierte pares de puntos en trazos cortos alternados (línea punteada)."""
    out = []
    for i in range(0, len(segs) - 1, 2):
        a, b = segs[i], segs[i + 1]
        n = max(int(sum((b[j] - a[j]) ** 2 for j in range(3)) ** 0.5 / max(unit, 1e-9)), 1)
        n = min(n + (n % 2 == 0), 400)
        for k in range(0, n, 2):
            t0, t1 = k / n, min((k + 1) / n, 1.0)
            out += [tuple(a[j] + (b[j] - a[j]) * t0 for j in range(3)), tuple(a[j] + (b[j] - a[j]) * t1 for j in range(3))]
    return out


def _draw_geo_pick(S):
    """Lo elegido (naranja), lo que señalas (blanco) y el plano que saldría en vivo."""
    orange, white = (1.0, 0.55, 0.1, 1.0), (1.0, 1.0, 1.0, 1.0)
    hover, kind = S.geo, S.pick_mode
    items = [hover] if kind == 'VERT' or S.rigid else list(S.geo_sel)
    if kind == 'EDGE' and not S.rigid and hover is not None and not any(
            ((q["a"] - hover["a"]).length < 1e-9 and (q["b"] - hover["b"]).length < 1e-9) for q in items):
        items.append(hover)
    built = plane_geo.build(kind, items, S.rv3d, S.plane_spin, S.rigid) if items else None
    if built:
        q = plane_geo.quad(built[0], built[2])
        fill(q, (1.0, 0.55, 0.1, 0.18))
        outline(q, orange)
    for e in S.geo_sel:
        lines3d([e["a"], e["b"]], orange, 4.0)
    if hover is not None and kind == 'EDGE':
        lines3d([hover["a"], hover["b"]], white, 3.0)
    elif hover is not None:
        draw_point(hover["p"], white, 9.0)
        for d in hover["dirs"]:                          # las aristas que cuentan para el plano
            lines3d([hover["p"], hover["p"] + d * hover["reach"] * 0.5], white, 3.0)


def draw_3d():
    """Dibuja en 3D: plano, sketch (rojo libre, blanco anclado), relleno de áreas y vista previa."""
    S = session.S
    if S is None or not is_this_view(S):
        return
    if S.livecut:
        return
    gpu.state.blend_set('ALPHA')
    gpu.state.depth_test_set('NONE')
    if S.hover_face:
        fill(S.hover_face, (1.0, 0.55, 0.1, 0.35))
        outline(S.hover_face, (1.0, 0.55, 0.1, 1.0))
    for f in (S.mfaces if S.stage == 'PLANE' else []):             # Multiple Planes: caras ya elegidas
        fill(f["p"], (0.25, 0.7, 1.0, 0.35))
        outline(f["p"], (0.3, 0.8, 1.0, 1.0))
    if S.stage == 'PLANE' and (S.geo or S.geo_sel):
        _draw_geo_pick(S)
    if S.stage == 'DRAW' and S.tool == 'PROJECT' and S.geo:            # lo que se proyectaría con un clic
        g = S.geo
        if g["kind"] == "EDGE":
            lines3d([g["a"], g["b"]], (1.0, 1.0, 1.0, 1.0), 3.0)
        else:
            draw_point(g["p"], (1.0, 1.0, 1.0, 1.0), 9.0)
    if S.plane is None:
        gpu.state.blend_set('NONE')
        return
    P, h = S.plane, S.plane_half
    if P.surface:                                                    # superficie curva: se marca el parche, no un cuadrado
        tri = P.triangles()
        draw_batch(flat(), 'TRIS', [v for t in tri for v in t], (0.2, 0.55, 1.0, 0.10))
    corners = [P.to_world(q) for q in ((-h, -h), (h, -h), (h, h), (-h, h))]
    o = P.to_world((0, 0))
    if not P.surface:
        fill(corners, (0.2, 0.5, 1.0, 0.06))
        outline(corners, (0.3, 0.6, 1.0, 0.5))
        lines3d([o, P.to_world((h * 0.5, 0))], (0.9, 0.3, 0.3, 0.8), 1.5)
        lines3d([o, P.to_world((0, h * 0.5))], (0.4, 0.9, 0.4, 0.8), 1.5)
    tris = S.fills()
    if tris:
        draw_batch(flat(), 'TRIS', [P.to_world(p) for t in tris for p in t], (0.45, 0.62, 0.95, 0.20))
    anch = S.anchored()
    white, red, sel, cons, proj, air = [], [], [], [], [], []
    for eid, pl, closed in S.polys():
        if eid in S.hide:
            continue
        pts = [P.to_world(p) for p in P.refine(pl, closed)]
        seq = pts + ([pts[0]] if closed else [])
        segs = [v for i in range(len(seq) - 1) for v in (seq[i], seq[i + 1])]
        if S.sketch.ents[eid].get("cn") and eid not in S.sel:      # construcción: punteada; amarilla si está medida, morada si está al aire
            (cons if eid in anch else air).extend(_dashed(segs, S.sketch.extent() * 0.02))
            continue
        if S.sketch.ents[eid].get("pj") and eid not in S.sel:       # geometría proyectada del modelo: fija, color propio
            proj.extend(segs)
            continue
        (sel if eid in S.sel else white if eid in anch else red).extend(segs)
    lines3d(white, INK, 2.0)
    lines3d(red, FREE, 2.0)          # geometría libre (sin origen): roja y movible
    lines3d(cons, (1.0, 0.85, 0.15, 1.0), 1.8)
    lines3d(air, (0.7, 0.4, 0.95, 1.0), 1.8)
    lines3d(proj, (0.95, 0.5, 0.95, 1.0), 2.4)
    lines3d(sel, SELC, 3.5)
    hulls = []                                          # polígono de control de las splines Control Point (punteado)
    for eid, e in S.sketch.ents.items():
        if e["t"] == "S" and e["k"] == "CP" and eid not in S.hide:
            cp = [P.to_world(tuple(S.sketch.pts[q])) for q in e["ps"]] + ([P.to_world(tuple(S.sketch.pts[e["ps"][0]]))] if e.get("cl") else [])
            hulls.extend(_dashed([v for i in range(len(cp) - 1) for v in (cp[i], cp[i + 1])], S.sketch.extent() * 0.015))
    lines3d(hulls, (1.0, 0.6, 0.2, 0.75), 1.2)
    prev = []
    for pl in S.preview:
        pts = [P.to_world(p) for p in P.refine(pl)]
        prev.extend(v for i in range(len(pts) - 1) for v in (pts[i], pts[i + 1]))
    lines3d(prev, PREV, 1.5)
    for poly in S.trim_lit:               # trozos que se van a recortar
        lines3d([v for i in range(len(poly) - 1) for v in (P.to_world(poly[i]), P.to_world(poly[i + 1]))], (1.0, 0.1, 0.1, 1.0), 5.0)
    if len(S.trim_path) > 1:
        strip([P.to_world(p) for p in S.trim_path], (0.6, 0.9, 1.0, 1.0), 1.5)
    gpu.state.blend_set('NONE')
