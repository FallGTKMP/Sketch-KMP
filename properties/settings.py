# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Ajustes del sketch: plano, resolución, imán, polígono, quads del corte... (también re-exporta lo de dimensiones)."""

from __future__ import annotations

import bpy
import math
from bpy.props import BoolProperty, CollectionProperty, FloatProperty, IntProperty

from .dimensions import ARCH_Dim, segments_changed
from ..core import session

from .dimensions import sync_dims, sync_segments  # noqa: F401  (el resto del addon los usa desde aquí)
from .keymap_key import command_for, dim_key_item, is_dim_key, modifier_command  # noqa: F401


def redraw_all(self=None, context=None):
    """Redibuja todas las vistas 3D."""
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def _plane_changed(self, context):
    """Se cambió el plano en los ajustes: recalcular."""
    S = session.S
    if S is not None:
        S.refresh_plane()
    redraw_all()


def _res_changed(self, context):
    """Resolución general: es la de las curvas que no tienen la suya propia."""
    S = session.S
    if S is not None:
        S.sketch.res = int(self.resolution)
        S.rev += 1
    redraw_all()


class ARCH_Settings(bpy.types.PropertyGroup):
    plane_offset: FloatProperty(name="Offset", subtype='DISTANCE', unit='LENGTH', default=0.0, update=_plane_changed,
                                description="Move the sketch plane along its normal")
    tilt_u: FloatProperty(name="Tilt around U", subtype='ANGLE', default=0.0, min=-math.pi, max=math.pi,
                          update=_plane_changed, description="Project the plane under another direction (red axis)")
    tilt_v: FloatProperty(name="Tilt around V", subtype='ANGLE', default=0.0, min=-math.pi, max=math.pi,
                          update=_plane_changed, description="Project the plane under another direction (green axis)")
    tilt_n: FloatProperty(name="Tilt around N (Z)", subtype='ANGLE', default=0.0, min=-math.pi, max=math.pi,
                          update=_plane_changed, description="Spin the plane around its own normal (the blue Z axis)")
    edge_count: IntProperty(name="Edges to pick", default=0, min=0, max=12,
                            description="Pick Edge: how many edges to pick before the plane is created. 0 = you finish manually (Enter / right click)")
    flip: BoolProperty(name="Flip Normal", default=False, update=_plane_changed)
    resolution: IntProperty(name="Resolution", default=32, min=6, max=512, update=_res_changed,
                            description="Default segments per full circle for new curves. Only changes how curves are drawn and meshed, never their radius or center")
    snap_grid: BoolProperty(name="Snap to Grid", default=False, update=redraw_all)
    show_marks: BoolProperty(name="Show Face Midpoints", default=True, update=redraw_all)
    cut_quad_sectors: BoolProperty(name="Quad Sectors", default=False,
                                   description="Face Cut: fill the areas between the face and the shape with quads only. Adds vertices along the face edges. Off keeps the original face vertices only")
    cut_depth: FloatProperty(name="Cut Start Depth", default=0.0, min=0.0, subtype='DISTANCE',
                             description="Live Boolean: starting depth of the boolean (you then set it with the mouse). 0 = 10% of the object size (Inset 3%)")
    auto_hide_cuts: BoolProperty(name="Auto-hide after operation", default=True,
                                 description="After a cut, its cutter and sketch hide themselves so the scene stays clean. Show them again from this panel")
    polygon_sides: IntProperty(name="Polygon Sides", default=6, min=3, max=1000)
    curve_segments: IntProperty(name="Segments", default=32, min=2, max=512, update=segments_changed,
                                description="Segments of the selected circle, arc, ellipse or spline (a spline counts them between each pair of points). Radius, center and angles do not change")
    dims: CollectionProperty(type=ARCH_Dim)


def grid_step_bu(scene):
    """Celda de la cuadrícula en unidades de Blender, leyendo lo que fijó el complemento de unidades."""
    from ..core import units
    u = getattr(scene, "viewcube_units", None)
    us = scene.unit_settings
    sym = units.display_unit(us.system, us.length_unit)
    step = getattr(u, "grid_step", 1.0) if u else 1.0
    return units.from_display(step, us.scale_length, sym)
