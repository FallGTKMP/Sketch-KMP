# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos animados de las restricciones (se usan como CK_<id>, igual que los iconos de siempre).
Cada uno 'muestra' lo que hace: los puntos se juntan, las líneas se ponen paralelas, el candado se cierra..."""

from __future__ import annotations

import math

from .prims import D, F, L, arc, circle, loop, lp, quad_tris, rect, rot, wave


def _settle(t, h, speed=0.8):
    """0 = desordenado, 1 = ya cumple la restricción. En reposo vale 1; con hover hace el gesto en bucle."""
    if h <= 0.01:
        return 1.0
    f = loop(t, speed)
    k = min(1.0, f * 1.8) if f < 0.75 else 1.0
    k = 1.0 - (1.0 - k) ** 3
    return 1.0 - h + h * k


def coincident(t, h):
    s = _settle(t, h)
    a = lp((-0.55, 0.35), (0, 0), s)
    b = lp((0.55, -0.35), (0, 0), s)
    return [L([(-0.95, 0.55), a], "ink", 0.9), L([(0.95, -0.55), b], "ink", 0.9), D(*a, 0.18, "main"), D(*b, 0.12, "hot")]


def tangent(t, h):
    s = _settle(t, h)
    cy, r = -0.1, 0.6
    ly = cy - r - (1 - s) * 0.32                    # la línea sube hasta tocar el círculo
    return [L(circle(0, cy, r, 32), "main", 1.1), L([(-0.95, ly), (0.95, ly)], "ink", 1.0), D(0, ly, 0.12, "hot")]


def concentric(t, h):
    s = _settle(t, h)
    off = (1 - s) * 0.35
    return [L(circle(-off, off * 0.5, 0.85, 36), "main", 1.1), L(circle(off, -off * 0.5, 0.42, 28), "hot", 1.0),
            D(0, 0, 0.1, "ink")]


def lock(t, h):
    up = 0.18 * h * wave(t, 0.9)
    body = quad_tris(-0.6, -0.85, 0.6, -0.05)
    shackle = arc(0, 0.25 + up, 0.38, 0, 180, 14)
    shackle = [(0.38, -0.05 + up)] + shackle + [(-0.38, -0.05 + up * 0.2)]
    return [L(shackle, "ink", 1.3), F(body, "main"), D(0, -0.42, 0.11, "ink")]


def parallel(t, h):
    s = _settle(t, h)
    a = (1 - s) * 22
    return [L(rot([(-0.85, 0.35), (0.85, 0.35)], a), "main", 1.2), L([(-0.85, -0.35), (0.85, -0.35)], "ink", 1.2)]


def perpendicular(t, h):
    s = _settle(t, h)
    a = (1 - s) * 25
    v = rot([(-0.5, -0.75), (-0.5, 0.9)], -a, -0.5, -0.75)
    return [L([(-0.95, -0.75), (0.9, -0.75)], "ink", 1.2), L(v, "main", 1.2),
            L([(-0.5, -0.4), (-0.15, -0.4), (-0.15, -0.75)], "hot", 0.9)]


def horizontal(t, h):
    s = _settle(t, h)
    a = (1 - s) * 25
    line = rot([(-0.85, 0.05), (0.85, 0.05)], a)
    bub = 0.35 * (1 - s)
    return [L(line, "main", 1.2), L(rect(-0.45, -0.75, 0.45, -0.38), "ink", 0.8), D(bub, -0.565, 0.11, "hot")]


def vertical(t, h):
    s = _settle(t, h)
    a = (1 - s) * 25
    line = rot([(0.05, -0.85), (0.05, 0.85)], a)
    bub = 0.35 * (1 - s)
    return [L(line, "main", 1.2), L(rect(-0.75, -0.45, -0.38, 0.45), "ink", 0.8), D(-0.565, bub, 0.11, "hot")]


def collinear(t, h):
    s = _settle(t, h)
    dy = (1 - s) * 0.4
    return [L([(-0.95, -0.1), (-0.15, -0.1)], "ink", 1.2), L([(0.15, -0.1 + dy), (0.95, -0.1 + dy)], "main", 1.2),
            L([(-0.15, -0.1), (0.15, -0.1)], "ghost", 0.7)]


def equal(t, h):
    s = _settle(t, h)
    w = 0.85 - (1 - s) * 0.45                       # la de abajo se estira hasta medir lo mismo
    return [L([(-0.85, 0.35), (0.85, 0.35)], "ink", 1.2), L([(-w, -0.35), (w, -0.35)], "main", 1.2),
            D(-w, -0.35, 0.08, "hot"), D(w, -0.35, 0.08, "hot")]


def midpoint(t, h):
    s = _settle(t, h)
    x = lp((0.6, 0), (0, 0), s)[0]
    return [L([(-0.9, -0.2), (0.9, -0.2)], "ink", 1.1), D(-0.9, -0.2, 0.09), D(0.9, -0.2, 0.09),
            D(x, -0.2, 0.17, "main"), L([(0, 0.15), (0, 0.55)], "hot", 0.8)]


def oncircle(t, h):
    a = math.radians(60 + 360 * loop(t, 0.35) * h)
    return [L(circle(0, 0, 0.75, 36), "ink", 1.0), D(0.75 * math.cos(a), 0.75 * math.sin(a), 0.17, "main")]


def online(t, h):
    x = -0.5 + 1.0 * (wave(t, 0.7) if h > 0.01 else 0.5)
    x = 0.0 * (1 - h) + x * h
    return [L([(-0.95, 0), (0.95, 0)], "ink", 1.1), D(x, 0, 0.18, "main")]


def fillet_c(t, h):
    r = 0.6 + 0.15 * h * math.sin(t * 3.4)
    pts = [(-0.8, 0.9), (-0.8, -0.8 + r)] + arc(-0.8 + r, -0.8 + r, r, 180, 270, 12)[1:] + [(0.9, -0.8)]
    return [L(pts, "main", 1.2), D(-0.8 + r, -0.8 + r, 0.08, "hot"),
            L([(0.25, 0.2), (0.25, 0.75), (0.5, 0.75), (0.55, 0.6), (0.5, 0.47), (0.25, 0.47)], "hot", 0.9),
            L([(0.42, 0.47), (0.6, 0.2)], "hot", 0.9)]


def polygon_c(t, h):
    s = _settle(t, h)
    import math as _m
    pts = []
    for i in range(7):                                   # hexágono irregular que se vuelve regular
        a = _m.radians(90 + 60 * i)
        r = 0.85 * (1.0 + (1 - s) * (0.18 if i % 2 else -0.12))
        pts.append((r * _m.cos(a), r * _m.sin(a)))
    pts[-1] = pts[0]
    ticks = []
    for i in range(6):
        m = lp(pts[i], pts[i + 1], 0.5)
        ticks.append(D(m[0] * 0.92, m[1] * 0.92, 0.06, "hot"))
    return [L(pts, "main", 1.1), D(0, 0, 0.09, "ink")] + ticks


ICONS = {"CK_POLYGON_C": polygon_c, "CK_COINCIDENT": coincident, "CK_TANGENT": tangent, "CK_CONCENTRIC": concentric, "CK_FIX": lock,
         "CK_PARALLEL": parallel, "CK_PERPENDICULAR": perpendicular, "CK_HORIZONTAL": horizontal,
         "CK_VERTICAL": vertical, "CK_COLLINEAR": collinear, "CK_EQUAL": equal, "CK_MIDPOINT": midpoint,
         "CK_ONCIRCLE": oncircle, "CK_ONLINE": online, "CK_FILLET_C": fillet_c}
