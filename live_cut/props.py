# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Propiedades del cortador (se guardan en el objeto): profundidad, operación y solver. USA BLENDER."""

from __future__ import annotations

import math

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty

from . import prism


MAIN, PART = "KMP Main ", "KMP Part "      # los modificadores se reconocen por su nombre (no aceptan propiedades propias)


def set_solver(m, solver):
    """Pone el solver del Boolean con un nombre que esta versión de Blender acepte (en 5.x 'Fast' puede llamarse 'Float')."""
    ids = [i.identifier for i in m.bl_rna.properties["solver"].enum_items]
    if solver == 'FAST':
        for cand in ('FAST', 'FLOAT', 'MANIFOLD', 'EXACT'):
            if cand in ids:
                m.solver = cand
                return
    elif solver in ids:
        m.solver = solver


def props_of(ob):
    """Valores del objeto vivo: los del sólido (Press solid) o los del cortador."""
    ks = getattr(ob, "kmp_solid", None)
    if ks is not None and ks.is_solid:
        return ks
    return ob.kmp_cut


def is_main(m):
    return m.name.startswith(MAIN)


KINDS = ("CHAMFER", "FILLET", "ARC", "FCHAMFER", "FFILLET")           # bordes que pueden estar activos a la vez (se encadenan en la forma del cortador)


def booleans_of(cutter, main_only=False):
    """Modificadores Boolean (de cualquier objeto) que usan este cortador."""
    out = []
    for ob in bpy.data.objects:
        for m in ob.modifiers:
            if m.type == 'BOOLEAN' and m.object == cutter and (not main_only or is_main(m)):
                out.append(m)
    return out


def _depth(self, context):
    try:
        prism.rebuild(self.id_data)
    except Exception:
        import traceback
        traceback.print_exc()


def _operation(self, context):
    for m in booleans_of(self.id_data, main_only=True):
        m.operation = self.operation


def _mode(self, context):
    ob = self.id_data
    if not ob.get("kmp_ready"):
        return
    try:
        from . import modes
        modes.apply(ob)
    except Exception:
        import traceback
        traceback.print_exc()


def _solver(self, context):
    for m in booleans_of(self.id_data):
        set_solver(m, self.solver)


def targets_of(cutter):
    """Objetos que reciben este cortador (los que tienen su Boolean principal)."""
    out = []
    for ob in bpy.data.objects:
        if any(m.type == 'BOOLEAN' and m.object == cutter and is_main(m) for m in ob.modifiers):
            out.append(ob)
    return out


def _bevel(self, context):
    """El borde (chamfer / fillet / arco) está en la forma del cortador: se vuelve a construir y el Boolean se actualiza solo."""
    try:
        ob = self.id_data
        for kind in KINDS:                                   # al activar uno sin ancho se propone uno razonable (5% del cortador)
            if getattr(self, kind.lower() + "_on") and getattr(self, kind.lower() + "_width") <= 0:
                setattr(self, kind.lower() + "_width", max(max(ob.dimensions) * 0.05, 1e-4))
                return                                       # ese cambio vuelve a llamar aquí
        prism.rebuild(ob)
    except Exception:
        import traceback
        traceback.print_exc()


def _show(self, context):
    try:
        self.id_data.hide_set(not self.show_cutter)           # con el ojo (no el monitor): así el Boolean sigue funcionando
        if self.show_cutter:
            self.id_data.hide_viewport = False
    except RuntimeError:
        pass


class KMP_Cut(bpy.types.PropertyGroup):
    is_cutter: BoolProperty(default=False)
    source: PointerProperty(type=bpy.types.Object, name="Sketch",
                            description="The sketch object this cut follows: edit it (Edit Sketch) and the cut changes shape")
    depth: FloatProperty(name="Depth", default=0.1, subtype='DISTANCE', update=_depth,
                         description="How far the cut goes into the surface (negative = outwards). Change it any time")
    operation: EnumProperty(name="Operation", items=[('DIFFERENCE', "Difference", "Subtract the shape"), ('UNION', "Join", "Add the shape"),
                                                     ('INTERSECT', "Intersect", "Keep only what is inside")],
                            default='DIFFERENCE', update=_operation)
    mode: EnumProperty(name="Mode", items=[("CUT", "Difference", "Subtract the shape"), ("SLICE", "Slice", "Cut and keep the removed part as another object"),
                                           ("INTERSECT", "Intersect", "Keep only what is inside the shape"), ("JOIN", "Join", "Add the shape to the mesh"),
                                           ("INSET", "Inset", "Shallow recess"), ("EXTRACT", "Extract", "Copy what is inside the shape to a new object")],
                       default="CUT", update=_mode, description="What the cutter does. Change it any time")
    solver: EnumProperty(name="Solver", items=[('EXACT', "Exact", "Slower, robust"), ('FAST', "Fast", "Quick, for simple shapes")],
                         default='EXACT', update=_solver)
    chamfer_on: BoolProperty(name="Chamfer", default=False, update=_bevel, description="Straight flat bevel (one segment)")
    chamfer_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    chamfer_segments: IntProperty(name="Segments", default=1, min=1, max=32, update=_bevel)
    fillet_on: BoolProperty(name="Fillet", default=False, update=_bevel, description="Round bevel")
    fillet_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    fillet_segments: IntProperty(name="Segments", default=4, min=2, max=32, update=_bevel)
    arc_on: BoolProperty(name="Arc Chamfer", default=False, update=_bevel, description="Chamfer with an arc: you choose how arched it is")
    arc_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    arc_segments: IntProperty(name="Segments", default=6, min=2, max=32, update=_bevel)
    fchamfer_on: BoolProperty(name="Floor Chamfer", default=False, update=_bevel, description="Chamfer on the bottom edge of the cut (where the extrusion ends)")
    fchamfer_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    fchamfer_segments: IntProperty(name="Segments", default=1, min=1, max=32, update=_bevel)
    ffillet_on: BoolProperty(name="Floor Fillet", default=False, update=_bevel, description="Round bevel on the bottom edge of the cut")
    ffillet_width: FloatProperty(name="Width", default=0.0, min=0.0, subtype='DISTANCE', update=_bevel)
    ffillet_segments: IntProperty(name="Segments", default=4, min=2, max=32, update=_bevel)
    arc_profile: FloatProperty(name="Arch", default=0.2, min=0.05, max=0.95, update=_bevel,
                               description="0.5 = straight (sharp chamfer); lower = arched inwards; higher = arched outwards")
    show_cutter: BoolProperty(name="Show Cutter", default=True, update=_show)
