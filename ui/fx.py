# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Efectos de dibujo: discos, arcos, halos de brillo, ondas y etiquetas tipo píldora."""

from __future__ import annotations

import math

from .gpu_draw import fill, rrect, strip, text, tw


def mix(a, b, f):
    """Mezcla dos colores (3 o 4 componentes)."""
    return tuple(a[i] + (b[i] - a[i]) * f for i in range(min(len(a), len(b))))


def rgb(c):
    return tuple(c[:3])


def circle_pts(cx, cy, r, n=40, a0=0.0, a1=math.tau):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def disc(cx, cy, r, color, n=40):
    if r <= 0.2:
        return
    fill([(cx, cy)] + circle_pts(cx, cy, r, n), color)


def arc(cx, cy, r, color, width=2.0, a0=0.0, a1=math.tau, n=48):
    """Arco con ángulos matemáticos (0 = derecha, antihorario)."""
    strip([(x, y, 0.0) for x, y in circle_pts(cx, cy, r, n, a0, a1)], color, width)


def glow_disc(cx, cy, r, col, amount, layers=3, step=4.0):
    """Halo suave alrededor de un disco."""
    if amount <= 0.01:
        return
    for k in range(layers, 0, -1):
        disc(cx, cy, r + k * step, (*rgb(col), 0.07 * amount), 40)


def ripple(cx, cy, r, col, amount, t, grow=16.0, width=2.0):
    """Onda que sale del borde y se desvanece (se repite)."""
    if amount <= 0.01:
        return
    f = (t * 1.1) % 1.0
    arc(cx, cy, r + f * grow, (*rgb(col), (1.0 - f) * 0.55 * amount), width, n=40)


def rbox(rect, color, r):
    x0, y0, x1, y1 = rect
    if x1 - x0 <= 0.5 or y1 - y0 <= 0.5:
        return
    fill(rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r), color)


def rbox_line(rect, color, r, width=1.5):
    x0, y0, x1, y1 = rect
    pts = rrect((x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0, r)
    strip([(x, y, 0.0) for x, y in pts + pts[:1]], color, width)


def glow_box(rect, col, amount, r, layers=3, step=3.0):
    """Halo suave alrededor de una ficha."""
    if amount <= 0.01:
        return
    x0, y0, x1, y1 = rect
    for k in range(layers, 0, -1):
        g = k * step
        rbox((x0 - g, y0 - g, x1 + g, y1 + g), (*rgb(col), 0.06 * amount), r + g)


def pill_text(cx, y, s, px, col, bg, pad=6.0, align="center"):
    """Texto con fondo de píldora. align: center (cx es el centro), left (cx es el borde izq.), right."""
    w = tw(s, px)
    h = px * 0.78
    x = cx - w / 2 if align == "center" else cx if align == "left" else cx - w
    rbox((x - pad, y - pad * 0.75, x + w + pad, y + h + pad * 0.75), bg, (h + pad * 1.5) / 2)
    text(x, y, s, px, col)
    return w
