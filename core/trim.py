# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Trim, paso 2: recorta una línea, círculo o arco conservando centro, radio y relaciones."""

from __future__ import annotations

from .trim_cuts import angle_cuts, dedupe, line_cuts
from . import geometry_2d as geom


GEOM_KEEP = {"HORIZONTAL", "VERTICAL", "PARALLEL", "PERPENDICULAR", "TANGENT",
             "ONCIRCLE", "ONLINE", "CONCENTRIC", "EQUAL", "COINCIDENT"}


DIM_FIRST = {"RADIUS", "DIAMETER", "ELLIPSE_A", "ELLIPSE_B"}


def _retarget(sk, old, pieces, ends=None):
    """Reasigna las restricciones del elemento recortado a sus piezas nuevas."""
    out = []
    for c in sk.cons:
        if old not in [r.partition(".")[0] for r in c["r"]]:
            out.append(c)
            continue
        if c["k"] in DIM_FIRST:
            targets = [pieces[0]]
        elif c["k"] in GEOM_KEEP:
            targets = list(pieces)
        else:
            continue
        for tgt in targets:
            refs, ok = [], True
            for r in c["r"]:
                base, _, w = r.partition(".")
                if base != old:
                    refs.append(r)
                elif w:
                    m = (ends or {}).get(w)
                    if not m or m[0] != tgt:
                        ok = False
                        break
                    refs.append(m[1])
                else:
                    refs.append(tgt)
            if ok:
                d = dict(c)
                d["r"] = refs
                out.append(d)
    sk.cons = out


def attach(sk, ref, pos, skip, prefer=None):
    """El extremo nuevo 'ref' (en pos) queda pegado a la(s) curva(s) que lo cortaron: así sigue al mover lo que cortó.
    Si el corte cayó justo en un punto que ya existía, ya está unido y no hace falta nada.
    prefer: la curva que se sabe que cortó (se pega a ella aunque la medida no sea exacta)."""
    tol = 1e-6 * max(1.0, sk.extent())
    tol_s = 2e-3 * max(1.0, sk.extent())                  # una spline es una curva muestreada: se mide con más margen
    n = 0
    order = ([prefer] if prefer in sk.ents else []) + [o for o in sk.ents if o != prefer]
    for oid in order:
        o = sk.ents[oid]
        if oid in skip or o["t"] not in ("L", "C", "A", "E", "S"):
            continue
        if oid != prefer and sk.dist_to(oid, pos) > (tol_s if o["t"] == "S" else tol):
            continue
        if any(geom.dist(tuple(sk.pts[q]), pos) <= tol for q in sk.ent_points(oid) if q in sk.pts and q != ref):
            if ref in sk.pts:
                return n                                     # justo en un vértice de la otra: se une con Coincident
        kind = "ONLINE" if o["t"] in ("L", "S") else "ONCIRCLE"
        if not any(c["k"] == kind and c["r"] == [ref, oid] for c in sk.cons):
            sk.cons.append({"k": kind, "r": [ref, oid]})
        n += 1
        if n >= 2:
            break
    return n


def _lock_radius(sk, eid, rad):
    """Un círculo/arco recortado conserva su radio: si no tenía dimensión de radio, se le crea una."""
    if not any(c["k"] in DIM_FIRST and c["r"][0] == eid for c in sk.cons):
        sk.cons.append({"k": "RADIUS", "r": [eid], "v": rad, "auto": True})


def _trim_line(sk, eid, click):
    """Recorta una línea en el trozo señalado."""
    e = sk.ents[eid]
    a, b = sk.line_ends(eid)
    cuts = line_cuts(sk, eid)
    tc = geom.seg_param(click, a, b)
    lo = max([0.0] + [t for t in cuts if t <= tc])
    hi = min([1.0] + [t for t in cuts if t >= tc])
    if not cuts:
        sk.delete_entity(eid)
        return "Line removed"
    pieces, joins = [], []
    pa, pb = e["a"], e["b"]
    if lo > 1e-9:
        before = set(sk.pts)
        q = sk.connect(geom.lerp(a, b, lo))
        pieces.append(sk.add_line_ids(pa, q))
        if q not in before:
            joins.append((q, geom.lerp(a, b, lo)))
    if hi < 1 - 1e-9:
        before = set(sk.pts)
        q = sk.connect(geom.lerp(a, b, hi))
        pieces.append(sk.add_line_ids(q, pb))
        if q not in before:
            joins.append((q, geom.lerp(a, b, hi)))
    if pieces:
        _retarget(sk, eid, pieces)
    for q, pos in joins:                                  # los extremos nuevos quedan sobre lo que cortó
        attach(sk, q, pos, set(pieces) | {eid})
    del sk.ents[eid]
    sk.gc()
    return "Line trimmed"


def _trim_round(sk, eid, click):
    """Recorta un círculo o arco; un círculo pasa a ser un arco con el mismo centro y radio."""
    e = sk.ents[eid]
    cen, rad = sk.center_radius(eid)
    cuts = angle_cuts(sk, eid)
    ac = geom.angle_of(cen, click) % geom.TAU
    if e["t"] == "C":
        if len(cuts) == 0:
            sk.delete_entity(eid)
            return "Circle removed"
        if len(cuts) == 1:                               # un solo punto de contacto: no queda tramo que conservar
            sk.delete_entity(eid)
            return "Circle removed (it only touched at one point)"
        prev = max([t for t in cuts if t <= ac] or [cuts[-1]])
        nxt = min([t for t in cuts if t > ac] or [cuts[0]])
        new = sk.add_arc_ids(e["c"], rad, nxt, prev)
        if "n" in e:
            sk.ents[new]["n"] = e["n"]
        _retarget(sk, eid, [new])
        _lock_radius(sk, new, rad)
        attach(sk, new + ".s", geom.polar(cen, rad, nxt), {new, eid})
        attach(sk, new + ".e", geom.polar(cen, rad, prev), {new, eid})
        del sk.ents[eid]
        sk.gc()
        return "Circle trimmed (center and radius kept)"
    a0, a1 = e["a0"], e["a1"]
    sp = geom.span(a0, a1)
    rel = dedupe([(t - a0) % geom.TAU for t in cuts if 1e-9 < (t - a0) % geom.TAU < sp - 1e-9], 1e-9)
    sc = (ac - a0) % geom.TAU
    if not rel:
        sk.delete_entity(eid)
        return "Arc removed"
    lo = max([0.0] + [t for t in rel if t <= sc])
    hi = min([sp] + [t for t in rel if t >= sc])
    pieces, ends = [], {}
    if lo > 1e-9:
        pieces.append(sk.add_arc_ids(e["c"], rad, a0, a0 + lo))
        ends["s"] = (pieces[-1], pieces[-1] + ".s")
    if hi < sp - 1e-9:
        pieces.append(sk.add_arc_ids(e["c"], rad, a0 + hi, a1))
        ends["e"] = (pieces[-1], pieces[-1] + ".e")
    for pc in pieces:
        if "n" in e:
            sk.ents[pc]["n"] = e["n"]
    if len(pieces) == 2:
        sk.cons.append({"k": "EQUAL", "r": [pieces[0], pieces[1]]})
    _retarget(sk, eid, pieces, ends)
    _lock_radius(sk, pieces[0], rad)
    if lo > 1e-9:
        attach(sk, pieces[0] + ".e", geom.polar(cen, rad, a0 + lo), set(pieces) | {eid})
    if hi < sp - 1e-9:
        attach(sk, pieces[-1] + ".s", geom.polar(cen, rad, a0 + hi), set(pieces) | {eid})
    del sk.ents[eid]
    sk.gc()
    return "Arc trimmed"


def trim(sk, eid, click):
    """Recorta la entidad eid en la parte situada bajo click. Devuelve un mensaje o None si no pudo."""
    t = sk.ents[eid]["t"]
    if t == "E":
        from .trim_ellipse import trim_ellipse
        return trim_ellipse(sk, eid, click)
    if t == "S":
        from .trim_spline import trim_spline
        return trim_spline(sk, eid, click)
    return _trim_line(sk, eid, click) if t == "L" else _trim_round(sk, eid, click) if t in ("C", "A") else None
