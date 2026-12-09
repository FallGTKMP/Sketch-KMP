# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos animados de MODIFY: Trim, Move, Rotate, Scale, Fillet, Chamfer, Unfillet, Unchamfer, Offset, Construction."""

from __future__ import annotations

import math

from .prims import D, F, L, arc, arrow_head, dashes, loop, rect, rot, wave


def trim(t, h):
    f = loop(t, 0.7) * h
    cut = [(0.05, 0.05), (0.9, 0.9)]
    drift = (0.25 * f, 0.25 * f)
    piece = [(cut[0][0] + drift[0], cut[0][1] + drift[1]), (cut[1][0] + drift[0], cut[1][1] + drift[1])]
    return [L([(-0.9, 0.9), (0.9, -0.9)], "ink", 1.0), L([(-0.9, -0.9), (0.0, 0.0)], "main", 1.15),
            L(piece, "main" if h < 0.05 else "ghost", 1.0 - 0.6 * f), D(0, 0, 0.13, "hot")]


def trim_cn(t, h):
    sh = loop(t, 0.8) * h
    return [L([(-0.9, 0.9), (0.9, -0.9)], "ink", 1.0), L([(-0.9, -0.9), (0.0, 0.0)], "main", 1.15),
            *[L(d, "hot", 0.9) for d in dashes([(0.08, 0.08), (0.9, 0.9)], 3, 0.55, sh)], D(0, 0, 0.13, "hot")]


def move(t, h):
    dx = 0.18 * h * math.sin(t * 3.2)
    dy = 0.18 * h * math.cos(t * 3.2)
    out = [L([(-0.95, 0), (0.95, 0)], "ink", 0.85), L([(0, -0.95), (0, 0.95)], "ink", 0.85),
           F(arrow_head((1.0, 0), (0, 0), 0.3) + arrow_head((-1.0, 0), (0, 0), 0.3)
             + arrow_head((0, 1.0), (0, 0), 0.3) + arrow_head((0, -1.0), (0, 0), 0.3), "ink"),
           L(rect(-0.32 + dx, -0.32 + dy, 0.32 + dx, 0.32 + dy), "main", 1.2), D(dx, dy, 0.1, "hot")]
    return out


def rotate(t, h):
    a = 360 * loop(t, 0.4) * h
    pts = rot(arc(0, 0, 0.82, 20, 300, 22), a)
    return [L(pts, "main", 1.2), F(arrow_head(pts[-1], pts[-3], 0.34), "main"), D(0, 0, 0.13, "hot"),
            L(rot([(0, 0), (0.82, 0)], a + 20), "ghost", 0.7)]


def scale(t, h):
    s = 1.0 - 0.45 * h * wave(t, 0.8)
    return [L(rect(-0.9, -0.9, -0.1, -0.1), "ghost", 0.9), L(rect(-0.9, -0.9, -0.9 + 1.8 * s, -0.9 + 1.8 * s), "main", 1.1),
            L([(-0.9 + 1.8 * s - 0.4, -0.9 + 1.8 * s), (-0.9 + 1.8 * s, -0.9 + 1.8 * s), (-0.9 + 1.8 * s, -0.9 + 1.8 * s - 0.4)], "hot", 1.1),
            D(-0.9, -0.9, 0.11)]


def _corner(r, kind):
    pts = [(-0.85, 0.9), (-0.85, -0.85 + r)]
    if kind == "fillet":
        pts += arc(-0.85 + r, -0.85 + r, r, 180, 270, 12)[1:]
    else:
        pts.append((-0.85 + r, -0.85))
    return pts + [(0.9, -0.85)]


def fillet(t, h):
    r = 0.62 + 0.2 * h * math.sin(t * 3.4)
    c = (-0.85 + r, -0.85 + r)
    return [L([(-0.85, 0.9), (-0.85, -0.85), (0.9, -0.85)], "ghost", 0.8), L(_corner(r, "fillet"), "main", 1.2),
            L([c, (c[0] - r * 0.707, c[1] - r * 0.707)], "hot", 0.8), D(*c, 0.09, "hot")]


def chamfer(t, h):
    c = 0.65 + 0.2 * h * math.sin(t * 3.4)
    return [L([(-0.85, 0.9), (-0.85, -0.85), (0.9, -0.85)], "ghost", 0.8), L(_corner(c, "chamfer"), "main", 1.2),
            D(-0.85, -0.85 + c, 0.1, "hot"), D(-0.85 + c, -0.85, 0.1, "hot")]


def _undo(t, h, kind):
    f = wave(t, 0.7) * h
    r = 0.62
    shape = _corner(r, kind)
    return [L([(-0.85, 0.9), (-0.85, -0.85), (0.9, -0.85)], "main", 1.2), L(shape, "ghost", 0.9 * (1 - f) + 0.1),
            L([(0.25, 0.55), (0.7, 0.1)], "hot", 1.0), L([(0.25, 0.1), (0.7, 0.55)], "hot", 1.0)]


def unfillet(t, h):
    return _undo(t, h, "fillet")


def unchamfer(t, h):
    return _undo(t, h, "chamfer")


def offset(t, h):
    d = 0.42 + 0.16 * h * math.sin(t * 3.0)
    inner = [(-0.95, -0.35), (0.25, -0.35), (0.25, 0.85)]
    outer = [(-0.95, -0.35 - d), (0.25 + d, -0.35 - d), (0.25 + d, 0.85)]
    return [L(inner, "ink", 1.0), L(outer, "main", 1.2), L([(0.25, -0.35), (0.25 + d, -0.35 - d)], "ghost", 0.7),
            D(0.25 + d, -0.35 - d, 0.1, "hot")]


def construction(t, h):
    sh = loop(t, 0.6) * h
    out = []
    for k, y in enumerate((0.62, 0.0, -0.62)):
        role = "main" if k != 1 else "hot"
        out += [L(d, role, 1.0) for d in dashes([(-0.95, y), (0.95, y)], 4, 0.55, sh * (1 if k % 2 == 0 else -1))]
    return out


ICONS = {"TRIM": trim, "TRIM_CUT": trim, "TRIM_CN": trim_cn, "MOVE": move, "ROTATE": rotate, "SCALE": scale,
         "FILLET": fillet, "CHAMFER": chamfer, "UNFILLET": unfillet, "UNCHAMFER": unchamfer, "OFFSET": offset,
         "CONSTRUCTION": construction}
PARENT = {"TRIM_CUT": "TRIM", "TRIM_CN": "TRIM", "CHAMFER": "FILLET", "UNCHAMFER": "UNFILLET"}
