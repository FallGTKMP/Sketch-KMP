# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Modo Objeto: crea el objeto Sketch (solo aristas) o Face (caras) y guarda el sketch dentro para editarlo. USA BLENDER."""

from __future__ import annotations

import bmesh
import bpy
from mathutils import Vector

from ...core.sketch import Sketch
from .geometry_output import add_geometry, orient_faces
from ...core import constants as C

SURFACE_PROP = "sketch_kmp_surface"


def make_mesh(sk, role, name="Sketch", plane=None):
    """Construye la malla del objeto (solo aristas, o con caras). Con un plano curvo (Multiple Planes) los puntos
    se pegan a la superficie y quedan en coordenadas del mundo."""
    me, bm = bpy.data.meshes.new(name), bmesh.new()
    if plane is not None and getattr(plane, "surface", False):
        def to_co(p):
            return plane.to_world(p)
        to_co.refine = plane.refine
        verts, edges, fcs = add_geometry(bm, sk, to_co, faces=(role == 'FACE'))
        if fcs:
            orient_faces(bm, verts, edges, fcs, plane.n)
    else:
        verts, edges, fcs = add_geometry(bm, sk, lambda p: (p[0], p[1], 0.0), faces=(role == 'FACE'))
        if fcs:
            orient_faces(bm, verts, edges, fcs, Vector((0, 0, 1)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6 * sk.extent())
    bm.to_mesh(me)
    bm.free()
    me.update()
    return me


def rebuild(ob, sk, role=None, plane=None):
    """Regenera la malla del objeto desde el sketch (mismo objeto: nada se pierde, nada se duplica).
    Los cortadores de Live Cut que siguen a este sketch se actualizan también."""
    if ob.type == 'CURVE':                            # objeto curva del Continuous Sketch: lo rehace continuous_mode/
        from ...continuous_mode.output import rebuild as curve_rebuild
        return curve_rebuild(ob, sk)
    k = getattr(ob, "kmp_cut", None)
    if k is not None and k.is_cutter:                 # un cortador se regenera como prisma, no como sketch plano
        from ...live_cut import prism
        return prism.rebuild(ob, sk)
    ks = getattr(ob, "kmp_solid", None)
    if ks is not None and ks.is_solid:                # un sólido (Press solid) se regenera como sólido
        from ...press_solid import build as solid_build
        return solid_build.rebuild(ob, sk)
    role = role or ob.get(C.ROLE_PROP, 'SKETCH')
    if plane is None and ob.get(SURFACE_PROP):                # sketch sobre una superficie: sigue pegado a ella
        from ...core import surface_plane
        plane = surface_plane.of_object(ob)
    old, ob.data = ob.data, make_mesh(sk, role, ob.name, plane)
    if old is not None and old.users == 0:
        bpy.data.meshes.remove(old)
    ob[C.OBJ_PROP], ob[C.ROLE_PROP] = sk.to_json(), role
    try:
        from ...live_cut import prism
        prism.update_cutters(ob, sk)
    except Exception:
        import traceback
        traceback.print_exc()


def create(context, sk, plane, role, name="Sketch"):
    """Crea el objeto Sketch en la escena (Sketch.000, Sketch.001...: el primer número libre, así no chocan)."""
    n = 0
    while "%s.%03d" % (name, n) in bpy.data.objects:
        n += 1
    name = "%s.%03d" % (name, n)
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    context.collection.objects.link(ob)
    ob.matrix_world = plane.matrix()
    rebuild(ob, sk, role, plane)
    if getattr(plane, "surface", False):
        from ...core import surface_plane
        ob[SURFACE_PROP] = True                       # hecho sobre una superficie curva: se guarda para reeditarlo
        surface_plane.store(ob, plane)
    return ob


def load(ob):
    return Sketch.from_json(ob[C.OBJ_PROP]) if C.OBJ_PROP in ob else None
