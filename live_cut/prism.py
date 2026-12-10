# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Malla del cortador: las formas cerradas del sketch extruidas en un solo lado. USA BLENDER."""

from __future__ import annotations

import json
import math

import bmesh

from mathutils import Vector

from ..core import constants as C
from ..core import flare
from ..core.sketch import Sketch
from ..tools.finish.quad_topology import region_faces

MIN_DEPTH = 1e-4
PATCH_PROP = "kmp_patch"            # en el objeto sketch: la superficie curva (Multiple Planes) sobre la que se hizo
_patches = {}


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


def patch_of(ob):
    """La superficie curva guardada en el objeto sketch (o None si es plano). Se guarda en memoria para no releerla."""
    raw = ob.get(PATCH_PROP) if ob is not None else None
    if not raw:
        return None
    hit = _patches.get(ob.name)
    if hit is None or hit[0] != raw:
        from ..core.surface_math import Patch
        hit = _patches[ob.name] = (raw, Patch.from_dict(json.loads(raw)))
    return hit[1]


def _densify(pts, L):
    """Contorno 2D con tramos de largo <= L (así el cortador sigue la curva de la superficie)."""
    pts = [tuple(p) for p in pts]
    if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-12:
        pts = pts[:-1]
    out, n = [], len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        k = max(1, min(400, int(math.hypot(b[0] - a[0], b[1] - a[1]) / L) + 1))
        out += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k) for j in range(k)]
    return out


def _wrap(bm, patch, L):
    """Pega el prisma (hecho en 2D + altura) a la superficie: cada punto va a su sitio en la superficie y la altura
    sigue la normal de allí. Antes se parten las caras grandes para que no corten en línea recta por dentro."""
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(14):
        long = [e for e in bm.edges if (e.verts[0].co.xy - e.verts[1].co.xy).length > L * 1.05]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    for v in bm.verts:
        x, y, z = v.co
        w, n = patch.to_world((x, y)), patch.normal_at((x, y))
        v.co = Vector((w[0] + n[0] * z, w[1] + n[1] * z, w[2] + n[2] * z))


def build_bm(sk, depth, k=None, patch=None):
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
    L = None
    if patch is not None:                                       # superficie curva: contornos más finos y boca más alta
        L = max(patch.fine * 0.5, sk.extent() / 300.0)          # (entre caras la superficie hace esquina)
        eps = max(eps, patch.fine * 0.1)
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
        if L:
            loops2 = [(_densify(r, L), o) for r, o in loops2]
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
    if patch is not None:
        _wrap(bm, patch, L)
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
    bm = build_bm(sk, ob.kmp_cut.depth, ob.kmp_cut, patch_of(src))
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
