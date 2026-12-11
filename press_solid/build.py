# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Malla del sólido: el prisma de live_cut/prism.py con la extensión elegida y los biseles hacia dentro. USA BLENDER."""

from __future__ import annotations

import math

import bpy

from . import modes as solid_modes
from ..core import constants as C
from ..core.sketch import Sketch
from ..live_cut import prism

SHARP = math.radians(30.0)


def is_solid(ob):
    k = getattr(ob, "kmp_solid", None) if ob is not None else None
    return k is not None and k.is_solid


def _shade(bm, smooth):
    """Caras suaves y aristas vivas por ángulo (Blender 4.1+ lo respeta sin modificadores)."""
    for f in bm.faces:
        f.smooth = smooth
    if not smooth:
        return
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(math.pi) < SHARP


def rebuild(ob, sk=None):
    """Regenera la malla del sólido a partir del sketch al que sigue (mismo objeto, misma malla)."""
    k = ob.kmp_solid
    src = k.source
    if sk is None:
        holder = src if src is not None and C.OBJ_PROP in src else ob
        if C.OBJ_PROP not in holder:
            return False
        sk = Sketch.from_json(holder[C.OBJ_PROP])
    elif src is None:
        ob[C.OBJ_PROP] = sk.to_json()
    front, back = solid_modes.extents(k.mode, k.depth, k.depth2)
    bm = prism.build_bm(sk, front, k, prism.patch_of(src), solid=back)
    if bm is None:
        return False
    _shade(bm, k.smooth)
    me = ob.data
    me.clear_geometry()
    bm.to_mesh(me)
    bm.free()
    me.update()
    return True


def update_solids(source, sk=None):
    """El sketch 'source' cambió: los sólidos que lo siguen se rehacen."""
    n = 0
    for ob in bpy.data.objects:
        k = getattr(ob, "kmp_solid", None)
        if k is not None and k.is_solid and k.source == source:
            if rebuild(ob, sk):
                n += 1
    return n
