# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos animados del anillo de planos (al empezar un sketch): XY, XZ, YZ, View, Pick Face / Edge / Vertex,
sus versiones rígidas y Multiple Planes (Unfold / Project).
Ejes con sus colores de siempre: X rojo ("ax"), Y verde ("ay"), Z azul ("az"). "soft" = relleno translúcido."""

from __future__ import annotations

import math

from .prims import D, F, L, arc, arrow_head, dashes, loop, wave


def iso(x, y, z):
    """Vista isométrica simple (3D -> 2D) para dibujar cubos y planos."""
    return ((x - y) * 0.64, z * 0.80 - (x + y) * 0.24)


def _quad3(p0, p1, p2, p3):
    a, b, c, d = (iso(*p) for p in (p0, p1, p2, p3))
    return [(a, b, c), (a, c, d)], [a, b, c, d, a]


def _axis(o, d, role, n=0.9):
    tip = iso(o[0] + d[0] * n, o[1] + d[1] * n, o[2] + d[2] * n)
    base = iso(*o)
    return [L([base, tip], role, 1.1), F(arrow_head(tip, base, 0.2), role)]


def _world(t, h, plane):
    """Plano del mundo flotando suave sobre sus dos ejes, con una línea de barrido."""
    b = 0.10 * h * math.sin(math.tau * 0.8 * t)
    s = 0.62
    if plane == "XY":
        pts = [(-s, -s, b), (s, -s, b), (s, s, b), (-s, s, b)]
        axes = [((-s, -s, b), (1, 0, 0), "ax"), ((-s, -s, b), (0, 1, 0), "ay")]
        sweep = lambda f: ((-s + 2 * s * f, -s, b), (-s + 2 * s * f, s, b))
    elif plane == "XZ":
        pts = [(-s, b, -s), (s, b, -s), (s, b, s), (-s, b, s)]
        axes = [((-s, b, -s), (1, 0, 0), "ax"), ((-s, b, -s), (0, 0, 1), "az")]
        sweep = lambda f: ((-s, b, -s + 2 * s * f), (s, b, -s + 2 * s * f))
    else:
        pts = [(b, -s, -s), (b, s, -s), (b, s, s), (b, -s, s)]
        axes = [((b, -s, -s), (0, 1, 0), "ay"), ((b, -s, -s), (0, 0, 1), "az")]
        sweep = lambda f: ((b, -s, -s + 2 * s * f), (b, s, -s + 2 * s * f))
    tris, outline = _quad3(*pts)
    out = [F(tris, "soft"), L(outline, "main", 1.1)]
    if h > 0.01:
        a, c = sweep(loop(t, 0.7))
        out.append(L([iso(*a), iso(*c)], "hot", 1.0))
    for o, d, role in axes:
        out += _axis(o, d, role, 1.55)
    return out


def plane_xy(t, h):
    return _world(t, h, "XY")


def plane_xz(t, h):
    return _world(t, h, "XZ")


def plane_yz(t, h):
    return _world(t, h, "YZ")


def plane_view(t, h):
    """La pantalla (plano de la vista) con un ojo que parpadea."""
    blink = 1.0 if h < 0.01 else (0.15 if loop(t, 0.9) < 0.12 else 1.0)
    scr = [(-0.85, -0.6), (0.85, -0.6), (0.85, 0.6), (-0.85, 0.6), (-0.85, -0.6)]
    eye_top = arc(0, -0.05, 0.42, 20, 160, 12, 0.26 * blink)
    eye_bot = arc(0, 0.05, 0.42, 200, 340, 12, 0.26 * blink)
    return [F([((-0.85, -0.6), (0.85, -0.6), (0.85, 0.6)), ((-0.85, -0.6), (0.85, 0.6), (-0.85, 0.6))], "soft"),
            L(scr, "main", 1.1), L(eye_top, "ink", 1.0), L(eye_bot, "ink", 1.0), D(0, 0, 0.11 * blink + 0.02, "hot")]


# ----------------------------------------------------------------- cubo de referencia
_C = 0.55
# aristas visibles del cubo en esta vista (arriba, las dos caras del frente y sus verticales)
_CUBE_E = [((-1, -1, 1), (1, -1, 1)), ((1, -1, 1), (1, 1, 1)), ((1, 1, 1), (-1, 1, 1)), ((-1, 1, 1), (-1, -1, 1)),
           ((1, -1, 1), (1, -1, -1)), ((1, 1, 1), (1, 1, -1)), ((-1, 1, 1), (-1, 1, -1)),
           ((1, -1, -1), (1, 1, -1)), ((1, 1, -1), (-1, 1, -1))]


def _cube(role="ghost"):
    return [L([iso(*(c * _C for c in a)), iso(*(c * _C for c in b))], role, 0.9) for a, b in _CUBE_E]


def _lock(x, y):
    """Candadito (versiones rígidas: plano fijo a 45°)."""
    return [F([((x - 0.16, y - 0.2), (x + 0.16, y - 0.2), (x + 0.16, y + 0.02)),
               ((x - 0.16, y - 0.2), (x + 0.16, y + 0.02), (x - 0.16, y + 0.02))], "hot"),
            L(arc(x, y + 0.02, 0.1, 0, 180, 8), "hot", 0.9)]


def pick_face(t, h):
    """Cubo con la cara de arriba encendida (late) y su centro marcado."""
    k = 1.0 + 0.08 * h * math.sin(math.tau * 1.2 * t)
    top = [(-_C * k, -_C * k, _C), (_C * k, -_C * k, _C), (_C * k, _C * k, _C), (-_C * k, _C * k, _C)]
    tris, outline = _quad3(*top)
    cx, cy = iso(0, 0, _C)
    return _cube() + [F(tris, "soft"), L(outline, "main", 1.2), D(cx, cy, 0.09, "hot")]


def _edge_plane(t, h, rigid):
    """Arista del cubo encendida y un plano que gira sobre ella (rígido: quieto a 45°)."""
    ang = 45.0 if rigid else 45.0 + 22.0 * h * math.sin(math.tau * 0.6 * t)
    a = math.radians(ang)
    e0, e1 = (_C, -_C, _C), (_C, _C, _C)                  # arista de arriba, entre la cara de arriba y la de la derecha
    d = (math.cos(a), 0.0, math.sin(a))                   # el plano sale de la arista (45° = justo entre las dos caras)
    ext = 0.25
    q0 = (e0[0] - d[0] * 0.15, e0[1] - ext, e0[2] - d[2] * 0.15)
    q1 = (e1[0] - d[0] * 0.15, e1[1] + ext, e1[2] - d[2] * 0.15)
    q2 = (e1[0] + d[0] * 0.8, e1[1] + ext, e1[2] + d[2] * 0.8)
    q3 = (e0[0] + d[0] * 0.8, e0[1] - ext, e0[2] + d[2] * 0.8)
    tris, outline = _quad3(q0, q1, q2, q3)
    out = _cube() + [F(tris, "soft"), L(outline, "main", 1.1), L([iso(*e0), iso(*e1)], "hot", 1.9)]
    if rigid:
        out += _lock(-0.62, 0.62)
    return out


def pick_edge(t, h):
    return _edge_plane(t, h, False)


def pick_edge_rigid(t, h):
    return _edge_plane(t, h, True)


def _vert_plane(t, h, rigid):
    """Esquina del cubo marcada y un plano (triángulo) que la corta inclinándose."""
    v = (_C, -_C, _C)
    tilt = 0.0 if rigid else 0.18 * h * math.sin(math.tau * 0.7 * t)
    r = 0.8
    pts = [(v[0] - r * (1 + tilt), v[1], v[2]), (v[0], v[1] + r, v[2]), (v[0], v[1], v[2] - r * (1 - tilt))]
    a, b, c = (iso(*p) for p in pts)
    pulse = 0.12 + (0.05 * h * wave(t, 1.5) if not rigid else 0.0)
    out = _cube() + [F([(a, b, c)], "soft"), L([a, b, c, a], "main", 1.1), D(*iso(*v), pulse, "hot")]
    if rigid:
        out += _lock(-0.62, 0.62)
    return out


def pick_vert(t, h):
    return _vert_plane(t, h, False)


def pick_vert_rigid(t, h):
    return _vert_plane(t, h, True)


# ----------------------------------------------------------------- planos múltiples
def _strip(f, n=6, w=0.42):
    """Tira de caras: f = 0 curvada (arco), f = 1 desplegada (plana, mismo largo)."""
    R, span = 0.75, math.radians(150)
    length = R * span
    top, bot = [], []
    for i in range(n + 1):
        u = i / n
        ang = math.radians(165) - span * u
        cx_, cy_ = R * math.cos(ang), R * math.sin(ang) - 0.35          # sobre el arco
        fx_, fy_ = (-length / 2 + length * u) * 0.82, -0.35             # sobre la recta
        x, y = cx_ + (fx_ - cx_) * f, cy_ + (fy_ - cy_) * f
        top.append((x, y + w * 0.5))
        bot.append((x + 0.18, y - w * 0.15))
    return top, bot


def multi_unfold(t, h):
    """Una tira curva que se despliega hasta quedar plana (y vuelve)."""
    f = (0.5 - 0.5 * math.cos(math.tau * 0.4 * t)) * h
    top, bot = _strip(f)
    out = [L(top, "main", 1.1), L(bot, "main", 1.1), L([top[0], bot[0]], "main", 1.0), L([top[-1], bot[-1]], "main", 1.0)]
    for i in range(1, len(top) - 1):
        out.append(L([top[i], bot[i]], "ghost", 0.8))
    tris = []
    for i in range(len(top) - 1):
        tris += [(top[i], top[i + 1], bot[i + 1]), (top[i], bot[i + 1], bot[i])]
    return [F(tris, "soft")] + out


def multi_project(t, h):
    """Superficie curva arriba, plano abajo y flechas que bajan proyectando."""
    curve = arc(0, -0.25, 0.95, 35, 145, 14)
    curve = [(x, y + 0.05) for x, y in curve]
    plane = [(-0.9, -0.82), (0.7, -0.82), (0.95, -0.6), (-0.65, -0.6), (-0.9, -0.82)]
    out = [F([(plane[0], plane[1], plane[2]), (plane[0], plane[2], plane[3])], "soft"), L(plane, "main", 1.1),
           L(curve, "ink", 1.2)]
    f = loop(t, 0.8) * h
    for x in (-0.45, 0.0, 0.45):
        top = next((p for p in curve if p[0] >= x), curve[-1])
        yb = -0.7
        y = top[1] + (yb - top[1]) * (f if h > 0.01 else 1.0)
        out += [L(d, "hot", 0.8) for d in dashes([top, (x, y)], 3, 0.6)]
        out.append(F(arrow_head((x, y), (x, y + 0.3), 0.16), "hot"))
    return out


ICONS = {"PLANE_XY": plane_xy, "PLANE_XZ": plane_xz, "PLANE_YZ": plane_yz, "PLANE_VIEW": plane_view,
         "PLANE_FACE": pick_face, "PLANE_EDGE": pick_edge, "PLANE_VERT": pick_vert,
         "PLANE_EDGE_R": pick_edge_rigid, "PLANE_VERT_R": pick_vert_rigid,
         "PLANE_MULTI_U": multi_unfold, "PLANE_MULTI_P": multi_project}
