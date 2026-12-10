# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Menús y pie menus nativos de Blender:

    clic derecho en el sketch    -> pie principal (Finish, Dimension, restricciones, Select, Sketch Mode...)
    mantener una tecla (L, R...)  -> pie con las variantes de esa herramienta
    Ctrl+Y fuera del sketch       -> pie Discrete / Continuous y luego el pie de planos
    terminar / salir              -> menú de opciones (Finish, Exit, cómo terminar, modos booleanos)
    cabecera del visor            -> menú "Sketch" con todo (también lo encuentra la búsqueda F3 de Blender)"""

from __future__ import annotations

import bpy

from ...core import constants as C
from ...core import session

PIE_MAIN = "ARCH_MT_pie_main"
PIE_SELECT = "ARCH_MT_pie_select"
PIE_MODE = "ARCH_MT_pie_mode"
PIE_VARIANTS = "ARCH_MT_pie_variants"
PIE_PLANE = "ARCH_MT_pie_plane"
PIE_TYPE = "ARCH_MT_pie_type"
MENU_DIALOG = "ARCH_MT_dialog"
MENU_SKETCH = "ARCH_MT_sketch"

PIE_ORDER = ("W", "E", "S", "N", "NW", "NE", "SW", "SE")      # orden en que Blender reparte layout.menu_pie()


def call_pie(name):
    try:
        bpy.ops.wm.call_menu_pie('INVOKE_DEFAULT', name=name)
        return True
    except Exception as ex:
        print("Sketch KMP: pie %s not opened: %s" % (name, ex))
        return False


def call_menu(name):
    try:
        bpy.ops.wm.call_menu('INVOKE_DEFAULT', name=name)
        return True
    except Exception as ex:
        print("Sketch KMP: menu %s not opened: %s" % (name, ex))
        return False


def _emit(pie, slots):
    for name in PIE_ORDER:
        f = slots.get(name)
        if f is None:
            pie.separator()
        else:
            f(pie)


def _pie_op(lay, pid, text, tip="", icon='NONE'):
    op = lay.operator("architect.pie", text=text, icon=icon)
    op.pid, op.tip = pid, tip


def _cmd(lay, cid, text=None, icon='NONE'):
    op = lay.operator("architect.cmd", text=text or dict(_labels()).get(cid, cid), icon=icon)
    op.cmd = cid


def _labels():
    from ...core import commands
    return commands.all_commands()


def variant_label(tool, name, desc):
    """Nombre de una variante; si otra variante se llama igual (Arc, Rectangle...) se añade su forma."""
    names = [n for _s, n, _d in C.SUBTOOLS.get(tool, ())]
    return "%s (%s)" % (name, desc.split(":")[0].split(" (")[0]) if names.count(name) > 1 else name


def _cons_column(lay, ids):
    col = lay.column(align=True)
    for cid in ids:
        info = C.CONS_INFO.get(cid)
        _pie_op(col, cid, info[1] if info else cid, C.PIE_DESC.get(cid, ""))


# ----------------------------------------------------------------- dentro del sketch

class ARCH_MT_pie_main(bpy.types.Menu):
    """Sketch menu: finish, dimension, constraints and selection"""
    bl_idname = PIE_MAIN
    bl_label = "Sketch KMP"

    def draw(self, context):
        _emit(self.layout.menu_pie(), {
            "N": lambda p: _pie_op(p, "FINISH", "Finish Sketch", C.PIE_DESC["FINISH"], 'CHECKMARK'),
            "S": lambda p: _pie_op(p, "DIMENSION", "Sketch Dimension", C.PIE_DESC["DIMENSION"], 'DRIVER_DISTANCE'),
            "W": lambda p: _cons_column(p, ("COINCIDENT", "HORIZONTAL", "VERTICAL", "PARALLEL", "PERPENDICULAR", "COLLINEAR")),
            "E": lambda p: _cons_column(p, ("TANGENT", "EQUAL", "CONCENTRIC", "MIDPOINT", "FIX")),
            "NW": lambda p: p.menu(PIE_SELECT, text="Select", icon='RESTRICT_SELECT_OFF'),
            "NE": lambda p: p.menu(PIE_MODE, text="Sketch Mode", icon='GREASEPENCIL'),
            "SW": lambda p: _cmd(p, "CONSTRUCTION", "Construction", 'MOD_WIREFRAME'),
            "SE": lambda p: _cmd(p, "DELETE", "Delete Selected", 'TRASH'),
        })


class ARCH_MT_pie_select(bpy.types.Menu):
    """Kind of selection"""
    bl_idname = PIE_SELECT
    bl_label = "Select"

    def draw(self, context):
        lay = self.layout
        for pid, label in C.PIE_SELECT:
            _pie_op(lay, pid, label, C.PIE_SELECT_DESC.get(pid, ""))


class ARCH_MT_pie_mode(bpy.types.Menu):
    """Sketch type: discrete or continuous"""
    bl_idname = PIE_MODE
    bl_label = "Sketch Mode"

    def draw(self, context):
        from ...core import modes
        lay = self.layout
        for m in modes.ORDER:
            _pie_op(lay, "MODE:" + m, modes.INFO[m][0], modes.INFO[m][1])


class ARCH_MT_pie_variants(bpy.types.Menu):
    """Variants of a sketch tool"""
    bl_idname = PIE_VARIANTS
    bl_label = "Tool"

    def draw(self, context):
        S = session.S
        tool = getattr(S, "ring_tool", None) if S is not None else None
        subs = C.SUBTOOLS.get(tool, ())
        pie = self.layout.menu_pie()
        names = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")          # sentido horario desde arriba, como antes
        slots = {}
        for (sid, name, desc), slot in zip(subs, names):
            slots[slot] = (lambda p, sid=sid, name=name, desc=desc:
                           _pie_op(p, "SUB:%s:%s" % (tool, sid), variant_label(tool, name, desc), desc))
        _emit(pie, slots)


def _plane(lay, ax):
    name, desc = next(((n, d) for a, n, d in C.PLANE_RING if a == ax), (ax, ""))
    _pie_op(lay, "PLANE:" + ax, name, desc)


def _plane_col(lay, axes):
    col = lay.column(align=True)
    for ax in axes:
        _plane(col, ax)


class ARCH_MT_pie_plane(bpy.types.Menu):
    """Sketch plane"""
    bl_idname = PIE_PLANE
    bl_label = "Sketch Plane"

    def draw(self, context):
        _emit(self.layout.menu_pie(), {
            "NW": lambda p: _plane(p, "XY"), "W": lambda p: _plane(p, "XZ"), "E": lambda p: _plane(p, "YZ"),
            "N": lambda p: _plane(p, "VIEW"), "S": lambda p: _plane(p, "FACE"),
            "NE": lambda p: _plane_col(p, ("EDGE", "EDGE_R")), "SW": lambda p: _plane_col(p, ("VERT", "VERT_R")),
            "SE": lambda p: _plane_col(p, ("MULTI_U", "MULTI_P")),
        })


# ----------------------------------------------------------------- fuera del sketch

class ARCH_MT_pie_type(bpy.types.Menu):
    """Start a sketch: discrete or continuous"""
    bl_idname = PIE_TYPE
    bl_label = "New Sketch"

    def draw(self, context):
        from ...core import modes
        pie = self.layout.menu_pie()
        slots = {}
        for m, slot in zip(modes.ORDER, ("W", "E", "S", "N")):
            def f(p, m=m):
                op = p.operator("architect.start_sketch", text=modes.INFO[m][0],
                                icon='GREASEPENCIL' if m == modes.DISCRETE else 'CURVE_DATA')
                op.sketch_type = m
            slots[slot] = f
        _emit(pie, slots)


# ----------------------------------------------------------------- terminar / salir

class ARCH_MT_dialog(bpy.types.Menu):
    """Finish, exit and how the sketch leaves"""
    bl_idname = MENU_DIALOG
    bl_label = "Sketch KMP"

    def draw(self, context):
        from ..layout import dialog as dialog_layout
        from ..layout.dialogs import card_of
        S = session.S
        lay = self.layout
        if S is None or not S.dialog:
            lay.label(text="Nothing to choose")
            return
        title, hint, buttons, _rect = dialog_layout(4000, 4000, S.dialog, 1.0)
        lay.label(text=title, icon='QUESTION')
        lay.separator()
        for bid, label, _r in buttons:
            op = lay.operator("architect.dialog", text=label, icon=_ICON.get(bid, 'BLANK1'))
            op.bid, op.tip = bid, card_of(S.dialog, bid)[1]
        if S.dialog in ('CUTS', 'CUTS_EDIT') and not any(b[0] == 'BACK' for b in buttons):
            op = lay.operator("architect.dialog", text="Back", icon='BACK')
            op.bid, op.tip = 'BACK', "Back to the previous choices"
        lay.separator()
        lay.label(text=hint, icon='INFO')


_ICON = {"YES": 'CHECKMARK', "NO": 'LOOP_BACK', "SKETCH": 'GREASEPENCIL', "FACE": 'MESH_PLANE', "CUTS": 'MOD_BOOLEAN',
         "NEWFACE": 'FACESEL', "CUT": 'MOD_EDGESPLIT', "BACK": 'BACK', "CUT_": 'SELECT_SUBTRACT',
         "SLICE": 'MOD_EDGESPLIT', "INTERSECT": 'SELECT_INTERSECT', "JOIN": 'SELECT_EXTEND', "INSET": 'MOD_SOLIDIFY',
         "EXTRACT": 'DUPLICATE'}


# ----------------------------------------------------------------- menú "Sketch" de la cabecera (y búsqueda F3)

def _tool_menu(lay, tool, label=None):
    if tool in C.SUBTOOLS:
        for sid, name, desc in C.SUBTOOLS[tool]:
            _pie_op(lay, "SUB:%s:%s" % (tool, sid), variant_label(tool, name, desc), desc)
    else:
        _cmd(lay, tool, label)


class ARCH_MT_sketch_draw(bpy.types.Menu):
    bl_idname = "ARCH_MT_sketch_draw"
    bl_label = "Draw"

    def draw(self, context):
        lay = self.layout
        for i, (tool, label) in enumerate(C.RIBBON_TOP):
            if i:
                lay.separator()
            _tool_menu(lay, tool, label)


class ARCH_MT_sketch_modify(bpy.types.Menu):
    bl_idname = "ARCH_MT_sketch_modify"
    bl_label = "Modify"

    def draw(self, context):
        lay = self.layout
        for _g, items in C.SIDE_GROUPS:
            for tool, label in items:
                if tool in C.SUBTOOLS:
                    _tool_menu(lay, tool)
                else:
                    _cmd(lay, tool, label)
            lay.separator()


class ARCH_MT_sketch_constraints(bpy.types.Menu):
    bl_idname = "ARCH_MT_sketch_constraints"
    bl_label = "Constraints"

    def draw(self, context):
        lay = self.layout
        for c in C.CONSTRAINTS:
            _pie_op(lay, c[0], c[1], C.PIE_DESC.get(c[0], ""))


class ARCH_MT_sketch_dimension(bpy.types.Menu):
    bl_idname = "ARCH_MT_sketch_dimension"
    bl_label = "Dimension"

    def draw(self, context):
        _tool_menu(self.layout, "DIMENSION")


class ARCH_MT_sketch_plane(bpy.types.Menu):
    bl_idname = "ARCH_MT_sketch_plane"
    bl_label = "Plane"

    def draw(self, context):
        lay = self.layout
        for ax, name, desc in C.PLANE_RING:
            _pie_op(lay, "PLANE:" + ax, name, desc)
        lay.separator()
        lay.operator("architect.set_plane", text="Remove Plane", icon='X').axis = 'CLEAR'


class ARCH_MT_sketch(bpy.types.Menu):
    """Everything the open sketch can do"""
    bl_idname = MENU_SKETCH
    bl_label = "Sketch"

    def draw(self, context):
        lay = self.layout
        lay.menu("ARCH_MT_sketch_draw", icon='GREASEPENCIL')
        lay.menu("ARCH_MT_sketch_modify", icon='MODIFIER')
        lay.menu("ARCH_MT_sketch_constraints", icon='CONSTRAINT')
        lay.menu("ARCH_MT_sketch_dimension", icon='DRIVER_DISTANCE')
        lay.menu(PIE_SELECT, icon='RESTRICT_SELECT_OFF')
        lay.menu("ARCH_MT_sketch_plane", icon='AXIS_TOP')
        lay.menu(PIE_MODE, icon='CURVE_DATA')
        lay.separator()
        _cmd(lay, "PROJECT", "Project", 'MOD_SHRINKWRAP')
        _cmd(lay, "CONSTRUCTION", "Construction", 'MOD_WIREFRAME')
        _cmd(lay, "DELETE", "Delete Selected", 'TRASH')
        lay.separator()
        _cmd(lay, "UNDO", "Undo", 'LOOP_BACK')
        _cmd(lay, "REDO", "Redo", 'LOOP_FORWARDS')
        lay.separator()
        op = lay.operator("architect.action", text="Finish Sketch", icon='CHECKMARK')
        op.action = 'FINISH'
        op = lay.operator("architect.action", text="Exit Sketch", icon='X')
        op.action = 'CANCEL'


classes = (ARCH_MT_pie_main, ARCH_MT_pie_select, ARCH_MT_pie_mode, ARCH_MT_pie_variants, ARCH_MT_pie_plane,
           ARCH_MT_pie_type, ARCH_MT_dialog, ARCH_MT_sketch_draw, ARCH_MT_sketch_modify, ARCH_MT_sketch_constraints,
           ARCH_MT_sketch_dimension, ARCH_MT_sketch_plane, ARCH_MT_sketch)
