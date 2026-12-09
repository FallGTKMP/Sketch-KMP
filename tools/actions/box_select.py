# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Selección por rectángulo (arrastrar en vacío) y selección de restricciones, para borrarlas de golpe.

Arrastrar de izquierda a derecha elige lo que queda ENTERO dentro; de derecha a izquierda, lo que el rectángulo toca.
Shift suma a la selección. 'Select' elige geometría; 'Select Constraints' elige solo restricciones y cotas."""

from __future__ import annotations

import math

from ...ui.dimension_draw import to_px


def start_box(S, m, add=False):
    """Empieza el rectángulo en el píxel m."""
    S.box = {"a": m, "b": m, "add": add}


def move_box(S, m):
    S.box["b"] = m


def _inside(r, p):
    return r[0] <= p[0] <= r[2] and r[1] <= p[1] <= r[3]


def _seg_hits(r, a, b):
    """¿El segmento a-b cruza el rectángulo r? (Liang-Barsky)"""
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - r[0]), (dx, r[2] - a[0]), (-dy, a[1] - r[1]), (dy, r[3] - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return False
    return True


def _entity_hit(pts, closed, r, crossing):
    if not pts:
        return False
    if not crossing:
        return all(_inside(r, p) for p in pts)
    if any(_inside(r, p) for p in pts):
        return True
    seq = pts + ([pts[0]] if closed else [])
    return any(_seg_hits(r, seq[i], seq[i + 1]) for i in range(len(seq) - 1))


def entities_in(S, rect, crossing):
    """Ids de las entidades que cumplen el rectángulo (en píxeles)."""
    hits = set()
    for eid, pl, closed in S.polys():
        px = [to_px(S, p) for p in pl]
        if all(px) and _entity_hit(px, closed, rect, crossing):
            hits.add(eid)
    for eid, e in S.sketch.ents.items():
        if e["t"] == "P":
            p = to_px(S, S.sketch.pts[e["p"]])
            if p and _inside(rect, p):
                hits.add(eid)
    return hits


def cons_rects(S):
    """Lo que se puede elegir: con Select Dimensions solo las cotas, con Select Constraints solo las restricciones."""
    return list(S.label_rects) if S.tool == 'SELECT_DIMS' else list(S.cons_rects)


def cons_in(S, rect, crossing):
    out = set()
    for i, r in cons_rects(S):
        full = rect[0] <= r[0] and rect[1] <= r[1] and r[2] <= rect[2] and r[3] <= rect[3]
        touch = not (r[2] < rect[0] or r[0] > rect[2] or r[3] < rect[1] or r[1] > rect[3])
        if (touch if crossing else full):
            out.add(i)
    return out


def end_box(S):
    """Suelta el rectángulo y aplica la selección."""
    b, S.box = S.box, None
    if not b:
        return
    a, e = b["a"], b["b"]
    if math.hypot(e[0] - a[0], e[1] - a[1]) < 4:          # fue un clic en vacío: limpia (salvo con Shift)
        if not b["add"]:
            S.select(set())
            S.sel_cons = set()
        return
    rect = (min(a[0], e[0]), min(a[1], e[1]), max(a[0], e[0]), max(a[1], e[1]))
    crossing = e[0] < a[0]
    if S.tool in ('SELECT_CONS', 'SELECT_DIMS', 'SELECT_SPEC'):
        hits = cons_in(S, rect, crossing)
        S.sel_cons = (S.sel_cons | hits) if b["add"] else hits
        S.msg = "%d %s selected - Delete removes them" % (len(S.sel_cons), "dimension(s)" if S.tool == 'SELECT_DIMS' else ("special constraint(s)" if S.tool == 'SELECT_SPEC' else "constraint(s)"))
    elif S.pbox and S.pbox["kind"] == "SYNC":                # Sync: el recuadro suma a lo que se está eligiendo (A, B o ejes)
        hits = entities_in(S, rect, crossing)
        key = S.pbox["target"]
        if key == "axes":
            hits = {h for h in hits if S.sketch.ents[h]["t"] == "L"}
        S.pbox[key] = S.pbox[key] + sorted(h for h in hits if h not in S.pbox[key])
        S.msg = "%d item(s) on this side" % len(S.pbox[key])
    else:
        hits = entities_in(S, rect, crossing)
        S.select((S.sel | hits) if b["add"] else hits)
        S.msg = "%d element(s) selected - Delete removes them" % len(S.sel)


def cons_press(S, event):
    """Clic con 'Select Constraints': elige una restricción o cota; en vacío empieza el rectángulo."""
    m = S.mouse
    hit = [(i, r) for i, r in cons_rects(S) if r[0] <= m[0] <= r[2] and r[1] <= m[1] <= r[3]]
    if not hit:
        start_box(S, m, event.shift)
        return
    i = min(hit, key=lambda ir: (ir[1][2] - ir[1][0]) * (ir[1][3] - ir[1][1]))[0]
    if event.shift:
        S.sel_cons = S.sel_cons ^ {i}
    else:
        S.sel_cons = {i}
