# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibujo básico con la GPU: rellenos, líneas, cajas redondeadas y texto."""

from __future__ import annotations

import blf
import bpy
import gpu
import math
from gpu_extras.batch import batch_for_shader

from .theme import TXT


_flat = None
_poly = None


def flat():
    """Shader de color liso."""
    global _flat
    if _flat is None:
        for name in ("UNIFORM_COLOR", "2D_UNIFORM_COLOR"):
            try:
                _flat = gpu.shader.from_builtin(name)
                break
            except Exception:
                continue
    return _flat


def poly_shader():
    """Shader de líneas con grosor."""
    global _poly
    if _poly is None:
        try:
            _poly = gpu.shader.from_builtin('POLYLINE_UNIFORM_COLOR')
        except Exception:
            _poly = False
    return _poly or None


def draw_batch(shader, mode, pts, color, indices=None):
    """Dibuja puntos o líneas con un shader."""
    if not pts or shader is None:
        return
    verts = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in pts]
    shader.bind()
    shader.uniform_float("color", color)
    kw = {"indices": indices} if indices else {}
    batch_for_shader(shader, mode, {"pos": verts}, **kw).draw(shader)


def fill(pts, color):
    draw_batch(flat(), 'TRIS', pts, color, [(0, i, i + 1) for i in range(1, len(pts) - 1)])


def outline(pts, color):
    draw_batch(flat(), 'LINE_LOOP', pts, color)


def lines3d(segs, color, width=2.0):
    """Segmentos sueltos (pares de puntos), en 3D o en píxeles, con grosor."""
    if not segs:
        return
    sh = poly_shader()
    verts = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in segs]
    if sh:
        sh.bind()
        sh.uniform_float("viewportSize", gpu.state.viewport_get()[2:])
        sh.uniform_float("lineWidth", width)
        sh.uniform_float("color", color)
        batch_for_shader(sh, 'LINES', {"pos": verts}).draw(sh)
    else:
        try:
            gpu.state.line_width_set(width)
        except Exception:
            pass
        draw_batch(flat(), 'LINES', verts, color)


def strip(pts, color, width=1.5):
    lines3d([p for i in range(len(pts) - 1) for p in (pts[i], pts[i + 1])], color, width)


def rrect(cx, cy, w, h, r, seg=6):
    """Puntos de un rectángulo con esquinas redondas."""
    r = min(r, w / 2, h / 2)
    out = []
    for x, y, a0 in ((cx + w / 2 - r, cy + h / 2 - r, 0), (cx - w / 2 + r, cy + h / 2 - r, 90),
                     (cx - w / 2 + r, cy - h / 2 + r, 180), (cx + w / 2 - r, cy - h / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            out.append((x + r * math.cos(a), y + r * math.sin(a)))
    return out


def box(rect, color, edge=None, r=5.0):
    """Caja con esquinas redondas."""
    x0, y0, x1, y1 = rect
    pts = rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r)
    fill(pts, color)
    if edge:
        outline(pts, edge)


_grad = [None]


def grad_shader():
    """Shader de color por vértice (degradados). None si esta versión de Blender no lo ofrece."""
    if _grad[0] is None:
        for name in ("SMOOTH_COLOR", "2D_SMOOTH_COLOR"):
            try:
                _grad[0] = gpu.shader.from_builtin(name)
                break
            except Exception:
                continue
        if _grad[0] is None:
            _grad[0] = False
    return _grad[0] or None


def _smooth(pts, cols, tris):
    """Dibuja triángulos con un color por vértice."""
    sh = grad_shader()
    if sh is None:
        return False
    try:
        batch_for_shader(sh, 'TRIS', {"pos": [(p[0], p[1], 0.0) for p in pts], "color": cols}, indices=tris).draw(sh)
        return True
    except Exception:
        return False


def gbox(rect, top, bottom, r=5.0):
    """Caja redondeada con degradado vertical (top arriba, bottom abajo)."""
    x0, y0, x1, y1 = rect
    pts = rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r)
    h = max(y1 - y0, 1e-6)
    cols = []
    for p in pts:
        t = (p[1] - y0) / h
        cols.append(tuple(bottom[i] + (top[i] - bottom[i]) * t for i in range(4)))
    if not _smooth(pts, cols, [(0, i, i + 1) for i in range(1, len(pts) - 1)]):
        fill(pts, tuple((top[i] + bottom[i]) / 2 for i in range(4)))


def ring(rect, w, left, right, r=5.0):
    """Borde redondeado de grosor w con degradado horizontal (left -> right)."""
    x0, y0, x1, y1 = rect
    outer = rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r)
    inner = rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0 - 2 * w, y1 - y0 - 2 * w, max(r - w, 0.5))
    n, wd = len(outer), max(x1 - x0, 1e-6)
    pts = outer + inner
    cols = []
    for p in pts:
        t = min(1.0, max(0.0, (p[0] - x0) / wd))
        cols.append(tuple(left[i] + (right[i] - left[i]) * t for i in range(4)))
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris += [(i, j, n + i), (j, n + j, n + i)]
    if not _smooth(pts, cols, tris):
        outline(outer, left)


def shadow(rect, r=5.0, off=2.0, grow=2.0, a=0.35):
    """Sombra suave debajo de una ficha (varias capas translúcidas)."""
    x0, y0, x1, y1 = rect
    for g, k in ((grow * 2.2, 0.35), (grow * 1.4, 0.55), (grow * 0.6, 0.8)):
        box((x0 - g, y0 - g - off, x1 + g, y1 + g - off), (0.0, 0.0, 0.0, a * k * 0.4), None, r + g)


def font(px):
    """Fija el tamaño del texto."""
    try:
        blf.size(0, px)
    except TypeError:
        blf.size(0, px, 72)


from ..i18n import tr as _tr  # noqa: E402  (idioma del add-on)


def text(x, y, s, px=12, color=TXT):
    """Escribe un texto (en el idioma elegido en Preferencias)."""
    s = _tr(s)
    font(px)
    blf.color(0, *color)
    blf.position(0, x, y, 0)
    blf.draw(0, s)


def tw(s, px=12):
    s = _tr(s)
    font(px)
    return blf.dimensions(0, s)[0]


def ctext(cx, y, s, px=12, color=TXT):
    text(cx - tw(s, px) / 2, y, s, px, color)


def is_this_view(S):
    """¿Es esta la vista 3D donde corre el sketch?"""
    r = bpy.context.region
    try:
        return r is not None and r.as_pointer() == S.region.as_pointer()
    except ReferenceError:
        return False


def draw_point(p, color, size=9.0):
    """Punto grande en el espacio 3D (vértice elegido)."""
    gpu.state.point_size_set(size)
    draw_batch(flat(), 'POINTS', [tuple(p)], color)


def draw_square(c, r, color):
    fill([(c[0] - r, c[1] - r), (c[0] + r, c[1] - r), (c[0] + r, c[1] + r), (c[0] - r, c[1] + r)], color)


def draw_arrow(tip, d, size, color):
    """Punta de flecha rellena con la punta en 'tip' mirando hacia 'd'."""
    n = (-d[1], d[0])
    fill([tip, (tip[0] - d[0] * size + n[0] * size * 0.35, tip[1] - d[1] * size + n[1] * size * 0.35),
          (tip[0] - d[0] * size - n[0] * size * 0.35, tip[1] - d[1] * size - n[1] * size * 0.35)], color)


def unit_vec(a, b):
    """Vector de largo 1 entre dos puntos, más su distancia."""
    d = (b[0] - a[0], b[1] - a[1])
    l = math.hypot(*d)
    return (d[0] / l, d[1] / l, l) if l > 1e-6 else (1.0, 0.0, 0.0)
