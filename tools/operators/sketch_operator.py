# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""El operador principal: abre el sketch y delega cada evento en la carpeta actions."""

from __future__ import annotations

import bpy
import traceback
from bpy.props import BoolProperty, EnumProperty

from ...core import modes

from ...tools.actions.events import handle_event
from ...tools.actions.session_flow import begin_session, end_session


class ARCH_OT_sketch(bpy.types.Operator):
    """Open the Sketch KMP sketch environment"""
    bl_idname = "architect.sketch"
    bl_label = "Sketch KMP"
    bl_options = {'REGISTER', 'UNDO'}
    edit: BoolProperty(name="Edit Sketch", default=False, options={'SKIP_SAVE'},
                       description="Re-open the sketch stored in the active object")

    sketch_type: EnumProperty(name="Sketch type", options={'SKIP_SAVE'}, default=modes.DISCRETE,
                              items=[(m, modes.INFO[m][0], modes.INFO[m][1]) for m in modes.ORDER])

    plane_ring: BoolProperty(name="Plane ring", default=False, options={'SKIP_SAVE', 'HIDDEN'},
                             description="Open the ring of planes right after starting (used by Ctrl+Y)")

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D'

    def invoke(self, context, event):
        res = begin_session(context, self, context.active_object if self.edit else None, self.sketch_type)
        if self.plane_ring and 'RUNNING_MODAL' in res:
            from ...core import session
            S = session.S
            if S is not None and S.stage == 'PLANE':          # aún sin plano: se ofrece el anillo de planos
                try:
                    from ..actions.pie_menu import open_plane_ring
                    S.mouse = (event.mouse_region_x, event.mouse_region_y)
                    open_plane_ring(S, S.mouse)
                except Exception:
                    traceback.print_exc()
        return res

    def cancel(self, context):
        end_session(context)

    def modal(self, context, event):
        """Cada evento pasa por handle_event; si algo falla, el sketch se cierra con seguridad."""
        try:
            return handle_event(self, context, event)
        except Exception:                                  # nunca dejar la sesión colgada ni romper Blender
            traceback.print_exc()
            self.report({'ERROR'}, "Sketch KMP stopped after an error (see the console)")
            return end_session(context)
