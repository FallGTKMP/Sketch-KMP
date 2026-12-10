# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Pie menus nativos del sketch: abrirlos y ejecutar la opción elegida."""

from __future__ import annotations

from ...core import constants as C


def open_pie(S, m=None):
    """Clic derecho: pie menu nativo del sketch (Finish, Dimension, restricciones, Select...)."""
    from ...ui.native import menus
    S.key_hold = None
    menus.call_pie(menus.PIE_MAIN)


def open_tool_ring(S, tool):
    """Tecla mantenida: pie nativo con las variantes de la herramienta (Line, Rectangle, Circle... o tipos de cota)."""
    from ...ui.native import menus
    S.ring_tool, S.key_hold = tool, None
    menus.call_pie(menus.PIE_VARIANTS)


def open_plane_ring(S, m=None):
    """Pie nativo de planos: se abre solo al empezar un sketch nuevo (Ctrl+Y), mientras todavía no hay plano."""
    from ...ui.native import menus
    menus.call_pie(menus.PIE_PLANE)
    S.msg = "Choose the sketch plane (or later in Sketch > Plane)"


def open_named(S, name):
    """Abre otro menú del sketch (Select, Sketch Mode)."""
    from ...ui.native import menus
    S.key_hold = None
    menus.call_menu(name)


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
        from .commands import run
        run(S, "SEARCH")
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
