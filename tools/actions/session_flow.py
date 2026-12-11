# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Abrir y cerrar la sesión de sketch."""

from __future__ import annotations

from ... import ui
from ...core import constants as C
from ...core import edit_geo
from ...core import plane as plane_mod
from ...core import session
from ...properties import settings
from ...tools import finish as build


def begin_session(context, op, obj=None, sketch_type=None):
    """Abre el sketch: crea la sesión, detecta la cara y empieza a escuchar eventos."""
    if session.S is not None:
        op.report({'WARNING'}, "Sketch KMP is already active")
        return {'CANCELLED'}
    area = context.area
    if area is None or area.type != 'VIEW_3D':
        return {'CANCELLED'}
    region = next((r for r in area.regions if r.type == 'WINDOW'), None)
    if region is None:
        return {'CANCELLED'}
    wm, s = context.window_manager, getattr(context.window_manager, C.PROP)
    act = context.active_object
    loaded = None
    if obj is not None:
        k = getattr(obj, "kmp_cut", None)
        if k is not None and k.is_cutter and k.source is not None:
            obj = k.source                                  # editar el cortador = editar su sketch (el corte lo sigue)
        ks = getattr(obj, "kmp_solid", None)
        if ks is not None and ks.is_solid and ks.source is not None:
            obj = ks.source                                 # editar el sólido = editar su sketch (el sólido lo sigue)
    if obj is not None:
        if obj.mode != 'OBJECT':
            op.report({'ERROR'}, "Leave %s mode on that object before editing its sketch" % obj.mode.title())
            return {'CANCELLED'}
        surf = None
        if obj.get("sketch_kmp_surface"):
            from ...core import surface_plane
            surf = surface_plane.of_object(obj)
            if surf is None:
                op.report({'ERROR'}, "This curved-surface sketch was made with an older version and can't be edited: draw it again")
                return {'CANCELLED'}
        loaded = build.load(obj)
        if loaded is None:
            op.report({'ERROR'}, "This object has no Sketch KMP sketch")
            return {'CANCELLED'}
        s.plane_offset, s.tilt_u, s.tilt_v, s.tilt_n, s.flip = 0.0, 0.0, 0.0, 0.0, False
    space = area.spaces.active
    edit_geo.reset()
    S = session.start(context, area, region, space.region_3d)
    S.saved_toolbar, space.show_region_toolbar = space.show_region_toolbar, False
    S.ts.sides = s.polygon_sides
    S.sketch.res = s.resolution
    S.targets = [o.name for o in context.selected_objects if o.type == 'MESH']
    if loaded is not None:
        S.sketch, S.obj, S.editing, S.stage = loaded, obj, True, 'DRAW'
        s.resolution = loaded.res
        if surf is not None:                                        # sobre la superficie donde se dibujó
            S.set_base(surf, [("origin", surf.to_world((0.0, 0.0)))])
        else:
            pl = plane_mod.from_matrix(obj.matrix_world)
            S.set_base(pl, [("origin", pl.o)])
        S.msg = "Editing sketch: change it and press Finish Sketch to update the object"
    else:
        # Se reconoce solo el modo de Blender: en Modo Objeto el sketch acaba en un objeto; en Modo Edición, en la malla.
        S.begin_mode = act.mode if act is not None else 'OBJECT'
        S.mesh_ob = act.name if act is not None and act.type == 'MESH' and S.begin_mode != 'OBJECT' else None
        if S.begin_mode == 'EDIT' and act is not None and act.type == 'MESH':
            face = plane_mod.selected_face(act)
            if face is not None:                          # hay una cara elegida: se dibuja ya sobre ella
                base, marks = plane_mod.from_polygon(*face)
                S.set_base(base, marks)
                S.stage = 'DRAW'
                S.msg = "Edit Mode: sketching on the selected face (use Plane to pick another). Finish adds it to the mesh"
            else:                                         # sin cara elegida: se elige el plano como en Modo Objeto
                S.msg = "Edit Mode: pick a face, edge or vertex (or XY / XZ / YZ). Finish adds the sketch to the mesh"
        elif S.begin_mode != 'OBJECT':
            base, marks = plane_mod.world_plane('XY', context.scene.cursor.location)
            S.set_base(base, marks)
            S.stage = 'DRAW'
            S.msg = "Plane XY: pick another plane in the sidebar if you need"
    settings.sync_dims(S.sketch)
    S.set_tool('LINE' if S.stage == 'DRAW' else 'SELECT')
    if loaded is None and sketch_type:                      # sketch nuevo: Discrete o Continuous (el elegido en el menú / botón)
        from ...core import modes
        S.sketch.mode = modes.valid(sketch_type)
        note = modes.get(S.sketch.mode)
        try:
            note.on_enter(S)
        except Exception:
            pass
        if not note.implemented:
            S.msg = "%s: its tools are not built yet, it works as Discrete for now" % modes.label(S.sketch.mode)
    wm.modal_handler_add(op)
    S.timer = wm.event_timer_add(1 / 60, window=context.window)      # 60 fps para las animaciones de la interfaz
    ui.install()
    area.tag_redraw()
    return {'RUNNING_MODAL'}


def end_session(context, changed=False):
    """Cierra la sesión. FINISHED solo si se cambió algo (así Blender registra el paso de deshacer)."""
    S = session.S
    if S is not None:
        try:
            context.window_manager.event_timer_remove(S.timer)
        except Exception:
            pass
        try:
            S.area.spaces.active.show_region_toolbar = S.saved_toolbar
            S.area.tag_redraw()
        except ReferenceError:
            pass
    ui.remove()
    edit_geo.reset()
    session.end()
    return {'FINISHED'} if changed else {'CANCELLED'}
