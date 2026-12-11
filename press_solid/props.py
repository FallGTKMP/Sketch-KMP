# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Propiedades del sólido (se guardan en el objeto): extensión, distancias y biseles. Mismos nombres que las del cortador
(así el cuadro de edición es el mismo). USA BLENDER."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty


KINDS = ("CHAMFER", "FILLET", "ARC", "FCHAMFER", "FFILLET")


def _rebuild(self, context):
    ob = self.id_data
    if not self.is_solid or self.source is None:
        return
    try:
        from . import build
        build.rebuild(ob)
    except Exception:
        import traceback
        traceback.print_exc()


def _bevel(self, context):
    """Al activar un bisel sin ancho se propone uno razonable (5% del sólido); luego se rehace."""
    try:
        ob = self.id_data
        for kind in KINDS:
            if getattr(self, kind.lower() + "_on") and getattr(self, kind.lower() + "_width") <= 0:
                setattr(self, kind.lower() + "_width", max(max(ob.dimensions) * 0.05, 1e-4))
                return                                       # ese cambio vuelve a llamar aquí
        _rebuild(self, context)
    except Exception:
        import traceback
        traceback.print_exc()


def _mode(self, context):
    if self.mode == "TWO" and self.depth2 <= 0:              # dos lados: el otro lado empieza con la mitad
        self.depth2 = abs(self.depth) * 0.5                  # (su update rehace el sólido)
        return
    _rebuild(self, context)


class KMP_Solid(bpy.types.PropertyGroup):
    is_solid: BoolProperty(default=False)
    source: PointerProperty(type=bpy.types.Object, name="Sketch",
                            description="The sketch object this solid follows: edit it (Edit Sketch) and the solid changes shape")
    mode: EnumProperty(name="Extent", items=[("ONE", "One side", "From the sketch plane to the distance"),
                                             ("SYM", "Symmetric", "Half the distance to each side of the plane"),
                                             ("TWO", "Two sides", "A distance to each side, each its own")],
                       default="ONE", update=_mode, description="How far the solid goes to each side of the sketch plane")
    depth: FloatProperty(name="Distance", default=-0.1, subtype='DISTANCE', update=_rebuild,
                         description="How far the solid goes (Symmetric: the whole length). The sign is the side: use Flip Side")
    depth2: FloatProperty(name="Other Side", default=0.0, min=0.0, subtype='DISTANCE', update=_rebuild,
                          description="Two sides: how far the solid goes to the other side of the sketch plane")
    chamfer_on: BoolProperty(name="Chamfer", default=False, update=_bevel, description="Straight bevel on the edge at the sketch side")
    chamfer_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    chamfer_segments: IntProperty(name="Segments", default=1, min=1, max=32, update=_bevel)
    fillet_on: BoolProperty(name="Fillet", default=False, update=_bevel, description="Round edge at the sketch side")
    fillet_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    fillet_segments: IntProperty(name="Segments", default=4, min=2, max=32, update=_bevel)
    arc_on: BoolProperty(name="Arc Chamfer", default=False, update=_bevel, description="Chamfer with an arc at the sketch side")
    arc_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    arc_segments: IntProperty(name="Segments", default=6, min=2, max=32, update=_bevel)
    arc_profile: FloatProperty(name="Arch", default=0.2, min=0.05, max=0.95, update=_bevel,
                               description="0.5 = straight (sharp chamfer); lower = arched inwards; higher = arched outwards")
    fchamfer_on: BoolProperty(name="End Chamfer", default=False, update=_bevel, description="Straight bevel on the edge at the far end")
    fchamfer_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    fchamfer_segments: IntProperty(name="Segments", default=1, min=1, max=32, update=_bevel)
    ffillet_on: BoolProperty(name="End Fillet", default=False, update=_bevel, description="Round edge at the far end")
    ffillet_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    ffillet_segments: IntProperty(name="Segments", default=4, min=2, max=32, update=_bevel)
    smooth: BoolProperty(name="Smooth Shading", default=True, update=_rebuild,
                         description="Fillets and curves look smooth; sharp edges (over 30 degrees) stay sharp")
