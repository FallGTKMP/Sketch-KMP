# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Herramientas de círculo: centro y radio, dos puntos (diámetro) y tres puntos."""

from __future__ import annotations

from ..core import geometry_2d as geom


def make_circle_center(sk, st, pts):
    """Círculo con el centro en el primer clic y el radio hasta el segundo."""
    a, b = pts[0], pts[-1]
    if geom.dist(a, b) < 1e-9:
        return False
    sk.add_circle(a, geom.dist(a, b))
    return True


def make_circle_2pt(sk, st, pts):
    """Círculo cuyo diámetro va entre los dos clics."""
    a, b = pts[0], pts[-1]
    if geom.dist(a, b) < 1e-9:
        return False
    sk.add_circle(geom.lerp(a, b, 0.5), geom.dist(a, b) / 2)
    return True


def make_circle_3pt(sk, st, pts):
    """Círculo que pasa por tres puntos."""
    res = geom.circle_3pts(*pts)
    if res is None:
        return False
    sk.add_circle(*res)
    return True
