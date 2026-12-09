# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Mover una cota arrastrando su cuadro (un clic sin arrastrar la sigue editando)."""

from __future__ import annotations

import math

from ...core import geometry_2d as geom
from ...core import plane as plane_mod


def start(S, idx, m, shift=False):
    """Pulsa sobre el cuadro de la cota idx: todavía no se sabe si es clic o arrastre.
    Con Select Dimensions, además, la cota queda elegida (Shift suma o quita)."""
    was = idx in S.sel_cons
    if S.tool == 'SELECT_DIMS':
        S.sel_cons = (S.sel_cons ^ {idx}) if shift else {idx}
    S.dimdrag = {"i": idx, "m0": m, "moved": False, "was": was and not shift}


def move(S, m):
    """Arrastra: la cota se coloca donde el cursor la lleva (se guarda en la propia restricción, clave 'o')."""
    d = S.dimdrag
    if not d["moved"]:
        if math.hypot(m[0] - d["m0"][0], m[1] - d["m0"][1]) < 5:
            return
        d["moved"] = True
        S.push()                                       # para deshacer con Ctrl+Z
    sk, c = S.sketch, S.sketch.cons[d["i"]]
    k, to_px = c["k"], lambda p: plane_mod.to_pixel(S.region, S.rv3d, S.plane, p)
    raw = plane_mod.mouse_to_plane(S.region, S.rv3d, m, S.plane)
    try:
        if k in ("LENGTH", "DISTANCE", "CHAMFER_C"):
            pa, pb = ((sk.line_ends(c["r"][0])) if k in ("LENGTH", "CHAMFER_C") else (sk.ref_pos(c["r"][0]), sk.ref_pos(c["r"][1])))
            a, b = to_px(pa), to_px(pb)
            if a and b:
                L = max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-9)
                n = (-(b[1] - a[1]) / L, (b[0] - a[0]) / L)
                ppu = plane_mod.px_per_unit(S.region, S.rv3d, S.plane, pa)
                c["o"] = ((m[0] - a[0]) * n[0] + (m[1] - a[1]) * n[1]) / ppu
        elif k == "SPLINE_LEN" and raw:
            from ...core import spline as spl
            mid = spl.resample(sk.spline_poly(c["r"][0], closed_loop=True), 3)[1]
            c["o"] = [raw[0] - mid[0], raw[1] - mid[1]]
        elif k in ("ELLIPSE_A", "ELLIPSE_B"):
            pa, pb = sk.ellipse_axis(c["r"][0], k[-1])
            a, b = to_px(pa), to_px(pb)
            if a and b:
                L = max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-9)
                n = (-(b[1] - a[1]) / L, (b[0] - a[0]) / L)
                c["o"] = ((m[0] - a[0]) * n[0] + (m[1] - a[1]) * n[1]) / plane_mod.px_per_unit(S.region, S.rv3d, S.plane, pa)
        elif k in ("DISTX", "DISTY") and raw:
            pa = sk.ref_pos(c["r"][0])
            c["o"] = raw[1] - pa[1] if k == "DISTX" else raw[0] - pa[0]
        elif k in ("RADIUS", "DIAMETER", "FILLET_C") and raw:
            cen, _r = sk.center_radius(c["r"][0])
            c["o"] = [raw[0] - cen[0], raw[1] - cen[1]]
        elif k in ("ARC_LEN", "ARC_ANGLE") and raw:       # arco de la cota: más lejos o más cerca del arco
            cen, rad = sk.center_radius(c["r"][0])
            c["o"] = geom.dist(raw, cen) - rad
        elif k == "ANGLE" and raw:
            a1, b1 = sk.line_ends(c["r"][0])
            vert = a1 if c.get("f", [1, 1])[0] == 1 else b1
            c["o"] = max(geom.dist(raw, vert), 1e-9)
    except KeyError:
        return
    S.rev += 1


def end(S):
    """Suelta. Si no se movió, es un clic: abre la cota para escribir su valor."""
    d, S.dimdrag = S.dimdrag, None
    if d and not d["moved"] and d["i"] < len(S.sketch.cons):
        if S.tool == 'SELECT_DIMS' and not d["was"]:       # primer clic: solo elige; otro clic encima: escribe el valor
            return
        S.edit_dim, S.field, S.buf = d["i"], 0, ""
