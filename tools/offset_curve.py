# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Offset de elipses (enteras o tramos) y splines.

La curva paralela a una elipse NO es otra elipse (como en AutoCAD, sale una spline): se toman puntos de la curva,
se desplazan a lo largo de su normal exacta y por ellos pasa una spline FIT. Con splines se hace igual."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom
from ..core.offset_link import samples


def signed_distance(sk, eid, cur):
    """Distancia con signo del cursor a la curva (positiva hacia el lado de la normal)."""
    sm, _closed = samples(sk, eid)
    p, n = min(sm, key=lambda q: geom.dist(q[0], cur))
    e = sk.ents[eid]
    if e["t"] == "E":
        c, rx, ry, rot = tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"]
        f = geom.ellipse_implicit(c, rx, ry, rot, cur)
        pe = geom.ellipse_at(c, rx, ry, rot, geom.ellipse_param(c, rx, ry, rot, cur))
        return math.copysign(geom.dist(cur, pe), f)
    return geom.dot(geom.sub(cur, p), n)


def make(sk, eid, sd):
    """Crea la spline paralela a distancia sd. Devuelve su id o None si no cabe (la curva se cruzaría)."""
    if abs(sd) < 1e-9:
        return None
    e = sk.ents[eid]
    if e["t"] == "E" and sd < 0 and -sd >= min(e["rx"], e["ry"]) ** 2 / max(e["rx"], e["ry"]) * 0.999:
        return None                                       # hacia dentro más que la curvatura mínima: haría picos
    sm, closed = samples(sk, eid)
    pts = [geom.add(p, geom.mul(n, sd)) for p, n in sm]
    if len(pts) < 3:
        return None
    new = sk.add_spline("FIT", pts, closed)
    if new and e.get("cn"):
        sk.ents[new]["cn"] = True
    if new and len(sk.ents[new]["ps"]) == len(sm):        # cota editable de la distancia (la copia sigue al original)
        sk.cons.append({"k": "OFFSET_C", "r": [eid, new], "v": abs(sd), "s": 1 if sd > 0 else -1})
    return new
