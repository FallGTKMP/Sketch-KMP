# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Terminar el sketch: objeto sketch/face en Modo Objeto, o Create New Face / Face Cut en la malla."""

from __future__ import annotations

import bmesh
import bpy
import traceback

from .session_flow import end_session
from ...core import constants as C
from ...tools import finish as build


def finish(op, context, S):
    """Pregunta cómo terminar el sketch (depende del modo de Blender)."""
    if not S.sketch.ents:
        S.msg = "Draw something first"
        return {'RUNNING_MODAL'}
    from ...core import modes
    if modes.current(S) == modes.CONTINUOUS:              # Continuous Sketch: su única salida es una curva (continuous_mode/)
        return modes.get(modes.CONTINUOUS).finish(op, context, S)
    if S.editing and S.obj is not None and S.obj.name in bpy.data.objects:
        build.rebuild(S.obj, S.sketch)
        return end_session(context, True)
    act = context.active_object                            # el modo se vuelve a leer ahora: la salida depende de dónde estás
    mode = act.mode if act is not None else 'OBJECT'
    if mode != 'OBJECT':
        if act is None or act.type != 'MESH':
            S.msg = "This mode finishes on a mesh object: select a mesh, or go back to Object Mode"
            return {'RUNNING_MODAL'}
        S.mesh_ob = act.name
        S.stage, S.dialog = 'POST', 'POSTMESH'
    else:
        S.stage, S.dialog = 'POST', 'POST'
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def apply_to_mesh(op, context, S, action):
    """Edición u otros modos: la forma entra en la malla activa (sin crear objetos en la colección)."""
    ob = bpy.data.objects.get(S.mesh_ob or "")
    if ob is None or ob.type != 'MESH' or context.view_layer.objects.active is not ob:
        S.msg = "The mesh you started on is no longer the active object"
        S.dialog, S.stage = None, 'DRAW'
        return {'RUNNING_MODAL'}
    inv = ob.matrix_world.inverted()

    def to_co(p):
        return inv @ S.plane.to_world(p)
    if getattr(S.plane, "surface", False):
        to_co.refine = S.plane.refine
    quads = getattr(context.window_manager, C.PROP).cut_quad_sectors
    surface = getattr(S.plane, "surface", False)
    if action == 'NEWFACE':
        fn = build.new_face
    elif surface:                                          # Multiple Planes (Unfold / Project): corte sobre las caras elegidas
        fn = (lambda bm, sk, to_co: build.face_cut_surface(bm, sk, to_co, S.plane, quads))
    else:
        fn = (lambda bm, sk, to_co: build.face_cut(bm, sk, to_co, quads))
    mode = ob.mode
    try:
        if mode == 'EDIT':
            bm = bmesh.from_edit_mesh(ob.data)
            msg = fn(bm, S.sketch, to_co)
            bmesh.update_edit_mesh(ob.data, loop_triangles=True, destructive=True)
        else:
            bpy.ops.object.mode_set(mode='OBJECT')
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            msg = fn(bm, S.sketch, to_co)
            bm.to_mesh(ob.data)
            bm.free()
            ob.data.update()
            bpy.ops.object.mode_set(mode=mode)
    except Exception:
        traceback.print_exc()
        S.msg = "Could not change the mesh (see the console)"
        S.dialog, S.stage = None, 'DRAW'
        return {'RUNNING_MODAL'}
    if msg.startswith(("Face Cut needs", "No face found", "Cut 0 ", "Nothing to add")):
        S.msg = msg + ("  -  for shapes over several faces use Boolean modes (live boolean)"
                       if action != 'NEWFACE' and not surface else "")
        S.dialog, S.stage = None, 'DRAW'                   # no cierra el sketch si no se hizo nada: puedes ajustar la forma
        S.area.tag_redraw()
        return {'RUNNING_MODAL'}
    op.report({'INFO'}, msg)
    return end_session(context, True)


def create_object(op, context, S, role):
    """Crea el objeto. Si hay otro modo activo (edición, escultura...) sale a Object Mode un instante y vuelve:
    así nunca se añaden datos mientras otro modo tiene la malla abierta."""
    loops, _o = S.sketch.loops()
    if role == 'FACE' and not loops:
        role = 'SKETCH'
        op.report({'WARNING'}, "No closed shape to fill: created as a sketch object")
    act = context.active_object
    prev_mode = act.mode if act is not None else 'OBJECT'
    try:
        if prev_mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        try:
            ob = build.create(context, S.sketch, S.plane, role)
        except Exception:
            if role != 'FACE':
                raise
            traceback.print_exc()                         # una cara sobre superficie curva puede fallar: queda como sketch
            op.report({'WARNING'}, "Could not fill the shape on the surface: created as a sketch object")
            ob = build.create(context, S.sketch, S.plane, 'SKETCH')
        for o in context.view_layer.objects:
            if o.select_get():
                o.select_set(False)
        ob.select_set(True)
        if prev_mode == 'OBJECT':
            context.view_layer.objects.active = ob
    finally:
        if prev_mode != 'OBJECT' and act is not None:
            try:
                context.view_layer.objects.active = act
                bpy.ops.object.mode_set(mode=prev_mode)
            except RuntimeError:
                pass
    return end_session(context, True)
