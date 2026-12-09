# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Splines: muestreo (Fit Point y Control Point) y utilidades de polilíneas. Matemática pura, sin Blender.

FIT: la curva pasa por todos los puntos (Catmull-Rom centrípeta, sin bucles ni picos).
CP:  la curva la gobiernan los puntos de control (B-spline cúbica; abierta toca el primero y el último)."""

from __future__ import annotations

import math

PER_SPAN = 16


def span_count(kind, n, closed=False):
    """Cuántas curvas (tramos) tiene una spline de n puntos. Fit: una entre cada par de puntos. Control Point: una por cada
    intervalo de nudos de la B-spline (con 4 puntos, 1; cada punto más suma otra)."""
    if n < 2:
        return 0
    if kind == "CP":
        return n if closed and n >= 3 else max(1, n - min(3, n - 1))
    return n if closed else n - 1


def _per(per, i):
    """Segmentos del tramo i (per es un número para todos o una lista con uno por tramo)."""
    if isinstance(per, (list, tuple)):
        return max(2, int(per[i] if i < len(per) else per[-1])) if per else PER_SPAN
    return max(1, int(per))


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _fit(pts, closed, per):
    n = len(pts)
    if n < 2:
        return list(pts)
    if n == 2 and not closed:
        return [pts[0], pts[1]]
    if closed:
        ext = [pts[-1]] + list(pts) + [pts[0], pts[1]]
        spans = n
    else:
        ext = [(2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1])] + list(pts) + \
              [(2 * pts[-1][0] - pts[-2][0], 2 * pts[-1][1] - pts[-2][1])]
        spans = n - 1
    out = []
    for i in range(spans):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        t0 = 0.0
        t1 = t0 + max(math.dist(p0, p1), 1e-9) ** 0.5
        t2 = t1 + max(math.dist(p1, p2), 1e-9) ** 0.5
        t3 = t2 + max(math.dist(p2, p3), 1e-9) ** 0.5
        pi = _per(per, i)
        for k in range(pi):
            t = t1 + (t2 - t1) * k / pi
            a1 = tuple((t1 - t) / (t1 - t0) * p0[j] + (t - t0) / (t1 - t0) * p1[j] for j in (0, 1))
            a2 = tuple((t2 - t) / (t2 - t1) * p1[j] + (t - t1) / (t2 - t1) * p2[j] for j in (0, 1))
            a3 = tuple((t3 - t) / (t3 - t2) * p2[j] + (t - t2) / (t3 - t2) * p3[j] for j in (0, 1))
            b1 = tuple((t2 - t) / (t2 - t0) * a1[j] + (t - t0) / (t2 - t0) * a2[j] for j in (0, 1))
            b2 = tuple((t3 - t) / (t3 - t1) * a2[j] + (t - t1) / (t3 - t1) * a3[j] for j in (0, 1))
            out.append(tuple((t2 - t) / (t2 - t1) * b1[j] + (t - t1) / (t2 - t1) * b2[j] for j in (0, 1)))
    if not closed:
        out.append(tuple(pts[-1]))
    return out


def _bspline_basis(i, p, u, knots):
    """Base de Cox-de Boor (recursiva, grados pequeños)."""
    if p == 0:
        return 1.0 if knots[i] <= u < knots[i + 1] else 0.0
    d1 = knots[i + p] - knots[i]
    d2 = knots[i + p + 1] - knots[i + 1]
    a = (u - knots[i]) / d1 * _bspline_basis(i, p - 1, u, knots) if d1 > 1e-12 else 0.0
    b = (knots[i + p + 1] - u) / d2 * _bspline_basis(i + 1, p - 1, u, knots) if d2 > 1e-12 else 0.0
    return a + b


def _cp(pts, closed, per, degree=3):
    n = len(pts)
    if n < 2:
        return list(pts)
    p = min(degree, n - 1)
    if closed and n >= 3:
        ctrl = list(pts) + list(pts[:p])
        m = len(ctrl)
        knots = [float(i) for i in range(m + p + 1)]
        lo, hi = p, m
        out = []
        for j in range(n):
            pj = _per(per, j)
            for k in range(pj):
                u = lo + j + k / pj
                x = y = 0.0
                for i in range(m):
                    w = _bspline_basis(i, p, u, knots)
                    if w:
                        x += w * ctrl[i][0]
                        y += w * ctrl[i][1]
                out.append((x, y))
        return out
    m = n
    knots = [0.0] * (p + 1) + [float(i) for i in range(1, m - p)] + [float(m - p)] * (p + 1)
    out = []
    for j in range(max(1, m - p)):
        pj = _per(per, j)
        for k in range(pj):
            u = j + k / pj
            x = y = 0.0
            for i in range(m):
                w = _bspline_basis(i, p, u, knots)
                if w:
                    x += w * pts[i][0]
                    y += w * pts[i][1]
            out.append((x, y))
    out.append(tuple(pts[-1]))
    return out


def sample(kind, pts, closed=False, per=PER_SPAN):
    """Polilínea de la spline. Si es cerrada no repite el primer punto."""
    pts = [tuple(p) for p in pts]
    if kind == "CP":
        return _cp(pts, closed, per)
    return _fit(pts, closed, per)


# ----------------------------------------------------------------- polilíneas
def seg_inter(a, b, c, d):
    """(t, u) donde el segmento ab corta al cd (0..1 cada uno) o None."""
    r = (b[0] - a[0], b[1] - a[1])
    s = (d[0] - c[0], d[1] - c[1])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-14:
        return None
    qp = (c[0] - a[0], c[1] - a[1])
    t = (qp[0] * s[1] - qp[1] * s[0]) / den
    u = (qp[0] * r[1] - qp[1] * r[0]) / den
    if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9:
        return t, u
    return None


def poly_len(poly):
    return sum(math.dist(poly[i], poly[i + 1]) for i in range(len(poly) - 1))


def point_at(poly, s):
    """Punto en el parámetro s (índice + fracción) de la polilínea."""
    i = max(0, min(int(s), len(poly) - 2))
    return _lerp(poly[i], poly[i + 1], min(max(s - i, 0.0), 1.0))


def closest(poly, p):
    """(distancia, parámetro s) del punto más cercano de la polilínea a p."""
    best = (1e300, 0.0)
    for i in range(len(poly) - 1):
        a, b = poly[i], poly[i + 1]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 < 1e-18 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
        q = (a[0] + dx * t, a[1] + dy * t)
        d = math.dist(p, q)
        if d < best[0]:
            best = (d, i + t)
    return best


def intersections(P, Q):
    """Cruces entre dos polilíneas: [(sP, sQ, punto)] ordenados por sP, sin repetidos."""
    out = []
    for i in range(len(P) - 1):
        for j in range(len(Q) - 1):
            r = seg_inter(P[i], P[i + 1], Q[j], Q[j + 1])
            if r:
                s = i + r[0]
                if not out or abs(out[-1][0] - s) > 1e-6:
                    out.append((s, j + r[1], _lerp(P[i], P[i + 1], r[0])))
    return out


def cut(poly, s0, s1):
    """Trozo de polilínea entre los parámetros s0 y s1."""
    pts = [point_at(poly, s0)]
    i0, i1 = int(math.floor(s0)) + 1, int(math.ceil(s1)) - 1
    pts += [poly[i] for i in range(i0, i1 + 1) if s0 < i < s1]
    pts.append(point_at(poly, s1))
    return pts


def resample(poly, n):
    """n puntos repartidos por longitud de arco a lo largo de la polilínea (incluye los dos extremos)."""
    L = poly_len(poly)
    if n < 2 or L < 1e-12:
        return [poly[0], poly[-1]]
    cum = [0.0]
    for i in range(len(poly) - 1):
        cum.append(cum[-1] + math.dist(poly[i], poly[i + 1]))
    out, j = [], 0
    for k in range(n):
        target = L * k / (n - 1)
        while j < len(cum) - 2 and cum[j + 1] < target:
            j += 1
        seg = cum[j + 1] - cum[j]
        out.append(_lerp(poly[j], poly[j + 1], 0 if seg < 1e-12 else (target - cum[j]) / seg))
    return out
