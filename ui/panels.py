# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Paneles de la barra lateral (pestaña Sketch KMP)."""

from __future__ import annotations

from ..i18n import UI
import bpy

from ..core import constants as C
from ..core import session


class ARCH_PT_main(bpy.types.Panel):
    bl_label = "Sketch KMP"
    bl_idname = "ARCH_PT_main"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Sketch KMP"

    def draw(self, context):
        """Contenido del panel principal."""
        layout, S = UI(self.layout), session.S
        s = getattr(context.window_manager, C.PROP)
        if S is None:
            col = layout.column(align=True)
            col.operator("architect.sketch", text="Sketch Discrete", icon='GREASEPENCIL').sketch_type = 'DISCRETE'
            col.operator("architect.sketch", text="Sketch Continuous", icon='CURVE_DATA').sketch_type = 'CONTINUOUS'
            ob = context.active_object
            if ob is not None and C.OBJ_PROP in ob:
                layout.operator("architect.sketch", text="Edit Sketch", icon='EDITMODE_HLT').edit = True
                col = layout.column(align=True)
                col.prop(s, "resolution")
                col.operator("architect.apply_resolution", icon='MOD_SMOOTH')
            from ..live_cut.visibility import draw_section
            draw_section(layout, context)
            return
        row = layout.row(align=True)
        row.operator("architect.action", text="Finish", icon='CHECKMARK').action = 'FINISH'
        row.operator("architect.action", text="Exit", icon='X').action = 'CANCEL'
        box = layout.box()
        box.label(text="Tools")
        grid = box.grid_flow(row_major=True, columns=2, align=True)
        for tid, label in (("SELECT", "Select"), ("LINE", "Line"), ("RECTANGLE", "Rectangle"), ("CIRCLE", "Circle"),
                           ("ARC", "Arc"), ("POLYGON", "Polygon"), ("POINT", "Point"), ("TRIM", "Trim"),
                           ("MOVE", "Move"), ("ROTATE", "Rotate"), ("SCALE", "Scale"), ("FILLET", "Fillet"), ("UNFILLET", "Unfillet"), ("OFFSET", "Offset"), ("MIRROR", "Mirror"), ("MIRROR_SYNC", "Synchronization"), ("RECTANGULAR", "Rect. Pattern"), ("CIRCULAR", "Circ. Pattern"), ("EDIT_ARRAY", "Edit Array"), ("DIMENSION", "Dimension")):
            grid.operator("architect.tool", text=label).tool = tid
        layout.operator("architect.action", text="Delete Selected", icon='TRASH').action = 'DELETE'
        layout.label(text="Tab: next measurement   Ctrl+Z / Ctrl+Shift+Z: undo / redo")
        layout.label(text="Right click: radial menu   Esc: close   Delete: remove")


class ARCH_PT_plane(bpy.types.Panel):
    bl_label = "Plane"
    bl_idname = "ARCH_PT_plane"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Sketch KMP"
    bl_parent_id = "ARCH_PT_main"

    @classmethod
    def poll(cls, context):
        return session.S is not None

    def draw(self, context):
        """Contenido del panel Plane."""
        layout, s = UI(self.layout), getattr(context.window_manager, C.PROP)
        row = layout.row(align=True)
        for ax in ('XY', 'XZ', 'YZ'):
            row.operator("architect.set_plane", text=ax).axis = ax
        row = layout.row(align=True)
        row.operator("architect.set_plane", text="View").axis = 'VIEW'
        row.operator("architect.set_plane", text="Pick Face", icon='FACESEL').axis = 'FACE'
        row = layout.row(align=True)
        row.operator("architect.set_plane", text="Pick Edge", icon='EDGESEL').axis = 'EDGE'
        row.operator("architect.set_plane", text="Pick Vertex", icon='VERTEXSEL').axis = 'VERT'
        row = layout.row(align=True)
        row.operator("architect.set_plane", text="Pick Edge Rigid", icon='EDGESEL').axis = 'EDGE_R'
        row.operator("architect.set_plane", text="Pick Vertex Rigid", icon='VERTEXSEL').axis = 'VERT_R'
        col = layout.column(align=True)
        col.label(text="Multiple Planes (curved surfaces, continuous faces):")
        row = col.row(align=True)
        row.operator("architect.set_plane", text="Unfold", icon='MOD_UVPROJECT').axis = 'MULTI_U'
        row.operator("architect.set_plane", text="Project", icon='MOD_SHRINKWRAP').axis = 'MULTI_P'
        if session.S is not None and session.S.mfaces and session.S.stage == 'PLANE':
            col.operator("architect.set_plane", text="Create from %d face(s)" % len(session.S.mfaces), icon='CHECKMARK').axis = 'MULTI_OK'
        layout.operator("architect.set_plane", text="Remove Plane", icon='X').axis = 'CLEAR'
        layout.prop(s, "edge_count")
        col = layout.column(align=True)
        col.label(text="Project the plane in another direction:")
        col.prop(s, "plane_offset")
        col.prop(s, "tilt_u")
        col.prop(s, "tilt_v")
        col.prop(s, "tilt_n")
        col.prop(s, "flip")


class ARCH_PT_sketch_opts(bpy.types.Panel):
    bl_label = "Sketch Options"
    bl_idname = "ARCH_PT_sketch_opts"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Sketch KMP"
    bl_parent_id = "ARCH_PT_main"

    @classmethod
    def poll(cls, context):
        return session.S is not None

    def draw(self, context):
        """Contenido del panel Sketch Options."""
        layout, s = UI(self.layout), getattr(context.window_manager, C.PROP)
        layout.prop(s, "show_marks")
        layout.prop(s, "snap_grid")
        layout.prop(s, "polygon_sides")
        layout.prop(s, "cut_quad_sectors")
        layout.prop(s, "cut_depth")
        box = layout.box()
        box.label(text="Curves")
        S = session.S
        curves = [e for e in S.sel if e in S.sketch.ents and S.sketch.ents[e]["t"] in ("C", "A", "E", "S")]
        if len(curves) == 1:
            box.prop(s, "curve_segments", text="Selected curve segments")
        else:
            box.label(text="Select one circle, arc, ellipse or spline to change its segments.")
        box.prop(s, "resolution", text="Default for new curves")
        box.label(text="Segments never change radius, center or angles.")


class ARCH_PT_dims(bpy.types.Panel):
    bl_label = "Dimensions"
    bl_idname = "ARCH_PT_dims"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Sketch KMP"
    bl_parent_id = "ARCH_PT_main"

    @classmethod
    def poll(cls, context):
        return session.S is not None

    def draw(self, context):
        """Contenido del panel Dimensions."""
        s = getattr(context.window_manager, C.PROP)
        if not s.dims:
            UI(self.layout).label(text="Use the Dimension tool to add some.")
        for d in s.dims:
            self.layout.prop(d, "angle" if d.is_angle else "length", text=d.label)


from .mode_menu import classes as _menu_classes  # noqa: E402

classes = (ARCH_PT_main, ARCH_PT_plane, ARCH_PT_sketch_opts, ARCH_PT_dims) + tuple(_menu_classes)
