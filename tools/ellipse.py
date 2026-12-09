# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Elipse: centro, extremo del primer eje y un punto que da el otro semieje."""

from __future__ import annotations

from ..core import geometry_2d as geom


def make_ellipse(sk, st, pts):
    c, p1, p2 = pts[0], pts[1], pts[2]
    rx = geom.dist(c, p1)
    if rx < 1e-9:
        return False
    u = geom.unit(geom.sub(p1, c))
    ry = abs(geom.cross(u, geom.sub(p2, c)))
    if ry < 1e-9:
        return False
    eid = sk.nid("e")
    sk.ents[eid] = {"t": "E", "c": sk.connect(c), "rx": rx, "ry": ry, "rot": geom.angle_of(c, p1)}
    inf = getattr(st, "ell_infer", None)                 # el eje quedó pegado a la horizontal/vertical: se añade la restricción
    if inf in ("H", "V"):
        sk.cons.append({"k": "HORIZONTAL" if inf == "H" else "VERTICAL", "r": [eid]})
    st.ell_infer = None
    return True
