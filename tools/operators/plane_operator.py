# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Botones de plano: XY, XZ, YZ, vista o cara."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty

from ...core import constants as C
from ...core import plane as plane_mod
from ...core import session


class ARCH_OT_set_plane(bpy.types.Operator):
    """Choose the sketch plane"""
    bl_idname = "architect.set_plane"
    bl_label = "Set Plane"
    bl_options = {'INTERNAL'}
    axis: EnumProperty(items=[('XY', "XY", ""), ('XZ', "XZ", ""), ('YZ', "YZ", ""), ('VIEW', "View", ""), ('FACE', "Face", ""),
                                ('EDGE', "Edge", ""), ('VERT', "Vertex", ""),
                                ('EDGE_R', "Edge Rigid", ""), ('VERT_R', "Vertex Rigid", ""),
                                ('MULTI_U', "Multiple Planes (Unfold)", ""), ('MULTI_P', "Multiple Planes (Project)", ""),
                                ('MULTI_OK', "Create Multiple Planes", ""),
                                ('CLEAR', "Remove Plane", "")])

    @classmethod
    def poll(cls, context):
        return session.S is not None

    def execute(self, context):
        """Cambia el plano del sketch."""
        S = session.S
        if self.axis == 'CLEAR':
            S.base = S.plane = None
            S.marks, S.hover_face, S.geo, S.face, S.geo_sel, S.plane_spin = [], None, None, None, [], 0
            S.mfaces, S.mhover = [], None
            S.pick_mode, S.rigid, S.stage = 'FACE', False, 'PLANE'
            s = getattr(context.window_manager, C.PROP)
            s.plane_offset, s.tilt_u, s.tilt_v, s.tilt_n, s.flip = 0.0, 0.0, 0.0, 0.0, False
            S.rev += 1
            S.msg = "Plane removed: choose a new plane (the sketch comes back on it)"
            S.area.tag_redraw()
            return {'FINISHED'}
        if self.axis in ('MULTI_U', 'MULTI_P'):
            S.stage, S.hover_face, S.geo, S.face, S.geo_sel, S.plane_spin = 'PLANE', None, None, None, [], 0
            S.mfaces, S.mhover, S.rigid, S.pick_mode = [], None, False, self.axis
            S.msg = "Click continuous faces (they must share edges). Click a picked face again to deselect it. Enter / right click = create the plane"
            S.area.tag_redraw()
            return {'FINISHED'}
        if self.axis == 'MULTI_OK':
            from ..actions.plane_pick import confirm_multi
            confirm_multi(S)
            return {'FINISHED'}
        if self.axis in ('FACE', 'EDGE', 'VERT', 'EDGE_R', 'VERT_R'):
            S.stage, S.hover_face, S.geo, S.face, S.geo_sel, S.plane_spin = 'PLANE', None, None, None, [], 0
            S.rigid = self.axis.endswith('_R')
            S.pick_mode = self.axis.split('_')[0]
            S.msg = {"EDGE_R": "Click one edge: fixed 45 deg plane at its midpoint", "VERT_R": "Click one vertex: fixed 45 deg plane",
                     "FACE": "Click a face", "EDGE": "Click edges (all of them count, 45 deg target), then Enter / right click to create the plane",
                     "VERT": "Click one vertex: all its edges count (45 deg target)"}[self.axis]
        else:
            origin = context.scene.cursor.location
            base, marks = (plane_mod.view_plane(S.rv3d, origin) if self.axis == 'VIEW'
                           else plane_mod.world_plane(self.axis, origin))
            S.set_base(base, marks)
            S.stage = 'DRAW'
            if S.tool == 'SELECT' and not S.sketch.ents:
                S.set_tool('LINE')
        S.area.tag_redraw()
        return {'FINISHED'}
