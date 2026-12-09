# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Leer la malla en cualquier modo de Blender. USA BLENDER.

En Modo Edición la malla 'de verdad' vive en el bmesh: hay que sincronizarla antes de leerla, y el raycast normal de
la escena no la ve bien. Aquí se lee siempre de forma segura: en edición se sincroniza una vez por sesión y se usa
un árbol BVH propio; en los demás modos se usa el objeto evaluado como siempre."""

from __future__ import annotations

from mathutils import Vector
from mathutils.bvhtree import BVHTree

_cache = {}


def reset():
    """Olvida lo guardado (al abrir y cerrar cada sesión de sketch)."""
    _cache.clear()


def in_edit(ob):
    return ob is not None and ob.type == 'MESH' and ob.mode == 'EDIT'


def mesh_data(context, ob):
    """(malla, matriz del mundo) listos para leer. En Modo Edición, con los últimos cambios del usuario."""
    if in_edit(ob):
        key = ("sync", ob.name)
        if key not in _cache:
            ob.update_from_editmode()
            _cache[key] = True
        return ob.data, ob.matrix_world
    ev = ob.evaluated_get(context.evaluated_depsgraph_get())
    return ev.data, ev.matrix_world


def _bvh(context, ob):
    key = ("bvh", ob.name)
    if key not in _cache:
        me, mw = mesh_data(context, ob)
        verts = [mw @ v.co for v in me.vertices]
        _cache[key] = BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons])
    return _cache[key]


def ray_cast(context, origin, direction, distance=1.70141e38):
    """Como scene.ray_cast, pero también ve las mallas que están en Modo Edición.
    Devuelve (ok, posición, normal, índice de cara, objeto, matriz)."""
    best = None
    for ob in context.view_layer.objects:
        if not (in_edit(ob) and ob.visible_get()):
            continue
        try:
            loc, nor, idx, dist = _bvh(context, ob).ray_cast(Vector(origin), Vector(direction), distance)
        except (RuntimeError, ReferenceError, ValueError, TypeError):
            continue
        if loc is not None and (best is None or dist < best[0]):
            best = (dist, loc, nor, idx, ob, ob.matrix_world.copy())
    ok, loc, nor, idx, ob, mw = context.scene.ray_cast(context.evaluated_depsgraph_get(), origin, direction, distance=distance)
    if ok and in_edit(ob):                                 # esta malla ya la resolvió el BVH propio
        ok = False
    if ok:
        d = (loc - Vector(origin)).length
        if best is None or d < best[0]:
            return True, loc, nor, idx, ob, mw
    if best is not None:
        return True, best[1], best[2], best[3], best[4], best[5]
    return False, None, None, -1, None, None
