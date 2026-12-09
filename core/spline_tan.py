# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Tangencia de una spline con una línea, círculo, arco o elipse.
Idea: cada forma tiene una distancia con signo (positiva fuera). La spline es tangente cuando esa distancia, medida a lo largo de la
spline, toca el cero sin cruzarlo: es decir, un mínimo (o un máximo) local que vale 0."""

from __future__ import annotations

import math


def sdf(sk, oid):
    """Función p -> distancia con signo a la forma oid (línea: a un lado +, al otro -; círculo/arco/elipse: fuera +)."""
    e = sk.ents[oid]
    if e["t"] == "L":
        a, b = sk.line_ends(oid)
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1e-12
        return lambda p: (dx * (p[1] - a[1]) - dy * (p[0] - a[0])) / ln
    if e["t"] in ("C", "A"):
        c, r = sk.center_radius(oid)
        return lambda p: math.hypot(p[0] - c[0], p[1] - c[1]) - r
    c = tuple(sk.pts[e["c"]])
    rx, ry, rot = e["rx"], e["ry"], e["rot"]
    co, si = math.cos(rot), math.sin(rot)

    def f(p):                                           # distancia aproximada (primer orden) a la elipse
        x, y = p[0] - c[0], p[1] - c[1]
        u, v = x * co + y * si, -x * si + y * co
        g = (u / rx) ** 2 + (v / ry) ** 2 - 1.0
        gr = math.hypot(2 * u / (rx * rx), 2 * v / (ry * ry))
        return g / gr if gr > 1e-12 else -min(rx, ry)
    return f


def extremes(P, f, closed=False):
    """Mínimos y máximos locales de f a lo largo de la polilínea P: [(valor, parámetro s, punto)].
    Si closed, P no repite el primer punto y la polilínea se cierra sola."""
    n = len(P)
    if n < 3:
        return []
    vals = [f(p) for p in P]
    out = []
    rng = range(n) if closed else range(1, n - 1)
    for i in rng:
        a, b, c = vals[(i - 1) % n], vals[i], vals[(i + 1) % n]
        is_min, is_max = b <= a and b <= c and (b < a or b < c), b >= a and b >= c and (b > a or b > c)
        if not (is_min or is_max):
            continue
        p0, p1, p2 = P[(i - 1) % n], P[i], P[(i + 1) % n]

        def at(u):
            q, r, w = (p0, p1, u) if u <= 1 else (p1, p2, u - 1)
            return (q[0] + (r[0] - q[0]) * w, q[1] + (r[1] - q[1]) * w)
        lo, hi = 0.0, 2.0
        sg = 1.0 if is_min else -1.0
        for _ in range(34):                            # búsqueda ternaria del extremo dentro de los dos tramos vecinos
            m1, m2 = lo + (hi - lo) / 3, hi - (hi - lo) / 3
            if sg * f(at(m1)) < sg * f(at(m2)):
                hi = m2
            else:
                lo = m1
        u = (lo + hi) / 2
        s = i - 1 + u
        if closed:
            s %= n
        out.append((f(at(u)), s, at(u)))
    return out


def spline_points(sk, sid):
    """(polilínea, cerrada) de la spline sin repetir el primer punto."""
    e = sk.ents[sid]
    return sk.spline_poly(sid), bool(e.get("cl"))


def tangent_value(sk, sid, oid):
    """Cuánto le falta a la spline sid para ser tangente a oid: el valor de la distancia con signo en el extremo local más cercano a 0."""
    P, closed = spline_points(sk, sid)
    f = sdf(sk, oid)
    ex = extremes(P, f, closed)
    if ex:
        return min((v for v, _s, _p in ex), key=abs)
    return min((f(p) for p in P), key=abs) if P else 0.0


def contact(sk, sid, oid, tol=None):
    """Punto donde la spline sid toca (tangente) a oid, o None si no la toca a menos de tol."""
    P, closed = spline_points(sk, sid)
    if tol is None:
        tol = 2e-3 * max(1.0, sk.extent())
    ex = extremes(P, sdf(sk, oid), closed)
    ex = [x for x in ex if abs(x[0]) <= tol]
    if not ex:
        return None
    v, s, p = min(ex, key=lambda x: abs(x[0]))
    return p


def end_state(sk, sid, oid, end):
    """Tangencia en un extremo de la spline (end 0 = inicio, -1 = final): [distancia del extremo a la forma, pendiente de esa distancia]."""
    P, closed = spline_points(sk, sid)
    if len(P) < 2 or closed:
        return [0.0, 0.0]
    f = sdf(sk, oid)
    p0, p1 = (P[0], P[1]) if not end else (P[-1], P[-2])
    h = max(math.hypot(p1[0] - p0[0], p1[1] - p0[1]), 1e-12)
    return [f(p0), (f(p1) - f(p0)) / h * 0.05 * max(1.0, sk.extent())]


def residual(sk, sid, oid, end=None):
    """Residuos de la restricción Tangent de una spline (end = extremo donde toca, o None si toca en el interior)."""
    return [tangent_value(sk, sid, oid)] if end is None else end_state(sk, sid, oid, end)
