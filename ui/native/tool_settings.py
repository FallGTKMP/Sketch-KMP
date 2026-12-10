# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Opciones de la herramienta activa (Mirror, Fillet, Polygon, Move / Rotate / Scale, patrones) con botones nativos:
en la cabecera de opciones de herramienta (Tool Settings) y en el panel "Tool" de la barra lateral.

Las filas salen de pbox_rows() (las mismas que tenía el cuadro flotante): cada fila es un botón que hace lo mismo que
hacer clic en ella; los valores numéricos se escriben con el teclado y se ven en la cabecera, como en Blender."""

from __future__ import annotations

import bpy

from ...core import constants as C
from ...core import session

KIND = {"C": "Circle", "A": "Arc", "E": "Ellipse", "S": "Spline"}


def _rows(S):
    from ...tools.actions.pbox_rows import pbox_rows
    return pbox_rows(S) if S is not None and S.pbox else None


def _button(lay, name, label, active):
    op = lay.operator("architect.pbox", text=label, depress=bool(active), translate=False)
    op.name = name


def selected_curve(S):
    """La curva (círculo, arco, elipse o spline) si hay exactamente una seleccionada; si no, None."""
    if S is None:
        return None
    cs = [e for e in S.sel if e in S.sketch.ents and S.sketch.ents[e]["t"] in KIND]
    return cs[0] if len(cs) == 1 else None


def spline_rows(layout, S, eid):
    """Una fila por curva (tramo) de la spline: nombre, -, valor (clic = escribirlo), +."""
    counts = S.sketch.spline_counts(eid)
    col = layout.column(align=True)
    for i, n in enumerate(counts):
        row = col.row(align=True)
        op = row.operator("architect.span_segments", text="Curve %d" % (i + 1), translate=False,
                          depress=getattr(S, "seg_curve", None) == i and getattr(S, "seg_eid", None) == eid)
        op.curve, op.delta = i, 0
        op = row.operator("architect.span_segments", text="", icon='REMOVE')
        op.curve, op.delta = i, -1
        op = row.operator("architect.span_segments", text=str(n), translate=False)
        op.curve, op.delta, op.type = i, 0, True
        op = row.operator("architect.span_segments", text="", icon='ADD')
        op.curve, op.delta = i, 1
    return counts


def draw_segments(layout, S):
    """Segmentos de la curva seleccionada, en la cabecera (como el recuadro que salía junto a la curva)."""
    eid = selected_curve(S)
    if eid is None:
        return
    t = S.sketch.ents[eid]["t"]
    layout.separator()
    if t == "S":
        counts = S.sketch.spline_counts(eid)
        layout.popover(ARCH_PT_spline_segments.bl_idname, icon='MOD_SMOOTH', translate=False,
                       text="Spline: %d curve%s, %d segments" % (len(counts), "" if len(counts) == 1 else "s", sum(counts)))
    else:
        s = getattr(bpy.context.window_manager, C.PROP)
        layout.prop(s, "curve_segments", text="%s segments" % KIND[t])


class ARCH_PT_spline_segments(bpy.types.Panel):
    """Segments of each curve of the selected spline"""
    bl_label = "Spline Segments"
    bl_idname = "ARCH_PT_spline_segments"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'HEADER'
    bl_ui_units_x = 11

    def draw(self, context):
        S = session.S
        eid = selected_curve(S)
        if eid is None or S.sketch.ents[eid]["t"] != "S":
            self.layout.label(text="Select one spline")
            return
        self.layout.label(text="Segments of each curve (click a value to type it)")
        spline_rows(self.layout, S, eid)


classes = (ARCH_PT_spline_segments,)


def draw_header(context, layout, tool):
    """Tool Settings (cabecera): título y botones en una fila, y los segmentos de la curva seleccionada."""
    S = session.S
    lay = _rows(S)
    if not lay:
        if S is not None and S.msg:
            layout.label(text=S.msg, translate=False)
        draw_segments(layout, S)
        return
    layout.label(text=lay["title"], translate=False)
    for name, label, active in lay["rows"]:
        if name != "hint":
            _button(layout, name, label, active)
    layout.separator()
    for name, label in lay["buttons"]:
        _button(layout, name, label, False)
    draw_segments(layout, S)


def draw_panel(layout):
    """Panel lateral: las mismas opciones en columna, con la ayuda."""
    S = session.S
    lay = _rows(S)
    if not lay:
        layout.label(text="This tool has no options")
        return
    layout.label(text=lay["title"], translate=False)
    col = layout.column(align=True)
    for name, label, active in lay["rows"]:
        if name == "hint":
            continue
        _button(col, name, label, active)
    if lay["hint"]:
        layout.label(text=lay["hint"], icon='INFO', translate=False)
    row = layout.row(align=True)
    for name, label in lay["buttons"]:
        _button(row, name, label, False)
