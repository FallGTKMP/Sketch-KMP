# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""EDIT PRESS SOLID: el mismo cuadro que Edit Boolean (se arrastra, se minimiza, valores con el ratón o escritos), con lo
propio del sólido: extensión (un lado, simétrico, dos lados), distancia(s) y biseles en sus dos extremos. USA BLENDER."""

from __future__ import annotations

import bpy

from . import modes as solid_modes
from ..live_cut.edit_modal import ARCH_OT_live_cut_edit

TOGGLES = (("CHAMFER", "Chamfer"), ("FILLET", "Fillet"), ("ARC", "Arc chamfer"), ("FCHAMFER", "End chamfer"), ("FFILLET", "End fillet"))
FIELDS = {
    "depth": ("depth", "Distance", "len"),
    "depth2": ("depth2", "Other side", "len"),
    "chamfer_width": ("chamfer_width", "Chamfer width", "len"),
    "chamfer_segments": ("chamfer_segments", "Chamfer segments", "int"),
    "fillet_width": ("fillet_width", "Fillet width", "len"),
    "fillet_segments": ("fillet_segments", "Fillet segments", "int"),
    "arc_width": ("arc_width", "Arc width", "len"),
    "arc_segments": ("arc_segments", "Arc segments", "int"),
    "arc_profile": ("arc_profile", "Arch (0.5 = straight)", "num"),
    "fchamfer_width": ("fchamfer_width", "End chamfer width", "len"),
    "fchamfer_segments": ("fchamfer_segments", "End chamfer segments", "int"),
    "ffillet_width": ("ffillet_width", "End fillet width", "len"),
    "ffillet_segments": ("ffillet_segments", "End fillet segments", "int"),
}


class ARCH_OT_press_solid_edit(ARCH_OT_live_cut_edit):
    """Edit Press Solid: extent (one side, symmetric, two sides), distance and optional chamfer / fillet / arc on its edges"""
    bl_idname = "architect.press_solid_edit"
    bl_label = "Edit Press Solid"
    bl_options = {'REGISTER', 'UNDO'}

    PROP = "kmp_solid"
    TITLE = "Edit Press Solid"
    MODES_LABEL = "Extent"
    MODES_ = tuple((m, solid_modes.INFO[m][0], solid_modes.INFO[m][2]) for m in solid_modes.MODES)
    TOGGLES_ = TOGGLES
    TOGGLE_ICON_ = {"CHAMFER": "SEDGE_CHAMFER", "FILLET": "SEDGE_FILLET", "ARC": "SEDGE_ARC",
                    "FCHAMFER": "SEDGE_ECHAMFER", "FFILLET": "SEDGE_EFILLET"}
    ROWS_ = (("Start edge (sketch side)", TOGGLES[:3]), ("End edge (far side)", TOGGLES[3:]))
    FIELDS_ = FIELDS
    ORDER_ = {"CHAMFER": ("chamfer_width", "chamfer_segments"), "FILLET": ("fillet_width", "fillet_segments"),
              "ARC": ("arc_width", "arc_segments", "arc_profile"), "FCHAMFER": ("fchamfer_width", "fchamfer_segments"),
              "FFILLET": ("ffillet_width", "ffillet_segments")}

    @classmethod
    def _find_cutter(cls, context):
        """El sólido elegido, o el del sketch elegido."""
        ob = context.active_object
        k = getattr(ob, "kmp_solid", None) if ob is not None else None
        if k is not None and k.is_solid:
            return ob
        if ob is None:
            return None
        cs = [o for o in bpy.data.objects if getattr(o, "kmp_solid", None) is not None and o.kmp_solid.is_solid
              and o.kmp_solid.source is ob]
        return cs[-1] if cs else None

    def extra_fields(self, k):
        return ["depth2"] if k.mode == "TWO" else []

    def drag_set(self, k, v):
        from .create import set_depth
        set_depth(k, v)

    def depth_suffix(self, k):
        if k.mode == "SYM":
            return " (total)"
        return " (flipped)" if k.depth > 0 else ""

    def hide_after(self, context):
        """El sólido se queda a la vista y elegido; con 'Auto-hide after operation' su sketch se oculta."""
        solid = self._cutter()
        if solid is None:
            return
        from .create import hide_sketch
        hide_sketch(context, solid)
        try:
            solid.select_set(True)
            context.view_layer.objects.active = solid
        except RuntimeError:
            pass
