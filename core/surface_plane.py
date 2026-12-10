# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Plano 'curvo' de Multiple Planes: se usa igual que un Plane, pero lo dibujado se pega a la superficie. USA BLENDER."""

from __future__ import annotations

from mathutils import Matrix, Vector

from . import surface_math as M

_V = Vector


class SurfacePlane:
    surface = True

    def __init__(self, patch, mode, faces=()):
        self.patch, self.mode = patch, mode
        # Caras elegidas (índice, índices de vértice, 2D de sus vértices): Face Cut las corta en Modo Edición
        self.faces = [(f.get("idx", -1), list(f["vi"]), list(uv)) for f, uv in zip(faces, patch.face_uv)]
        o, u, v, n = patch.frame
        self.o, self.u, self.v, self.n = _V(o), _V(u), _V(v), _V(n)

    def to_world(self, p):
        return _V(self.patch.to_world(p))

    def to_2d(self, w):
        return self.patch.to_2d((w[0], w[1], w[2]))

    def ray_to_2d(self, origin, direction):
        return self.patch.ray_to_2d((origin[0], origin[1], origin[2]), (direction[0], direction[1], direction[2]))

    def refine(self, pl, closed=False):
        return self.patch.refine(pl, closed) if len(pl) > 1 else pl

    def matrix(self):
        """Los objetos que salen de una superficie ya llevan las coordenadas del mundo: matriz identidad."""
        return Matrix.Identity(4)

    def derive(self, *_a, **_k):
        return self                                   # offset / inclinación no se aplican a una superficie

    def triangles(self):
        """Triángulos 3D del parche (para dibujarlo)."""
        return [tuple(_V(p) for p in t[0]) for t in self.patch.tris]


def build(faces, mode):
    """SurfacePlane desde caras [{'vi','p'}] o None si no son continuas. mode: 'UNFOLD' | 'PROJECT'."""
    patch = M.unfold(faces) if mode == 'UNFOLD' else M.project(faces)
    return SurfacePlane(patch, mode, faces) if patch is not None else None


PATCH_PROP, MODE_PROP = "kmp_patch", "kmp_patch_mode"


def store(ob, plane):
    """Guarda la superficie en el objeto sketch: así se puede volver a editar y el corte vivo la reconstruye."""
    import json
    ob[PATCH_PROP] = json.dumps(plane.patch.to_dict())
    ob[MODE_PROP] = plane.mode


def of_object(ob):
    """SurfacePlane guardado en un objeto sketch (o None: plano, o un sketch curvo de una versión anterior)."""
    raw = ob.get(PATCH_PROP) if ob is not None else None
    if not raw:
        return None
    import json
    try:
        return SurfacePlane(M.Patch.from_dict(json.loads(raw)), ob.get(MODE_PROP, 'PROJECT'))
    except Exception:
        return None
