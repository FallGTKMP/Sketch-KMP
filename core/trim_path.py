# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Trim por trazo: arrastras una línea y se recortan de una vez todos los trozos que cruza."""

from __future__ import annotations

from .trim import trim
from .trim_cuts import angle_cuts, dedupe, line_cuts
from . import geometry_2d as geom


def pieces(sk, eid):
    """Trozos en que las intersecciones dividen una entidad: [{'mid': punto, 'poly': puntos}]."""
    e = sk.ents[eid]
    out = []
    if e["t"] == "L":
        a, b = sk.line_ends(eid)
        cuts = [0.0] + line_cuts(sk, eid) + [1.0]
        for lo, hi in zip(cuts, cuts[1:]):
            out.append({"mid": geom.lerp(a, b, (lo + hi) / 2), "poly": [geom.lerp(a, b, lo), geom.lerp(a, b, hi)]})
        return out
    if e["t"] == "E":
        from .trim_ellipse import ellipse_pieces
        return ellipse_pieces(sk, eid)
    if e["t"] == "S":
        from .trim_spline import pieces as spline_pieces
        return spline_pieces(sk, eid)
    if e["t"] not in ("C", "A"):
        return out
    cen, rad = sk.center_radius(eid)
    cuts = angle_cuts(sk, eid)
    if e["t"] == "C":
        if len(cuts) < 2:
            return [{"mid": geom.polar(cen, rad, 0.0), "poly": geom.circle_points(cen, rad, 48) + [geom.polar(cen, rad, 0.0)]}]
        spans = [(cuts[i], cuts[(i + 1) % len(cuts)]) for i in range(len(cuts))] if len(cuts) > 1 else []
    else:
        a0, sp = e["a0"], geom.span(e["a0"], e["a1"])
        rel = [0.0] + dedupe([(t - a0) % geom.TAU for t in cuts if 1e-9 < (t - a0) % geom.TAU < sp - 1e-9], 1e-9) + [sp]
        spans = [(a0 + lo, a0 + hi) for lo, hi in zip(rel, rel[1:])]
    for lo, hi in spans:
        out.append({"mid": geom.polar(cen, rad, lo + geom.span(lo, hi) / 2), "poly": geom.arc_points(cen, rad, lo, hi, 48)})
    return out


def _seg_cross(a, b, c, d):
    r = geom.line_line(a, b, c, d)
    return bool(r) and 0 <= r[0] <= 1 and 0 <= r[1] <= 1


def pieces_hit_by(sk, path):
    """Trozos que cruza un trazo (lista de puntos). Un solo punto elige el trozo bajo él."""
    hit = []
    for eid, e in sk.ents.items():
        if e["t"] not in ("L", "C", "A", "E", "S"):
            continue
        for pc in pieces(sk, eid):
            poly = pc["poly"]
            for i in range(len(path) - 1):
                if any(_seg_cross(path[i], path[i + 1], poly[j], poly[j + 1]) for j in range(len(poly) - 1)):
                    hit.append(pc)
                    break
    return hit


def trim_path(sk, path):
    """Recorta de una vez todos los trozos que cruza el trazo. Devuelve cuántos se quitaron."""
    mids = [pc["mid"] for pc in pieces_hit_by(sk, path)] if len(path) > 1 else []
    tol = 1e-6 * max(sk.extent(), 1.0)
    n = 0
    for mid in mids:
        eid = sk.nearest(mid, tol, ("L", "C", "A", "E", "S"))
        if not eid:                                       # elipses y splines se miden con su curva muestreada: algo más de margen
            eid = sk.nearest(mid, 2e-3 * max(sk.extent(), 1.0), ("E", "S"))
        if eid and trim(sk, eid, mid):
            n += 1
    return n
