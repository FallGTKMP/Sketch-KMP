# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Malla del cortador: las formas cerradas del sketch extruidas en un solo lado. USA BLENDER."""

from __future__ import annotations

import bmesh

from mathutils import Vector

from ..core import constants as C
from ..core import flare
from ..core.sketch import Sketch
from ..tools.finish.quad_topology import region_faces

MIN_DEPTH = 1e-4


def _edges(k, depth, sk):
    """(perfil de la boca, ancho de la boca, perfil del fondo, ancho del fondo) según las opciones del cortador."""
    if k is None:
        return [], 0.0, [], 0.0
    D = abs(depth)
    loops, _o = sk.loops()
    small = min([min(max(p[0] for p in l) - min(p[0] for p in l), max(p[1] for p in l) - min(p[1] for p in l)) for l in loops] or [D])
    fl, wf = flare.floor_profile(k.fchamfer_width if k.fchamfer_on else 0.0, k.fchamfer_segments,
                                 k.ffillet_width if k.ffillet_on else 0.0, k.ffillet_segments, limit=min(D * 0.45, small * 0.4))
    prof, w = flare.profile(k.chamfer_width if k.chamfer_on else 0.0, k.fillet_width if k.fillet_on else 0.0, k.fillet_segments,
                            k.arc_width if k.arc_on else 0.0, k.arc_segments, k.arc_profile, limit=(D - wf) * 0.9, chamfer_seg=k.chamfer_segments)
    return prof, w, fl, wf


def build_bm(sk, depth, k=None):
    """bmesh del prisma en coordenadas del plano del sketch (z = normal). depth > 0 va hacia dentro (-z); < 0 hacia fuera (+z).
    Sobresale un poco por el lado del plano para que el corte no quede justo sobre la superficie. Si hay borde (chamfer / fillet / arco)
    el prisma se ensancha en la boca como un embudo: el Boolean solo cambia el borde del corte, nunca otras aristas de la malla.
    None si no hay formas cerradas."""
    if abs(depth) < MIN_DEPTH:
        depth = MIN_DEPTH if depth >= 0 else -MIN_DEPTH
    loops, _o = sk.loops()
    groups = sk.loop_groups(loops)
    if not groups:
        return None
    eps = 1e-3 * max(sk.extent(), 1e-3) + 1e-4
    sgn = 1.0 if depth >= 0 else -1.0
    D = abs(depth)
    prof, W, fl, Wf = _edges(k, depth, sk)
    steps = [(W, -eps)] + prof if prof else [(0.0, -eps)]
    if fl:
        steps += [(0.0, D - Wf)] + [(o, D - Wf + u) for o, u in fl]
    else:
        steps += [(0.0, D)]
    bm = bmesh.new()
    for outer, holes in groups:
        loops2 = [(list(r), True) for r in [outer]] + [(list(r), False) for r in holes]
        rings = []                                              # rings[j][i] = vértices del contorno i a la altura j
        for o, u in steps:
            z = -u * sgn
            rings.append([[bm.verts.new((x, y, z)) for x, y in flare.offset_loop(pts, o, is_outer)] for pts, is_outer in loops2])
        for j in range(len(rings) - 1):                         # paredes entre alturas consecutivas
            for i in range(len(loops2)):
                a, b = rings[j][i], rings[j + 1][i]
                n = len(a)
                for q in range(n):
                    try:
                        bm.faces.new((a[q], a[(q + 1) % n], b[(q + 1) % n], b[q]))
                    except ValueError:
                        pass
        region_faces(bm, rings[0], Vector((0, 0, 1)))           # tapas
        region_faces(bm, rings[-1], Vector((0, 0, -1)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    return bm


def rebuild(ob, sk=None):
    """Regenera la malla del cortador con su profundidad, a partir del sketch al que sigue (en la misma malla)."""
    src = ob.kmp_cut.source
    if sk is None:
        holder = src if src is not None and C.OBJ_PROP in src else ob
        sk = Sketch.from_json(holder[C.OBJ_PROP])
    elif src is None:
        ob[C.OBJ_PROP] = sk.to_json()
    bm = build_bm(sk, ob.kmp_cut.depth, ob.kmp_cut)
    if bm is None:
        return False
    me = ob.data
    me.clear_geometry()
    bm.to_mesh(me)
    bm.free()
    me.update()
    return True


def update_cutters(source, sk=None):
    """El sketch 'source' cambió: todos los cortadores que lo siguen se vuelven a construir (y su Boolean se actualiza solo)."""
    import bpy
    n = 0
    for ob in bpy.data.objects:
        k = getattr(ob, "kmp_cut", None)
        if k is not None and k.is_cutter and k.source == source:
            if rebuild(ob, sk):
                n += 1
    return n
