# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Geometría 2D pura (sin Blender): distancias, intersecciones, tangentes, arcos y puntos de curvas."""

from __future__ import annotations

import math


TAU = 2.0 * math.pi
EPS = 1e-9


def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def mul(a, k): return (a[0] * k, a[1] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1]
def cross(a, b): return a[0] * b[1] - a[1] * b[0]
def length(a): return math.hypot(a[0], a[1])
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def perp(a): return (-a[1], a[0])
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def polar(c, r, ang): return (c[0] + r * math.cos(ang), c[1] + r * math.sin(ang))
def angle_of(c, p): return math.atan2(p[1] - c[1], p[0] - c[0])


def unit(a):
    """Vector de longitud 1 (o (1, 0) si es nulo)."""
    l = length(a)
    return (a[0] / l, a[1] / l) if l > 1e-15 else (1.0, 0.0)


def span(a0, a1):
    """Barrido antihorario de a0 a a1. Dos ángulos iguales significan círculo completo."""
    s = (a1 - a0) % TAU
    return s if s > 1e-12 else TAU


def in_arc(a, a0, a1, eps=1e-9):
    """True si el ángulo a cae dentro del arco antihorario a0 -> a1."""
    return (a - a0) % TAU <= span(a0, a1) + eps


def seg_param(p, a, b):
    """Parámetro t de la proyección de p sobre la recta a-b (0 en a, 1 en b)."""
    d = sub(b, a)
    l2 = dot(d, d)
    return 0.0 if l2 < 1e-30 else dot(sub(p, a), d) / l2


def dist_point_segment(p, a, b):
    t = min(1.0, max(0.0, seg_param(p, a, b)))
    return dist(p, lerp(a, b, t))


def line_line(a, b, c, d):
    """Intersección de las rectas a-b y c-d. Devuelve (t, u) sobre cada una, o None si son paralelas."""
    r, s = sub(b, a), sub(d, c)
    den = cross(r, s)
    if abs(den) < 1e-14 * max(1.0, length(r) * length(s)):
        return None
    qp = sub(c, a)
    return cross(qp, s) / den, cross(qp, r) / den


def line_circle(a, b, c, r):
    """Parámetros t donde la recta a-b corta al círculo (c, r)."""
    d, f = sub(b, a), sub(a, c)
    A = dot(d, d)
    if A < 1e-30:
        return []
    B = 2.0 * dot(f, d)
    C = dot(f, f) - r * r
    disc = B * B - 4.0 * A * C
    if disc < -1e-12 * max(1.0, B * B):
        return []
    sq = math.sqrt(max(disc, 0.0))
    ts = [(-B - sq) / (2 * A), (-B + sq) / (2 * A)]
    return [ts[0]] if abs(ts[0] - ts[1]) < 1e-12 else ts


def circle_circle(c1, r1, c2, r2):
    """Puntos de intersección entre dos círculos."""
    d = dist(c1, c2)
    if d < 1e-12 or d > r1 + r2 + 1e-12 or d < abs(r1 - r2) - 1e-12:
        return []
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0.0))
    ux, uy = (c2[0] - c1[0]) / d, (c2[1] - c1[1]) / d
    mx, my = c1[0] + ux * a, c1[1] + uy * a
    if h < 1e-12:
        return [(mx, my)]
    return [(mx - uy * h, my + ux * h), (mx + uy * h, my - ux * h)]


def tangents_from_point(p, c, r):
    """Puntos de tangencia de las dos rectas tangentes al círculo (c, r) desde p."""
    d = dist(p, c)
    if d <= r + 1e-12:
        return []
    base, al = angle_of(c, p), math.acos(r / d)
    return [polar(c, r, base + al), polar(c, r, base - al)]


def tangent_lines(c1, r1, c2, r2):
    """Rectas tangentes comunes a dos círculos: lista de (punto en 1, punto en 2). Hasta 4."""
    d = dist(c1, c2)
    if d < 1e-12:
        return []
    phi = angle_of(c1, c2)
    out = []
    for ext in (True, False):
        cosb = (r2 - r1) / d if ext else -(r1 + r2) / d
        if abs(cosb) > 1.0:
            continue
        g = math.acos(cosb)
        for s in (1, -1):
            n = (math.cos(phi + s * g), math.sin(phi + s * g))
            p1 = (c1[0] - r1 * n[0], c1[1] - r1 * n[1])
            k = -r2 if ext else r2
            p2 = (c2[0] + k * n[0], c2[1] + k * n[1])
            out.append((p1, p2))
    return out


def circle_3pts(a, b, c):
    """Centro y radio del círculo que pasa por tres puntos (None si son colineales)."""
    d = 2.0 * (a[0] * (b[1] - c[1]) + b[0] * (c[1] - a[1]) + c[0] * (a[1] - b[1]))
    if abs(d) < 1e-14:
        return None
    a2, b2, c2 = dot(a, a), dot(b, b), dot(c, c)
    ux = (a2 * (b[1] - c[1]) + b2 * (c[1] - a[1]) + c2 * (a[1] - b[1])) / d
    uy = (a2 * (c[0] - b[0]) + b2 * (a[0] - c[0]) + c2 * (b[0] - a[0])) / d
    return (ux, uy), dist((ux, uy), a)


def arc_3pts(a, b, c):
    """Arco por tres puntos: (centro, radio, a0, a1) en sentido antihorario pasando por b."""
    res = circle_3pts(a, b, c)
    if res is None:
        return None
    ctr, r = res
    aa, ab, ac = angle_of(ctr, a), angle_of(ctr, b), angle_of(ctr, c)
    if in_arc(ab, aa, ac):
        return ctr, r, aa, ac
    return ctr, r, ac, aa


def arc_points(c, r, a0, a1, res):
    """Puntos de un arco; la cantidad de segmentos sale de la resolución (segmentos por vuelta completa)."""
    s = span(a0, a1)
    n = max(2, int(math.ceil(res * s / TAU - 1e-9)))
    return [polar(c, r, a0 + s * i / n) for i in range(n + 1)]


def circle_points(c, r, res):
    n = max(3, int(res))
    return [polar(c, r, TAU * i / n) for i in range(n)]


def ellipse_points(c, rx, ry, rot, res):
    """Puntos de una elipse completa (centro c, semiejes rx y ry, giro rot); `res` segmentos."""
    n = max(int(round(res)), 12)
    cr, sr = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        t = TAU * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((c[0] + x * cr - y * sr, c[1] + x * sr + y * cr))
    return out


def ellipse_at(c, rx, ry, rot, t):
    """Punto de la elipse para el parámetro t (ángulo paramétrico, no el polar)."""
    x, y = rx * math.cos(t), ry * math.sin(t)
    cr, sr = math.cos(rot), math.sin(rot)
    return (c[0] + x * cr - y * sr, c[1] + x * sr + y * cr)


def ellipse_param(c, rx, ry, rot, p):
    """Parámetro t del punto de la elipse más parecido a p (0..2pi)."""
    cr, sr = math.cos(rot), math.sin(rot)
    dx, dy = p[0] - c[0], p[1] - c[1]
    x, y = dx * cr + dy * sr, -dx * sr + dy * cr
    return math.atan2(y / ry, x / rx) % TAU


def ellipse_arc_points(c, rx, ry, rot, res, t0, t1):
    """Puntos de un tramo de elipse (de t0 a t1, antihorario); `res` = segmentos por vuelta completa."""
    sp = span(t0, t1)
    n = max(2, int(math.ceil(res * sp / TAU - 1e-9)))
    return [ellipse_at(c, rx, ry, rot, t0 + sp * i / n) for i in range(n + 1)]


def ellipse_implicit(c, rx, ry, rot, p):
    """Vale 0 sobre la elipse, <0 dentro, >0 fuera (en unidades de longitud aproximadas)."""
    cr, sr = math.cos(rot), math.sin(rot)
    dx, dy = p[0] - c[0], p[1] - c[1]
    x, y = (dx * cr + dy * sr) / rx, (-dx * sr + dy * cr) / ry
    return (math.hypot(x, y) - 1.0) * min(rx, ry)


def ellipse_extreme_param(c, rx, ry, rot, p, far=False, n=96):
    """Parámetro t del punto de la elipse más cercano (o más lejano con far=True) a p."""
    cr, sr = math.cos(rot), math.sin(rot)
    dx, dy = p[0] - c[0], p[1] - c[1]
    px, py = dx * cr + dy * sr, -dx * sr + dy * cr
    sgn = -1.0 if far else 1.0
    g = lambda t: sgn * math.hypot(rx * math.cos(t) - px, ry * math.sin(t) - py)
    step = TAU / n
    best = min(range(n), key=lambda i: g(i * step))
    lo, hi = (best - 1) * step, (best + 1) * step
    phi = 0.6180339887
    for _ in range(40):
        m1, m2 = hi - phi * (hi - lo), lo + phi * (hi - lo)
        if g(m1) < g(m2):
            hi = m2
        else:
            lo = m1
    return ((lo + hi) / 2) % TAU


def ellipse_extreme_dist(c, rx, ry, rot, p, far=False, n=96):
    """Distancia mínima (o máxima con far=True) de un punto a la curva de la elipse."""
    return geom_dist(p, ellipse_at(c, rx, ry, rot, ellipse_extreme_param(c, rx, ry, rot, p, far, n)))


def geom_dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])
