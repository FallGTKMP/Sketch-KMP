# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Cada forma del sketch como tramos Bézier cúbicos (puro Python, sin Blender).

Un tramo es (p0, h0, h1, p1): punto inicial, su tirador de salida, el tirador de entrada del final y el punto final.
- Línea: recta exacta (tiradores a 1/3 y 2/3).
- Arco / círculo: trozos de 90° como máximo con k = 4/3·tan(θ/4) (error < 0,03 % del radio).
- Elipse / tramo de elipse: la elipse es un círculo estirado, así que se estiran los mismos tramos (igual de exacto).
- Spline (Fit o Control Point): un tramo por cada curva que detecta. Cada curva de la spline es un polinomio cúbico,
  así que su Bézier es EXACTO (sale de 4 puntos de la curva) y las uniones quedan igual de suaves que en el sketch.
Lo que es de construcción y los puntos sueltos no salen (una curva no puede guardar un punto solo)."""

from __future__ import annotations

import math

from ...core import geometry_2d as geom
from ...core import spline as spl

PER = 24          # muestras por curva de spline (múltiplo de 3: se toman 4 puntos de cada curva)


def _circle_unit(t0, sweep):
    """Tramos Bézier del círculo unidad de t0 a t0+sweep (sweep > 0), como máximo 90° cada uno."""
    n = max(1, int(math.ceil(abs(sweep) / (math.pi / 2) - 1e-9)))
    d = sweep / n
    k = 4.0 / 3.0 * math.tan(d / 4.0)
    out = []
    for i in range(n):
        a, b = t0 + d * i, t0 + d * (i + 1)
        p0, p1 = (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))
        h0 = (p0[0] - k * p0[1], p0[1] + k * p0[0])
        h1 = (p1[0] + k * p1[1], p1[1] - k * p1[0])
        out.append((p0, h0, h1, p1))
    return out


def _affine(segs, c, rx, ry, rot):
    """Aplica centro, semiejes y giro a tramos del círculo unidad (sirve para círculo y elipse)."""
    cr, sr = math.cos(rot), math.sin(rot)

    def M(p):
        x, y = p[0] * rx, p[1] * ry
        return (c[0] + x * cr - y * sr, c[1] + x * sr + y * cr)
    return [tuple(M(q) for q in s) for s in segs]


def line(a, b):
    return [(a, geom.lerp(a, b, 1 / 3), geom.lerp(a, b, 2 / 3), b)]


def arc(c, r, a0, a1, full=False):
    sw = geom.TAU if full else geom.span(a0, a1)
    return _affine(_circle_unit(a0, sw), c, r, r, 0.0)


def ellipse(c, rx, ry, rot, t0=None, t1=None):
    if t0 is None:
        return _affine(_circle_unit(0.0, geom.TAU), c, rx, ry, rot)
    return _affine(_circle_unit(t0, geom.span(t0, t1)), c, rx, ry, rot)


def spline(kind, pts, closed):
    """Tramos Bézier de una spline (uno por cada curva que detecta)."""
    n = spl.span_count(kind, len(pts), closed)
    if n < 1:
        return []
    S = spl.sample(kind, pts, closed, PER)
    if closed:
        S = S + [S[0]]
    total = len(S) - 1
    per = total // n if n else total
    if per < 2:
        return [(S[i], geom.lerp(S[i], S[i + 1], 1 / 3), geom.lerp(S[i], S[i + 1], 2 / 3), S[i + 1]) for i in range(total)]

    out = []
    for i in range(n):                                   # cada curva de la spline es un polinomio cúbico: 4 muestras lo fijan exacto
        lo = i * per
        q0, q1, q2, q3 = S[lo], S[lo + per // 3], S[lo + 2 * per // 3], S[lo + per]
        b1 = tuple((-5 * q0[j] + 18 * q1[j] - 9 * q2[j] + 2 * q3[j]) / 6 for j in (0, 1))
        b2 = tuple((2 * q0[j] - 9 * q1[j] + 18 * q2[j] - 5 * q3[j]) / 6 for j in (0, 1))
        out.append((q0, b1, b2, q3))
    return out


def entity(sk, eid):
    """(tramos, cerrada) de la entidad eid, o ([], False) si no sale como curva."""
    e = sk.ents[eid]
    if e.get("cn"):
        return [], False
    t = e["t"]
    if t == "L":
        a, b = sk.line_ends(eid)
        return (line(a, b) if geom.dist(a, b) > 1e-12 else []), False
    if t == "C":
        c, r = sk.center_radius(eid)
        return arc(c, r, 0.0, 0.0, full=True), True
    if t == "A":
        c, r = sk.center_radius(eid)
        return arc(c, r, e["a0"], e["a1"]), False
    if t == "E":
        c = tuple(sk.pts[e["c"]])
        if "t0" in e:
            return ellipse(c, e["rx"], e["ry"], e["rot"], e["t0"], e["t1"]), False
        return ellipse(c, e["rx"], e["ry"], e["rot"]), True
    if t == "S":
        closed = bool(e.get("cl"))
        return spline(e["k"], [tuple(sk.pts[p]) for p in e["ps"]], closed), closed
    return [], False
