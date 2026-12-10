# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""LAYOUT: zonas de clic sobre el dibujo (etiquetas de cota) y el contenido de las elecciones (Finish, Exit, cómo terminar)."""

from __future__ import annotations

from .dialogs import dialog  # noqa: F401


def inside(rect, px, py):
    """¿El punto (px, py) está dentro del rectángulo (x0, y0, x1, y1)?"""
    return rect[0] <= px <= rect[2] and rect[1] <= py <= rect[3]
