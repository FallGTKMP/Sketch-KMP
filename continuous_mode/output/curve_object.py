# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Salida del Continuous Sketch: un objeto CURVA de Blender (Bézier), sin caras ni áreas. USA BLENDER.

- Cada curva continua (geometry/chains.py) es un spline Bézier; los cerrados quedan cíclicos.
- Los tiradores son libres (FREE): las esquinas siguen siendo esquinas y lo tangente sigue siendo suave.
- El sketch (su matemática) se guarda dentro del objeto, así 'Edit Sketch' lo vuelve a abrir y al terminar
  se rehace la MISMA curva (no se duplica nada).
- Resolución: la del sketch (segmentos por vuelta completa) repartida en cada tramo de 90°."""

from __future__ import annotations

import bpy

from ...core import constants as C
from ..geometry import chains

ROLE = "CURVE"                    # valor de ROLE_PROP para los objetos curva del Continuous Sketch
NAME = "Curve Sketch"


def _to3(plane, p, surface):
    if surface:
        w = plane.to_world(p)
        return (w[0], w[1], w[2])
    return (p[0], p[1], 0.0)


def fill_curve(cu, sk, plane=None):
    """Rellena (de nuevo) los splines de la curva cu con el sketch."""
    surface = plane is not None and getattr(plane, "surface", False)
    cu.splines.clear()
    cu.dimensions = '3D' if surface else '2D'
    if not surface:
        cu.fill_mode = 'NONE'                             # solo la curva: nada de áreas
    cu.resolution_u = max(2, int(getattr(sk, "res", 32)) // 4)
    cu.render_resolution_u = cu.resolution_u
    n = 0
    for segs, closed in chains.build(sk):
        sp = cu.splines.new('BEZIER')
        count = len(segs) if closed else len(segs) + 1
        sp.bezier_points.add(count - 1)
        bp = sp.bezier_points
        for i in range(count):
            bp[i].handle_left_type = bp[i].handle_right_type = 'FREE'
        for i, (p0, h0, h1, p1) in enumerate(segs):
            a, b = bp[i], bp[(i + 1) % count]
            a.co = _to3(plane, p0, surface)
            a.handle_right = _to3(plane, h0, surface)
            b.co = _to3(plane, p1, surface)
            b.handle_left = _to3(plane, h1, surface)
        if not closed:                                    # los extremos libres: tirador corto en la misma dirección
            bp[0].handle_left = bp[0].co
            bp[count - 1].handle_right = bp[count - 1].co
        sp.use_cyclic_u = closed
        n += 1
    return n


def _name():
    n = 0
    while "%s.%03d" % (NAME, n) in bpy.data.objects:
        n += 1
    return "%s.%03d" % (NAME, n)


def create(context, sk, plane):
    """Crea el objeto curva en la colección activa y lo devuelve."""
    name = _name()
    cu = bpy.data.curves.new(name, 'CURVE')
    ob = bpy.data.objects.new(name, cu)
    context.collection.objects.link(ob)
    surface = getattr(plane, "surface", False)
    if not surface:
        ob.matrix_world = plane.matrix()
    fill_curve(cu, sk, plane)
    store(ob, sk, surface)
    return ob


def store(ob, sk, surface=False):
    ob[C.OBJ_PROP], ob[C.ROLE_PROP] = sk.to_json(), ROLE
    if surface:
        ob["sketch_kmp_surface"] = True


def is_curve_sketch(ob):
    return ob is not None and ob.type == 'CURVE' and C.OBJ_PROP in ob


def rebuild(ob, sk):
    """Rehace la curva del objeto desde el sketch editado (mismo objeto, misma posición)."""
    fill_curve(ob.data, sk, None)
    store(ob, sk)
    return ob
