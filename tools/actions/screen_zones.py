# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Zonas de la pantalla: dónde está la barra lateral y el Orbit Gizmo Cube, para no pisarlos."""

from __future__ import annotations

import bpy


def ui_scale():
    return bpy.context.preferences.system.ui_scale


def over_ui(S, ex, ey):
    """True si el puntero está sobre la barra lateral, cabeceras u otras regiones del área."""
    for r in S.area.regions:
        if r.type != 'WINDOW' and r.width > 1 and r.height > 1 and r.x <= ex < r.x + r.width and r.y <= ey < r.y + r.height:
            return True
    return False


def over_viewcube(S, mx, my):
    """Deja pasar los clics sobre el Orbit Gizmo Cube (si está activo), sea donde sea que esté ahora."""
    s = getattr(bpy.context.window_manager, "viewcube_nav", None)
    if s is None or not getattr(s, "enabled", False):
        return False
    sc = ui_scale()
    _left, right, top, _limit = S.edges(sc)
    size = s.size * sc * 1.12 + 20 * sc
    h = size + (5 * 34 * sc + 20 * sc if s.show_navbar else 0)
    return mx >= right - size and my >= top - h


def toggle_sidebar(S):
    """La tecla N abre/cierra la barra lateral. El cubo y la cinta se recolocan solos en el siguiente dibujo."""
    try:
        sp = S.area.spaces.active
        sp.show_region_ui = not sp.show_region_ui
    except (AttributeError, ReferenceError):
        return
    S.ui_sig = None
    S.area.tag_redraw()
