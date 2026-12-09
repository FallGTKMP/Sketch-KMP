# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Añade el sketch a una malla: contornos cerrados a caras; líneas abiertas y puntos quedan tal cual. USA BLENDER."""

from __future__ import annotations

from mathutils import Vector

from .quad_topology import edge_between, region_faces


def plane_normal(to_co):
    """Normal del plano del sketch en el espacio de destino (para orientar las caras nuevas)."""
    a, b, c = (Vector(to_co(q)) for q in ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)))
    n = (b - a).cross(c - a)
    return n.normalized() if n.length > 1e-12 else Vector((0, 0, 1))


def add_geometry(bm, sk, to_co, faces=True):
    """Añade el sketch a un bmesh. Devuelve (vértices, aristas, caras) nuevos.
    Con faces=True los contornos cerrados pasan a caras (huecos en quads); líneas abiertas y puntos no se tocan."""
    loops, opens = sk.loops()
    verts, edges, fcs = [], [], []

    refine = getattr(to_co, "refine", None)           # sobre una superficie curva las curvas se subdividen

    def ring(pl, closed):
        if refine is not None:
            pl = refine(pl, closed)
            if closed and len(pl) > 1 and abs(pl[0][0] - pl[-1][0]) + abs(pl[0][1] - pl[-1][1]) < 1e-12:
                pl = pl[:-1]
        vs = [bm.verts.new(to_co(p)) for p in pl]
        verts.extend(vs)
        for i in range(len(vs) - (0 if closed else 1)):
            e = edge_between(bm, vs[i], vs[(i + 1) % len(vs)])
            if e is not None:
                edges.append(e)
        return vs

    if faces:
        cache = {}

        def get(r):                                  # un solo juego de vértices por contorno (se comparten)
            if id(r) not in cache:
                cache[id(r)] = ring(r, True)
            return cache[id(r)]

        for outer, holes in sk.loop_groups(loops):
            fcs += region_faces(bm, [get(r) for r in [outer] + holes], plane_normal(to_co))
    else:
        for lp in loops:
            ring(lp, True)
    for ch in opens:
        ring(ch, False)
    for p in sk.point_positions():
        verts.append(bm.verts.new(to_co(p)))
    return verts, edges, fcs


def orient_faces(bm, verts, edges, fcs, normal=None):
    """Orienta las caras nuevas. No se disuelve nada: los quads se conservan tal cual."""
    bm.normal_update()
    if normal is not None:
        for f in fcs:
            if f.is_valid and f.normal.dot(normal) < 0:
                f.normal_flip()
