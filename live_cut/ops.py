# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Botones del cortador: invertir lado y aplicar (hornear) el modificador. USA BLENDER."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty

from .props import booleans_of, targets_of


def _cutter(context):
    ob = context.active_object
    return ob if ob is not None and getattr(ob, "kmp_cut", None) is not None and ob.kmp_cut.is_cutter else None


class ARCH_OT_live_cut_flip(bpy.types.Operator):
    """Make the boolean go to the other side of the surface"""
    bl_idname = "architect.live_cut_flip"
    bl_label = "Flip Side"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return _cutter(context) is not None

    def execute(self, context):
        k = _cutter(context).kmp_cut
        k.depth = -k.depth
        return {'FINISHED'}


class ARCH_OT_live_cut_apply(bpy.types.Operator):
    """Bake the Boolean into the mesh (this one is destructive: do it when you are happy)"""
    bl_idname = "architect.live_cut_apply"
    bl_label = "Apply Boolean"
    bl_options = {'REGISTER', 'UNDO'}
    remove_cutter: BoolProperty(name="Remove Cutter", default=True)

    @classmethod
    def poll(cls, context):
        return _cutter(context) is not None and context.mode == 'OBJECT'

    def execute(self, context):
        cutter = _cutter(context)
        done = 0
        targets = targets_of(cutter)
        for m in booleans_of(cutter):
            target = next((o for o in bpy.data.objects if m.name in o.modifiers and o.modifiers[m.name] == m), None)
            if target is None:
                continue
            try:
                with context.temp_override(object=target, active_object=target, selected_objects=[target]):
                    bpy.ops.object.modifier_apply(modifier=m.name, single_user=True)
                done += 1
            except RuntimeError as exc:
                self.report({'WARNING'}, "Could not apply on %s: %s" % (target.name, exc))
        if self.remove_cutter and done:
            me = cutter.data
            bpy.data.objects.remove(cutter, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
        self.report({'INFO'}, "Applied on %d object(s)" % done)
        return {'FINISHED'}
