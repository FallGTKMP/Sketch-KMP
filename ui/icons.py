# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos propios dibujados con líneas (no usan imágenes)."""

from __future__ import annotations

import math

from .gpu_draw import draw_square, strip


def circle_shape(r=1.0, n=64, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]


def arc_shape(a0, a1, r=1.0, n=12):
    return [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def _sq(cx, cy, h=.2, rot=0.0):
    c, s_ = math.cos(rot), math.sin(rot)
    return [(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in ((-h, -h * .7), (h, -h * .7), (h, h * .7), (-h, h * .7), (-h, -h * .7))]


def _ring_squares(r, n, h=.17, a0=90, rx=None, ry=None):
    out = []
    for i in range(n):
        a = math.radians(a0 + 360 * i / n)
        rx_, ry_ = rx or r, ry or r
        out.append(_sq(rx_ * math.cos(a), ry_ * math.sin(a), h, a + math.pi / 2 if rx is None else 0.0))
    return out


ARRAY_ICONS = {
    "RPAT_QUAD": [_sq(-.55, -.55, .27), _sq(.2, -.55, .27), _sq(-.55, .2, .27), [(.62, -.8), (.9, -.55), (.62, -.3)], [(-.8, .62), (-.55, .9), (-.3, .62)]],
    "RPAT_CENTER": [_sq(0, 0, .3), _sq(-.75, 0, .17), _sq(.75, 0, .17), _sq(0, .75, .17), _sq(0, -.75, .17)],
    "RPAT_POINTS": [[(-.8, -.6), (.8, -.6), (0, .8), (-.8, -.6)], _sq(-.8, -.6, .14), _sq(.8, -.6, .14), _sq(0, .8, .14), _sq(0, -.6, .14), _sq(.4, .1, .14), _sq(-.4, .1, .14)],
    "RPAT_FILL": [[(-.95, -.8), (.95, -.8), (.95, .8), (-.95, .8), (-.95, -.8)]] + [_sq(x, y, .13) for x in (-.5, 0, .5) for y in (-.4, .4)],
    "RPAT_PATH": [[(-1, -.7), (-.2, -.7), (.3, .1), (1, .5)], _sq(-.7, -.7, .17), _sq(0, -.62, .17, .55), _sq(.65, .3, .17, .5)],
    "CPAT_POINT": [circle_shape(.7, 24), [(-.15, 0), (.15, 0)], [(0, -.15), (0, .15)]] + _ring_squares(.7, 3, .15),
    "CPAT_OBJECT": [circle_shape(.28, 16)] + [circle_shape(.17, 10, .75 * math.cos(math.radians(a)), .75 * math.sin(math.radians(a))) for a in range(0, 360, 60)],
    "CPAT_CIRCLE": [circle_shape(.8, 32)] + _ring_squares(.8, 4, .17),
    "CPAT_ELLIPSE": [[(.95 * math.cos(math.radians(a)), .55 * math.sin(math.radians(a))) for a in range(0, 361, 10)]] + _ring_squares(0, 4, .15, 0, .95, .55),
    "CPAT_ARC": [arc_shape(-20, 200, .8, 18)] + [_sq(.8 * math.cos(math.radians(a)), .8 * math.sin(math.radians(a)), .16, math.radians(a) + math.pi / 2) for a in (-20, 60, 140, 200)],
}


ICONS = {
    "LINE": [[(-1, -1), (1, 1)]],
    "RECTANGLE": [[(-1, -.7), (1, -.7), (1, .7), (-1, .7), (-1, -.7)]],
    "RECT_C": [[(-1, -.7), (1, -.7), (1, .7), (-1, .7), (-1, -.7)], [(-.35, 0), (.35, 0)], [(0, -.3), (0, .3)]],
    "CIRCLE": [circle_shape()],
    "ARC": [arc_shape(10, 150)],
    "SLOT": [[(-.5, -.6), (.5, -.6)], [(-.5, .6), (.5, .6)], arc_shape(-90, 90, .6)[:0] or [(.5, -.6), (1, 0), (.5, .6)], [(-.5, -.6), (-1, 0), (-.5, .6)]],
    "POLYGON": [circle_shape(1.0, 6)],
    "SPLINE": [[(-1 + i / 6, .7 * math.sin(i * 0.9)) for i in range(13)]],
    "POINT": [[(-.8, 0), (.8, 0)], [(0, -.8), (0, .8)]],
    "TRIM": [[(-1, 1), (1, -1)], [(-1, -1), (1, 1)], [(-.2, 0), (.2, 0)]],
    "FILLET": [[(-1, -1), (-1, .2), (-.8, .6), (-.4, .9), (0, 1), (1, 1)]],
    "UNFILLET": [[(-1, -1), (-1, 1), (1, 1)], [(-1, 1), (-.5, .5)], [(-.2, .8), (.2, .4)], [(.2, .8), (-.2, .4)]],
    "EDIT_ARRAY": [[(-1, -1), (-.4, -1), (-.4, -.4), (-1, -.4), (-1, -1)], [(.1, -1), (.7, -1)], [(-1, .1), (-.4, .1), (-.4, .7), (-1, .7), (-1, .1)],
                   [(.2, .2), (.9, .9)], [(.9, .9), (1, .6)], [(.9, .9), (.6, 1)], [(.2, .2), (.15, .45)], [(.2, .2), (.45, .15)]],
    "CHAMFER": [[(-1, -1), (-1, .2), (-.2, 1), (1, 1)]],
    "UNCHAMFER": [[(-1, -1), (-1, 1), (1, 1)], [(-1, 1), (-.5, .5)], [(-.2, .8), (.2, .4)], [(.2, .8), (-.2, .4)]],
    "OFFSET": [[(-1, -.5), (.2, -.5), (.2, .7)], [(-1, -1), (.8, -1), (.8, 1)]],
    "ROTATE": [[(.9, .2)] + [(.9 * math.cos(math.radians(a)), .9 * math.sin(math.radians(a))) for a in range(10, 300, 15)] + [(.45, -.8)], [(.9, .2), (.95, .75)], [(.9, .2), (.4, .3)], [(0, 0), (0.05, 0)]],
    "SCALE": [[(-1, -1), (-.1, -1), (-.1, -.1), (-1, -.1), (-1, -1)], [(.05, .05), (.95, .95)], [(.35, .95), (.95, .95), (.95, .35)]],
    "MOVE": [[(-1, 0), (1, 0)], [(0, -1), (0, 1)], [(.6, .3), (1, 0), (.6, -.3)], [(.3, .6), (0, 1), (-.3, .6)]],
    "MIRROR_SYNC": [[(-1, 0), (1, 0)], [(.5, .5), (1, 0), (.5, -.5)], [(-.5, .5), (-1, 0), (-.5, -.5)]],
    "MIRROR": [[(0, -1), (0, 1)], [(-1, -.6), (-.3, 0), (-1, .6), (-1, -.6)], [(1, -.6), (.3, 0), (1, .6), (1, -.6)]],
    "RECTANGULAR": [[(-1, -1), (-.4, -1), (-.4, -.4), (-1, -.4), (-1, -1)], [(.4, -1), (1, -1), (1, -.4), (.4, -.4), (.4, -1)],
                    [(-1, .4), (-.4, .4), (-.4, 1), (-1, 1), (-1, .4)], [(.4, .4), (1, .4), (1, 1), (.4, 1), (.4, .4)]],
    "CIRCULAR": [circle_shape(.3, 8, 0, .7), circle_shape(.3, 8, .7, -.5), circle_shape(.3, 8, -.7, -.5)],
    "DIMENSION": [[(-1, 0), (1, 0)], [(-1, -.6), (-1, .6)], [(1, -.6), (1, .6)], [(-.6, .25), (-1, 0), (-.6, -.25)], [(.6, .25), (1, 0), (.6, -.25)]],
    "SELECT": [[(-.6, 1), (-.6, -1), (-.2, -.6), (.2, -1.1), (.5, -.9), (.1, -.5), (.7, -.5), (-.6, 1)]],
    "SELECT_CONS": [[(-.6, 1), (-.6, -1), (-.2, -.6), (.2, -1.1), (.5, -.9), (.1, -.5), (.7, -.5), (-.6, 1)], [(.3, .9), (1, .9), (1, .2), (.3, .2), (.3, .9)]],
    "SELECT_SPEC": [[(-.6, 1), (-.6, -1), (-.2, -.6), (.2, -1.1), (.5, -.9), (.1, -.5), (.7, -.5), (-.6, 1)], [(.3, .9), (1, .9), (1, .2), (.3, .2), (.3, .9)], [(.3, .55), (1, .55)]],
    "SELECT_DIMS": [[(-.6, 1), (-.6, -1), (-.2, -.6), (.2, -1.1), (.5, -.9), (.1, -.5), (.7, -.5), (-.6, 1)], [(.2, .9), (1, .9)], [(.2, .6), (.2, 1.2)], [(1, .6), (1, 1.2)]],
    "CONSTRUCTION": [[(-1, -.7), (-.55, -.7)], [(-.25, -.7), (.25, -.7)], [(.55, -.7), (1, -.7)], [(-1, 0), (-.55, 0)], [(-.25, 0), (.25, 0)], [(.55, 0), (1, 0)], [(-1, .7), (-.55, .7)], [(-.25, .7), (.25, .7)], [(.55, .7), (1, .7)]],
    "LOCK": [[(-.7, -.1), (.7, -.1), (.7, -1), (-.7, -1), (-.7, -.1)],
             [(-.45, -.1)] + [(.45 * math.cos(math.radians(a)), .35 + .5 * math.sin(math.radians(a))) for a in range(180, -1, -30)] + [(.45, -.1)],
             [(0, -.45), (0, -.75)]],
    "PROJECT": [[(-1, -.9), (.6, -.9), (1, -.4), (-.6, -.4), (-1, -.9)], [(0, 1), (0, -.2)], [(-.3, .2), (0, -.2), (.3, .2)]],
    "UNDO": [arc_shape(160, 20, .8)[:0] or [(.8 * math.cos(math.radians(a)), .4 + .6 * math.sin(math.radians(a))) for a in range(180, -20, -20)], [(-.6, .55), (-.8, .4), (-.45, .15)]],
    "REDO": [[(-.8 * math.cos(math.radians(a)), .4 + .6 * math.sin(math.radians(a))) for a in range(180, -20, -20)], [(.6, .55), (.8, .4), (.45, .15)]],
    "FINISH": [[(-.9, 0), (-.3, -.7), (.9, .8)]],
}
ICONS.update(ARRAY_ICONS)

def _stadium(cx=0.0, cy=0.0, hw=.55, r=.4, rot=0.0):
    pts = [(hw + r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(-90, 91, 15)]
    pts += [(-hw - r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in range(90, -91, -15)]
    pts.append(pts[0])
    c, s_ = math.cos(rot), math.sin(rot)
    return [(cx + x * c - y * s_, cy + x * s_ + y * c) for x, y in pts]


def _poly(n, r=.9, a0=90, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(math.radians(a0 + 360 * i / n)), cy + r * math.sin(math.radians(a0 + 360 * i / n))) for i in range(n + 1)]


def _rot(pts, a, cx=0.0, cy=0.0):
    c, s_ = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s_, cy + (x - cx) * s_ + (y - cy) * c) for x, y in pts]


def _curved_slot(a0=20, a1=160, r0=.5, r1=.95):
    rm, cr = (r0 + r1) / 2, (r1 - r0) / 2
    pol = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))      # noqa: E731
    out = [[pol(r1, a0 + (a1 - a0) * i / 14) for i in range(15)], [pol(r0, a0 + (a1 - a0) * i / 14) for i in range(15)]]
    for a, lo in ((a0, a0 - 180), (a1, a1)):
        cx, cy = pol(rm, a)
        out.append([(cx + cr * math.cos(math.radians(t)), cy + cr * math.sin(math.radians(t))) for t in range(lo, lo + 181, 15)])
    return out


_tg = (-.3, -.3, .55)
_tp = (_tg[0] + _tg[2] * math.cos(math.radians(60)), _tg[1] + _tg[2] * math.sin(math.radians(60)))
_td = (-math.sin(math.radians(60)), math.cos(math.radians(60)))
_TILT = [(-.8, -.2), (.1, -.75), (.55, .0), (-.35, .55), (-.8, -.2)]

SUB_ICONS = {
    "LINE_MID": [[(-1, -.8), (1, .8)], [(-.12, .12), (.12, -.12)]],
    "LINE_TANGENT": [circle_shape(_tg[2], 28, _tg[0], _tg[1]), [(_tp[0] - 1.1 * _td[0], _tp[1] - 1.1 * _td[1]), (_tp[0] + 1.1 * _td[0], _tp[1] + 1.1 * _td[1])]],
    "RECT_2PT": [[(-1, -.7), (1, -.7), (1, .7), (-1, .7), (-1, -.7)]],
    "RECT_CENTER": [[(-1, -.7), (1, -.7), (1, .7), (-1, .7), (-1, -.7)], [(0, 0), (1, .7)]],
    "RECT_3PT": [_TILT],
    "RECT_3PT_CENTER": [_TILT, [(-.125, -.1), (.55, .0)]],
    "CIRCLE_CENTER": [circle_shape(.9, 40), [(0, 0), (.64, .64)]],
    "CIRCLE_2PT": [circle_shape(.9, 40), [(-.9, 0), (.9, 0)]],
    "CIRCLE_3PT": [circle_shape(.9, 40)],
    "ELLIPSE": [[(.95 * math.cos(math.radians(a)), .55 * math.sin(math.radians(a))) for a in range(0, 361, 10)], [(0, 0), (.95, 0)], [(0, 0), (0, .55)]],
    "ARC_3PT": [arc_shape(15, 165, .9, 18)],
    "ARC_CENTER": [arc_shape(20, 160, .9, 18), [(0, 0), (.85, .31)]],
    "ARC_TANGENT": [[(-1, -.8), (-.1, -.8)], [(-.1 + .9 * math.cos(math.radians(a)), .1 + .9 * math.sin(math.radians(a))) for a in range(-90, 15, 8)]],
    "ARC_DYNAMIC": [[(-1, -.8), (-.1, -.8)], [(-.1 + .9 * math.cos(math.radians(a)), .1 + .9 * math.sin(math.radians(a))) for a in range(-90, -5, 8)],
                    [(.55, .18), (.95, .42)], [(.55, .42), (.95, .18)]],
    "POLYGON_INS": [circle_shape(.95, 40), _poly(6, .95)],
    "POLYGON_CIR": [circle_shape(.78, 40), _poly(6, .78 / math.cos(math.radians(30)), 90)],
    "POLYGON_SIDE": [_poly(6, .95, 120), [(-.4, -.8), (.4, -.8)]],
    "SLOT_C2C": [_stadium(0, 0, .5, .4), [(-.5, 0), (.5, 0)]],
    "SLOT_OVERALL": [_stadium(0, .25, .5, .4), [(-1, -.65), (1, -.65)], [(-.8, -.52), (-1, -.65), (-.8, -.78)], [(.8, -.52), (1, -.65), (.8, -.78)]],
    "SLOT_CENTER": [_stadium(0, 0, .5, .4), [(0, 0), (.5, 0)]],
    "SLOT_ARC3": _curved_slot(),
    "SLOT_ARC_CENTER": _curved_slot() + [[(0, 0), (.75 * math.cos(math.radians(20)), .75 * math.sin(math.radians(20)))]],
}
SUB_NODES = {
    "SPLINE_FIT": [(-1, -.2), (-.35, .6), (.35, -.5), (1, .3)], "SPLINE_CP": [(-.95, -.55), (-.35, .85), (.35, -.85), (.95, .55)],
    "LINE_MID": [(0, 0), (-1, -.8), (1, .8)], "LINE_TANGENT": [_tp],
    "RECT_2PT": [(-1, -.7), (1, .7)], "RECT_CENTER": [(0, 0), (1, .7)], "RECT_3PT": [_TILT[0], _TILT[1], _TILT[2]],
    "RECT_3PT_CENTER": [(-.125, -.1), _TILT[2], _TILT[1]],
    "CIRCLE_CENTER": [(0, 0), (.64, .64)], "CIRCLE_2PT": [(-.9, 0), (.9, 0)],
    "CIRCLE_3PT": [(0, .9), (-.78, -.45), (.78, -.45)], "ELLIPSE": [(0, 0), (.95, 0), (0, .55)],
    "ARC_3PT": [(.9 * math.cos(math.radians(15)), .9 * math.sin(math.radians(15))), (-.9 * math.cos(math.radians(15)), .9 * math.sin(math.radians(15))), (0, .9)],
    "ARC_CENTER": [(0, 0), (.85, .31)], "ARC_TANGENT": [(-.1, -.8)], "ARC_DYNAMIC": [(-.1, -.8)],
    "POLYGON_INS": [(0, 0), (0, .95)], "POLYGON_CIR": [(0, 0)], "POLYGON_SIDE": [(-.4, -.8), (.4, -.8)],
    "SLOT_C2C": [(-.5, 0), (.5, 0)], "SLOT_OVERALL": [(-1, -.65), (1, -.65)], "SLOT_CENTER": [(0, 0), (.5, 0)],
    "SLOT_ARC3": [(.95 * math.cos(math.radians(20)), .95 * math.sin(math.radians(20))), (-.95 * math.cos(math.radians(20)), .95 * math.sin(math.radians(20))), (0, .95)],
    "SLOT_ARC_CENTER": [(0, 0)],
}


def _catmull(pts, n=10):
    ext = [(2 * pts[0][0] - pts[1][0], 2 * pts[0][1] - pts[1][1])] + list(pts) + [(2 * pts[-1][0] - pts[-2][0], 2 * pts[-1][1] - pts[-2][1])]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for k in range(n):
            t = k / n
            out.append(tuple(.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def _bezier(p, n=24):
    return [tuple((1 - t) ** 3 * p[0][j] + 3 * (1 - t) ** 2 * t * p[1][j] + 3 * (1 - t) * t * t * p[2][j] + t ** 3 * p[3][j] for j in (0, 1)) for t in (i / n for i in range(n + 1))]


_FIT = [(-1, -.2), (-.35, .6), (.35, -.5), (1, .3)]
_CPS = [(-.95, -.55), (-.35, .85), (.35, -.85), (.95, .55)]
SUB_ICONS["SPLINE_FIT"] = [_catmull(_FIT)]
SUB_ICONS["SPLINE_CP"] = [_bezier(_CPS), _CPS]
_CS = _catmull([(-.95, -.35), (-.4, .55), (.3, -.5), (.95, .35)])
SUB_ICONS["CPAT_SPLINE"] = [_CS] + [_sq(x, y, .15) for x, y in (_CS[0], _CS[len(_CS) // 3], _CS[2 * len(_CS) // 3], _CS[-1])]
_M = [(-.95, -.4), (-.35, .5), (.3, -.45), (.95, .4)]
SUB_ICONS["SKETCH_MODE"] = [[(-.9, -.6), (.9, -.6)], [(-.9, 0), (.9, 0)], [(-.9, .6), (.9, .6)]]
SUB_ICONS["MODE_DISCRETE"] = [_M] + [_sq(x, y, .14) for x, y in _M]
SUB_ICONS["MODE_CONTINUOUS"] = [_catmull(_M)]
SUB_ICONS["MODE_IGES"] = [_bezier(_M), _M] + [_sq(x, y, .12) for x, y in _M]
_circ = lambda cx, cy, r, n=14: [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
SUB_ICONS["SEARCH"] = [_circ(-.2, .2, .6), [(.25, -.25), (.9, -.9)]]
SUB_ICONS["THEMES"] = [_circ(0, 0, .9)] + [_circ(x, y, .14, 8) for x, y in ((-.4, .35), (.1, .5), (.45, .1), (-.1, -.4))]
# Tipos de cota (Dimension): mantener D o la flechita del botón
_AR = lambda x, y, dx, dy: [(x - dy * .22 - dx * .3, y + dx * .22 - dy * .3), (x, y), (x + dy * .22 - dx * .3, y - dx * .22 - dy * .3)]      # noqa: E731
SUB_ICONS["DIM_SMART"] = [[(-1, -.55), (1, -.55)], [(-1, -.85), (-1, -.25)], [(1, -.85), (1, -.25)],
                          _AR(-1, -.55, -1, 0), _AR(1, -.55, 1, 0), [(-.45, .15), (-.1, .9), (.1, .3), (.55, .55)]]
SUB_ICONS["DIM_HORIZONTAL"] = [[(-1, .3), (1, .3)], [(-1, -.9), (-1, .55)], [(1, -.5), (1, .55)], _AR(-1, .3, -1, 0), _AR(1, .3, 1, 0)]
SUB_ICONS["DIM_VERTICAL"] = [[(.3, -1), (.3, 1)], [(-.9, -1), (.55, -1)], [(-.5, 1), (.55, 1)], _AR(.3, -1, 0, -1), _AR(.3, 1, 0, 1)]
SUB_ICONS["DIM_ALIGNED"] = [[(-.95, -.35), (.35, .95)], [(-.55, -.95), (-1.05, -.45)], [(.95, .35), (.45, .85)],
                            _AR(-.95, -.35, -.707, -.707), _AR(.35, .95, .707, .707), [(-.55, -.95), (.95, .35)]]
SUB_ICONS["DIM_ANGLE"] = [[(-.9, -.8), (1, -.8)], [(-.9, -.8), (.45, .85)],
                          [(-.9 + .95 * math.cos(math.radians(a)), -.8 + .95 * math.sin(math.radians(a))) for a in range(0, 51, 5)]]
SUB_ICONS["DIM_RADIUS"] = [circle_shape(.8, 36, -.15, -.15), [(-.15, -.15), (.42, .42)], _AR(.42, .42, .707, .707)]
SUB_ICONS["DIM_DIAMETER"] = [circle_shape(.8, 36), [(-.57, -.57), (.57, .57)], _AR(.57, .57, .707, .707), _AR(-.57, -.57, -.707, -.707)]
SUB_ICONS["DIM_ARCLEN"] = [arc_shape(20, 160, .6, 16), arc_shape(20, 160, .95, 16),
                           [(.6 * math.cos(math.radians(20)), .6 * math.sin(math.radians(20))), (1.0 * math.cos(math.radians(20)), 1.0 * math.sin(math.radians(20)))],
                           [(-.6 * math.cos(math.radians(20)), .6 * math.sin(math.radians(20))), (-1.0 * math.cos(math.radians(20)), 1.0 * math.sin(math.radians(20)))]]
SUB_NODES.update({"DIM_SMART": [(-1, -.55), (1, -.55)], "DIM_HORIZONTAL": [(-1, -.9), (1, -.5)], "DIM_VERTICAL": [(-.9, -1), (-.5, 1)],
                  "DIM_ALIGNED": [(-.55, -.95), (.95, .35)], "DIM_ANGLE": [(-.9, -.8)], "DIM_RADIUS": [(-.15, -.15)], "DIM_DIAMETER": [(0, 0)],
                  "DIM_ARCLEN": [(0, .6)]})
# Trim normal y Trim Construction (el trozo cortado queda punteado = construcción)
SUB_ICONS["TRIM_CUT"] = [[(-1, 1), (1, -1)], [(-1, -1), (1, 1)], [(-.2, 0), (.2, 0)]]
SUB_ICONS["TRIM_CN"] = [[(-1, -1), (.25, .25)], [(-1, .25), (.25, -1)],
                        [(.45, .45), (.62, .62)], [(.78, .78), (.95, .95)], [(-1, .9), (-.55, .9)], [(-.25, .9), (.2, .9)]]
SUB_NODES.update({"TRIM_CUT": [], "TRIM_CN": [(.25, .25)]})
ICONS.update(SUB_ICONS)


def draw_icon(tid, cx, cy, k, col, width=1.5, lit=False):
    try:
        from . import icon_images
        if icon_images.draw(tid, cx, cy, k, lit):          # iconos PNG con curvas suaves
            return True
    except Exception:
        pass
    if tid.startswith("CK_") and tid not in ICONS:         # restricción sin icono: quien llama dibuja la marca en texto
        return False
    for pl in ICONS.get(tid, [[(-.6, -.6), (.6, -.6), (.6, .6), (-.6, .6), (-.6, -.6)]]):
        strip([(cx + x * k, cy + y * k, 0.0) for x, y in pl], col, width)
    nodes = NODES.get(tid)
    if nodes:                                          # puntos de acento (extremos / centro), como en el diseño nuevo
        from .theme import ICON_ACCENT
        for x, y in nodes:
            draw_square((cx + x * k, cy + y * k), max(1.8, 0.16 * k), ICON_ACCENT)
    return True


NODES = {"LINE": [(-1, -1), (1, 1)], "CIRCLE": [(0, 0)], "ARC": [(1, 0.2), (-0.9, 0.2)], "SPLINE": [(-1, 0), (1, 0.2)],
         "FILLET": [(-1, -1), (1, 1)], "CHAMFER": [(-1, -1), (1, 1)], "OFFSET": [(-1, -1), (-1, -0.5)], "MOVE": [(0, 0)], "ROTATE": [(0, 0)], "SCALE": [(-1, -1), (.95, .95)], "POLYGON": [(0, 0)],
         "SLOT": [(-.5, 0), (.5, 0)], "PROJECT": [(0, 1)]}
NODES.update(SUB_NODES)
