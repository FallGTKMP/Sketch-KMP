# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Crea el sólido (Press solid) y su sketch guardado, y lo que pasa al confirmar o cancelar la distancia. USA BLENDER."""

from __future__ import annotations

import bpy
from mathutils import Vector

from . import build
from . import modes as solid_modes
from ..core import constants as C
from ..live_cut.create import SKETCHES, _collection, next_number
from ..tools import finish as sketch_build

COLLECTION = "Solids"
NAME = "Solid"


def _drop(ob):
    if ob is None:
        return
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def discard(solid, with_sketch=True):
    """Quita el sólido (y su sketch) sin dejar nada suelto."""
    src = solid.kmp_solid.source
    _drop(solid)
    if with_sketch:
        _drop(src)


def begin(context, S, mode, edit):
    """Prepara el sólido. Devuelve (ok, mensaje). Si algo falla a medias se deshace todo."""
    made = {}
    try:
        return _begin(context, S, mode, made)
    except Exception:
        import sys
        import traceback
        traceback.print_exc()
        try:
            if made.get("solid") is not None:
                discard(made["solid"])
            elif made.get("sk") is not None:
                _drop(made["sk"])
        except Exception:
            traceback.print_exc()
        e = sys.exc_info()[1]
        return False, "Press solid failed: %s: %s (nothing was left behind)" % (type(e).__name__, str(e)[:120])


def _begin(context, S, mode, made):
    surface = getattr(S.plane, "surface", False)
    loops, _o = S.sketch.loops()
    if not loops:
        return False, "Press solid needs a closed shape (lines and points alone can't make a solid)"
    act = context.active_object
    if act is not None and act.mode != 'OBJECT':            # el sólido es un objeto nuevo: se sale a Object Mode
        bpy.ops.object.mode_set(mode='OBJECT')
    s = getattr(context.window_manager, C.PROP)
    size = max(S.sketch.extent(), 1e-4)
    depth = -(float(s.cut_depth) or size * 0.25)            # sale hacia fuera de la cara (hacia +Z del plano)
    if mode == "SYM":
        depth *= 2.0
    num = next_number(("Sketch", NAME))                     # Sketch.000 y Solid.000: el mismo número los une
    sk_name = "Sketch.%03d" % num
    sk_ob = bpy.data.objects.new(sk_name, bpy.data.meshes.new(sk_name))
    sk_ob.matrix_world = S.plane.matrix()
    _collection(context, SKETCHES).objects.link(sk_ob)
    made["sk"] = sk_ob
    if surface:
        from ..core import surface_plane
        surface_plane.store(sk_ob, S.plane)
        sk_ob[sketch_build.object_output.SURFACE_PROP] = True
    sketch_build.rebuild(sk_ob, S.sketch, 'SKETCH', S.plane if surface else None)
    label = "%s.%03d" % (NAME, num)
    me = bpy.data.meshes.new(label)
    solid = bpy.data.objects.new(label, me)
    solid.parent = sk_ob                                    # mover o girar el sketch mueve el sólido
    made["solid"] = solid
    k = solid.kmp_solid
    k.source = sk_ob
    k.is_solid = True
    k.mode = mode
    if mode == "TWO":
        k.depth2 = abs(depth) * 0.5
    k.depth = depth                                         # su update construye la malla
    build.rebuild(solid)
    if not len(me.polygons):
        discard(solid)
        made.clear()
        if surface and S.plane.mode == 'UNFOLD':
            return False, ("This surface curves in two directions (like a sphere): unfolded, the shape does not close. "
                           "Use Multiple Planes > Project for this solid")
        return False, "Could not build the solid from this sketch"
    _collection(context, COLLECTION).objects.link(solid)
    context.view_layer.update()
    n = (solid.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    p0 = solid.matrix_world.translation.copy()
    if surface:                                             # el ratón arrastra por la normal del centro del sketch
        pts = [p for g in S.sketch.loop_groups(loops) for p in g[0]]
        c2 = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        pt = S.plane.patch
        p0, n = Vector(pt.to_world(c2)), Vector(pt.frame[3] if pt.flat else pt.normal_at(c2))
    S.livecut = {"ob": solid.name, "p0": p0, "n": n, "buf": "", "dups": [], "solid": True}
    S.dialog, S.stage = None, 'DRAW'
    return True, ("Move the mouse to set the distance. Click = confirm (then the Edit Press Solid box opens for "
                  "fillet / chamfer), type a number + Enter, Esc = cancel")


def set_depth(k, v):
    """Distancia según el ratón (simétrico: el ratón marca media longitud)."""
    k.depth = v * 2.0 if k.mode == "SYM" else v


def confirm(context, S, solid):
    """Clic: el sketch se cierra, el sólido queda elegido y se abre su cuadro (distancia y biseles)."""
    from ..tools.actions.session_flow import end_session
    for o in context.view_layer.objects:
        if o.select_get():
            o.select_set(False)
    solid.select_set(True)
    context.view_layer.objects.active = solid
    S.livecut = None
    ret = end_session(context, True)
    try:
        bpy.ops.architect.press_solid_edit('INVOKE_DEFAULT')
    except Exception:
        import traceback
        traceback.print_exc()
    hide_sketch(context, solid)
    return ret


def hide_sketch(context, solid):
    """Con 'Auto-hide after operation' el sketch del sólido se oculta (el sólido se queda a la vista)."""
    if not getattr(context.window_manager, C.PROP).auto_hide_cuts:
        return
    src = solid.kmp_solid.source
    if src is not None:
        try:
            src.hide_set(True)
        except RuntimeError:
            pass


def cancel(S, solid):
    """Esc: se quita el sólido y su sketch guardado; el sketch sigue abierto."""
    discard(solid)
    S.livecut = None
    S.msg = "Press solid cancelled"


def label_of(mode):
    return solid_modes.INFO[mode][0]
