# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""El 'enrutador': recibe cada clic, decide qué herramienta lo procesa y calcula la vista previa."""

from __future__ import annotations

from .arc import arc_tangent_end, arc_tangent_start, make_arc_3pt, make_arc_center, make_arc_dynamic
from .slot import (make_slot_arc3, make_slot_arc_center, make_slot_c2c, make_slot_center, make_slot_overall)
from .circle import make_circle_2pt, make_circle_3pt, make_circle_center
from .line import make_line, make_line_mid, tangent_line
from .point import make_point
from .ellipse import make_ellipse
from . import spline as spline_tool
from .offset import make_offset
from .rectangle import make_polygon, make_polygon_circ, make_polygon_side, make_rect_2pt, make_rect_3pt, make_rect_3pt_center, make_rect_center
from .state import NEEDED, SWEEP_TOOLS, effective
from ..core import geometry_2d as geom
from ..core import trim as trim_mod


MAKERS = {
    "POINT": make_point,
    "LINE": make_line, "LINE_MID": make_line_mid,
    "CIRCLE_CENTER": make_circle_center, "CIRCLE_2PT": make_circle_2pt, "CIRCLE_3PT": make_circle_3pt,
    "ARC_3PT": make_arc_3pt, "ARC_CENTER": make_arc_center, "ARC_DYNAMIC": make_arc_dynamic,
    "SLOT_C2C": make_slot_c2c, "SLOT_OVERALL": make_slot_overall, "SLOT_CENTER": make_slot_center,
    "SLOT_ARC3": make_slot_arc3, "SLOT_ARC_CENTER": make_slot_arc_center,
    "RECT_2PT": make_rect_2pt, "RECT_CENTER": make_rect_center,
    "RECT_3PT": make_rect_3pt, "RECT_3PT_CENTER": make_rect_3pt_center,
    "POLYGON_INS": make_polygon, "POLYGON_CIR": make_polygon_circ, "POLYGON_SIDE": make_polygon_side,
    "ELLIPSE": make_ellipse,
}


def make(sk, st, tool, pts):
    """Crea la forma de la herramienta con los puntos ya clicados."""
    maker = MAKERS.get(tool)
    return maker(sk, st, pts) if maker else False


def click(sk, st, tool, cur, tol, typed=None):
    """Procesa un clic. Devuelve True si el sketch cambió."""
    p = effective(st, tool, cur, typed or {})
    if tool in spline_tool.SPLINE_TOOLS:
        return spline_tool.click(sk, st, tool, p, tol)
    if tool == "LINE_TANGENT":
        return tangent_line(sk, st, cur, tol)
    if tool in ("ARC_TANGENT", "ARC_DYNAMIC") and not st.pts:
        return arc_tangent_start(sk, st, cur, tol)
    if tool == "ARC_TANGENT":
        return arc_tangent_end(sk, st, cur, tol)
    if tool == "TRIM":
        eid = sk.nearest(cur, tol, ("L", "C", "A", "E", "S"))
        st.msg = trim_mod.trim(sk, eid, cur) or "Nothing to trim here" if eid else "Click on a line, circle, arc or ellipse"
        return bool(eid) and not st.msg.startswith("Nothing")
    if tool == "OFFSET":
        if not st.pts:
            eid = sk.nearest(cur, tol, ("L", "C", "A", "E", "S"))
            if eid:
                st.pts, st.ref = [cur], [eid]
            else:
                st.msg = "Offset: click a line, arc, circle or a connected chain"
            return False
        return make_offset(sk, st, cur, typed)
    st.pts.append(p)
    if tool in SWEEP_TOOLS and len(st.pts) == 2:            # empieza el barrido desde el punto inicial
        st.sweep, st.last_ang = 0.0, geom.angle_of(st.pts[0], p)
    if len(st.pts) < NEEDED.get(tool, 1):
        return False
    if tool in SWEEP_TOOLS and typed and "sweep" in typed:
        st.sweep = max(-geom.TAU + 1e-3, min(geom.TAU - 1e-3, typed["sweep"]))
    pts = list(st.pts)
    changed = make(sk, st, tool, pts)
    if tool == "LINE" and changed:
        st.pts = [pts[-1]]           # las líneas encadenan: el final es el inicio de la siguiente
    else:
        st.reset()
    return changed


def simulate(sk, st, tool, cur, tol, typed):
    """Vista previa de lo que se crearía con el siguiente clic en cur."""
    if tool in spline_tool.SPLINE_TOOLS:
        return spline_tool.preview(sk, st, tool, effective(st, tool, cur, typed)) if st.pts else []
    if tool in ("TRIM", "POINT", "LINE_TANGENT") or not st.pts:
        return []
    eff = effective(st, tool, cur, typed)
    if NEEDED.get(tool, 1) - len(st.pts) > 1:       # faltan varios clics: goma elástica por los puntos ya puestos
        return [list(st.pts) + [eff]]
    before = set(sk.ents)
    s2, t2 = sk.clone(), st.copy()
    click(s2, t2, tool, cur, tol, typed)
    new = [pl for eid, pl, _c in s2.polylines() if eid not in before]
    if tool in ("ARC_TANGENT", "ARC_DYNAMIC") and st.ref:             # guía verde: la tangente que sale del extremo elegido
        s0, t = st.pts[0], st.ref[0][0]
        new.append([s0, geom.add(s0, geom.mul(t, max(geom.dist(s0, cur), 1e-9) * 0.6))])
    if not new and tool == "ARC_TANGENT" and st.ref:  # aún sin objetivo: muestra el arco dinámico que seguiría al cursor
        s3, t3 = sk.clone(), st.copy()
        before2 = set(s3.ents)
        click(s3, t3, "ARC_DYNAMIC", cur, tol, typed)
        new = [pl for eid, pl, _c in s3.polylines() if eid not in before2]
    if not new:
        new = [[st.pts[-1], eff]]
    return new
