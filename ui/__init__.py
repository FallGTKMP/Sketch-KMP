# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""UI: el dibujo del sketch en el visor (geometría, cotas, símbolos) y la interfaz nativa (ui/native: barra T, pie menus,
menús, paneles). Aquí se arranca y se para el dibujo del sketch."""

from __future__ import annotations

import bpy

from .overlay import draw_2d
from .view_3d import draw_3d


_handles = []


def install():
    """Empieza a dibujar la interfaz encima del viewport."""
    if not _handles:
        _handles.append(bpy.types.SpaceView3D.draw_handler_add(draw_3d, (), 'WINDOW', 'POST_VIEW'))
        _handles.append(bpy.types.SpaceView3D.draw_handler_add(draw_2d, (), 'WINDOW', 'POST_PIXEL'))


def remove():
    """Deja de dibujar la interfaz."""
    for h in _handles:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, 'WINDOW')
        except Exception:
            pass
    _handles.clear()
