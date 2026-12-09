# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Menú circular (clic derecho): abrirlo, elegir y ejecutar."""

from __future__ import annotations

from .screen_zones import ui_scale
from ...core import constants as C


def open_pie(S, m):
    """Abre el menú circular donde está el ratón."""
    sc, w, h = ui_scale(), S.region.width, S.region.height
    pad = (C.PIE_RADIUS * 0.9 + 170) * sc
    c = (min(max(m[0], pad), w - pad), min(max(m[1], C.PIE_RADIUS * sc + 40 * sc), h - C.PIE_RADIUS * sc - 140 * sc))
    S.pie = {"c": c, "sector": None, "moved": False}
    S.press_btn, S.drop = None, None
    S.area.tag_redraw()


def open_tool_ring(S, tool):
    """Anillo con las variantes de una herramienta (Line, Rectangle, Circle..., o los tipos de cota de Dimension)."""
    open_pie(S, S.mouse)
    S.pie["sub"] = "TOOLS:" + tool
    S.msg = "Release over a type (or click one) - Esc closes"


def open_plane_ring(S, m=None):
    """Anillo de planos: se abre solo al empezar un sketch nuevo (Ctrl+Y), mientras todavía no hay plano."""
    open_pie(S, m or S.mouse)
    S.pie["sub"] = "PLANE"
    S.msg = "Choose the sketch plane (or click the center to choose it later in the sidebar)"


def pie_event(S, event, value):
    """Eventos con el menú abierto: elegir con clic, soltar o cerrar con Esc."""
    from ...ui import layout
    if event.type == 'ESC' and value == 'PRESS':
        S.pie = None
    elif (event.type == 'LEFTMOUSE' and value == 'PRESS') or (event.type == 'RIGHTMOUSE' and value == 'RELEASE' and S.pie["moved"]):
        sec = S.pie["sector"]
        sub_now = str(S.pie.get("sub", ""))
        if sec is None and (sub_now.startswith("TOOLS:") or sub_now == "PLANE") and event.type == 'LEFTMOUSE':
            S.pie = None                                  # anillo de variantes: clic en el centro lo cierra
        elif sec is None and S.pie.get("sub") and event.type == 'LEFTMOUSE':
            S.pie["sub"] = None                          # clic en el centro del anillo de modos: vuelve al anillo principal
        elif sec is not None:
            pid = layout.pie_entries(S)[sec][0]
            sub = {"SKETCH_MODE": "MODE", "SELECT_MENU": "SELECT", "THEMES": "THEME"}.get(pid)
            if sub:                                       # se abre el apartado: el anillo pasa a mostrar sus opciones
                S.pie["sub"], S.pie["sector"] = sub, None
            else:
                S.pie = None
                pie_action(S, pid)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def pie_action(S, pid):
    """Ejecuta la opción elegida del menú circular."""
    from ...core import modes
    if pid.startswith("SUB:"):                            # variante elegida en el anillo de una herramienta
        _s, tool, sid = pid.split(":", 2)
        S.subs[tool] = sid
        S.set_tool(tool)
        S.msg = next((n + " - " + d for i, n, d in C.SUBTOOLS[tool] if i == sid), "")
        return
    if pid.startswith("PLANE:"):                          # plano elegido en el anillo de planos
        import bpy
        try:
            bpy.ops.architect.set_plane(axis=pid[6:])
        except Exception as ex:
            S.msg = "Plane: %s" % ex
        return
    if pid == "DIMENSION":
        S.set_tool('DIMENSION')
        S.msg = "Sketch Dimension: click a line, circle/arc or point"
    elif pid == "FINISH":
        S.dialog = 'FINISH'
    elif pid == "SEARCH":
        S.search = {"q": "", "i": 0}
    elif pid.startswith("THEME:"):
        apply_theme(S, pid[6:])
    elif pid.startswith("MODE:"):
        S.msg = modes.activate(S, pid[5:])
    elif pid in C.CONS_INFO:
        S.set_constraint(pid)
    else:
        S.set_tool(pid)


def apply_theme(S, key):
    """Pone el tema elegido en la rueda (y lo guarda en las preferencias si se puede)."""
    from ...ui import theme
    try:
        import bpy
        prefs = bpy.context.preferences.addons[__package__.partition(".tools")[0]].preferences
        prefs.theme = key                                 # su update aplica el tema
    except Exception:
        theme.apply(key)
    S.msg = "Theme: %s" % theme.THEMES[key][0]
