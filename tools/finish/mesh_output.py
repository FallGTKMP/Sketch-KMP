# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Modo Edición y otros: 'Create New Face' y 'Face Cut' sobre la malla activa. USA BLENDER."""

from __future__ import annotations

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from .geometry_output import add_geometry, orient_faces, plane_normal
from .quad_topology import connect_to_face, join_to_quads, region_faces


def new_face(bm, sk, to_co):
    """Create New Face: añade la forma a la malla. Devuelve un mensaje."""
    verts, edges, fcs = add_geometry(bm, sk, to_co, faces=True)
    if not (verts or edges):
        return "Nothing to add"
    orient_faces(bm, verts, edges, fcs, plane_normal(to_co))
    for g in list(bm.verts) + list(bm.edges) + list(bm.faces):
        g.select = False
    vset = set(verts)
    for g in verts + edges + [f for f in bm.faces if f.is_valid and all(v in vset for v in f.verts)]:
        if g.is_valid:
            g.select = True
    return "Added %d face(s)" % len([f for f in fcs if f.is_valid])


def face_cut(bm, sk, to_co, quad_sectors=False):
    """Face Cut: la cara que contiene la forma se reemplaza por la forma más lo que la rodea, sin perder ningún
    vértice de la cara ni de la forma. Los anillos entre contornos son quads. La forma debe quedar dentro de la cara."""
    loops, _opens = sk.loops()
    groups = [(o, h, min(d, 1)) for o, h, d in sk.loop_tree(loops)]
    if not groups:
        return "Face Cut needs a closed profile"
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    by_face, skipped = {}, 0
    for outer, holes, depth in groups:
        cen = (sum(p[0] for p in outer) / len(outer), sum(p[1] for p in outer) / len(outer))
        hit = bvh.find_nearest(Vector(to_co(cen)))
        if hit is None or hit[2] is None:
            skipped += 1
            continue
        by_face.setdefault(bm.faces[hit[2]], []).append((outer, holes, depth))
    if not by_face:
        return "No face found under the sketch"
    cut = 0
    for f, grp in list(by_face.items()):
        if not f.is_valid:
            skipped += len(grp)
            continue
        n, v0 = f.normal.copy(), f.verts[0].co.copy()
        proj = lambda p: (lambda c: c - n * n.dot(c - v0))(Vector(to_co(p)))
        tops = [g for g in grp if g[2] == 0]
        if not all(bmesh.geometry.intersect_face_point(f, proj(p)) for outer, _h, _d in tops for p in outer):
            skipped += len(grp)
            continue
        if not cut:                                    # se deselecciona una vez: quedan elegidas todas las formas
            for g in list(bm.verts) + list(bm.edges) + list(bm.faces):
                g.select = False
        inner, _links = cut_in_face(bm, f, grp, proj, n, quad_sectors)
        for g in inner:
            if g.is_valid:
                g.select = True
        cut += len(grp)
    bm.select_flush(True)
    msg = "Cut %d shape(s) into the face" % cut
    return msg + ("; %d skipped (the shape must stay inside one face)" % skipped if skipped else "")


def cut_in_face(bm, f, grp, proj, n, quad_sectors=False, on_vert=None):
    """Núcleo de Face Cut en UNA cara plana: la cara se reemplaza por los contornos de grp [(outer, holes, depth)]
    (2D) y lo que los rodea. proj: 2D -> coordenada en la cara. on_vert(v, p2d): aviso de cada vértice nuevo.
    Devuelve (caras de dentro, caras de enlace con el borde de la cara)."""
    P = list(f.verts)
    cache = {}                                   # un solo juego de vértices por contorno (se comparten)

    def ring_of(r):
        if id(r) not in cache:
            vs = []
            for p in r:
                v = bm.verts.new(proj(p))
                if on_vert is not None:
                    on_vert(v, p)
                vs.append(v)
            cache[id(r)] = vs
        return cache[id(r)]
    group_rings = [[ring_of(r) for r in [outer] + holes] for outer, holes, _d in grp]
    top_outers = [ring_of(o) for o, _h, d in grp if d == 0]
    bmesh.ops.delete(bm, geom=[f], context='FACES_ONLY')      # solo la cara: aristas y vértices se conservan
    inner = []
    for rings in group_rings:
        inner += region_faces(bm, rings, n)
    links = connect_to_face(bm, P, top_outers[0], n, quad_sectors) if len(top_outers) == 1 else None
    if links is None:                                         # varias formas separadas en la misma cara
        es = []
        for ring_vs in [P] + top_outers:
            es += [e for e in (bm.edges.get((ring_vs[i], ring_vs[(i + 1) % len(ring_vs)])) for i in range(len(ring_vs))) if e]
        ret = bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es, normal=n)
        links = [x for x in ret.get("geom", []) if isinstance(x, bmesh.types.BMFace)]
        join_to_quads(bm, links)
    bm.normal_update()
    for g in inner + links:
        if g.is_valid and g.normal.dot(n) < 0:
            g.normal_flip()
    return [g for g in inner if g.is_valid], [g for g in links if g.is_valid]
