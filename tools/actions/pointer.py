# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Movimiento del ratón: cursor con imán, resaltado y vista previa."""

from __future__ import annotations

import bpy
import time

from .screen_zones import ui_scale
from . import dim_drag, dim_place
from .box_select import move_box
from .select_drag import drag_move
from ...core import geometry_2d as geom
from ...core import plane as plane_mod
from ...core import plane_geo
from ...core import trim_path
from ...ui import layout


def on_mouse_move(S, m):
    """Mueve el cursor, resalta y actualiza la vista previa."""
    S.mouse = m
    sc = ui_scale()
    if S.pie:
        dx, dy = m[0] - S.pie["c"][0], m[1] - S.pie["c"][1]
        S.pie["sector"] = layout.pie_sector(dx, dy, sc, len(layout.pie_entries(S)))
        S.pie["moved"] = S.pie["moved"] or S.pie["sector"] is not None
        S.area.tag_redraw()
        return
    it = layout.hit(S.items, *m)
    S.hover_item = it["id"] if it else None
    if S.drop:
        for sid, _n, _d, rect in layout.dropdown(S.items, S.drop, sc, S.layout.get("limit")):
            if layout.inside(rect, *m):
                S.hover_item = sid
    if S.dialog:
        w, h = S.region.width, S.region.height
        for bid, _l, rect in layout.dialog(w, h, S.dialog, sc)[2]:
            if layout.inside(rect, *m):
                S.hover_item = "dlg_" + bid
    elif S.stage == 'PLANE':
        now = time.time()
        if now - S.last_pick >= 0.06:                    # el raycast es lo más pesado: se limita
            S.last_pick = now
            if S.pick_mode.startswith('MULTI'):
                S.mhover = plane_mod.pick_face_full(bpy.context, S.region, S.rv3d, m)
                S.hover_face = S.mhover["p"] if S.mhover else None
            elif S.pick_mode == 'FACE':
                face = plane_mod.pick_face(bpy.context, S.region, S.rv3d, m)
                S.face, S.hover_face = face, (face[1] if face else None)
            else:
                S.geo = plane_geo.pick(bpy.context, S.region, S.rv3d, m, S.pick_mode)
        S.area.tag_redraw()
    elif S.plane is not None and S.stage == 'DRAW':
        S.compute_cursor(m)
        if S.tool == 'PROJECT':
            hover_model(S, m)
        elif S.tool == 'DIMENSION' and S.dim_place:
            dim_place.update(S, m)
        if S.dimdrag:
            dim_drag.move(S, m)
        elif S.pbox and S.pbox.get("drag"):
            from .modify_action import pat_drag_move
            pat_drag_move(S)
        elif S.box:
            move_box(S, m)
        elif S.drag:
            drag_move(S, m)
        elif S.trim_path:
            if geom.dist(S.cursor, S.trim_path[-1]) > S.tol() * 0.25:
                S.trim_path.append(S.cursor)
                S.trim_lit = [pc["poly"] for pc in trim_path.pieces_hit_by(S.sketch, S.trim_path)]
        elif S.tool == 'TRIM':
            S.trim_lit = hover_piece(S)
        S.update_preview()
    S.area.tag_redraw()


def hover_model(S, m):
    """Project: el vértice o la arista del modelo que hay bajo el ratón (el vértice manda si está cerca)."""
    now = time.time()
    if now - S.last_pick < 0.06:
        return
    S.last_pick = now
    S.geo = (plane_geo.pick(bpy.context, S.region, S.rv3d, m, 'VERT')
             or plane_geo.pick(bpy.context, S.region, S.rv3d, m, 'EDGE'))


def hover_piece(S):
    """El trozo que se recortaría al pasar el cursor por encima."""
    sk, cur = S.sketch, S.cursor
    eid = sk.nearest(cur, S.tol(), ("L", "C", "A", "E", "S"))
    if not eid:
        return []

    def d(pc):
        p = pc["poly"]
        return min((geom.dist_point_segment(cur, p[i], p[i + 1]) for i in range(len(p) - 1)), default=1e30)
    pcs = trim_path.pieces(sk, eid)
    return [min(pcs, key=d)["poly"]] if pcs else []
