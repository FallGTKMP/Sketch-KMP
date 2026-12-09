# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Visibilidad de los booleanos y sketches de los objetos SELECCIONADOS, con atajos para editarlos sin buscar en el outliner. USA BLENDER."""

from __future__ import annotations

from ..i18n import UI
import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import constants as C

MAX_ROWS = 40


def cutters_for(context):
    """Cortadores de los objetos seleccionados (y el propio cortador si es lo que está seleccionado)."""
    sel = {o.name for o in context.selected_objects}
    if context.active_object is not None:
        sel.add(context.active_object.name)
    out = []
    for ob in bpy.data.objects:
        k = getattr(ob, "kmp_cut", None)
        if k is None or not k.is_cutter:
            continue
        if ob.name in sel or any(n in sel for n in ob.get("kmp_targets", [])):
            out.append(ob)
    return out


def _hidden(ob):
    try:
        return ob.hide_get() or ob.hide_viewport
    except RuntimeError:                                      # el objeto no está en esta capa de vista
        return True


def _show(ob, visible):
    try:
        ob.hide_set(not visible)
    except RuntimeError:
        pass
    if visible:
        ob.hide_viewport = False                              # al ocultar se usa solo el ojo: con el monitor apagado el Boolean dejaría de funcionar
    if getattr(ob, "kmp_cut", None) is not None and ob.kmp_cut.is_cutter and ob.kmp_cut.show_cutter != visible:
        ob.kmp_cut.show_cutter = visible


def sketches_of(cutters):
    seen, out = set(), []
    for c in cutters:
        s = c.kmp_cut.source
        if s is not None and s.name not in seen:
            seen.add(s.name)
            out.append(s)
    return out


class ARCH_OT_vis_toggle(bpy.types.Operator):
    """Show or hide the booleans / sketches of the selected objects"""
    bl_idname = "architect.vis_toggle"
    bl_label = "Show / Hide"
    bl_options = {'REGISTER', 'UNDO'}
    kind: EnumProperty(items=[('BOOL', "Booleans", ""), ('SKETCH', "Sketches", "")])

    def execute(self, context):
        cs = cutters_for(context)
        obs = cs if self.kind == 'BOOL' else sketches_of(cs)
        if not obs:
            self.report({'INFO'}, "Nothing to show or hide for the selection")
            return {'CANCELLED'}
        show = all(_hidden(o) for o in obs)                    # si alguno está visible se ocultan todos; si todos ocultos, se muestran
        for o in obs:
            _show(o, show)
        return {'FINISHED'}


class ARCH_OT_vis_edit(bpy.types.Operator):
    """Edit the boolean or the sketch of this cut without looking for it in the outliner"""
    bl_idname = "architect.vis_edit"
    bl_label = "Edit"
    bl_options = {'REGISTER', 'UNDO'}
    cut_name: StringProperty()
    what: EnumProperty(items=[('BOOL', "Boolean", ""), ('SKETCH', "Sketch", "")])

    def execute(self, context):
        c = bpy.data.objects.get(self.cut_name)
        if c is None:
            return {'CANCELLED'}
        _show(c, True)
        if self.what == 'SKETCH' and c.kmp_cut.source is not None:
            _show(c.kmp_cut.source, True)
        for o in context.view_layer.objects:
            if o.select_get():
                o.select_set(False)
        c.select_set(True)
        context.view_layer.objects.active = c
        if self.what == 'BOOL':
            bpy.ops.architect.live_cut_edit('INVOKE_DEFAULT')
        else:
            bpy.ops.architect.sketch('INVOKE_DEFAULT', edit=True)
        return {'FINISHED'}


def draw_section(layout, context):
    layout = layout if isinstance(layout, UI) else UI(layout)
    """Sección 'Booleans and Sketches' del panel principal (solo cuando no hay un sketch abierto)."""
    s = getattr(context.window_manager, C.PROP)
    layout.separator()
    layout.label(text="Booleans and Sketches", icon='MODIFIER')
    layout.prop(s, "auto_hide_cuts")
    cs = cutters_for(context)
    sk = sketches_of(cs)
    if not cs:
        layout.label(text="The selected object has no cuts yet (make one with Boolean modes)")
    row = layout.row(align=True)
    row.enabled = bool(cs)
    bh = all(_hidden(o) for o in cs)
    sh = all(_hidden(o) for o in sk) if sk else True
    op = row.operator("architect.vis_toggle", text="Booleans", icon='HIDE_ON' if bh else 'HIDE_OFF', depress=not bh)
    op.kind = 'BOOL'
    op = row.operator("architect.vis_toggle", text="Sketches", icon='HIDE_ON' if sh else 'HIDE_OFF', depress=not sh)
    op.kind = 'SKETCH'
    col = layout.column(align=True)
    for c in cs[:MAX_ROWS]:
        box = col.box()
        r = box.row(align=True)
        r.label(text="%s  (%s)" % (c.name, c.kmp_cut.mode.title()), icon='HIDE_ON' if _hidden(c) else 'HIDE_OFF')
        r = box.row(align=True)
        op = r.operator("architect.vis_edit", text="Edit Boolean", icon='MODIFIER')
        op.cut_name, op.what = c.name, 'BOOL'
        op = r.operator("architect.vis_edit", text="Edit Sketch", icon='EDITMODE_HLT')
        op.cut_name, op.what = c.name, 'SKETCH'
    if len(cs) > MAX_ROWS:
        layout.label(text="... and %d more" % (len(cs) - MAX_ROWS))
