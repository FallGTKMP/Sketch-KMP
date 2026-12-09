# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Piezas básicas de los iconos animados. Todo en coordenadas -1..1 (y hacia arriba).

Un icono devuelve una lista de capas:
    ("L", puntos, papel, grosor)     polilínea
    ("F", triángulos, papel)          relleno
    ("D", (x, y, r), papel)           punto (disco)
Papel = qué color usa: "main" (color del botón), "ink" (blanco), "ghost" (guía tenue), "dim" (gris), "hot" (color
secundario), "c0".."c4" (paleta completa, para Themes)."""

from __future__ import annotations

import math

TAU = math.tau


def wave(t, speed=1.0, phase=0.0):
    """0..1 que sube y baja."""
    return 0.5 + 0.5 * math.sin(TAU * speed * t + phase)


def loop(t, speed=1.0, phase=0.0):
    """0..1 que avanza y vuelve a empezar."""
    return (t * speed + phase) % 1.0


def lerp(a, b, f):
    return a + (b - a) * f


def lp(p, q, f):
    return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f)


def arc(cx, cy, r, a0, a1, n=18, ry=None):
    """Arco en grados (0 = derecha, antihorario). ry para elipses."""
    ry = r if ry is None else ry
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def circle(cx, cy, r, n=32, ry=None):
    return arc(cx, cy, r, 0, 360, n, ry)


def rot(pts, deg, cx=0.0, cy=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def move(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


def scale(pts, s, cx=0.0, cy=0.0):
    return [(cx + (x - cx) * s, cy + (y - cy) * s) for x, y in pts]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def poly(n, r, a0=90.0, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(math.radians(a0 + 360.0 * i / n)), cy + r * math.sin(math.radians(a0 + 360.0 * i / n)))
            for i in range(n + 1)]


def stadium(hw, r, cx=0.0, cy=0.0):
    return (arc(cx + hw, cy, r, -90, 90, 10) + arc(cx - hw, cy, r, 90, 270, 10)
            + [(cx + hw, cy - r)])


def partial(pts, f):
    """Solo el primer tramo (fracción f del largo) de una polilínea: para dibujar 'a mano'."""
    if f >= 0.999 or len(pts) < 2:
        return list(pts)
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    goal = sum(seg) * max(0.0, f)
    out = [pts[0]]
    for i, L in enumerate(seg):
        if goal <= L:
            out.append(lp(pts[i], pts[i + 1], goal / L if L > 1e-9 else 0.0))
            return out
        goal -= L
        out.append(pts[i + 1])
    return out


def sub(pts, a, b):
    """Trozo de la polilínea entre las fracciones a y b de su largo."""
    a, b = max(0.0, a), min(1.0, b)
    if b <= a or len(pts) < 2:
        return []
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(seg) or 1.0
    ga, gb = a * tot, b * tot
    out, acc = [], 0.0
    for i, Ls in enumerate(seg):
        s0, s1 = acc, acc + Ls
        if s1 >= ga and s0 <= gb and Ls > 1e-12:
            fa = max(0.0, (ga - s0) / Ls)
            fb = min(1.0, (gb - s0) / Ls)
            pa, pb = lp(pts[i], pts[i + 1], fa), lp(pts[i], pts[i + 1], fb)
            if not out:
                out.append(pa)
            out.append(pb)
        acc = s1
    return out


def point_at(pts, f):
    return partial(pts, f)[-1]


def dashes(pts, n=6, on=0.55, shift=0.0):
    """Polilínea punteada (n trazos) cuyo punteado corre con 'shift' (0..1)."""
    out = []
    for i in range(-1, n):
        a = (i + shift % 1.0) / n
        piece = sub(pts, a, a + on / n)
        if len(piece) >= 2:
            out.append(piece)
    return out


def arrow_head(tip, frm, size=0.28):
    """Punta de flecha (triángulo) en 'tip' que viene desde 'frm'."""
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    b = (tip[0] - ux * size, tip[1] - uy * size)
    return [(tip, (b[0] + nx * size * 0.55, b[1] + ny * size * 0.55), (b[0] - nx * size * 0.55, b[1] - ny * size * 0.55))]


def disc_tris(cx, cy, r, n=14):
    pts = circle(cx, cy, r, n)
    return [((cx, cy), pts[i], pts[i + 1]) for i in range(n)]


def quad_tris(x0, y0, x1, y1):
    return [((x0, y0), (x1, y0), (x1, y1)), ((x0, y0), (x1, y1), (x0, y1))]


# atajos para construir capas
def L(pts, role="main", w=1.0):
    return ("L", pts, role, w)


def F(tris, role="main"):
    return ("F", tris, role)


def D(x, y, r=0.11, role="ink"):
    return ("D", (x, y, r), role)
