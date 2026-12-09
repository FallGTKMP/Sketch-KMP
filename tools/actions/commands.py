# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Ejecutar un comando (por tecla o desde la búsqueda) y la búsqueda de herramientas."""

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
    elif cid == "SEARCH":
        S.search = {"q": "", "i": 0}
    elif cid == "PIE":
        from .pie_menu import open_pie
        open_pie(S, S.mouse)
    elif cid == "SELECT_MENU":
        from .pie_menu import open_pie
        open_pie(S, S.mouse)
        S.pie["sub"] = "SELECT"
    elif cid == "MODE_MENU":                              # el anillo de tipos de sketch, con sus imágenes
        from .pie_menu import open_pie
        open_pie(S, S.mouse)
        S.pie["sub"] = "MODE"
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


def search_event(S, event, value):
    """Teclas con la búsqueda abierta: escribe, flechas, Enter ejecuta, Esc cierra."""
    from ...core import commands
    if value != 'PRESS':
        return {'RUNNING_MODAL'}
    sr, t = S.search, event.type
    res = commands.search(sr["q"])
    if t == 'ESC':
        S.search = None
    elif t in {'RET', 'NUMPAD_ENTER'}:
        S.search = None
        if res:
            run(S, res[min(sr["i"], len(res) - 1)][0])
    elif t == 'DOWN_ARROW':
        sr["i"] = (sr["i"] + 1) % max(len(res), 1)
    elif t == 'UP_ARROW':
        sr["i"] = (sr["i"] - 1) % max(len(res), 1)
    elif t == 'BACK_SPACE':
        sr["q"], sr["i"] = sr["q"][:-1], 0
    elif event.unicode and len(event.unicode) == 1 and event.unicode.isprintable():
        sr["q"], sr["i"] = sr["q"] + event.unicode, 0
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}
