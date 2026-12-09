# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Colocar una cota con el cursor: horizontal, vertical o alineada según dónde pongas el ratón (como en SolidCraft)."""

from __future__ import annotations

import math

from ...core import geometry_2d as geom
from ...core import plane as plane_mod


def _ends(sk, first, second):
    """Referencias y posiciones de los dos extremos que se acotan, y la línea si se eligió una."""
    if first[0] == "line":
        e = sk.ents[first[1]]
        return e["a"], e["b"], sk.pts[e["a"]], sk.pts[e["b"]], first[1]
    return first[1], second[1], sk.ref_pos(first[1]), sk.ref_pos(second[1]), None


def orientation(a, b, c):
    """'H', 'V' o 'A' (alineada) según la posición c del cursor respecto a los puntos a y b."""
    in_x = min(a[0], b[0]) <= c[0] <= max(a[0], b[0])
    in_y = min(a[1], b[1]) <= c[1] <= max(a[1], b[1])
    if in_x and not in_y:
        return "H"
    if in_y and not in_x:
        return "V"
    return "A"


def build(S, place, raw):
    """La cota (dict de restricción) que saldría con el cursor en raw (2D del plano); None si no se puede."""
    sk, first, second = S.sketch, place["first"], place["second"]
    dt = S.subs.get("DIMENSION", "DIM_SMART")
    if first[0] in ("arclen", "arcang"):                  # largo / ángulo de un arco
        e = sk.ents[first[1]]
        cen, rad = sk.center_radius(first[1])
        sp = geom.span(e["a0"], e["a1"])
        if first[0] == "arclen":
            return {"k": "ARC_LEN", "r": [first[1]], "v": rad * sp, "o": geom.dist(raw, cen) - rad}
        return {"k": "ARC_ANGLE", "r": [first[1]], "v": sp, "o": geom.dist(raw, cen) - rad}
    if first[0] == "circle":
        cen, rad = sk.center_radius(first[1])
        if dt == "DIM_DIAMETER":
            return {"k": "DIAMETER", "r": [first[1]], "v": 2 * rad, "o": [raw[0] - cen[0], raw[1] - cen[1]]}
        return {"k": "RADIUS", "r": [first[1]], "v": rad, "o": [raw[0] - cen[0], raw[1] - cen[1]]}
    if first[0] == "spline":
        from ...core import spline as spl
        pl = sk.spline_poly(first[1], closed_loop=True)
        mid = spl.resample(pl, 3)[1]
        c = {"k": "SPLINE_LEN", "r": [first[1]], "v": spl.poly_len(pl), "o": [raw[0] - mid[0], raw[1] - mid[1]]}
        if dt in ("DIM_RADIUS", "DIM_DIAMETER"):
            c["m"] = "R" if dt == "DIM_RADIUS" else "D"
        return c
    if first[0] == "ellipse":
        which = first[2] if len(first) > 2 else "A"
        pa, pb = sk.ellipse_axis(first[1], which)
        a, b = plane_mod.to_pixel(S.region, S.rv3d, S.plane, pa), plane_mod.to_pixel(S.region, S.rv3d, S.plane, pb)
        c = {"k": "ELLIPSE_" + which, "r": [first[1]], "v": geom.dist(pa, pb)}
        if dt == "DIM_RADIUS":
            c["m"] = "R"
        if a and b:
            L = max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-9)
            n = (-(b[1] - a[1]) / L, (b[0] - a[0]) / L)
            m = S.mouse
            c["o"] = ((m[0] - a[0]) * n[0] + (m[1] - a[1]) * n[1]) / plane_mod.px_per_unit(S.region, S.rv3d, S.plane, pa)
        return c
    ra, rb, pa, pb, line = _ends(sk, first, second)
    if geom.dist(pa, pb) < 1e-9:
        return None
    ori = {"DIM_HORIZONTAL": "H", "DIM_VERTICAL": "V", "DIM_ALIGNED": "A"}.get(dt) or orientation(pa, pb, raw)
    if ori == "H" and abs(pb[0] - pa[0]) > 1e-9:
        return {"k": "DISTX", "r": [ra, rb], "v": abs(pb[0] - pa[0]), "s": 1.0 if pb[0] >= pa[0] else -1.0, "o": raw[1] - pa[1]}
    if ori == "V" and abs(pb[1] - pa[1]) > 1e-9:
        return {"k": "DISTY", "r": [ra, rb], "v": abs(pb[1] - pa[1]), "s": 1.0 if pb[1] >= pa[1] else -1.0, "o": raw[0] - pa[0]}
    a, b = plane_mod.to_pixel(S.region, S.rv3d, S.plane, pa), plane_mod.to_pixel(S.region, S.rv3d, S.plane, pb)
    off = None
    if a and b:                                         # desplazamiento perpendicular en píxeles → unidades
        L = max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-9)
        n = (-(b[1] - a[1]) / L, (b[0] - a[0]) / L)
        m = S.mouse
        off = ((m[0] - a[0]) * n[0] + (m[1] - a[1]) * n[1]) / plane_mod.px_per_unit(S.region, S.rv3d, S.plane, pa)
    c = {"k": "LENGTH", "r": [line], "v": geom.dist(pa, pb)} if line else {"k": "DISTANCE", "r": [ra, rb], "v": geom.dist(pa, pb)}
    if off is not None:
        c["o"] = off
    return c


def update(S, m):
    """El ratón se mueve mientras se coloca la cota."""
    pl = S.dim_place
    raw = plane_mod.mouse_to_plane(S.region, S.rv3d, m, S.plane)
    if pl and raw:
        try:
            pl["c"] = build(S, pl, raw)
        except KeyError:
            pl["c"] = None
