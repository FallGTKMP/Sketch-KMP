# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Ejecutar un comando (por tecla, menú, pie menu o barra de herramientas)."""

from __future__ import annotations

from ...core import constants as C
from .select_drag import delete_selected


def run(S, cid):
    """Hace lo que dice el comando cid."""
    S.msg = ""
    if cid == "UNDO":
        S.undo()
    elif cid == "REDO":
        S.redo()
    elif cid == "DELETE":
        delete_selected(S)
    elif cid == "FINISH":
        S.dialog = 'FINISH'
    elif cid == "SEARCH":                                 # la búsqueda de Blender (F3) encuentra el menú Sketch
        import bpy
        try:
            bpy.ops.wm.search_menu('INVOKE_DEFAULT')
        except Exception:
            S.msg = "Use F3 (Blender search) to find any sketch tool"
    elif cid == "PIE":
        from .pie_menu import open_pie
        open_pie(S)
    elif cid == "SELECT_MENU":
        from .pie_menu import open_named
        open_named(S, "ARCH_MT_pie_select")
    elif cid == "MODE_MENU":                              # tipo de sketch (Discrete / Continuous)
        from .pie_menu import open_named
        open_named(S, "ARCH_MT_pie_mode")
    elif cid == "CONSTRUCTION":
        from .ribbon_buttons import toggle_construction
        toggle_construction(S)
    elif cid in C.CONS_INFO:
        S.set_constraint(cid)
    elif cid in C.IMPLEMENTED:
        S.set_tool(cid)
        if cid == "EDIT_ARRAY":
            S.msg = "Click an array (a copy or the original) to edit it"
    else:
        S.msg = "%s is not available yet" % cid
    S.area.tag_redraw()
