# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dimensiones editables en la barra lateral y segmentos de la curva seleccionada."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty, StringProperty

from ..core import constants
from ..core import session


_syncing = False


def dimension_changed(self, context):
    """Se editó una dimensión en la barra lateral: se aplica al sketch y se resuelve."""
    global _syncing
    S = session.S
    if _syncing or S is None:
        return
    S.set_dim(self.idx, self.angle if self.is_angle else self.length)


def segments_changed(self, context):
    """Segmentos de la curva seleccionada (círculo o arco): solo cambia cómo se dibuja, no sus medidas."""
    global _syncing
    S = session.S
    if _syncing or S is None:
        return
    S.set_segments(int(self.curve_segments))


class ARCH_Dim(bpy.types.PropertyGroup):
    idx: IntProperty()
    label: StringProperty()
    is_angle: BoolProperty()
    length: FloatProperty(name="Value", subtype='DISTANCE', unit='LENGTH', precision=4, update=dimension_changed)
    angle: FloatProperty(name="Value", subtype='ANGLE', unit='ROTATION', update=dimension_changed)


def sync_dims(sketch):
    """Copia las dimensiones del sketch a la lista de la barra lateral sin disparar actualizaciones."""
    global _syncing
    s = getattr(bpy.context.window_manager, constants.PROP, None)
    if s is None:
        return
    _syncing = True
    try:
        s.dims.clear()
        for i, c in enumerate(sketch.cons):
            if c["k"] in constants.DIM_KINDS:
                d = s.dims.add()
                d.idx, d.is_angle = i, c["k"] in constants.ANGLE_KINDS
                d.label = constants.DIM_LABEL.get(c["k"], c["k"].title())
                if d.is_angle:
                    d.angle = c["v"]
                else:
                    d.length = c["v"]
    finally:
        _syncing = False


def sync_segments(S):
    """Muestra en la barra lateral los segmentos de la curva seleccionada."""
    global _syncing
    s = getattr(bpy.context.window_manager, constants.PROP, None)
    curves = [e for e in S.sel if e in S.sketch.ents and S.sketch.ents[e]["t"] in ("C", "A", "E", "S")]
    if s is None or len(curves) != 1:
        return
    _syncing = True
    try:
        s.curve_segments = S.sketch.seg_count(curves[0])
    finally:
        _syncing = False
