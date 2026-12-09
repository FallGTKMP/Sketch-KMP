# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos animados de dibujo: Line, Rectangle, Circle, Arc, Slot, Polygon, Spline, Point y sus variantes.
f(t, h): t = segundos (reloj), h = 0..1 energía (0 = quieto, 1 = ratón encima)."""

from __future__ import annotations

import math

from .prims import (D, F, L, arc, circle, loop, lp, point_at, poly, rect, rot, stadium, sub, wave, arrow_head)


def _draw_on(t, h, speed=0.7):
    """Fracción dibujada: 1 en reposo; con hover se 'redibuja' en bucle."""
    if h <= 0.01:
        return 1.0
    f = min(1.0, loop(t, speed) * 1.35)
    return 1.0 - h + h * f


# ----------------------------------------------------------------- líneas
def line(t, h):
    a, b = (-0.85, -0.75), (0.85, 0.75)
    f = _draw_on(t, h)
    tip = lp(a, b, f)
    out = [L([a, b], "ghost"), L([a, tip], "main", 1.15), D(*a, 0.12), D(*tip, 0.14 + 0.05 * h, "hot")]
    return out


def line_mid(t, h):
    c, a, b = (0.0, 0.0), (-0.85, -0.75), (0.85, 0.75)
    f = _draw_on(t, h)
    return [L([a, b], "ghost"), L([lp(c, a, f), lp(c, b, f)], "main", 1.15), D(0, 0, 0.15, "hot"),
            D(*lp(c, a, f), 0.1), D(*lp(c, b, f), 0.1)]


def line_tangent(t, h):
    ang = 125 + 25 * math.sin(t * 2.2) * h
    r = 0.42
    p = (r * math.cos(math.radians(ang)) - 0.25, r * math.sin(math.radians(ang)) - 0.2)
    d = (-math.sin(math.radians(ang)), math.cos(math.radians(ang)))
    a, b = (p[0] - d[0] * 1.0, p[1] - d[1] * 1.0), (p[0] + d[0] * 1.2, p[1] + d[1] * 1.2)
    return [L(circle(-0.25, -0.2, r, 28), "ghost", 1.0), L([a, b], "main", 1.15), D(*p, 0.13, "hot")]


# ----------------------------------------------------------------- rectángulos
def rectangle(t, h):
    pts = rect(-0.9, -0.62, 0.9, 0.62)
    f = loop(t, 0.5)
    out = [L(pts, "main", 1.1)]
    if h > 0.01:
        trail = sub(pts, max(0.0, f - 0.14), f)
        if len(trail) >= 2:
            out.append(L(trail, "hot", 1.7))
        out.append(D(*point_at(pts, f), 0.12 * h + 0.02, "hot"))
    return out + [D(-0.9, -0.62, 0.1), D(0.9, 0.62, 0.1)]


def rect_2pt(t, h):
    s = 1.0 + 0.12 * h * math.sin(t * 4)
    return [L(rect(-0.9, -0.62, -0.9 + 1.8 * s, -0.62 + 1.24 * s), "main", 1.1), D(-0.9, -0.62, 0.12, "hot"),
            D(-0.9 + 1.8 * s, -0.62 + 1.24 * s, 0.12)]


def rect_center(t, h):
    s = 1.0 + 0.14 * h * math.sin(t * 4)
    return [L(rect(-0.9 * s, -0.62 * s, 0.9 * s, 0.62 * s), "main", 1.1), L([(-0.25, 0), (0.25, 0)], "ink", 0.8),
            L([(0, -0.25), (0, 0.25)], "ink", 0.8), D(0, 0, 0.1, "hot"), D(0.9 * s, 0.62 * s, 0.1)]


def rect_3pt(t, h):
    a = 18 + 10 * h * math.sin(t * 2.5)
    pts = rot(rect(-0.8, -0.5, 0.8, 0.5), a)
    return [L(pts, "main", 1.1), D(*pts[0], 0.11, "hot"), D(*pts[1], 0.11), D(*pts[2], 0.11)]


def rect_3pt_center(t, h):
    a = 18 + 10 * h * math.sin(t * 2.5)
    pts = rot(rect(-0.8, -0.5, 0.8, 0.5), a)
    return [L(pts, "main", 1.1), D(0, 0, 0.12, "hot"), D(*pts[1], 0.1), D(*pts[2], 0.1)]


# ----------------------------------------------------------------- círculos
def circle_center(t, h):
    a = 45 + 360 * loop(t, 0.45) * h
    r = 0.85
    e = (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    return [L(circle(0, 0, r, 40), "main", 1.1), L([(0, 0), e], "ink", 0.8), D(0, 0, 0.12, "hot"), D(*e, 0.1)]


def circle_2pt(t, h):
    a = 360 * loop(t, 0.35) * h
    r = 0.85
    e = (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    return [L(circle(0, 0, r, 40), "main", 1.1), L([(-e[0], -e[1]), e], "ink", 0.8), D(*e, 0.12, "hot"),
            D(-e[0], -e[1], 0.12, "hot")]


def circle_3pt(t, h):
    out = [L(circle(0, 0, 0.85, 40), "main", 1.1)]
    for k in range(3):
        a = 90 + 120 * k + 120 * loop(t, 0.3) * h
        out.append(D(0.85 * math.cos(math.radians(a)), 0.85 * math.sin(math.radians(a)), 0.12, "hot"))
    return out


def ellipse(t, h):
    rx = 0.92 - 0.12 * h * wave(t, 0.8)
    ry = 0.52 + 0.14 * h * wave(t, 0.8)
    return [L(circle(0, 0, rx, 40, ry), "main", 1.1), L([(0, 0), (rx, 0)], "ink", 0.8), L([(0, 0), (0, ry)], "ink", 0.8),
            D(0, 0, 0.1, "hot"), D(rx, 0, 0.09), D(0, ry, 0.09)]


# ----------------------------------------------------------------- arcos
def arc3(t, h):
    end = 165 - 120 * h * (1 - min(1.0, loop(t, 0.6) * 1.3))
    pts = arc(0, -0.25, 0.9, 15, end, 22)
    return [L(arc(0, -0.25, 0.9, 15, 165, 22), "ghost"), L(pts, "main", 1.15), D(*pts[0], 0.11), D(*pts[-1], 0.13, "hot"),
            D(0, 0.65, 0.1)]


def arc_center(t, h):
    end = 160 - 110 * h * (1 - min(1.0, loop(t, 0.6) * 1.3))
    pts = arc(0, -0.3, 0.9, 20, end, 22)
    return [L(pts, "main", 1.15), L([(0, -0.3), pts[0]], "ink", 0.7), L([(0, -0.3), pts[-1]], "ghost", 0.7),
            D(0, -0.3, 0.12, "hot"), D(*pts[-1], 0.1)]


def arc_tangent(t, h):
    end = 20 - 90 * h * (1 - min(1.0, loop(t, 0.6) * 1.3))
    pts = arc(-0.1, 0.1, 0.9, -90, max(-85, end), 20)
    return [L([(-1.0, -0.8), (-0.1, -0.8)], "ink", 1.0), L(pts, "main", 1.15), D(-0.1, -0.8, 0.12, "hot"), D(*pts[-1], 0.1)]


def arc_dynamic(t, h):
    sw = 8 * h * math.sin(t * 3.0)
    pts = rot(arc(-0.1, 0.1, 0.9, -90, -5, 18), sw, -0.1, -0.8)
    return [L([(-1.0, -0.8), (-0.1, -0.8)], "ink", 1.0), L(pts, "main", 1.15), D(-0.1, -0.8, 0.12, "hot"),
            L([(0.55, 0.2), (0.95, 0.5)], "hot", 0.8), L([(0.55, 0.5), (0.95, 0.2)], "hot", 0.8)]


# ----------------------------------------------------------------- ranuras
def slot(t, h):
    hw = 0.45 + 0.12 * h * math.sin(t * 3.5)
    return [L(stadium(hw, 0.42), "main", 1.1), L([(-hw, 0), (hw, 0)], "ghost", 0.8), D(-hw, 0, 0.11, "hot"), D(hw, 0, 0.11, "hot")]


def slot_overall(t, h):
    hw = 0.45 + 0.1 * h * math.sin(t * 3.5)
    a, b = (-hw - 0.42, -0.72), (hw + 0.42, -0.72)
    return [L(stadium(hw, 0.38, 0, 0.18), "main", 1.1), L([a, b], "ink", 0.8),
            F(arrow_head(a, b, 0.22) + arrow_head(b, a, 0.22), "ink")]


def slot_center(t, h):
    hw = 0.45 + 0.12 * h * math.sin(t * 3.5)
    return [L(stadium(hw, 0.42), "main", 1.1), L([(0, 0), (hw, 0)], "ink", 0.8), D(0, 0, 0.12, "hot"), D(hw, 0, 0.09)]


def _curved(a0, a1, r0=0.5, r1=0.95):
    rm, rw = (r0 + r1) / 2, (r1 - r0) / 2
    c0 = (rm * math.cos(math.radians(a0)), rm * math.sin(math.radians(a0)))
    c1 = (rm * math.cos(math.radians(a1)), rm * math.sin(math.radians(a1)))
    return (arc(0, 0, r1, a0, a1, 18) + arc(c1[0], c1[1], rw, a1, a1 + 180, 8)
            + arc(0, 0, r0, a1, a0, 18) + arc(c0[0], c0[1], rw, a0 + 180, a0 + 360, 8))


def slot_arc3(t, h):
    d = 12 * h * math.sin(t * 3)
    pts = _curved(25 - d, 155 + d)
    return [L(move_y(pts, -0.35), "main", 1.1), D(0, 0.37, 0.1, "hot")]


def slot_arc_center(t, h):
    d = 12 * h * math.sin(t * 3)
    pts = _curved(25 - d, 155 + d)
    return [L(move_y(pts, -0.35), "main", 1.1), L([(0, -0.35), (0.62, 0.0)], "ghost", 0.7), D(0, -0.35, 0.12, "hot")]


def move_y(pts, dy):
    return [(x, y + dy) for x, y in pts]


# ----------------------------------------------------------------- polígonos
def polygon(t, h):
    a = 90 + 60 * loop(t, 0.25) * h
    pts = poly(6, 0.92, a)
    return [L(pts, "main", 1.1), D(0, 0, 0.1, "hot")] + [D(x, y, 0.07) for x, y in pts[:-1]]


def polygon_ins(t, h):
    a = 90 + 60 * loop(t, 0.25) * h
    return [L(circle(0, 0, 0.95, 40), "ghost"), L(poly(6, 0.95, a), "main", 1.1), D(0, 0, 0.1, "hot")]


def polygon_cir(t, h):
    a = 90 + 60 * loop(t, 0.25) * h
    return [L(circle(0, 0, 0.8, 40), "ghost"), L(poly(6, 0.8 / math.cos(math.radians(30)), a), "main", 1.1),
            D(0, 0, 0.1, "hot")]


def polygon_side(t, h):
    pts = poly(6, 0.9, 120)
    k = int(loop(t, 0.8) * 6) if h > 0.3 else 4
    return [L(pts, "main", 1.0), L([pts[k], pts[k + 1]], "hot", 1.7), D(*pts[k], 0.1), D(*pts[k + 1], 0.1)]


# ----------------------------------------------------------------- splines
def _spline_pts(ph, amp=0.62):
    return [(-1 + 2 * i / 24, amp * math.sin(i / 24 * math.tau * 0.85 + ph)) for i in range(25)]


def spline(t, h):
    ph = t * 3.0 * h
    pts = _spline_pts(ph)
    return [L(pts, "main", 1.15), D(*pts[0], 0.1), D(*pts[-1], 0.1), D(*pts[12], 0.12, "hot")]


def spline_fit(t, h):
    ph = t * 3.0 * h
    pts = _spline_pts(ph)
    return [L(pts, "main", 1.15)] + [D(*pts[i], 0.11, "hot" if i == 12 else "ink") for i in (0, 6, 12, 18, 24)]


def spline_cp(t, h):
    b = 0.15 * h * math.sin(t * 4)
    cp = [(-0.95, -0.55), (-0.35, 0.85 + b), (0.35, -0.85 - b), (0.95, 0.55)]
    curve = []
    for i in range(25):
        u = i / 24
        a = [(1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3]
        curve.append((sum(a[j] * cp[j][0] for j in range(4)), sum(a[j] * cp[j][1] for j in range(4))))
    return [L(cp, "ghost", 0.8), L(curve, "main", 1.15)] + [D(x, y, 0.1, "hot") for x, y in cp]


# ----------------------------------------------------------------- punto
def point(t, h):
    r = 0.45 + 0.35 * loop(t, 0.9) * h
    out = [L([(-0.85, 0), (-0.25, 0)], "ink", 0.9), L([(0.25, 0), (0.85, 0)], "ink", 0.9),
           L([(0, -0.85), (0, -0.25)], "ink", 0.9), L([(0, 0.25), (0, 0.85)], "ink", 0.9), D(0, 0, 0.2, "main")]
    if h > 0.01:
        out.append(L(circle(0, 0, r, 28), "main", 0.9))
    return out


ICONS = {
    "LINE": line, "LINE_MID": line_mid, "LINE_TANGENT": line_tangent,
    "RECTANGLE": rectangle, "RECT_2PT": rect_2pt, "RECT_CENTER": rect_center, "RECT_3PT": rect_3pt,
    "RECT_3PT_CENTER": rect_3pt_center,
    "CIRCLE": circle_center, "CIRCLE_CENTER": circle_center, "CIRCLE_2PT": circle_2pt, "CIRCLE_3PT": circle_3pt,
    "ELLIPSE": ellipse,
    "ARC": arc3, "ARC_3PT": arc3, "ARC_CENTER": arc_center, "ARC_TANGENT": arc_tangent, "ARC_DYNAMIC": arc_dynamic,
    "SLOT": slot, "SLOT_C2C": slot, "SLOT_OVERALL": slot_overall, "SLOT_CENTER": slot_center,
    "SLOT_ARC3": slot_arc3, "SLOT_ARC_CENTER": slot_arc_center,
    "POLYGON": polygon, "POLYGON_INS": polygon_ins, "POLYGON_CIR": polygon_cir, "POLYGON_SIDE": polygon_side,
    "SPLINE": spline, "SPLINE_FIT": spline_fit, "SPLINE_CP": spline_cp,
    "POINT": point,
}
PARENT = {k: p for p, ks in {
    "LINE": ("LINE_MID", "LINE_TANGENT"), "RECTANGLE": ("RECT_2PT", "RECT_CENTER", "RECT_3PT", "RECT_3PT_CENTER"),
    "CIRCLE": ("CIRCLE_CENTER", "CIRCLE_2PT", "CIRCLE_3PT", "ELLIPSE"),
    "ARC": ("ARC_3PT", "ARC_CENTER", "ARC_TANGENT", "ARC_DYNAMIC"),
    "SLOT": ("SLOT_C2C", "SLOT_OVERALL", "SLOT_CENTER", "SLOT_ARC3", "SLOT_ARC_CENTER"),
    "POLYGON": ("POLYGON_INS", "POLYGON_CIR", "POLYGON_SIDE"), "SPLINE": ("SPLINE_FIT", "SPLINE_CP"),
}.items() for k in ks}
