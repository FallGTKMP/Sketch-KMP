# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Ctrl+Y fuera del sketch: antes era un menú circular de Blender; ahora es el anillo animado propio (ui/type_ring.py)."""

from __future__ import annotations

from .type_ring import classes  # noqa: F401


def load_icons():
    """Ya no hacen falta imágenes: los iconos del anillo son vectoriales y animados."""
    return None


def free_icons():
    return None
