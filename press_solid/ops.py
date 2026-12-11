# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Botones del sólido: cambiar de lado, ver / ocultar su sketch y dejarlo como malla independiente. USA BLENDER."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty

from .build import is_solid


def _solid(context):
    ob = context.active_object
    return ob if is_solid(ob) else None


class ARCH_OT_press_solid_flip(bpy.types.Operator):
    """Make the solid grow to the other side of the sketch plane"""
    bl_idname = "architect.press_solid_flip"
    bl_label = "Flip Side"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _solid(context) is not None

    def execute(self, context):
        k = _solid(context).kmp_solid
        k.depth = -k.depth
        return {'FINISHED'}


class ARCH_OT_press_solid_sketch_vis(bpy.types.Operator):
    """Show or hide the sketch this solid follows"""
    bl_idname = "architect.press_solid_sketch_vis"
    bl_label = "Show Sketch"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        ob = _solid(context)
        return ob is not None and ob.kmp_solid.source is not None

    def execute(self, context):
        src = _solid(context).kmp_solid.source
        try:
            vis = src.hide_get()
            src.hide_set(not vis)
            if vis:
                src.hide_viewport = False
        except RuntimeError:
            self.report({'WARNING'}, "The sketch is not in this view layer")
            return {'CANCELLED'}
        return {'FINISHED'}


class ARCH_OT_press_solid_apply(bpy.types.Operator):
    """Make the solid an ordinary mesh: it stops following its sketch (do it when you are happy)"""
    bl_idname = "architect.press_solid_apply"
    bl_label = "Make Independent"
    bl_options = {'REGISTER', 'UNDO'}
    remove_sketch: BoolProperty(name="Remove Sketch", default=False,
                                description="Also delete the sketch object the solid was following")

    @classmethod
    def poll(cls, context):
        return _solid(context) is not None and context.mode == 'OBJECT'

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        ob = _solid(context)
        k = ob.kmp_solid
        src = k.source
        mw = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = mw
        k.is_solid = False
        k.source = None
        if self.remove_sketch and src is not None and not any(
                getattr(o, "kmp_solid", None) is not None and o.kmp_solid.is_solid and o.kmp_solid.source is src for o in bpy.data.objects) \
                and not any(getattr(o, "kmp_cut", None) is not None and o.kmp_cut.is_cutter and o.kmp_cut.source is src
                            for o in bpy.data.objects):
            me = src.data
            bpy.data.objects.remove(src, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        self.report({'INFO'}, "%s is now an ordinary mesh" % ob.name)
        return {'FINISHED'}
