# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Lo que se ve sobre el dibujo mientras trabajas: la medida en vivo y la curva de spline elegida."""

from __future__ import annotations

import math

from .dimension_draw import draw_label, to_px
from .gpu_draw import draw_square, lines3d, strip, tw
from .. import tools
from ..core import geometry_2d as geom
from ..core import plane as plane_mod
from ..core import session


def live_value(name, S):
    """Valor actual de un campo mientras se dibuja."""
    if name == "sweep":
        return "%.2f\u00b0" % math.degrees(S.ts.sweep)
    if name == "radius" and S.cur_tool() == "ARC_3PT" and len(S.ts.pts) == 2:
        res = geom.arc_3pts(S.ts.pts[0], S.cursor, S.ts.pts[1])
        return S.fmt(res[1]) if res else "-"
    tool = S.cur_tool()
    if name == "width" and tool.startswith("SLOT"):
        return S.fmt(slot_width(S, tool))
    p0, cur = S.ts.pts[0], S.cursor
    d = geom.sub(cur, p0)
    if tool == "MOVE":
        return S.fmt(d[0] if name == "dx" else d[1])
    if tool == "ROTATE":
        return "%.2f\u00b0" % math.degrees(tools.xform.rot_angle(p0, S.pbox["ref"], cur))
    if tool == "SCALE":
        return "x%.4g" % tools.xform.scale_factor(p0, S.pbox["ref"], cur)
    if name == "distance":
        return S.fmt(tools.offset_distance(S.sketch, S.ts, cur))
    if name in ("length", "radius"):
        return S.fmt(geom.length(d))
    if name == "angle":
        rel = tools.between_angle(S.ts, d) if S.cur_tool() == "LINE" else None
        return "%.2f\u00b0" % math.degrees(rel if rel is not None else math.atan2(d[1], d[0]))
    return S.fmt(abs(d[0]) if name == "width" else abs(d[1]))


def slot_width(S, tool):
    """Media anchura que tendría la ranura con el cursor donde está."""
    pts = S.ts.pts
    if tool in tools.SLOT_ARCS:
        c, r = tools.slot_arc_circle(tool, S.ts)
        return abs(geom.dist(S.cursor, c) - r) if c else 0.0
    return abs(geom.cross(geom.unit(geom.sub(pts[1], pts[0])), geom.sub(S.cursor, pts[0])))


def draw_live_dims(S, sc):
    """La línea de la medida mientras se dibuja (longitud, radio, ancho y alto), antes de confirmar."""
    if S.stage != 'DRAW' or S.cursor is None or not S.ts.pts or S.tool in session.NO_TOOL_PREVIEW:
        return
    tool = S.cur_tool()
    p0, e = S.ts.pts[0], tools.effective(S.ts, tool, S.cursor, S.typed)
    col = (0.55, 0.82, 1.0, 0.95)
    if tool in ("MOVE", "ROTATE", "SCALE"):
        _xform_live(S, tool, p0, e, sc, col)
    elif tool in ("LINE", "LINE_MID", "ARC_3PT", "POLYGON_SIDE") and len(S.ts.pts) == 1:
        a = geom.sub(geom.mul(p0, 2), e) if tool == "LINE_MID" else p0
        pa, pb = to_px(S, a), to_px(S, e)
        if pa and pb and geom.dist(a, e) > 1e-9:
            _live_line(S, pa, pb, S.fmt(geom.dist(a, e)), sc, col)
        if tool == "LINE":
            _between_arc(S, p0, e, sc, col)
    elif tool in tools.SLOT_LINEAR + ("SLOT_ARC3",) and len(S.ts.pts) == 1:
        pa, pb = to_px(S, p0), to_px(S, e)
        if pa and pb and geom.dist(p0, e) > 1e-9:
            _live_line(S, pa, pb, S.fmt(geom.dist(p0, e)), sc, col)
    elif tool.startswith("SLOT") and len(S.ts.pts) == tools.NEEDED[tool] - 1:
        w = slot_width(S, tool)
        pa = to_px(S, S.cursor)
        if pa:
            draw_label(S, None, pa[0], pa[1] + 22 * sc, "W " + S.fmt(w * 2), sc, False)
    elif tool in ("CIRCLE_CENTER", "ARC_CENTER", "POLYGON_INS", "POLYGON_CIR") and len(S.ts.pts) == 1:
        pa, pb = to_px(S, p0), to_px(S, e)
        if pa and pb and geom.dist(p0, e) > 1e-9:
            lines3d([pa, pb], col, 1.2)
            draw_square(pa, 3 * sc, col)
            draw_label(S, None, (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 + 14 * sc, "R " + S.fmt(geom.dist(p0, e)), sc, False)
    elif tool == "CIRCLE_2PT" and len(S.ts.pts) == 1:
        pa, pb = to_px(S, p0), to_px(S, e)
        if pa and pb and geom.dist(p0, e) > 1e-9:
            _live_line(S, pa, pb, "\u00d8 " + S.fmt(geom.dist(p0, e)), sc, col)
    elif tool in ("RECT_2PT", "RECT_CENTER") and len(S.ts.pts) == 1:
        a = geom.sub(geom.mul(p0, 2), e) if tool == "RECT_CENTER" else p0
        w, h = abs(e[0] - a[0]), abs(e[1] - a[1])
        if w > 1e-9 and h > 1e-9:
            c1, c2, c3 = to_px(S, (a[0], a[1])), to_px(S, (e[0], a[1])), to_px(S, (e[0], e[1]))
            if c1 and c2 and c3:
                draw_label(S, None, (c1[0] + c2[0]) / 2, (c1[1] + c2[1]) / 2 + (-16 if e[1] >= a[1] else 16) * sc, S.fmt(w), sc, False)
                draw_label(S, None, (c2[0] + c3[0]) / 2 + (16 if e[0] >= a[0] else -16) * sc, (c2[1] + c3[1]) / 2, S.fmt(h), sc, False)


def _xform_live(S, tool, p0, e, sc, col):
    """Mover: el recorrido con sus dos catetos (X, Y) y la hipotenusa. Rotar: el pivote, la referencia, la dirección nueva y el ángulo."""
    pa = to_px(S, p0)
    if not pa:
        return
    draw_square(pa, 4 * sc, col)
    if tool == "MOVE":
        pb, corner = to_px(S, e), to_px(S, (e[0], p0[1]))
        if not pb or not corner or geom.dist(p0, e) < 1e-9:
            return
        lines3d([pa, corner], (*col[:3], 0.55), 1.0)
        lines3d([corner, pb], (*col[:3], 0.55), 1.0)
        lines3d([pa, pb], col, 1.3)
        draw_square(pb, 3 * sc, col)
        draw_label(S, None, (pa[0] + corner[0]) / 2, (pa[1] + corner[1]) / 2 + (-16 if e[1] >= p0[1] else 16) * sc, "X " + S.fmt(e[0] - p0[0]), sc, False)
        draw_label(S, None, (corner[0] + pb[0]) / 2 + (16 if e[0] >= p0[0] else -16) * sc * 3, (corner[1] + pb[1]) / 2, "Y " + S.fmt(e[1] - p0[1]), sc, False)
        draw_label(S, None, (pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2 + 18 * sc, S.fmt(geom.dist(p0, e)), sc, False)
        return
    if tool == "SCALE":                                    # Escalar: del pivote al cursor, y el factor
        fac = tools.xform.scale_factor(p0, S.pbox["ref"], S.cursor, S.typed)
        pc = to_px(S, S.cursor)
        if pc:
            lines3d([pa, pc], col, 1.3)
            draw_square(pc, 3 * sc, col)
            draw_label(S, None, (pa[0] + pc[0]) / 2, (pa[1] + pc[1]) / 2 + 18 * sc, "x%.4g" % fac, sc, False)
        return
    ref = S.pbox["ref"]
    ang = tools.xform.rot_angle(p0, ref, S.cursor, S.typed)
    rho = 70 * sc / plane_mod.px_per_unit(S.region, S.rv3d, S.plane, p0)
    pr, pc = to_px(S, geom.polar(p0, rho * 1.3, ref)), to_px(S, geom.polar(p0, rho * 1.3, ref + ang))
    if pr and pc:
        lines3d([pa, pr], (*col[:3], 0.55), 1.0)
        lines3d([pa, pc], col, 1.3)
    arc = [to_px(S, geom.polar(p0, rho, ref + ang * i / 20)) for i in range(21)]
    if all(arc):
        strip(arc, col, 1.2)
        mid = to_px(S, geom.polar(p0, rho * 1.7, ref + ang / 2))
        if mid:
            draw_label(S, None, mid[0], mid[1], "%.1f\u00b0" % math.degrees(ang), sc, False)


def _live_line(S, pa, pb, s, sc, col):
    """Medida mientras dibujas: solo una guía fina y el valor junto al cursor (la cota de verdad se pone con Sketch Dimension)."""
    lines3d([pa, pb], col, 1.0)
    draw_label(S, None, pb[0] + (tw(s, 14 * sc) / 2 + 18 * sc), pb[1] - 16 * sc, s, sc, False)


def _between_arc(S, p0, e, sc, col):
    """Ángulo entre la línea anterior (la que termina en el inicio) y la nueva, con su arco y su valor."""
    ref = S.ts.refdir
    d = geom.sub(e, p0)
    ang = tools.between_angle(S.ts, d)
    if ref is None or ang is None or ang < 1e-4:
        return
    t0 = math.atan2(ref[1], ref[0])
    side = 1.0 if geom.cross(ref, d) >= 0 else -1.0
    rho = 38 * sc / plane_mod.px_per_unit(S.region, S.rv3d, S.plane, p0)
    pts = [to_px(S, geom.polar(p0, rho, t0 + side * ang * i / 16)) for i in range(17)]
    if any(p is None for p in pts):
        return
    strip(pts, col, 1.2)
    pr = to_px(S, geom.polar(p0, rho * 2.1, t0 + side * ang / 2))
    if pr:
        draw_label(S, None, pr[0], pr[1], "%.1f\u00b0" % math.degrees(ang), sc, False)


def draw_curve_highlight(S, sc):
    """Resalta sobre la spline la curva (tramo) elegida en el panel Sketch Options > Curves."""
    eid = getattr(S, "seg_eid", None)
    active = getattr(S, "seg_curve", None)
    sk = S.sketch
    if eid not in S.sel or eid not in sk.ents or sk.ents[eid]["t"] != "S" or active is None:
        return
    counts = sk.spline_counts(eid)
    if not 0 <= active < len(counts):
        return
    pl = sk.spline_poly(eid, closed_loop=True)
    a = sum(counts[:active])
    part = pl[a:a + counts[active] + 1]
    px = [to_px(S, q) for q in part]
    if len(part) > 1 and all(px):
        strip(px, (0.69, 0.38, 0.14, 1.0), 3.0)
