# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Plano del sketch (de una cara, del mundo o de la vista) y paso de ratón a coordenadas del plano. USA BLENDER."""

from __future__ import annotations

import math
from bpy_extras import view3d_utils
from . import edit_geo
from mathutils import Matrix, Quaternion, Vector, geometry


class Plane:
    def __init__(self, origin, u, v):
        """Crea el plano con un origen y dos ejes."""
        self.o = Vector(origin)
        self.u = Vector(u).normalized()
        self.v = Vector(v).normalized()
        self.n = self.u.cross(self.v).normalized()

    surface = False

    def to_world(self, p):
        return self.o + self.u * p[0] + self.v * p[1]

    def refine(self, pl, closed=False):
        """En un plano plano no hace falta subdividir (en una superficie curva sí)."""
        return pl

    def to_2d(self, w):
        d = Vector(w) - self.o
        return (d.dot(self.u), d.dot(self.v))

    def matrix(self):
        """Matriz 4x4 del plano (posición y giro del objeto sketch)."""
        m = Matrix.Identity(4)
        for i in range(3):
            m[i][0], m[i][1], m[i][2], m[i][3] = self.u[i], self.v[i], self.n[i], self.o[i]
        return m

    def derive(self, offset=0.0, tilt_u=0.0, tilt_v=0.0, flip=False, tilt_n=0.0):
        """Plano proyectado: invierte, desplaza a lo largo de la normal e inclina sobre sus ejes."""
        u, v = self.u.copy(), self.v.copy()
        if flip:
            v = -v
        n = u.cross(v).normalized()
        o = self.o + n * offset
        if tilt_u:
            q = Quaternion(u, tilt_u)
            v, n = q @ v, q @ n
        if tilt_v:
            q = Quaternion(v, tilt_v)
            u, n = q @ u, q @ n
        if tilt_n:                                   # giro sobre su propia normal (el eje Z azul)
            q = Quaternion(n, tilt_n)
            u = q @ u
        return Plane(o, u, n.cross(u))


def from_matrix(m):
    return Plane(m.translation, m.col[0].to_3d(), m.col[1].to_3d())


def world_plane(axis, origin=(0.0, 0.0, 0.0)):
    u, v = {"XY": ((1, 0, 0), (0, 1, 0)), "XZ": ((1, 0, 0), (0, 0, 1)), "YZ": ((0, 1, 0), (0, 0, 1))}[axis]
    return Plane(origin, u, v), [("origin", Vector(origin))]


def view_plane(rv3d, origin):
    r = rv3d.view_rotation
    return Plane(origin, r @ Vector((1, 0, 0)), r @ Vector((0, 1, 0))), [("origin", Vector(origin))]


def _face_axis(world_verts, n):
    """Eje X del plano de una cara: alineado con una de sus aristas (así el plano no sale girado respecto a la cara).
    Cara de pie (esfera, cilindro): la arista más horizontal. Cara tumbada: la más parecida al X del mundo."""
    k, best = len(world_verts), None
    flat = abs(n.z) > 0.985
    for i in range(k):
        d = world_verts[(i + 1) % k] - world_verts[i]
        d = d - n * d.dot(n)
        if d.length < 1e-9:
            continue
        L = d.length
        d = d / L
        score = (-abs(d.x), -L) if flat else (round(abs(d.z), 3), -L)
        if best is None or score < best[0]:
            best = (score, d)
    if best is None:
        u = Vector((1, 0, 0)) - n * n.x
        if u.length < 1e-3:
            u = Vector((0, 1, 0)) - n * n.y
        return u.normalized()
    u = best[1]
    if flat:
        if u.x < -1e-6 or (abs(u.x) <= 1e-6 and u.y < 0):
            u = -u
    elif n.cross(u).z < 0:                      # la Y del sketch hacia arriba
        u = -u
    return u


def from_polygon(world_verts, world_normal):
    """Plano y puntos medios (centro, esquinas, medios de arista) de una cara dada por sus vértices en el mundo."""
    n = Vector(world_normal).normalized()
    center = sum(world_verts, Vector()) / len(world_verts)
    u = _face_axis(world_verts, n)
    marks = [("face center", center)]
    k = len(world_verts)
    for i in range(k):
        a, b = world_verts[i], world_verts[(i + 1) % k]
        marks.append(("corner", a.copy()))
        marks.append(("edge mid", (a + b) / 2))
    return Plane(center, u, n.cross(u)), marks


def mesh_face(me, mw, index):
    """Vértices en el mundo y normal de la cara 'index' de una malla (con su matriz del mundo)."""
    poly = me.polygons[index]
    verts = [mw @ me.vertices[i].co for i in poly.vertices]
    nrm = (mw.to_3x3().inverted_safe().transposed() @ poly.normal).normalized()
    return verts, nrm


def pick_face(context, region, rv3d, mouse):
    """Cara bajo el cursor: (objeto, vértices del mundo, normal) o None. Nunca lanza: en modo edición u otros
    modos puede fallar la consulta y simplemente no se resalta nada."""
    try:
        o = view3d_utils.region_2d_to_origin_3d(region, rv3d, mouse)
        d = view3d_utils.region_2d_to_vector_3d(region, rv3d, mouse)
        ok, _loc, _nor, idx, ob, _mw = edit_geo.ray_cast(context, o, d)
        if not ok or ob is None or ob.type != 'MESH':
            return None
        me, mw = edit_geo.mesh_data(context, ob)
        if not 0 <= idx < len(me.polygons):
            return None
        verts, nrm = mesh_face(me, mw, idx)
        return ob, verts, nrm
    except (RuntimeError, ReferenceError, TypeError, ValueError, IndexError):
        return None


def pick_face_full(context, region, rv3d, mouse):
    """Como pick_face pero con lo que necesita Multiple Planes: {ob, idx, vi (índices de vértice), p (vértices del mundo)}."""
    try:
        o = view3d_utils.region_2d_to_origin_3d(region, rv3d, mouse)
        d = view3d_utils.region_2d_to_vector_3d(region, rv3d, mouse)
        ok, _loc, _nor, idx, ob, _mw = edit_geo.ray_cast(context, o, d)
        if not ok or ob is None or ob.type != 'MESH':
            return None
        me, mw = edit_geo.mesh_data(context, ob)
        if not 0 <= idx < len(me.polygons):
            return None
        poly = me.polygons[idx]
        return {"ob": ob, "idx": idx, "vi": list(poly.vertices),
                "p": [tuple(mw @ me.vertices[i].co) for i in poly.vertices]}
    except (RuntimeError, ReferenceError, TypeError, ValueError, IndexError):
        return None


def selected_face(ob):
    """Primera cara seleccionada de un objeto en modo edición (lectura segura, sin tocar bmesh)."""
    try:
        ob.update_from_editmode()
        me, mw = ob.data, ob.matrix_world
        poly = next((p for p in me.polygons if p.select), None)
        if poly is None:
            return None
        verts = [mw @ me.vertices[i].co for i in poly.vertices]
        nrm = (mw.to_3x3().inverted_safe().transposed() @ poly.normal).normalized()
        return verts, nrm
    except (RuntimeError, ReferenceError, AttributeError):
        return None


def mouse_to_plane(region, rv3d, mouse, plane):
    """Dónde toca el ratón sobre el plano del sketch (coordenadas 2D)."""
    o = view3d_utils.region_2d_to_origin_3d(region, rv3d, mouse)
    d = view3d_utils.region_2d_to_vector_3d(region, rv3d, mouse)
    if getattr(plane, "surface", False):                    # superficie curva: el ratón toca la superficie, no un plano
        return plane.ray_to_2d(o, d)
    hit = geometry.intersect_line_plane(o, o + d * 1000.0, plane.o, plane.n)
    return plane.to_2d(hit) if hit is not None else None


def to_pixel(region, rv3d, plane, p2):
    q = view3d_utils.location_3d_to_region_2d(region, rv3d, plane.to_world(p2))
    return (q.x, q.y) if q is not None else None


def px_per_unit(region, rv3d, plane, p2):
    """Cuántos píxeles mide una unidad del sketch (sirve para el tamaño del imán)."""
    a = to_pixel(region, rv3d, plane, p2)
    b = to_pixel(region, rv3d, plane, (p2[0] + 1.0, p2[1]))
    if a is None or b is None:
        return 1.0
    return max(math.hypot(a[0] - b[0], a[1] - b[1]), 1e-9)
