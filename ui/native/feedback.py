# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Textos del sketch en la interfaz de Blender (sin cuadros dibujados):

    barra de estado        -> ayuda de lo que se puede hacer y el último aviso
    cabecera del visor     -> los campos que se escriben (Tab), como en Mover / Rotar / Escalar de Blender"""

from __future__ import annotations

import math

import bpy

from ...core import constants as C

_last = {"status": None, "header": None}


def hint(S):
    """La ayuda de la barra de estado (antes era la línea de abajo a la izquierda)."""
    if S.livecut:
        s = "Live boolean depth: move the mouse  ·  Click / Enter: confirm  ·  Type a number  ·  Esc: cancel"
    elif S.dialog:
        s = "Choose in the menu  ·  Click: show the choices again  ·  Esc: back"
    elif S.stage == 'PLANE' and S.rigid:
        s = "Click one %s: fixed 45 deg plane%s  ·  Shift + wheel: other solution" % (
            "vertex" if S.pick_mode == 'VERT' else "edge", "" if S.pick_mode == 'VERT' else " at its midpoint")
    elif S.stage == 'PLANE' and S.pick_mode.startswith('MULTI'):
        s = ("Multiple Planes (%s): click continuous faces (%d picked)  ·  Click a picked face: deselect  ·  "
             "Enter / right click: create  ·  Backspace: remove last  ·  Esc: clear") % (
            "Unfold" if S.pick_mode == 'MULTI_U' else "Project", len(S.mfaces))
    elif S.stage == 'PLANE':
        s = {"FACE": "Pick a face (its midpoints are detected at once)",
             "EDGE": "Click edges (every one counts, 45 deg target)  ·  Enter / right click: create  ·  Backspace: undo last  ·  Shift + wheel: other solution",
             "VERT": "Click one vertex: all its edges count (45 deg target)  ·  Shift + wheel: other solution"}.get(S.pick_mode, "Pick") \
            + "  ·  Or choose a plane in Sketch > Plane"
    elif S.stage == 'POST':
        s = "Choose how to finish the sketch"
    else:
        s = ("Tab: type a measurement  ·  Right click: sketch menu  ·  Esc: cancel  ·  Delete: remove  ·  "
             "Drag in empty space: box select  ·  Ctrl+Z / Ctrl+Shift+Z: undo / redo  ·  Red = free (drag it)")
    return (S.msg + "   |   " + s) if S.msg else s


def _field_names(S):
    from ... import tools
    from ...core import session
    if S.edit_dim is not None:
        return ["value"]
    if S.tool not in session.NO_TOOL_PREVIEW and S.stage == 'DRAW' and S.cursor is not None:
        return tools.fields(S.cur_tool(), S.ts)
    return []


def typing_text(S):
    """Texto de la cabecera mientras se escribe un valor (o None si no se está escribiendo)."""
    if S.livecut:
        ob = bpy.data.objects.get(S.livecut["ob"])
        d = ob.kmp_cut.depth if ob is not None else 0.0
        buf = S.livecut["buf"]
        return "Depth: %s%s" % ((buf + "|") if buf else S.fmt(abs(d)), " (outwards)" if d < 0 else "")
    if S.edit_seg:
        return "Segments: %s|   (Enter: apply · Esc: cancel)" % S.buf
    if S.pbox and S.pbox.get("edit") and S.field is not None:
        return "Value: %s|   (Enter: apply · Esc: cancel)" % S.buf
    if S.field is None:
        return None
    names = _field_names(S)
    if not names:
        return "Value: %s|" % S.buf
    from ..live_draw import live_value
    parts = []
    for i, n in enumerate(names):
        if S.field == i:
            val = "[%s|]" % S.buf
        elif n in S.typed:
            v = S.typed[n]
            val = "%.2f°" % math.degrees(v) if n in ("angle", "sweep") else ("x%.4g" % v if n == "factor" else S.fmt(v))
        elif S.edit_dim is not None:
            val = "type a value"
        else:
            try:
                val = live_value(n, S)
            except Exception:
                val = "-"
        parts.append("%s: %s" % (C.FIELD_LABEL.get(n, n.title()), val))
    return "   ".join(parts) + "      (Tab: next · Enter: apply · Esc: cancel)"


def update(S, context=None):
    """Actualiza la barra de estado y la cabecera solo cuando cambian."""
    status = hint(S)
    header = typing_text(S)
    ctx = context or bpy.context
    if status != _last["status"]:
        try:
            ctx.workspace.status_text_set(status)
        except Exception:
            pass
        _last["status"] = status
    if header != _last["header"]:
        try:
            S.area.header_text_set(header)
        except Exception:
            pass
        _last["header"] = header


def clear(S=None, context=None):
    ctx = context or bpy.context
    try:
        ctx.workspace.status_text_set(None)
    except Exception:
        pass
    try:
        if S is not None:
            S.area.header_text_set(None)
    except Exception:
        pass
    _last.update(status=None, header=None)
