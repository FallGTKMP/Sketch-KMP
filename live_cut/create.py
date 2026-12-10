# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Crea el cortador y los modificadores Boolean (no destructivo). USA BLENDER."""

from __future__ import annotations

import bpy
from mathutils import Vector

import json

from . import modes, prism
from .props import MAIN, PART, booleans_of, set_solver
from .. import cut_modes
from ..core import constants as C
from ..tools import finish as build

COLLECTION = "Boolean Operations"
OLD_COLLECTIONS = ("KMP Booleans",)                 # nombres antiguos: se renombran solos (los archivos viejos siguen funcionando)
SKETCHES = "Sketch"


def next_number(bases):
    """El primer número (000, 001, 002...) que está libre para todos esos nombres a la vez: así nunca chocan."""
    n = 0
    while any("%s.%03d" % (b, n) in bpy.data.objects for b in bases):
        n += 1
    return n


def _collection(context, name):
    """La carpeta (colección) por defecto: se crea la primera vez y cuelga de la escena."""
    coll = bpy.data.collections.get(name)
    if coll is None and name == COLLECTION:
        old = next((bpy.data.collections.get(o) for o in OLD_COLLECTIONS if bpy.data.collections.get(o)), None)
        if old is not None:
            old.name = name                                 # misma carpeta, solo cambia el nombre
            coll = old
    if coll is None:
        coll = bpy.data.collections.new(name)
    if coll.name not in {c.name for c in context.scene.collection.children_recursive}:
        context.scene.collection.children.link(coll)
    return coll


def discard(cutter, dups=(), with_sketch=True):
    """Quita un corte entero (modificadores, copias, cortador y su sketch) sin dejar nada suelto."""
    for m in booleans_of(cutter):
        for o in bpy.data.objects:
            if m.name in o.modifiers and o.modifiers[m.name] == m:
                o.modifiers.remove(m)
                break
    for n in dups:
        ob = bpy.data.objects.get(n)
        if ob is not None:
            me = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
    src = cutter.kmp_cut.source
    for ob in (cutter, src if with_sketch else None):
        if ob is not None:
            me = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)


def begin(context, S, mode, edit):
    """Prepara el corte vivo. Devuelve (ok, mensaje). Si algo falla a medias se deshace todo (no quedan booleanos sueltos)."""
    made = {}
    try:
        return _begin(context, S, mode, edit, made)
    except Exception:
        import traceback
        traceback.print_exc()
        if made.get("cutter") is not None:
            try:
                discard(made["cutter"], made.get("dups", ()))
            except Exception:
                traceback.print_exc()
        sk = made.get("sk")
        if made.get("cutter") is None and sk is not None:
            try:
                me = sk.data
                bpy.data.objects.remove(sk, do_unlink=True)
                if me is not None and me.users == 0:
                    bpy.data.meshes.remove(me)
            except Exception:
                traceback.print_exc()
        import sys
        e = sys.exc_info()[1]
        return False, "The cut failed: %s: %s (nothing was left behind)" % (type(e).__name__, str(e)[:120])


def _begin(context, S, mode, edit, made):
    surface = getattr(S.plane, "surface", False)            # Multiple Planes: el cortador se pega a la superficie
    loops, _o = S.sketch.loops()
    if not loops:
        return False, "Live boolean needs a closed shape"
    names = [S.mesh_ob] if edit and S.mesh_ob else ([] if edit else list(S.targets))
    targets = [bpy.data.objects[n] for n in names if n in bpy.data.objects and bpy.data.objects[n].type == 'MESH']
    if not targets:
        return False, "Select a mesh object first (the cut needs something to cut)"
    act = context.active_object
    if act is not None and act.mode != 'OBJECT':            # un corte no destructivo necesita el objeto: se sale a Object Mode
        bpy.ops.object.mode_set(mode='OBJECT')
    s = getattr(context.window_manager, C.PROP)
    size = max(max(t.dimensions) for t in targets)
    depth = float(s.cut_depth) or size * 0.1
    if mode == "INSET":
        depth = float(s.cut_depth) or size * 0.03
    if mode == "JOIN":
        depth = -depth                                       # unir: la forma sale hacia fuera
    num = next_number(("Sketch", cut_modes.INFO[mode][0]))   # Sketch.000 y Difference.000: el mismo número une sketch y booleano
    sk_name = "Sketch.%03d" % num
    sk_ob = bpy.data.objects.new(sk_name, bpy.data.meshes.new(sk_name))      # el sketch queda guardado como objeto y el corte lo sigue
    sk_ob.matrix_world = S.plane.matrix()
    sketches = _collection(context, SKETCHES)
    sketches.objects.link(sk_ob)
    made["sk"] = sk_ob
    if surface:
        from ..core import surface_plane
        surface_plane.store(sk_ob, S.plane)
        sk_ob[build.object_output.SURFACE_PROP] = True
    build.rebuild(sk_ob, S.sketch, 'SKETCH', S.plane if surface else None)
    label = "%s.%03d" % (cut_modes.INFO[mode][0], num)       # el cortador se llama como su operación y el número de su sketch
    me = bpy.data.meshes.new(label)
    cutter = bpy.data.objects.new(label, me)
    cutter.parent = sk_ob                                    # moverlo o girarlo mueve el corte
    made["cutter"] = cutter
    k = cutter.kmp_cut
    k.is_cutter, k.mode, k.source = True, mode, sk_ob      # (el modo aún no reconfigura nada: falta 'kmp_ready')
    k.operation = cut_modes.OPERATION[mode]
    k.depth = depth                                          # su update construye la malla
    prism.rebuild(cutter)                                    # por si la profundidad coincidía con el valor por defecto (no hay update)
    if not len(me.polygons):
        for o in (cutter, sk_ob):
            m = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(m)
        if surface and S.plane.mode == 'UNFOLD':
            return False, ("This surface curves in two directions (like a sphere): unfolded, the shape does not close. "
                           "Use Multiple Planes > Project for this cut")
        return False, "Could not build the cutter from this sketch"
    coll = _collection(context, COLLECTION)
    coll.objects.link(cutter)
    cutter.display_type, cutter.hide_render, cutter.show_in_front = 'WIRE', True, True
    dups = made.setdefault("dups", [])
    dupmap = {}
    for t in targets:
        if mode in ("SLICE", "EXTRACT"):
            dup = modes.make_part(cutter, t, mode)
            dups.append(dup.name)
            dupmap[t.name] = dup.name
        if mode != "EXTRACT":
            m = t.modifiers.new(MAIN + cutter.name, 'BOOLEAN')
            m.object, m.operation = cutter, k.operation
            set_solver(m, 'FAST')
    cutter["kmp_targets"] = [t.name for t in targets]
    cutter["kmp_dups"] = json.dumps(dupmap)
    cutter["kmp_prev_mode"] = mode
    cutter["kmp_ready"] = True                               # desde aquí cambiar el modo del panel reconfigura el corte
    k.solver = 'FAST'                                        # mientras se arrastra: rápido; al confirmar pasa a Exact
    context.view_layer.update()                              # el cortador es hijo del sketch: se actualiza su matriz antes de leerla
    n = (cutter.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    p0 = cutter.matrix_world.translation.copy()
    if surface:                                              # el ratón arrastra la profundidad por la normal del centro del sketch
        pts = [p for g in S.sketch.loop_groups(loops) for p in g[0]]
        c2 = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))
        pt = S.plane.patch
        p0, n = Vector(pt.to_world(c2)), Vector(pt.frame[3] if pt.flat else pt.normal_at(c2))
    S.livecut = {"ob": cutter.name, "p0": p0, "n": n, "buf": "", "dups": dups}
    S.dialog, S.stage = None, 'DRAW'
    return True, "Move the mouse to set the depth. Click = confirm (then the Edit Boolean window opens for chamfer / fillet / arc), type a number + Enter, Esc = cancel"
