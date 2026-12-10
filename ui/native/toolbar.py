# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Herramientas del sketch en la barra de herramientas de Blender (T), como WorkSpaceTools nativas.

Se registran al abrir un sketch y se quitan al cerrarlo, así la barra de Blender solo las muestra mientras se dibuja.
Cada grupo (Line, Rectangle, Arc, Constraints...) es un botón con sus variantes, igual que las herramientas de Blender.
La herramienta activa y la del sketch se mantienen iguales en los dos sentidos (barra -> sketch y sketch -> barra)."""

from __future__ import annotations

import os

import bpy
from bpy.types import WorkSpaceTool

from ...core import constants as C

PREFIX = "sketch_kmp."
_ICON_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                         "assets", "tool_icons")


def _subs(tool):
    """Variantes de una herramienta. Si varias se llaman igual (Rectangle, Circle...) se añade su forma: 'Rectangle (Center point)'."""
    from .menus import variant_label
    return [(tool, sid, None, variant_label(tool, name, desc), desc) for sid, name, desc in C.SUBTOOLS[tool]]


def _one(tool, label, desc):
    return [(tool, None, None, label, desc)]


def groups():
    """Grupos de la barra (cada uno es un botón con variantes): [[(tool, sub, restricción, texto, descripción)]]."""
    out = [
        _one("SELECT", "Select", "Select shapes and points (click, Shift, or drag a box)")
        + _one("SELECT_CONS", "Select Constraints", "Select normal constraints (to delete them)")
        + _one("SELECT_DIMS", "Select Dimensions", "Select dimensions (to delete them)")
        + _one("SELECT_SPEC", "Select Special", "Select mirror, array, fillet and rectangle marks"),
    ]
    for tool, label in C.RIBBON_TOP:
        out.append(_subs(tool) if tool in C.SUBTOOLS else _one(tool, label, "Draw a %s" % label.lower()))
    out.append(_subs("TRIM"))
    out.append(_one("MOVE", "Move", "Move the selection") + _one("ROTATE", "Rotate", "Rotate the selection")
               + _one("SCALE", "Scale", "Scale the selection")
               + _one("OFFSET", "Offset", "Copy a shape at a distance"))
    out.append(_subs("FILLET") + _subs("UNFILLET"))
    out.append(_one("MIRROR", "Mirror", "Mirror shapes over a line")
               + _one("MIRROR_SYNC", "Synchronization", "Keep two sides in sync (B follows A)"))
    out.append(_subs("RECTANGULAR") + _one("EDIT_ARRAY", "Edit Array", "Click an array to edit it"))
    out.append(_subs("CIRCULAR"))
    out.append(_subs("DIMENSION"))
    out.append([("CONSTRAIN", None, c[0], c[1], "Constraint: pick %d element(s)" % len(c[2])) for c in C.CONSTRAINTS])
    out.append(_one("PROJECT", "Project", "Project model vertices and edges onto the sketch"))
    return out


def key_of(tool, sub, cons):
    """Clave única de una herramienta (sirve de idname)."""
    if cons:
        return "CONS_" + cons
    return sub or tool


def idname(key):
    return PREFIX + key.lower()


def _icon(tool, sub, cons):
    for name in (("CK_" + cons) if cons else None, sub, tool):
        if name and os.path.exists(os.path.join(_ICON_DIR, name + ".dat")):
            return os.path.join(_ICON_DIR, name)
    return "ops.generic.select"


def current_key(S):
    """Clave de la herramienta activa del sketch."""
    if S.tool == 'CONSTRAIN':
        return "CONS_" + S.cons_kind if S.cons_kind else None
    if S.tool in C.SUBTOOLS:
        return S.subs.get(S.tool) or C.DEFAULT_SUB[S.tool]
    return S.tool


# ----------------------------------------------------------------- registro (solo mientras hay un sketch abierto)

_registered = []          # clases registradas con register_tool
_by_id = {}               # idname -> (tool, sub, restricción)
_state = {"mode": None, "prev": None, "synced": None}


def _make_class(mode, tool, sub, cons, label, desc):
    from . import tool_settings

    key = key_of(tool, sub, cons)
    return type("ARCH_WST_%s_%s" % (key, mode), (WorkSpaceTool,), {
        "bl_space_type": 'VIEW_3D',
        "bl_context_mode": mode,
        "bl_idname": idname(key),
        "bl_label": label,
        "bl_description": desc,
        "bl_icon": _icon(tool, sub, cons),
        "bl_widget": None,
        "bl_keymap": None,                       # los clics los recibe la sesión del sketch
        "draw_settings": staticmethod(tool_settings.draw_header),
    })


def register(context):
    """Pone las herramientas del sketch en la barra T del modo actual y la muestra."""
    unregister(context)
    mode = context.mode
    _state["mode"] = mode
    try:
        t = context.workspace.tools.from_space_view3d_mode(mode, create=False)
        _state["prev"] = t.idname if t else None
    except Exception:
        _state["prev"] = None
    for gi, group in enumerate(groups()):
        first = None
        for tool, sub, cons, label, desc in group:
            cls = _make_class(mode, tool, sub, cons, label, desc)
            try:
                if first is None:
                    bpy.utils.register_tool(cls, separator=(gi == 0), group=len(group) > 1)
                    first = cls.bl_idname
                else:
                    bpy.utils.register_tool(cls, after={first})
            except Exception as ex:
                print("Sketch KMP: tool %s not registered: %s" % (cls.bl_idname, ex))
                continue
            _registered.append(cls)
            _by_id[cls.bl_idname] = (tool, sub, cons)
    _state["synced"] = None


def unregister(context=None):
    """Quita las herramientas del sketch y vuelve a la herramienta que había antes."""
    if not _registered:
        return
    prev = _state.get("prev")
    try:
        bpy.ops.wm.tool_set_by_id(name=prev or "builtin.select_box", space_type='VIEW_3D')
    except Exception:
        pass
    for cls in reversed(_registered):
        try:
            bpy.utils.unregister_tool(cls)
        except Exception:
            pass
    _registered.clear()
    _by_id.clear()
    _state.update(mode=None, prev=None, synced=None)


def _active_id(context):
    try:
        t = context.workspace.tools.from_space_view3d_mode(_state["mode"] or context.mode, create=False)
        return t.idname if t else None
    except Exception:
        return None


def _apply(S, tool, sub, cons):
    """La herramienta elegida en la barra pasa al sketch (con los mismos avisos que antes)."""
    from ...tools.actions.commands import run
    from ...tools.actions.pie_menu import pie_action
    if cons:
        run(S, cons)
    elif sub:
        pie_action(S, "SUB:%s:%s" % (tool, sub))
    else:
        run(S, tool)


def sync(S, context):
    """Llamado en cada evento del sketch: barra -> sketch si el usuario eligió otra herramienta, y sketch -> barra."""
    if not _registered or S is None:
        return
    active = _active_id(context)
    want = current_key(S)
    if active in _by_id and active != _state["synced"] and S.stage == 'DRAW' and not S.dialog:
        tool, sub, cons = _by_id[active]
        if key_of(tool, sub, cons) != want:
            _apply(S, tool, sub, cons)
            want = current_key(S)
    target = idname(want) if want else None
    if target and target in _by_id and target != active:
        try:
            bpy.ops.wm.tool_set_by_id(name=target, space_type='VIEW_3D')
        except Exception:
            pass
    _state["synced"] = target
