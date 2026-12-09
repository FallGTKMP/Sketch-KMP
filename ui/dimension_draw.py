# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Cotas al estilo CAD (longitud, radio, ángulo) y símbolos de restricciones."""

from __future__ import annotations

import math

from .gpu_draw import box, draw_arrow, draw_square, lines3d, strip, text, tw, unit_vec
from .theme import TXT

DIMBLUE = (0.35, 0.6, 1.0, 0.95)                      # las cotas van en azul
DIMTXT = (0.62, 0.8, 1.0, 1.0)
from ..core import geometry_2d as geom
from ..core import plane as plane_mod


def to_px(S, p2):
    return plane_mod.to_pixel(S.region, S.rv3d, S.plane, p2)


def draw_label(S, idx, cx, cy, s, sc, editing, color=DIMTXT):
    """Cuadro con el valor de una cota (se puede clicar para editarla)."""
    w = tw(s, 14 * sc) + 10 * sc
    rect = (cx - w / 2, cy - 10 * sc, cx + w / 2, cy + 10 * sc)
    box(rect, (0.9, 0.4, 0.05, 0.95) if editing else (0.1, 0.12, 0.18, 0.85), None, 4 * sc)
    text(rect[0] + 5 * sc, rect[1] + 4 * sc, s, 14 * sc, color)
    if idx is not None:
        S.label_rects.append((idx, rect))


def dim_linear(S, idx, a, b, s, sc, editing, col=DIMBLUE, off=38, user=None):
    """Cota paralela con líneas de extensión y flechas; el texto interrumpe la línea."""
    ux, uy, L = unit_vec(a, b)
    n = (-uy, ux)
    off = off * sc if user is None else user              # user: distancia en píxeles puesta al arrastrar la cota
    sg = 1.0 if off >= 0 else -1.0
    a2, b2 = (a[0] + n[0] * off, a[1] + n[1] * off), (b[0] + n[0] * off, b[1] + n[1] * off)
    lines3d([(a[0] + n[0] * 4 * sc * sg, a[1] + n[1] * 4 * sc * sg), (a2[0] + n[0] * 8 * sc * sg, a2[1] + n[1] * 8 * sc * sg),
             (b[0] + n[0] * 4 * sc * sg, b[1] + n[1] * 4 * sc * sg), (b2[0] + n[0] * 8 * sc * sg, b2[1] + n[1] * 8 * sc * sg)], col, 1.0)
    mid = ((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2)
    gap = min(L / 2, (tw(s, 14 * sc) / 2 + 6 * sc) * max(abs(ux), 0.35) + 4 * sc)
    lines3d([a2, (mid[0] - ux * gap, mid[1] - uy * gap), (mid[0] + ux * gap, mid[1] + uy * gap), b2], col, 1.0)
    draw_arrow(a2, (-ux, -uy), 9 * sc, col)
    draw_arrow(b2, (ux, uy), 9 * sc, col)
    draw_label(S, idx, mid[0], mid[1], s, sc, editing)


def dim_ortho(S, idx, pa, pb, qa, qb, s, sc, editing, col=DIMBLUE):
    """Cota horizontal o vertical: líneas de extensión desde los puntos pa/pb hasta la línea de cota qa-qb."""
    for p, q in ((pa, qa), (pb, qb)):
        ux, uy, L = unit_vec(p, q)
        lines3d([(p[0] + ux * 4 * sc, p[1] + uy * 4 * sc), (q[0] + ux * 7 * sc, q[1] + uy * 7 * sc)], col, 1.0)
    ux, uy, L = unit_vec(qa, qb)
    mid = ((qa[0] + qb[0]) / 2, (qa[1] + qb[1]) / 2)
    gap = min(L / 2, (tw(s, 14 * sc) / 2 + 6 * sc) * max(abs(ux), 0.35) + 4 * sc)
    lines3d([qa, (mid[0] - ux * gap, mid[1] - uy * gap), (mid[0] + ux * gap, mid[1] + uy * gap), qb], col, 1.0)
    draw_arrow(qa, (-ux, -uy), 9 * sc, col)
    draw_arrow(qb, (ux, uy), 9 * sc, col)
    draw_label(S, idx, mid[0], mid[1], s, sc, editing)


def draw_dim(S, i, c, sc, editing=False):
    """Dibuja una cota (la ya puesta o la que se está colocando). i = índice en sk.cons o None."""
    sk, k = S.sketch, c["k"]
    txt = dim_text(S, c)
    o = c.get("o")
    if k in ("LENGTH", "DISTANCE", "CHAMFER_C"):
        pa, pb = (sk.line_ends(c["r"][0]) if k in ("LENGTH", "CHAMFER_C") else (sk.ref_pos(c["r"][0]), sk.ref_pos(c["r"][1])))
        a, b = to_px(S, pa), to_px(S, pb)
        if a and b:
            user = None if o is None else o * plane_mod.px_per_unit(S.region, S.rv3d, S.plane, pa)
            dim_linear(S, i, a, b, txt, sc, editing, user=user)
    elif k == "SPLINE_LEN":
        from ..core import spline as spl
        mid = spl.resample(sk.spline_poly(c["r"][0], closed_loop=True), 3)[1]
        o = o or [0.0, 0.0]
        p, q = to_px(S, mid), to_px(S, (mid[0] + o[0], mid[1] + o[1]))
        if p and q:
            lines3d([p, q], DIMBLUE, 1.0)
            draw_square(p, 3 * sc, DIMBLUE)
            draw_label(S, i, q[0], q[1] + (10 * sc if o == [0.0, 0.0] else 0), txt, sc, editing)
    elif k in ("ELLIPSE_A", "ELLIPSE_B"):
        pa, pb = sk.ellipse_axis(c["r"][0], k[-1])
        a, b = to_px(S, pa), to_px(S, pb)
        if a and b:
            user = None if o is None else o * plane_mod.px_per_unit(S.region, S.rv3d, S.plane, pa)
            dim_linear(S, i, a, b, txt, sc, editing, user=user)
    elif k in ("DISTX", "DISTY"):
        pa, pb = sk.ref_pos(c["r"][0]), sk.ref_pos(c["r"][1])
        off = 0.0 if o is None else o
        if k == "DISTX":
            qa, qb = (pa[0], pa[1] + off), (pb[0], pa[1] + off)
        else:
            qa, qb = (pa[0] + off, pa[1]), (pa[0] + off, pb[1])
        a, b, qa_, qb_ = to_px(S, pa), to_px(S, pb), to_px(S, qa), to_px(S, qb)
        if a and b and qa_ and qb_:
            dim_ortho(S, i, a, b, qa_, qb_, txt, sc, editing)
    elif k in ("RADIUS", "DIAMETER", "FILLET_C"):
        cen, rad = sk.center_radius(c["r"][0])
        ang = math.atan2(o[1], o[0]) if o and (o[0] or o[1]) else 0.7
        p, q = to_px(S, cen), to_px(S, geom.polar(cen, rad, ang))
        far = to_px(S, (cen[0] + o[0], cen[1] + o[1])) if o else None
        if p and q:
            dim_radius(S, i, p, q, txt, sc, editing, end=far)
    elif k == "ANGLE":
        dim_angle(S, i, c, sk, sc, editing)
    elif k in ("ARC_LEN", "ARC_ANGLE"):
        dim_arc(S, i, c, sk, sc, editing, txt)
    elif k == "LINE_DIST":
        a1, b1 = sk.line_ends(c["r"][0])
        p, q = sk.line_ends(c["r"][1])
        m = geom.lerp(p, q, 0.5)
        foot = geom.lerp(a1, b1, geom.seg_param(m, a1, b1))
        a, b = to_px(S, foot), to_px(S, m)
        if a and b:
            dim_linear(S, i, a, b, txt, sc, editing, off=0)
    elif k == "OFFSET_C":
        from ..core import offset_link
        pq = offset_link.marker(sk, c)
        if pq:
            a, b = to_px(S, pq[0]), to_px(S, pq[1])
            if a and b:
                dim_linear(S, i, a, b, txt, sc, editing, off=0)


def dim_arc(S, idx, c, sk, sc, editing, txt):
    """Largo o ángulo de un arco: un arco paralelo (por fuera) con flechas en sus extremos y el valor en el medio."""
    e = sk.ents[c["r"][0]]
    cen = tuple(sk.pts[e["c"]])
    sp = geom.span(e["a0"], e["a1"])
    ppu = plane_mod.px_per_unit(S.region, S.rv3d, S.plane, cen)
    rho = e["r"] + (c.get("o") if isinstance(c.get("o"), (int, float)) else 24 * sc / max(ppu, 1e-12))
    pts = [to_px(S, geom.polar(cen, rho, e["a0"] + sp * j / 24)) for j in range(25)]
    if any(p is None for p in pts):
        return
    col = DIMBLUE
    for a in (e["a0"], e["a1"]):                          # líneas de extensión desde los extremos del arco
        p, q = to_px(S, geom.polar(cen, e["r"], a)), to_px(S, geom.polar(cen, rho, a))
        if p and q:
            lines3d([p, q], col, 1.0)
    strip(pts, col, 1.0)
    for tip, nb in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        ux, uy, _l = unit_vec(nb, tip)
        draw_arrow(tip, (ux, uy), 9 * sc, col)
    m = pts[12]
    draw_label(S, idx, m[0], m[1], txt, sc, editing)


def dim_radius(S, idx, c, p, s, sc, editing, end=None):
    """Cota de radio con su línea guía (end: dónde acaba si el usuario la arrastró)."""
    ux, uy, _l = unit_vec(c, p)
    col = DIMBLUE
    if end is None:
        end = (p[0] + ux * 70 * sc, p[1] + uy * 70 * sc)
    else:
        ux, uy, _l = unit_vec(p, end)
    lines3d([c, end], col, 1.0)
    draw_arrow(p, (ux, uy), 10 * sc, col)
    draw_square(c, 3 * sc, col)
    draw_label(S, idx, end[0] + (tw(s, 14 * sc) / 2 + 8 * sc) * (1 if ux >= 0 else -1), end[1] + 6 * sc, s, sc, editing)


def dim_angle(S, idx, c, sk, sc, editing):
    """Cota de ángulo con arco y flechas."""
    f = c.get("f", [1, 1])
    a1, b1 = sk.line_ends(c["r"][0])
    a2, b2 = sk.line_ends(c["r"][1])
    d1 = geom.mul(geom.sub(b1, a1), f[0])
    d2 = geom.mul(geom.sub(b2, a2), f[1])
    vert = a1 if f[0] == 1 else b1
    t1 = math.atan2(d1[1], d1[0])
    sweep = c["v"]
    ppu = plane_mod.px_per_unit(S.region, S.rv3d, S.plane, vert)
    rho = c.get("o", 70 * sc / ppu)                    # 'o': radio del arco puesto al arrastrar la cota
    pts = [to_px(S, geom.polar(vert, rho, t1 + sweep * i / 16)) for i in range(17)]
    if any(p is None for p in pts):
        return
    col = DIMBLUE
    strip(pts, col, 1.0)
    for tip, nb in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        ux, uy, _l = unit_vec(nb, tip)
        draw_arrow(tip, (ux, uy), 9 * sc, col)
    m = to_px(S, geom.polar(vert, rho * 1.0, t1 + sweep / 2))
    if m:
        draw_label(S, idx, m[0], m[1], "%.1f\u00b0" % abs(math.degrees(sweep)), sc, editing)


def dim_text(S, c):
    from ..core import dim_mode
    if c["k"] == "ARC_ANGLE":
        return "\u2220%.1f\u00b0" % math.degrees(c["v"])
    txt = {"FILLET_C": "R", "CHAMFER_C": "C ", "ARC_LEN": "\u2312 ", "OFFSET_C": "\u2225 "}.get(c["k"]) or dim_mode.prefix(c)
    v = dim_mode.shown(c) if dim_mode.letters(c) else c["v"]
    txt += S.fmt(v)
    return txt + (" (%d)" % len(c["r"]) if c["k"] == "FILLET_C" and len(c["r"]) > 1 else "")


def glyph_pos(sk, c):
    """Dónde dibujar el símbolo de una restricción."""
    ref = c["r"][0]
    try:
        if ref in sk.pts or "." in ref:
            return sk.ref_pos(ref)
        e = sk.ents[ref]
        if c["k"] == "TANGENT" and "S" in (e["t"], sk.ents[c["r"][1]]["t"]):     # tangencia con spline: el símbolo va en el punto de contacto
            from ..core import spline_tan
            sp, ot = (ref, c["r"][1]) if e["t"] == "S" else (c["r"][1], ref)
            q = spline_tan.contact(sk, sp, ot, 0.05 * max(1.0, sk.extent()))
            if q is not None:
                return q
        if c["k"] == "TANGENT" and e["t"] == "E" and sk.ents[c["r"][1]]["t"] == "E":      # elipse-elipse: en el punto de contacto
            from ..core import ellipse_tan
            return ellipse_tan.contact(sk, ref, c["r"][1], c.get("m", "ext"))
        if e["t"] == "S":
            pl = sk.spline_poly(ref)
            return tuple(pl[len(pl) // 2])
        if e["t"] == "L":
            return geom.lerp(*sk.line_ends(ref), 0.5)
        if e["t"] == "E":
            return geom.ellipse_at(tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"], 2.3)
        cen, rad = sk.center_radius(ref)
        return geom.polar(cen, rad, 2.3)
    except KeyError:
        return None
