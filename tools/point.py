# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Herramienta Point: un punto suelto."""

from __future__ import annotations


def make_point(sk, st, pts):
    """Crea un punto."""
    sk.add_point_ent(pts[0])
    return True
