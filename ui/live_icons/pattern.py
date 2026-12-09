# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos animados de PATTERN: Mirror, Synchronization, arrays rectangulares y circulares (y sus variantes), Edit Array."""

from __future__ import annotations

import math

from .prims import D, F, L, arc, arrow_head, circle, dashes, loop, point_at, quad_tris, rect, rot


def _sq(cx, cy, s, role="main", a=0.0, filled=False):
    pts = rot(rect(cx - s, cy - s, cx + s, cy + s), a, cx, cy)
    if filled:
        return F(quad_tris(cx - s, cy - s, cx + s, cy + s) if a == 0 else
                 [(pts[0], pts[1], pts[2]), (pts[0], pts[2], pts[3])], role)
    return L(pts, role, 1.0)


def _pop(t, h, k, n):
    """Tamaño 'latido' de la copia k (las copias se encienden una tras otra)."""
    return 1.0 + 0.35 * h * max(0.0, math.sin(math.tau * (loop(t, 0.9) - k / n)))


# ----------------------------------------------------------------- espejo
def mirror(t, h):
    fl = math.cos(math.tau * loop(t, 0.5)) if h > 0.01 else 1.0
    fl = 1.0 - h + h * fl
    left = [(-0.15, -0.6), (-0.95, 0.0), (-0.15, 0.6), (-0.15, -0.6)]
    right = [(-x * fl, y) for x, y in left]               # la copia 'gira' sobre el eje
    out = [*[L(d, "ink", 0.9) for d in dashes([(0, -1.0), (0, 1.0)], 5, 0.6, loop(t, 0.6) * h)],
           F([(left[0], left[1], left[2])], "main"), L(right, "hot", 1.1)]
    return out


def mirror_sync(t, h):
    a = 360 * loop(t, 0.35) * h
    top = rot(arc(0, 0, 0.5, 30, 150, 10), a)
    bot = rot(arc(0, 0, 0.5, 210, 330, 10), a)
    return [L(top, "main", 1.1), F(arrow_head(top[-1], top[-3], 0.26), "main"),
            L(bot, "hot", 1.1), F(arrow_head(bot[-1], bot[-3], 0.26), "hot"),
            F([((-0.95, -0.35), (-0.55, 0.0), (-0.95, 0.35))], "ink"), F([((0.95, -0.35), (0.55, 0.0), (0.95, 0.35))], "ink")]


# ----------------------------------------------------------------- arrays rectangulares
def rectangular(t, h):
    out = []
    k = 0
    for j, y in enumerate((0.5, -0.5)):
        for i, x in enumerate((-0.5, 0.5)):
            s = 0.3 * _pop(t, h, k, 4)
            out.append(_sq(x, y, s, "main" if k else "hot", filled=(k == 0)))
            k += 1
    return out


def rpat_quad(t, h):
    out = [_sq(-0.55, -0.55, 0.26, "hot", filled=True)]
    for k, (x, y) in enumerate(((0.2, -0.55), (-0.55, 0.2), (0.2, 0.2))):
        out.append(_sq(x, y, 0.26 * _pop(t, h, k + 1, 4)))
    out += [L([(0.62, -0.85), (0.95, -0.55), (0.62, -0.25)], "ink", 0.8), L([(-0.85, 0.62), (-0.55, 0.95), (-0.25, 0.62)], "ink", 0.8)]
    return out


def rpat_center(t, h):
    out = [_sq(0, 0, 0.28, "hot", filled=True)]
    for k, (x, y) in enumerate(((-0.75, 0), (0, 0.75), (0.75, 0), (0, -0.75))):
        out.append(_sq(x, y, 0.17 * _pop(t, h, k, 4)))
    return out


def rpat_points(t, h):
    tri = [(-0.8, -0.6), (0.8, -0.6), (0, 0.8), (-0.8, -0.6)]
    out = [L(tri, "ghost", 0.8)]
    pts = [(-0.8, -0.6), (0.8, -0.6), (0, 0.8), (0, -0.6), (0.4, 0.1), (-0.4, 0.1)]
    for k, (x, y) in enumerate(pts):
        out.append(_sq(x, y, 0.13 * _pop(t, h, k, len(pts)), "hot" if k == 0 else "main", filled=(k == 0)))
    return out


def rpat_path(t, h):
    path = [(-1, -0.7), (-0.2, -0.7), (0.3, 0.1), (1, 0.5)]
    out = [L(path, "ghost", 0.8)]
    for k in range(3):
        f = (k / 3 + loop(t, 0.25) * h) % 1.0 if h > 0.01 else (0.15 + k * 0.35)
        x, y = point_at(path, f)
        out.append(_sq(x, y, 0.16, "hot" if k == 0 else "main", a=35 * f))
    return out


def rpat_fill(t, h):
    out = [L(rect(-0.95, -0.8, 0.95, 0.8), "ink", 0.9)]
    k = 0
    for x in (-0.5, 0.0, 0.5):
        for y in (-0.38, 0.38):
            out.append(_sq(x, y, 0.13 * _pop(t, h, k, 6), "main", filled=(k == 0)))
            k += 1
    return out


# ----------------------------------------------------------------- arrays circulares
def _orbit(t, h, n=6, r=0.72, s=0.16, ry=None, a0=90, a1=None, center=True):
    out = []
    ry = r if ry is None else ry
    spin = 360 * loop(t, 0.18) * h
    for k in range(n):
        a = math.radians((a0 + (360 if a1 is None else a1 - a0) * k / (n if a1 is None else max(1, n - 1))) + spin)
        out.append(D(r * math.cos(a), ry * math.sin(a), s * (1.0 + 0.3 * h * max(0.0, math.sin(math.tau * loop(t, 0.9) - k))),
                     "hot" if k == 0 else "main"))
    if center:
        out.append(D(0, 0, 0.09, "ink"))
    return out


def circular(t, h):
    return [L(circle(0, 0, 0.72, 36), "ghost", 0.7)] + _orbit(t, h)


def cpat_point(t, h):
    return [L(circle(0, 0, 0.7, 36), "ghost", 0.7), L([(-0.15, 0), (0.15, 0)], "ink", 0.8),
            L([(0, -0.15), (0, 0.15)], "ink", 0.8)] + _orbit(t, h, 3, 0.7, 0.15, center=False)


def cpat_object(t, h):
    return [L(circle(0, 0, 0.28, 16), "ink", 0.9)] + _orbit(t, h, 6, 0.75, 0.15, center=False)


def cpat_circle(t, h):
    return [L(circle(0, 0, 0.8, 36), "ink", 0.9)] + _orbit(t, h, 4, 0.8, 0.16)


def cpat_ellipse(t, h):
    return [L(circle(0, 0, 0.95, 36, 0.55), "ink", 0.9)] + _orbit(t, h, 4, 0.95, 0.15, ry=0.55, a0=0)


def cpat_arc(t, h):
    return [L(arc(0, 0, 0.8, -20, 200, 22), "ink", 0.9)] + _orbit(t, h * 0.25, 4, 0.8, 0.15, a0=-20, a1=200)


def cpat_spline(t, h):
    pts = [(-1 + 2 * i / 20, 0.5 * math.sin(i / 20 * math.tau)) for i in range(21)]
    out = [L(pts, "ink", 0.9)]
    for k in range(4):
        f = (k / 4 + loop(t, 0.25) * h) % 1.0 if h > 0.01 else 0.1 + k * 0.27
        out.append(D(*point_at(pts, f), 0.14, "hot" if k == 0 else "main"))
    return out


def edit_array(t, h):
    out = [_sq(-0.62, -0.62, 0.26, "main"), _sq(0.05, -0.62, 0.26, "main"), _sq(-0.62, 0.05, 0.26, "main")]
    w = 10 * h * math.sin(t * 5.0)
    pencil = rot([(0.15, 0.15), (0.85, 0.85)], w, 0.15, 0.15)
    out += [L(pencil, "hot", 1.6), F(arrow_head((0.1, 0.1), (0.4, 0.4), 0.25), "hot")]
    return out


ICONS = {"MIRROR": mirror, "MIRROR_SYNC": mirror_sync, "RECTANGULAR": rectangular, "RPAT_QUAD": rpat_quad,
         "RPAT_CENTER": rpat_center, "RPAT_POINTS": rpat_points, "RPAT_PATH": rpat_path, "RPAT_FILL": rpat_fill,
         "CIRCULAR": circular, "CPAT_POINT": cpat_point, "CPAT_OBJECT": cpat_object, "CPAT_CIRCLE": cpat_circle,
         "CPAT_ELLIPSE": cpat_ellipse, "CPAT_ARC": cpat_arc, "CPAT_SPLINE": cpat_spline, "EDIT_ARRAY": edit_array}
PARENT = {k: "RECTANGULAR" for k in ("RPAT_QUAD", "RPAT_CENTER", "RPAT_POINTS", "RPAT_PATH", "RPAT_FILL")}
PARENT.update({k: "CIRCULAR" for k in ("CPAT_POINT", "CPAT_OBJECT", "CPAT_CIRCLE", "CPAT_ELLIPSE", "CPAT_ARC", "CPAT_SPLINE")})
