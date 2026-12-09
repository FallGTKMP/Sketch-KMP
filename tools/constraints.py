# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Elegir elementos del sketch y crear restricciones con lo elegido."""

from __future__ import annotations

from ..core import geometry_2d as geom


def pick_for(sk, pos, tol, wants):
    """Elemento bajo pos: ('point', ref), ('line', id) o ('circle', id)."""
    if "point" in wants:
        ref = sk.nearest_point(pos, tol, quad="quad" in wants)
        if ref:
            return ("point", ref)
    kinds = (["L"] if "line" in wants else []) + (["S"] if "spline" in wants else []) + (["C", "A"] if "circle" in wants else []) + (["E"] if "ellipse" in wants else [])
    eid = sk.nearest(pos, tol, kinds) if kinds else None
    if eid:
        t = sk.ents[eid]["t"]
        return ("line" if t == "L" else "ellipse" if t == "E" else "spline" if t == "S" else "circle", eid)
    return None


def apply_constraint(sk, kind, picks):
    """Crea la restricción con lo elegido. Devuelve (restricción, error)."""
    refs = [p[1] for p in picks]
    c = {"k": kind, "r": refs}
    if kind == "COINCIDENT" and refs[0] == refs[1]:
        return None, "Pick two different points"
    if kind == "FIX":
        if refs[0] in sk.ents:                         # Lock sobre una forma entera: guarda dónde está cada punto
            e = sk.ents[refs[0]]
            c["v"] = {pid: list(sk.pts[pid]) for pid in set(sk.ent_points(refs[0]))}
            c["e"] = {k: e[k] for k in ("r", "a0", "a1", "rx", "ry", "rot") if k in e}
        elif refs[0] in sk.pts:
            c["v"] = list(sk.pts[refs[0]])
        else:
            return None, "Pick a point, a line or a circle"
    elif kind == "TANGENT":
        t = [p[0] for p in picks]
        if "spline" in t:
            if t == ["spline", "spline"]:
                return None, "A spline can be tangent to a line, circle, arc or ellipse (not to another spline)"
            return c, None
        if t == ["ellipse", "ellipse"]:                  # por fuera, o una dentro de la otra: la más parecida al dibujo
            if refs[0] == refs[1]:
                return None, "Pick two different ellipses"
            from ..core import ellipse_tan
            c["m"] = ellipse_tan.best_mode(sk, refs[0], refs[1])
            return c, None
        if "ellipse" in t and sorted(t) not in (["ellipse", "line"], ["circle", "ellipse"]):
            return None, "An ellipse can be tangent to a line, a circle/arc or another ellipse"
        if sorted(t) == ["circle", "ellipse"]:           # tangente por fuera (cerca) o abarcándola (lejos): la más parecida al dibujo
            el, ci = (refs[0], refs[1]) if t[0] == "ellipse" else (refs[1], refs[0])
            ee = sk.ents[el]
            cen, rad = sk.center_radius(ci)
            a = (tuple(sk.pts[ee["c"]]), ee["rx"], ee["ry"], ee["rot"], cen)
            c["m"] = "far" if abs(geom.ellipse_extreme_dist(*a, far=True) - rad) < abs(geom.ellipse_extreme_dist(*a) - rad) else "near"
        if t == ["line", "line"]:
            return None, "Tangent needs at least one circle or arc"
        if t == ["circle", "circle"]:
            (c1, r1), (c2, r2) = sk.center_radius(refs[0]), sk.center_radius(refs[1])
            d = geom.dist(c1, c2)
            c["m"] = "int" if abs(d - abs(r1 - r2)) < abs(d - (r1 + r2)) else "ext"
    elif kind == "POLYGON_C":
        loop = closed_loop(sk, refs[0])
        if not loop:
            return None, "Pick a side of a closed shape made only of lines (3 or more sides)"
        if any(c["k"] == "POLYGON_C" and set(loop) <= set(c["r"]) for c in sk.cons):
            return None, "That polygon is already regular"
        c["r"] = loop
    elif kind == "FILLET_C":
        return _merge_fillets(sk, refs)
    elif kind == "EQUAL" and picks[0][0] != picks[1][0]:
        return None, "Pick two lines, two circles/arcs or two ellipses"
    elif kind in ("HORIZONTAL", "VERTICAL") and picks[0][0] == "point":     # dos puntos alineados (tipo CAD)
        if len(picks) < 2 or picks[1][0] != "point":
            return None, "Pick a second point"
        if refs[0] == refs[1]:
            return None, "Pick two different points"
    elif kind == "COLLINEAR":
        if refs[0] == refs[1]:
            return None, "Pick two different lines"
    elif kind == "ONLINE" and picks[0][0] != "point":
        return None, "Pick a point first, then a line"
    return c, None


def closed_loop(sk, eid):
    """Los lados (en orden) del contorno cerrado de líneas que contiene la línea eid; [] si no es un contorno simple."""
    if eid not in sk.ents or sk.ents[eid]["t"] != "L":
        return []
    ends = {}
    for lid, e in sk.ents.items():
        if e["t"] == "L":
            for p in (e["a"], e["b"]):
                ends.setdefault(p, []).append(lid)
    loop, cur = [eid], eid
    start = sk.ents[eid]["a"]
    p = sk.ents[eid]["b"]
    while p != start:
        nxt = [l for l in ends.get(p, []) if l != cur]
        if len(ends.get(p, [])) != 2 or len(nxt) != 1 or nxt[0] in loop:
            return []
        cur = nxt[0]
        loop.append(cur)
        e = sk.ents[cur]
        p = e["b"] if e["a"] == p else e["a"]
    return loop if len(loop) >= 3 else []


def _merge_fillets(sk, refs):
    """Une los grupos de fillets de los dos arcos elegidos en uno solo (mismo radio, una sola cota)."""
    groups = []
    for a in refs:
        g = next((c for c in sk.cons if c["k"] == "FILLET_C" and a in c["r"]), None)
        if g is None:
            return None, "Pick arcs made with Fillet"
        groups.append(g)
    if groups[0] is groups[1]:
        return None, "Those fillets already share the same radius"
    keep, other = groups
    members = keep["r"] + [a for a in other["r"] if a not in keep["r"]]
    sk.cons = [c for c in sk.cons if c is not keep and c is not other]
    return {"k": "FILLET_C", "r": members, "v": keep["v"]}, None
