# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Pasos de cada herramienta: cuántos clics necesita, qué valores se pueden teclear y el punto efectivo."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom


NEEDED = {"POINT": 1, "LINE": 2, "LINE_MID": 2, "LINE_TANGENT": 2, "CIRCLE_CENTER": 2,
          "CIRCLE_2PT": 2, "CIRCLE_3PT": 3, "ARC_3PT": 3, "ARC_CENTER": 3, "ARC_TANGENT": 2, "ARC_DYNAMIC": 2,
          "SLOT_C2C": 3, "SLOT_OVERALL": 3, "SLOT_CENTER": 3, "SLOT_ARC3": 4, "SLOT_ARC_CENTER": 4,
          "RECT_2PT": 2, "RECT_CENTER": 2, "RECT_3PT": 3, "RECT_3PT_CENTER": 3, "POLYGON_INS": 2, "POLYGON_CIR": 2, "POLYGON_SIDE": 2, "ELLIPSE": 3, "OFFSET": 2, "TRIM": 1}


SLOT_LINEAR = ("SLOT_C2C", "SLOT_OVERALL", "SLOT_CENTER")
SLOT_ARCS = ("SLOT_ARC3", "SLOT_ARC_CENTER")
SWEEP_TOOLS = ("ARC_CENTER", "SLOT_ARC_CENTER")      # herramientas cuyo barrido sigue al cursor


def _through_from_radius(a, b, cur, r):
    """Punto intermedio de un arco menor entre a y b con el radio r, abombado hacia el lado del cursor."""
    L = geom.dist(a, b)
    if L < 1e-12:
        return cur
    r = max(r, L / 2)
    mid, u = geom.lerp(a, b, 0.5), geom.unit(geom.sub(b, a))
    n = geom.perp(u)
    side = 1.0 if geom.dot(geom.sub(cur, mid), n) >= 0 else -1.0
    return geom.add(mid, geom.mul(n, side * (r - math.sqrt(max(r * r - L * L / 4, 0.0)))))


def fields(tool, st):
    """Campos que se pueden teclear en el paso actual de la herramienta."""
    if tool in ("ARC_CENTER", "SLOT_ARC_CENTER") and len(st.pts) == 2:
        return ["sweep"]
    if tool in SLOT_LINEAR and len(st.pts) == 2 or tool in SLOT_ARCS and len(st.pts) == NEEDED[tool] - 1:
        return ["width"]
    if tool in SLOT_LINEAR + ("SLOT_ARC_CENTER",) and len(st.pts) == 1:
        return ["length", "angle"] if tool != "SLOT_ARC_CENTER" else ["radius", "angle"]
    if tool == "SLOT_ARC3" and len(st.pts) == 1:
        return ["length", "angle"]
    if tool == "ARC_3PT" and len(st.pts) == 2:
        return ["radius"]
    if len(st.pts) != 1:
        return []
    if tool == "MOVE":
        return ["dx", "dy"]
    if tool == "ROTATE":
        return ["angle"]
    if tool == "SCALE":
        return ["factor"]
    if tool in ("LINE", "LINE_MID", "ARC_3PT", "POLYGON_SIDE"):
        return ["length", "angle"]
    if tool == "OFFSET":
        return ["distance"]
    if tool == "ARC_CENTER":
        return ["radius", "angle"]
    if tool in ("CIRCLE_CENTER", "POLYGON_INS", "POLYGON_CIR"):
        return ["radius"]
    if tool in ("RECT_2PT", "RECT_CENTER"):
        return ["width", "height"]
    return []


def effective(st, tool, cur, typed):
    """Punto real tras aplicar los valores tecleados (el resto sigue al cursor)."""
    if not typed or not st.pts:
        return cur
    p0 = st.pts[0]
    d = geom.sub(cur, p0)
    ang = math.atan2(d[1], d[0])
    if tool == "MOVE":
        return (p0[0] + typed.get("dx", d[0]), p0[1] + typed.get("dy", d[1]))
    if tool in SLOT_LINEAR and len(st.pts) == 2 and "width" in typed:        # anchura tecleada
        a, b = st.pts[0], st.pts[1]
        u = geom.unit(geom.sub(b, a))
        side = 1.0 if geom.cross(u, geom.sub(cur, a)) >= 0 else -1.0
        return geom.add(geom.lerp(a, b, 0.5), geom.mul(geom.perp(u), side * typed["width"]))
    if tool in SLOT_ARCS and len(st.pts) == NEEDED[tool] - 1:
        if "width" not in typed:
            return cur
        c, r = _slot_arc_circle(tool, st)
        return geom.polar(c, r + typed["width"], geom.angle_of(c, cur)) if c else cur
    if tool in SLOT_ARCS and len(st.pts) == 2 and tool == "SLOT_ARC_CENTER":
        return cur
    if tool in SLOT_LINEAR + ("SLOT_ARC3",):
        return geom.polar(p0, typed.get("length", geom.length(d)), typed.get("angle", ang))
    if tool == "SLOT_ARC_CENTER":
        return geom.polar(p0, typed.get("radius", geom.length(d)), typed.get("angle", ang))
    if tool == "ARC_3PT" and len(st.pts) == 2:              # tercer punto a partir del radio tecleado
        return _through_from_radius(st.pts[0], st.pts[1], cur, typed["radius"]) if "radius" in typed else cur
    if tool in ("LINE", "LINE_MID", "ARC_3PT", "POLYGON_SIDE"):
        if tool == "LINE" and st.refdir is not None and "angle" in typed:     # ángulo entre la línea anterior y la nueva
            base = math.atan2(st.refdir[1], st.refdir[0])
            side = 1.0 if geom.cross(st.refdir, d) >= 0 else -1.0
            ang = base + side * typed["angle"]
            return geom.polar(p0, typed.get("length", geom.length(d)), ang)
        return geom.polar(p0, typed.get("length", geom.length(d)), typed.get("angle", ang))
    if tool == "ARC_CENTER":
        return geom.polar(p0, typed.get("radius", geom.length(d)), typed.get("angle", ang))
    if tool in ("CIRCLE_CENTER", "POLYGON_INS", "POLYGON_CIR"):
        return geom.polar(p0, typed.get("radius", geom.length(d)), ang)
    if tool in ("RECT_2PT", "RECT_CENTER"):
        k = 0.5 if tool == "RECT_CENTER" else 1.0
        w, h = typed.get("width", abs(d[0]) / k) * k, typed.get("height", abs(d[1]) / k) * k
        return (p0[0] + (1 if d[0] >= 0 else -1) * w, p0[1] + (1 if d[1] >= 0 else -1) * h)
    return cur


def between_angle(st, d):
    """Ángulo (0..π) entre la línea en la que empieza la nueva y la dirección d, o None si no empieza en una línea."""
    if st.refdir is None or geom.length(d) < 1e-12:
        return None
    u = geom.unit(d)
    return math.atan2(abs(geom.cross(st.refdir, u)), geom.dot(st.refdir, u))


def _slot_arc_circle(tool, st):
    """Centro y radio de la línea de centro de una ranura curva ya definida por sus clics."""
    if tool == "SLOT_ARC3":
        res = geom.arc_3pts(st.pts[0], st.pts[2], st.pts[1])
        return (res[0], res[1]) if res else (None, 0.0)
    return st.pts[0], geom.dist(st.pts[0], st.pts[1])
