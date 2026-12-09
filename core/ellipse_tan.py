# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Tangencia elipse - elipse.

Idea: f2(p) = 0 sobre la elipse 2, < 0 dentro y > 0 fuera (geometry_2d.ellipse_implicit). Recorremos la elipse 1:
- 'ext' (se tocan por fuera): el valor MÍNIMO de f2 sobre la elipse 1 es 0 (la toca sin entrar).
- 'in1' (la 1 dentro de la 2): el valor MÁXIMO de f2 sobre la elipse 1 es 0 (la toca sin salir).
- 'in2' (la 2 dentro de la 1): igual pero mirando la 2 sobre la 1.
El extremo se busca muestreando y luego afinando (sección áurea), así el residuo es suave y el arrastre es fluido."""

from __future__ import annotations

import math

from . import geometry_2d as geom

GOLD = (math.sqrt(5) - 1) / 2


def _par(sk, eid):
    e = sk.ents[eid]
    return tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"]


def _extreme(on, of, far, n=64):
    """Mínimo (o máximo con far) de la función implícita de 'of' recorriendo la elipse 'on'. Devuelve (valor, t)."""
    f = lambda t: geom.ellipse_implicit(*of, geom.ellipse_at(*on, t)) * (-1.0 if far else 1.0)
    best = min(range(n), key=lambda i: f(geom.TAU * i / n))
    a, b = geom.TAU * (best - 1) / n, geom.TAU * (best + 1) / n
    x1, x2 = b - GOLD * (b - a), a + GOLD * (b - a)
    f1, f2 = f(x1), f(x2)
    for _ in range(40):
        if f1 < f2:
            b, x2, f2 = x2, x1, f1
            x1 = b - GOLD * (b - a)
            f1 = f(x1)
        else:
            a, x1, f1 = x1, x2, f2
            x2 = a + GOLD * (b - a)
            f2 = f(x2)
    t = (a + b) / 2
    return f(t) * (-1.0 if far else 1.0), t


def residual(sk, e1, e2, mode):
    """Residuo de la tangencia (0 cuando se cumple)."""
    E1, E2 = _par(sk, e1), _par(sk, e2)
    if mode == "in2":
        return [_extreme(E2, E1, True)[0]]
    return [_extreme(E1, E2, mode == "in1")[0]]


def best_mode(sk, e1, e2):
    """El tipo de tangencia según cómo están dibujadas: si el centro de una cae dentro de la otra, va por dentro."""
    E1, E2 = _par(sk, e1), _par(sk, e2)
    in2 = geom.ellipse_implicit(*E1, E2[0]) < 0          # centro de la 2 dentro de la 1
    in1 = geom.ellipse_implicit(*E2, E1[0]) < 0
    if in1 and in2:                                       # se pisan mucho: la pequeña va dentro de la grande
        return "in1" if E1[1] * E1[2] < E2[1] * E2[2] else "in2"
    return "in2" if in2 else "in1" if in1 else "ext"


def contact(sk, e1, e2, mode):
    """Punto de contacto (para dibujar la marca T)."""
    E1, E2 = _par(sk, e1), _par(sk, e2)
    if mode == "in2":
        return geom.ellipse_at(*E2, _extreme(E2, E1, True)[1])
    return geom.ellipse_at(*E1, _extreme(E1, E2, mode == "in1")[1])
