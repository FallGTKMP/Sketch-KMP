# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Crear dimensiones (longitud, radio, distancia, ángulo) con el valor actual."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom


def make_dimension(sk, first, second):
    """Dimensión a partir de dos clics (como en CAD):
    punto+punto = distancia; línea+línea = ángulo; línea y vacío = longitud; círculo/arco = radio."""
    if first[0] == "point":
        if second and second[0] == "point" and second[1] != first[1]:
            return {"k": "DISTANCE", "r": [first[1], second[1]],
                    "v": geom.dist(sk.ref_pos(first[1]), sk.ref_pos(second[1]))}
        return None
    if first[0] == "spline":
        from ..core import spline as spl
        return {"k": "SPLINE_LEN", "r": [first[1]], "v": spl.poly_len(sk.spline_poly(first[1], closed_loop=True))}
    if first[0] == "ellipse":
        w = first[2] if len(first) > 2 else "A"
        e = sk.ents[first[1]]
        return {"k": "ELLIPSE_" + w, "r": [first[1]], "v": 2 * e["rx" if w == "A" else "ry"]}
    if first[0] == "circle":
        return {"k": "RADIUS", "r": [first[1]], "v": sk.ents[first[1]]["r"]}
    if second and second[0] == "line" and second[1] != first[1]:
        l1, l2 = first[1], second[1]
        e1, e2 = sk.ents[l1], sk.ents[l2]
        shared = next(((p, e1["a"] == p, e2["a"] == p) for p in (e1["a"], e1["b"]) if p in (e2["a"], e2["b"])), None)
        f = [1, 1] if shared is None else [1 if shared[1] else -1, 1 if shared[2] else -1]
        d1 = geom.mul(geom.sub(*reversed(sk.line_ends(l1))), f[0])
        d2 = geom.mul(geom.sub(*reversed(sk.line_ends(l2))), f[1])
        return {"k": "ANGLE", "r": [l1, l2], "f": f, "v": math.atan2(geom.cross(d1, d2), geom.dot(d1, d2))}
    a, b = sk.line_ends(first[1])
    return {"k": "LENGTH", "r": [first[1]], "v": geom.dist(a, b)}
