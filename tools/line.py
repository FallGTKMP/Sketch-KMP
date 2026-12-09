# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Herramientas de línea: dos puntos, desde el punto medio y tangente a círculos."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom


def make_line(sk, st, pts):
    """Línea entre el primer y el último clic."""
    a, b = pts[0], pts[-1]
    if geom.dist(a, b) < 1e-9:
        return False
    eid = sk.add_line(a, b)
    infer = getattr(st, "infer", None)            # el cursor estaba pegado a la horizontal/vertical: se añade la restricción
    if infer == "H":
        sk.add_con({"k": "HORIZONTAL", "r": [eid]})
    elif infer == "V":
        sk.add_con({"k": "VERTICAL", "r": [eid]})
    return True


def make_line_mid(sk, st, pts):
    """Línea cuyo punto medio es el primer clic (queda con una restricción de punto medio)."""
    a, b = pts[0], pts[-1]
    if geom.dist(a, b) < 1e-9:
        return False
    eid = sk.add_line(geom.sub(geom.mul(a, 2), b), b)
    sk.cons.append({"k": "MIDPOINT", "r": [sk.connect(a), eid]})
    return True


def tangent_line(sk, st, cur, tol):
    """Línea tangente. Usa el centro y radio guardados del círculo/arco, aunque haya sido recortado."""
    if not st.ref:
        eid = sk.nearest(cur, tol, ("C", "A", "E"))
        if eid:
            st.ref, st.pts = [eid], [cur]
        return False
    c1, first = st.ref[0], st.pts[0]
    if sk.ents[c1]["t"] == "E":                          # elipse: tangente desde un punto libre
        return _ellipse_tangent(sk, st, c1, first, cur)
    C1, r1 = sk.center_radius(c1)
    eid2 = sk.nearest(cur, tol, ("C", "A"))
    if eid2 and eid2 != c1:
        C2, r2 = sk.center_radius(eid2)
        cand = geom.tangent_lines(C1, r1, C2, r2)
        if not cand:
            return False
        p1, p2 = min(cand, key=lambda t: geom.dist(t[0], first) + geom.dist(t[1], cur))
        eid = sk.add_line(p1, p2)
        e = sk.ents[eid]
        sk.cons += [{"k": "TANGENT", "r": [eid, c1]}, {"k": "TANGENT", "r": [eid, eid2]},
                    {"k": "ONCIRCLE", "r": [e["a"], c1]}, {"k": "ONCIRCLE", "r": [e["b"], eid2]}]
    else:
        cand = geom.tangents_from_point(cur, C1, r1)
        if not cand:
            return False
        t = min(cand, key=lambda q: geom.dist(q, first))
        eid = sk.add_line(cur, t)
        sk.cons += [{"k": "TANGENT", "r": [eid, c1]}, {"k": "ONCIRCLE", "r": [sk.ents[eid]["b"], c1]}]
    st.reset()
    return True


def _ellipse_tangent(sk, st, eid, first, cur):
    """Línea desde el punto 'cur' tangente a la elipse (la que queda del lado donde se hizo el primer clic)."""
    e = sk.ents[eid]
    c, rx, ry, rot = tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"]
    cr, sr = math.cos(rot), math.sin(rot)

    def loc(p):
        dx, dy = p[0] - c[0], p[1] - c[1]
        return ((dx * cr + dy * sr) / rx, (-dx * sr + dy * cr) / ry)

    def back(q):
        x, y = q[0] * rx, q[1] * ry
        return (c[0] + x * cr - y * sr, c[1] + x * sr + y * cr)
    tp = geom.tangents_from_point(loc(cur), (0.0, 0.0), 1.0)
    if not tp:
        st.msg = "Click a point outside the ellipse"
        return False
    pts = [back(q) for q in tp]
    t = min(pts, key=lambda q: geom.dist(q, first))
    eid2 = sk.add_line(cur, t)
    sk.cons += [{"k": "TANGENT", "r": [eid2, eid]}, {"k": "ONCIRCLE", "r": [sk.ents[eid2]["b"], eid]}]
    st.reset()
    return True
