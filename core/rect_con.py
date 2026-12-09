# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Restricción especial RECTANGLE (RECT_C): mantiene la forma de rectángulo y, si tiene centro, lo mantiene en su punto.

Forma guardada: {"k": "RECT_C", "r": [l0, l1, l2, l3] (+ [punto_centro] si tiene centro)}.
- Forma: tres esquinas a 90° (lados consecutivos perpendiculares) -> el rectángulo puede crecer, girar y moverse
  pero sigue siendo rectángulo (aunque se quiten sus H/V o se gire).
- Centro: el punto medio de las cuatro esquinas (cruce de los lados, sirve aunque las esquinas tengan fillet/chaflán)
  coincide con el punto centro. Si el centro se puso en el origen o en un punto de la proyección, el rectángulo
  se puede estirar pero su centro no se mueve de allí; si el centro es libre, al arrastrarlo se mueve el rectángulo entero."""

from __future__ import annotations

from . import geometry_2d as geom


def lines(c):
    return c["r"][:4]


def center_ref(c):
    """El punto centro (id) o None."""
    return c["r"][4] if len(c["r"]) > 4 else None


def corners(sk, c):
    """Las cuatro esquinas: cruce de cada par de lados consecutivos (None si dos lados seguidos son paralelos)."""
    ls = [sk.line_ends(l) for l in lines(c)]
    out = []
    for i in range(4):
        (a, b), (p, q) = ls[i], ls[(i + 1) % 4]
        hit = geom.line_line(a, b, p, q)
        if hit is None:
            return None
        out.append(geom.lerp(a, b, hit[0]))
    return out


def center(sk, c):
    cs = corners(sk, c)
    if not cs:
        return None
    return (sum(p[0] for p in cs) / 4.0, sum(p[1] for p in cs) / 4.0)


def _shape_pairs(sk, c):
    """Pares de lados seguidos que necesitan la condición de 90°: solo los que no quedan ya resueltos por H/V.
    Sin esto habría restricciones repetidas (H/V + 90°) y, a mitad de un arrastre, el resolutor creería que el
    rectángulo no tiene libertad y lo dejaría rígido (sin dinamismo)."""
    ls = lines(c)
    axis = {r[0] for k in sk.cons if k["k"] in ("HORIZONTAL", "VERTICAL") and len(k["r"]) == 1 for r in [k["r"]] if r[0] in ls}
    group = {l: ("axis" if l in axis else l) for l in ls}
    out = []
    for i in range(4):
        a, b = ls[i], ls[(i + 1) % 4]
        ga, gb = group[a], group[b]
        if ga != gb:                                     # une los dos grupos: así salen justo las condiciones necesarias
            out.append((a, b))
            for l in ls:
                if group[l] == gb:
                    group[l] = ga
    return out


def residual(sk, c):
    """Residuos de forma (los 90° que faltan) y del centro (2)."""
    out = []
    for la, lb in _shape_pairs(sk, c):
        a1, b1 = sk.line_ends(la)
        a2, b2 = sk.line_ends(lb)
        d1, d2 = geom.sub(b1, a1), geom.sub(b2, a2)
        out.append(geom.dot(d1, d2) / (max(geom.length(d1), 1e-12) * max(geom.length(d2), 1e-12)))
    cr = center_ref(c)
    if cr is not None:
        m = center(sk, c)
        p = sk.ref_pos(cr)
        out += [0.0, 0.0] if m is None else [p[0] - m[0], p[1] - m[1]]
    return out


def res_len(c, sk=None):
    n = len(_shape_pairs(sk, c)) if sk is not None else 3
    return n + (2 if center_ref(c) is not None else 0)
