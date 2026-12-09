# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Elegir la cara donde se dibuja el sketch."""

from __future__ import annotations

import bpy

from ...core import constants as C
from ...core import plane as plane_mod
from ...core import plane_geo


def pick_plane(S):
    """Usa la cara resaltada como plano del sketch."""
    if S.pick_mode.startswith('MULTI'):
        return pick_multi(S)
    if S.pick_mode != 'FACE':
        return pick_plane_geo(S)
    face = S.face
    if not face:
        return {'RUNNING_MODAL'}
    ob, verts, nrm = face
    base, marks = plane_mod.from_polygon(verts, nrm)
    S.set_base(base, marks)
    S.stage, S.hover_face = 'DRAW', None
    if ob.name not in S.targets:
        S.targets.append(ob.name)
    S.set_tool('LINE')
    S.msg = "Face midpoints detected: snap to the orange squares"
    S.compute_cursor(S.mouse)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def _same(a, b):
    """¿Es la misma arista o el mismo vértice?"""
    if a["kind"] != b["kind"]:
        return False
    if a["kind"] == "VERT":
        return (a["p"] - b["p"]).length < 1e-9
    return ((a["a"] - b["a"]).length < 1e-9 and (a["b"] - b["b"]).length < 1e-9) or \
           ((a["a"] - b["b"]).length < 1e-9 and (a["b"] - b["a"]).length < 1e-9)


def pick_plane_geo(S):
    """Clic en el modo Pick Edge o Pick Vertex.
    Vértice: un solo clic crea el plano. Arista: cada clic suma una; con la cantidad fijada se crea sola,
    si no, Enter / clic derecho / volver a pulsar la última arista."""
    g = S.geo
    if g is None:
        return {'RUNNING_MODAL'}
    if S.pick_mode == 'VERT' or S.rigid:
        return create_plane(S, [g])
    if any(_same(q, g) for q in S.geo_sel):
        return create_plane(S, list(S.geo_sel))
    S.geo_sel.append(g)
    S.plane_spin = 0
    want = getattr(bpy.context.window_manager, C.PROP).edge_count
    if want and len(S.geo_sel) >= want:
        return create_plane(S, list(S.geo_sel))
    S.msg = "%d edge(s) picked - Enter / right click to create the plane" % len(S.geo_sel)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def confirm_edges(S):
    """Enter o clic derecho: crea el plano con las aristas elegidas (más la que señalas, si no estaba)."""
    if S.pick_mode != 'EDGE' or S.rigid:
        return {'RUNNING_MODAL'}
    items = list(S.geo_sel)
    if S.geo is not None and not any(_same(q, S.geo) for q in items):
        items.append(S.geo)
    return create_plane(S, items)


def create_plane(S, items):
    built = plane_geo.build(S.pick_mode, items, S.rv3d, S.plane_spin, S.rigid)
    if built is None:
        return {'RUNNING_MODAL'}
    base, marks, half = built
    S.set_base(base, marks)
    S.plane_half = half
    for ob in {it["ob"].name for it in items}:
        if ob not in S.targets:
            S.targets.append(ob)
    S.stage, S.hover_face, S.geo, S.geo_sel, S.plane_spin = 'DRAW', None, None, [], 0
    S.set_tool('LINE')
    S.msg = "Plane created: snap to the orange squares"
    S.compute_cursor(S.mouse)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def undo_pick(S):
    """Backspace: quita la última arista elegida."""
    if S.geo_sel:
        S.geo_sel.pop()
        S.plane_spin = 0
    S.area.tag_redraw()


def spin_plane(S, step):
    """Shift + rueda: pasa a otra solución del plano (otro giro alrededor de la arista, u otro equilibrio)."""
    S.plane_spin += step
    S.area.tag_redraw()


def _key(f):
    return (f["ob"].name, f["idx"])


def pick_multi(S):
    """Multiple Planes: clic suma una cara continua con las ya elegidas; clic en una elegida la quita."""
    from ...core import surface_math as sm
    f = S.mhover
    if f is None:
        return {'RUNNING_MODAL'}
    for i, q in enumerate(S.mfaces):
        if _key(q) == _key(f):
            S.mfaces.pop(i)
            groups = len(sm.components(S.mfaces)) if S.mfaces else 0
            S.msg = "Face deselected (%d left)" % len(S.mfaces) + ("  -  WARNING: they are now %d separate groups, not continuous" % groups if groups > 1 else "")
            S.area.tag_redraw()
            return {'RUNNING_MODAL'}
    if S.mfaces and S.mfaces[0]["ob"].name != f["ob"].name:
        S.msg = "Pick faces of the same object (%s)" % S.mfaces[0]["ob"].name
    elif not sm.can_attach(S.mfaces, f):
        S.msg = "Not continuous: this face must share an edge with the faces already picked"
    else:
        S.mfaces.append(f)
        S.msg = "%d face(s) picked - Enter / right click to create the plane, click a picked face to deselect it" % len(S.mfaces)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def confirm_multi(S):
    """Enter o clic derecho: crea el plano curvo con las caras elegidas (deben ser continuas)."""
    from ...core import surface_math as sm
    from ...core import surface_plane
    if S.pick_mode not in ('MULTI_U', 'MULTI_P') or S.stage != 'PLANE':
        return {'RUNNING_MODAL'}
    if not S.mfaces:
        S.msg = "Pick at least one face first"
        return {'RUNNING_MODAL'}
    groups = sm.components(S.mfaces)
    if len(groups) > 1:
        S.msg = "The faces are not continuous (%d separate groups). Click a face to deselect it or pick the faces that join them" % len(groups)
        S.area.tag_redraw()
        return {'RUNNING_MODAL'}
    sp = surface_plane.build(S.mfaces, 'UNFOLD' if S.pick_mode == 'MULTI_U' else 'PROJECT')
    if sp is None:
        S.msg = "Could not build the plane from these faces"
        return {'RUNNING_MODAL'}
    from mathutils import Vector
    marks = [("origin", sp.to_world((0.0, 0.0)))] + [("face center", Vector(sm.centroid(f["p"]))) for f in S.mfaces[:60]]
    S.set_base(sp, marks)
    ob = S.mfaces[0]["ob"].name
    if ob not in S.targets:
        S.targets.append(ob)
    S.stage, S.hover_face, S.mhover = 'DRAW', None, None
    S.set_tool('LINE')
    S.msg = ("Unfolded %d face(s): draw flat, it wraps onto the surface" if S.pick_mode == 'MULTI_U' else
             "Projected plane over %d face(s): the sketch is projected onto the surface") % len(S.mfaces)
    S.compute_cursor(S.mouse)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def undo_multi(S):
    """Backspace: quita la última cara elegida."""
    if S.mfaces:
        S.mfaces.pop()
        S.msg = "%d face(s) picked" % len(S.mfaces)
    S.area.tag_redraw()
