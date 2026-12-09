# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Terminar un Continuous Sketch: su ÚNICA salida es un objeto curva, se esté en Modo Objeto o en Modo Edición.
No hay ventana de opciones (ni Face, ni Face Cut, ni Boolean modes). USA BLENDER.

- Editando una curva ya hecha ('Edit Sketch'): se rehace esa misma curva.
- En Modo Edición (u otro modo): se sale a Modo Objeto (en Blender no se puede meter una curva dentro de una malla)
  y queda elegida la curva nueva, como cuando añades una curva."""

from __future__ import annotations

import traceback

import bpy

from ..output import curve_object


def finish(op, context, S):
    from ...tools.actions.session_flow import end_session
    if not any(not e.get("cn") and e["t"] != "P" for e in S.sketch.ents.values()):
        S.msg = "Continuous Sketch: draw a line or a curve first (construction and points don't become curves)"
        return {'RUNNING_MODAL'}
    if S.editing and S.obj is not None and S.obj.name in bpy.data.objects:
        from ...tools import finish as build
        build.rebuild(S.obj, S.sketch)                    # una curva se rehace como curva (ver tools/finish/object_output.py)
        return end_session(context, True)
    act = context.active_object
    try:
        if act is not None and act.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        ob = curve_object.create(context, S.sketch, S.plane)
        for o in context.view_layer.objects:
            if o.select_get():
                o.select_set(False)
        ob.select_set(True)
        context.view_layer.objects.active = ob
    except Exception:
        traceback.print_exc()
        S.msg = "Could not create the curve (see the console)"
        return {'RUNNING_MODAL'}
    op.report({'INFO'}, "Curve created: %s" % ob.name)
    return end_session(context, True)
