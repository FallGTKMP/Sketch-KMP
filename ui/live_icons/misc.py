# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos animados de INSPECT, REFERENCE, SELECT y del anillo: cotas, Project, selecciones, Finish, modos, buscar, temas."""

from __future__ import annotations

import math

from .prims import D, F, L, arc, arrow_head, circle, dashes, loop, partial, rect, rot


# ----------------------------------------------------------------- cotas
def _dim(a, b, off, t, h, role="main"):
    """Cota entre a y b, separada 'off' en la normal; los extremos 'respiran' con hover."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    Lg = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / Lg * off, dx / Lg * off
    e = 0.06 * h * math.sin(t * 4.0)
    a2 = (a[0] + nx - dx / Lg * e, a[1] + ny - dy / Lg * e)
    b2 = (b[0] + nx + dx / Lg * e, b[1] + ny + dy / Lg * e)
    return [L([a, (a[0] + nx * 1.25, a[1] + ny * 1.25)], "ghost", 0.7), L([b, (b[0] + nx * 1.25, b[1] + ny * 1.25)], "ghost", 0.7),
            L([a2, b2], role, 1.0), F(arrow_head(a2, b2, 0.22) + arrow_head(b2, a2, 0.22), role)]


def dimension(t, h):
    return [L([(-0.85, -0.55), (0.85, -0.55)], "ink", 1.1)] + _dim((-0.85, -0.55), (0.85, -0.55), 0.9, t, h)


def dim_smart(t, h):
    sp = 0.5 + 0.5 * math.sin(t * 2.0) * h
    return dimension(t, h) + [D(0.55, 0.75, 0.1 + 0.06 * sp, "hot")]


def dim_horizontal(t, h):
    a, b = (-0.8, -0.6), (0.8, 0.2)
    return [L([a, b], "ink", 1.0)] + _dim((a[0], 0.55), (b[0], 0.55), 0.0, t, h) + [
        L([a, (a[0], 0.6)], "ghost", 0.6), L([b, (b[0], 0.6)], "ghost", 0.6)]


def dim_vertical(t, h):
    a, b = (-0.6, -0.8), (0.2, 0.8)
    return [L([a, b], "ink", 1.0)] + _dim((0.65, a[1]), (0.65, b[1]), 0.0, t, h) + [
        L([a, (0.7, a[1])], "ghost", 0.6), L([b, (0.7, b[1])], "ghost", 0.6)]


def dim_aligned(t, h):
    a, b = (-0.8, -0.7), (0.6, 0.5)
    return [L([a, b], "ink", 1.0)] + _dim(a, b, 0.45, t, h)


def dim_angle(t, h):
    a1 = 50 + 12 * h * math.sin(t * 3)
    arm = rot([(-0.8, -0.7), (0.95, -0.7)], a1, -0.8, -0.7)
    pts = arc(-0.8, -0.7, 1.0, 0, a1, 14)
    return [L([(-0.8, -0.7), (0.95, -0.7)], "ink", 1.0), L(arm, "ink", 1.0), L(pts, "main", 1.0),
            F(arrow_head(pts[-1], pts[-3], 0.2) + arrow_head(pts[0], pts[2], 0.2), "main")]


def dim_radius(t, h):
    a = 40 + 50 * h * math.sin(t * 2.5)
    e = (0.85 * math.cos(math.radians(a)), 0.85 * math.sin(math.radians(a)))
    return [L(circle(0, 0, 0.85, 36), "ink", 1.0), L([(0, 0), e], "main", 1.0), F(arrow_head(e, (0, 0), 0.24), "main"),
            D(0, 0, 0.09, "hot")]


def dim_diameter(t, h):
    a = 40 + 60 * h * math.sin(t * 2.5)
    e = (0.85 * math.cos(math.radians(a)), 0.85 * math.sin(math.radians(a)))
    return [L(circle(0, 0, 0.85, 36), "ink", 1.0), L([(-e[0], -e[1]), e], "main", 1.0),
            F(arrow_head(e, (0, 0), 0.24) + arrow_head((-e[0], -e[1]), (0, 0), 0.24), "main")]


def dim_arclen(t, h):
    pts = arc(0, -0.5, 0.75, 20, 160, 16)
    outer = arc(0, -0.5, 1.05 + 0.05 * h * math.sin(t * 4), 20, 160, 16)
    return [L(pts, "ink", 1.1), L(outer, "main", 1.0), F(arrow_head(outer[0], outer[2], 0.2) + arrow_head(outer[-1], outer[-3], 0.2), "main")]


# ----------------------------------------------------------------- referencia
def project(t, h):
    f = loop(t, 0.8) * h
    edge = [(-0.7, 0.85), (0.7, 0.45)]
    plane = [(-0.95, -0.85), (0.6, -0.85), (0.95, -0.45), (-0.6, -0.45), (-0.95, -0.85)]
    out = [L(plane, "ghost", 0.8), L(edge, "ink", 1.1), L([(-0.7, -0.62), (0.7, -0.66)], "main", 1.2)]
    for x0, y0, y1 in ((-0.7, 0.85, -0.62), (0.7, 0.45, -0.66)):
        y = y0 + (y1 - y0) * (f if h > 0.01 else 0.6)
        out += [L(d, "hot", 0.7) for d in dashes([(x0, y0), (x0, y)], 3, 0.6)]
        out.append(D(x0, y, 0.09, "hot"))
    return out


# ----------------------------------------------------------------- selección
_CURSOR = [(-0.55, 0.95), (-0.55, -0.75), (-0.15, -0.38), (0.15, -0.95), (0.42, -0.82), (0.13, -0.25), (0.62, -0.25), (-0.55, 0.95)]


def _cursor(t, h, dx=0.0, dy=0.0):
    tap = 0.07 * h * max(0.0, math.sin(t * 6.0))
    pts = [(x * 0.85 + dx - tap, y * 0.85 + dy - tap) for x, y in _CURSOR]
    return [F([(pts[0], pts[1], pts[6]), (pts[1], pts[2], pts[6]), (pts[2], pts[5], pts[6]), (pts[2], pts[3], pts[4]),
               (pts[2], pts[4], pts[5])], "main"), L(pts, "ink", 0.7)]


def _badge(t, h, shape):
    sh = loop(t, 0.8) * h
    box = rect(0.2, 0.2, 1.0, 0.95)
    out = [L(d, "hot", 0.8) for d in dashes(box, 6, 0.55, sh)]
    return out + shape


def select(t, h):
    sh = loop(t, 0.8) * h
    out = [L(d, "ghost", 0.8) for d in dashes(rect(-0.95, -0.95, 0.95, 0.95), 8, 0.5, sh)] if h > 0.01 else []
    return out + _cursor(t, h, -0.05, 0.0)


def select_cons(t, h):
    return _cursor(t, h, -0.25, -0.1) + _badge(t, h, [L([(0.42, 0.58), (0.78, 0.58)], "hot", 1.0),
                                                     L([(0.42, 0.42), (0.78, 0.42)], "hot", 1.0)])


def select_dims(t, h):
    return _cursor(t, h, -0.25, -0.1) + _badge(t, h, [L([(0.35, 0.55), (0.85, 0.55)], "hot", 1.0),
                                                     F(arrow_head((0.35, 0.55), (0.6, 0.55), 0.16)
                                                       + arrow_head((0.85, 0.55), (0.6, 0.55), 0.16), "hot")])


def select_spec(t, h):
    return _cursor(t, h, -0.25, -0.1) + _badge(t, h, [D(0.6, 0.57, 0.15, "hot")])


# ----------------------------------------------------------------- anillo
def finish(t, h):
    f = 1.0 if h <= 0.01 else min(1.0, loop(t, 0.6) * 1.5)
    f = 1.0 - h + h * f
    check = partial([(-0.55, 0.0), (-0.15, -0.42), (0.6, 0.48)], f)
    return [L(circle(0, 0, 0.9, 36), "main", 1.0), L(check, "ink", 1.6)]


def sketch_mode(t, h):
    w = 8 * h * math.sin(t * 4.0)
    pen = rot([(-0.55, -0.55), (0.65, 0.65)], w, -0.55, -0.55)
    return [L([(-0.95, -0.85), (0.95, -0.85)], "ghost", 0.8), L(pen, "main", 2.2),
            F(arrow_head((-0.7, -0.7), (-0.4, -0.4), 0.3), "hot"), L([(-0.95, -0.85), (-0.4, -0.85)], "hot", 1.0)]


def search(t, h):
    sw = 14 * h * math.sin(t * 3.5)
    lens = rot(circle(-0.2, 0.2, 0.55, 30), sw, 0.3, -0.3)
    handle = rot([(0.2, -0.2), (0.85, -0.85)], sw, 0.3, -0.3)
    return [L(lens, "main", 1.2), L(handle, "main", 2.0), L(rot(arc(-0.2, 0.2, 0.36, 100, 160, 6), sw, 0.3, -0.3), "ink", 0.8)]


def themes(t, h):
    out = [L(circle(0, 0, 0.9, 36, 0.78), "ink", 0.9)]
    for k in range(5):
        a = math.radians(90 + 72 * k + 40 * loop(t, 0.2) * h)
        r = 0.16 * (1.0 + 0.3 * h * max(0.0, math.sin(t * 5 - k)))
        out.append(D(0.52 * math.cos(a), 0.45 * math.sin(a), r, "c%d" % k))
    return out


def mode_discrete(t, h):
    """Discreto: puntos y tramos rectos que se dibujan uno tras otro."""
    pts = [(-0.95, -0.55), (-0.45, 0.55), (0.1, -0.3), (0.55, 0.45), (0.95, -0.1)]
    f = 1.0 - h + h * min(1.0, loop(t, 0.55) * 1.4)
    drawn = partial(pts, f)
    out = [L(pts, "ghost", 0.8), L(drawn, "main", 1.3)]
    for i, (x, y) in enumerate(pts):
        on = h < 0.01 or i < len(drawn)
        out.append(D(x, y, 0.13 if on else 0.08, "hot" if on else "ghost"))
    return out


def mode_continuous(t, h):
    """Continuo: una sola curva suave que ondula y un punto que la recorre."""
    ph = t * 3.0 * h
    pts = [(-1 + 2 * i / 30, 0.55 * math.sin(i / 30 * math.tau + ph) * (0.6 + 0.4 * math.cos(i / 30 * 3.1))) for i in range(31)]
    out = [L(pts, "main", 1.4), D(*pts[0], 0.1, "ink"), D(*pts[-1], 0.1, "ink")]
    if h > 0.01:
        from .prims import point_at
        out.append(D(*point_at(pts, loop(t, 0.5)), 0.14, "hot"))
    return out


ICONS = {"DIMENSION": dimension, "DIM_SMART": dim_smart, "DIM_HORIZONTAL": dim_horizontal, "DIM_VERTICAL": dim_vertical,
         "DIM_ALIGNED": dim_aligned, "DIM_ANGLE": dim_angle, "DIM_RADIUS": dim_radius, "DIM_DIAMETER": dim_diameter,
         "DIM_ARCLEN": dim_arclen, "PROJECT": project,
         "SELECT": select, "SELECT_CONS": select_cons, "SELECT_DIMS": select_dims, "SELECT_SPEC": select_spec,
         "FINISH": finish, "SKETCH_MODE": sketch_mode, "SEARCH": search, "THEMES": themes,
         "MODE_DISCRETE": mode_discrete, "MODE_CONTINUOUS": mode_continuous}
PARENT = {k: "DIMENSION" for k in ("DIM_SMART", "DIM_HORIZONTAL", "DIM_VERTICAL", "DIM_ALIGNED", "DIM_ANGLE",
                                   "DIM_RADIUS", "DIM_DIAMETER", "DIM_ARCLEN")}
