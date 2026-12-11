# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Elegir hasta dónde corta: el ratón arrastra la profundidad en vivo. USA BLENDER."""

from __future__ import annotations

import bpy
from bpy_extras import view3d_utils

from .props import booleans_of, props_of


def _cutter(S):
    return bpy.data.objects.get(S.livecut["ob"]) if S.livecut else None


def depth_at(S, m):
    """Profundidad según el ratón: punto de la normal del plano más cercano al rayo del ratón (hacia dentro = positivo)."""
    L = S.livecut
    o = view3d_utils.region_2d_to_origin_3d(S.region, S.rv3d, m)
    d = view3d_utils.region_2d_to_vector_3d(S.region, S.rv3d, m)
    n, p0 = L["n"], L["p0"]
    w0 = p0 - o
    b, c, dd, e = n.dot(d), d.dot(d), n.dot(w0), d.dot(w0)
    den = c - b * b
    if abs(den) < 1e-6:
        return None
    return -((b * e - c * dd) / den)


def live_event(op, context, S, event, m, inside):
    """Eventos mientras se elige la profundidad."""
    from ..tools.actions.session_flow import end_session
    cutter = _cutter(S)
    if cutter is None:
        S.livecut = None
        return {'RUNNING_MODAL'}
    t, k = event.type, props_of(cutter)
    solid = S.livecut.get("solid", False)
    if t == 'MOUSEMOVE':
        if inside and not S.livecut["buf"]:
            v = depth_at(S, m)
            if v is not None:
                if solid:
                    from ..press_solid.create import set_depth
                    set_depth(k, v)
                else:
                    k.depth = v
            S.area.tag_redraw()
        return {'PASS_THROUGH'}
    if event.value != 'PRESS':
        return {'RUNNING_MODAL'}
    if t == 'LEFTMOUSE' or t in {'RET', 'NUMPAD_ENTER'}:
        if S.livecut["buf"]:
            v = S.parse(S.livecut["buf"])
            if v is None:
                S.msg = "Could not read '%s'" % S.livecut["buf"]
                return {'RUNNING_MODAL'}
            if solid and k.depth < 0 and v > 0:              # escrito: positivo = hacia fuera, como al arrastrar
                v = -v
            k.depth = v
        if solid:
            from ..press_solid import create as solid_create
            return solid_create.confirm(context, S, cutter)
        return confirm(context, S, cutter)
    if t in {'ESC', 'RIGHTMOUSE'}:
        if solid:
            from ..press_solid import create as solid_create
            solid_create.cancel(S, cutter)
        else:
            cancel(S, cutter)
    elif t == 'BACK_SPACE':
        S.livecut["buf"] = S.livecut["buf"][:-1]
    elif event.unicode and len(event.unicode) == 1 and event.unicode.isprintable():
        S.livecut["buf"] += event.unicode
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def confirm(context, S, cutter):
    from ..tools.actions.session_flow import end_session
    cutter.kmp_cut.solver = 'EXACT'
    for o in context.view_layer.objects:
        if o.select_get():
            o.select_set(False)
    cutter.select_set(True)
    context.view_layer.objects.active = cutter
    S.livecut = None
    ret = end_session(context, True)
    try:                                                   # el sketch terminó: aparece el cuadro Edit Boolean (profundidad y biseles)
        bpy.ops.architect.live_cut_edit('INVOKE_DEFAULT')
    except Exception:
        import traceback
        traceback.print_exc()
    hide_new(context, cutter)
    return ret


def hide_new(context, cutter):
    """Hecha la operación, el cortador y su sketch quedan ocultos (con el ojo: el Boolean sigue funcionando).
    Se vuelven a ver desde el panel Booleans and Sketches. Se puede desactivar con 'Auto-hide after operation'."""
    from ..core import constants as C
    if not getattr(context.window_manager, C.PROP).auto_hide_cuts:
        return
    from .visibility import _show
    _show(cutter, False)
    if cutter.kmp_cut.source is not None:
        _show(cutter.kmp_cut.source, False)


def cancel(S, cutter):
    """Esc: se quita todo lo que se creó (cortador, sketch, copias y modificadores) y queda el sketch abierto."""
    from .create import discard
    discard(cutter, S.livecut["dups"])
    S.livecut = None
    S.msg = "Live boolean cancelled"
