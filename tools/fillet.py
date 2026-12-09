# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Fillet: redondea la esquina donde se juntan dos líneas con un arco tangente a ambas."""

from __future__ import annotations

import math

from ..core import constants as C
from ..core import geometry_2d as geom


def _lines_at(sk, P):
    """Líneas (no de construcción) que terminan en el punto P."""
    return [o for o, e in sk.ents.items() if e["t"] == "L" and not e.get("cn") and P in (e["a"], e["b"])]


def _geometry(sk, P, ids):
    """(p, u1, u2, l1, l2, theta) de la esquina P entre las líneas ids, o None si no es redondeable."""
    e1, e2 = sk.ents[ids[0]], sk.ents[ids[1]]
    p = tuple(sk.pts[P])
    far1 = tuple(sk.pts[e1["b" if e1["a"] == P else "a"]])
    far2 = tuple(sk.pts[e2["b" if e2["a"] == P else "a"]])
    l1, l2 = geom.dist(p, far1), geom.dist(p, far2)
    if l1 < 1e-9 or l2 < 1e-9:
        return None
    u1, u2 = geom.unit(geom.sub(far1, p)), geom.unit(geom.sub(far2, p))
    theta = math.acos(max(-1.0, min(1.0, geom.dot(u1, u2))))
    if theta < 1e-3 or theta > math.pi - 1e-3:
        return None
    return p, u1, u2, l1, l2, theta


def default_radius(sk, P):
    """Radio por defecto de la esquina P: un cuarto de la línea más corta (nunca más de lo que cabe)."""
    from . import fillet_spline, fillet_curve
    if P in sk.pts and fillet_spline.is_corner(sk, P):
        return fillet_spline.default_radius(sk, P)
    ids = _lines_at(sk, P) if P in sk.pts else []
    if len(ids) != 2 and fillet_curve.is_corner(sk, P):     # arcos, tramos de elipse...: fillet entre curvas
        return fillet_curve.default_radius(sk, P)
    g = _geometry(sk, P, ids[:2]) if len(ids) == 2 else None
    return 0.25 * min(g[3], g[4]) * math.tan(g[5] / 2) if g else None


def corner_near(sk, cur, tol):
    """Esquina (punto con exactamente dos líneas) más cercana al cursor, o None."""
    best, bd = None, tol * 2
    from . import fillet_spline
    for P in sk.used_points():
        if len(_lines_at(sk, P)) == 2 or fillet_spline.is_corner(sk, P):
            d = geom.dist(cur, sk.pts[P])
            if d <= bd:
                best, bd = P, d
    from . import fillet_curve
    for K in fillet_curve.corner_keys(sk):                # uniones con arcos / elipses (y extremos de arco sin punto)
        d = geom.dist(cur, sk.ref_pos(K))
        if d < bd:
            best, bd = K, d
    return best


def chain_corners(sk, P):
    """Todas las esquinas de la cadena de líneas a la que pertenece la esquina P (incluida P)."""
    seen, stack, out = set(), [P], []
    while stack:
        q = stack.pop()
        if q in seen:
            continue
        seen.add(q)
        ids = _lines_at(sk, q)
        if len(ids) == 2:
            out.append(q)
        for o in ids:
            stack += [k for k in (sk.ents[o]["a"], sk.ents[o]["b"]) if k not in seen]
    return out


def fillet_corner(sk, P, radius):
    """Redondea la esquina P con un arco de ese radio (recortado si no cabe). Devuelve el id del arco o None."""
    from . import fillet_spline, fillet_curve
    if P in sk.pts and fillet_spline.is_corner(sk, P):
        return fillet_spline.fillet_corner(sk, P, radius)
    ids = _lines_at(sk, P) if P in sk.pts else []
    if len(ids) != 2:
        return fillet_curve.fillet_corner(sk, P, radius) if fillet_curve.is_corner(sk, P) else None
    g = _geometry(sk, P, ids)
    if not g:
        return None
    p, u1, u2, l1, l2, theta = g
    eid, e2id = ids
    e1, e2 = sk.ents[eid], sk.ents[e2id]
    k1, k2 = ("a" if e1["a"] == P else "b"), ("a" if e2["a"] == P else "b")
    half = theta / 2
    r = min(radius, math.tan(half) * min(l1, l2) * 0.999)
    d = r / math.tan(half)
    t1, t2 = geom.add(p, geom.mul(u1, d)), geom.add(p, geom.mul(u2, d))
    cen = geom.add(p, geom.mul(geom.unit(geom.add(u1, u2)), r / math.sin(half)))
    ang1, ang2 = geom.angle_of(cen, t1), geom.angle_of(cen, t2)
    a0, a1 = (ang1, ang2) if geom.cross(geom.sub(t1, cen), geom.sub(t2, cen)) > 0 else (ang2, ang1)
    q1, q2 = sk.nid("p"), sk.nid("p")
    sk.pts[q1], sk.pts[q2] = [t1[0], t1[1]], [t2[0], t2[1]]
    e1[k1], e2[k2] = q1, q2
    sk.cons = [c for c in sk.cons if not _stale(c, eid, e2id, P)]
    n0 = len(sk.cons)
    arc = sk.add_arc_ids(sk.connect(cen), r, a0, a1)
    sk.cons += [{"k": "TANGENT", "r": [eid, arc]}, {"k": "TANGENT", "r": [e2id, arc]}]
    for c in sk.cons[n0:]:
        c["hid"] = True                                   # las uniones del fillet no se dibujan: manda la restricción Fillet
    return arc


def _links(sk):
    """Todas las copias sincronizadas (Mirror o Copias): (restricción, instancia, original, copia, eje)."""
    out = []
    for c in sk.cons:
        if c["k"] == "MIRROR_C" and c.get("sync", True):
            out += [(c, None, s, cp, ax) for s, cp, ax in c["pairs"]]
        elif c["k"] == "CLONE_C" and c.get("sync", True):
            out += [(c, inst, s, cp, None) for inst in c["insts"] for s, cp in inst["pairs"]]
    return out


def _shared(sk, a, b):
    """El punto que comparten dos líneas (None si no es uno solo)."""
    ea, eb = sk.ents[a], sk.ents[b]
    sh = {ea["a"], ea["b"]} & {eb["a"], eb["b"]}
    return next(iter(sh)) if len(sh) == 1 else None


def synced_op(sk, P, op, echo):
    """Aplica op en la esquina P y lo repite en la esquina equivalente de cada copia sincronizada (Mirror o Copias).
    Si P es una esquina de una copia, se trabaja en la del original: la copia se rehace sola.
    op(sk, P) -> id de lo creado; echo(sk, P2, nuevo, (copia de la 1.ª línea, copia de la 2.ª)) -> id de lo creado en la copia."""
    ids = _lines_at(sk, P)
    links = _links(sk) if len(ids) == 2 else []
    if links:
        srcs = [next((l[2] for l in links if l[3] == i), None) for i in ids]
        if all(srcs) and srcs[0] != srcs[1]:
            P2 = _shared(sk, srcs[0], srcs[1])
            if P2 and len(_lines_at(sk, P2)) == 2:
                P, ids = P2, list(srcs)
    new = op(sk, P)
    if new is None or not links:
        return new
    for c1, inst1, s1, cp1, ax1 in links:
        if s1 != ids[0]:
            continue
        for c2, inst2, s2, cp2, ax2 in links:
            if c2 is c1 and inst2 is inst1 and ax2 == ax1 and s2 == ids[1] and cp1 in sk.ents and cp2 in sk.ents:
                Q = _shared(sk, cp1, cp2)
                if Q and len(_lines_at(sk, Q)) == 2:
                    new2 = echo(sk, Q, new, (cp1, cp2))
                    if new2:
                        if inst1 is None:
                            c1["pairs"].append([new, new2, ax1])
                        else:
                            inst1["pairs"].append([new, new2])
                        c1["r"] = sorted(set(c1["r"]) | {new, new2})
    return new


def fillet_corner_s(sk, P, radius):
    """fillet_corner que también redondea la esquina de las copias sincronizadas."""
    return synced_op(sk, P, lambda s, p: fillet_corner(s, p, radius), lambda s, p, n, legs: fillet_corner(s, p, s.ents[n]["r"]))


def fillet(sk, cur, tol, chain=False, share=None):
    """Redondea la esquina más cercana a cur (o toda su cadena, con chain). Cada operación es un grupo nuevo con su
    propia restricción Fillet (una sola cota para todo el grupo). Con share (un arco de otro grupo) se une a ese grupo.
    Devuelve (lista de arcos, mensaje)."""
    P = corner_near(sk, cur, tol)
    if P is None:
        return [], "Fillet: click near a corner where two curves meet (lines, arcs, ellipse arcs, splines)"
    corners = chain_corners(sk, P) if chain else [P]
    group = next((c for c in sk.cons if c["k"] == "FILLET_C" and share in c["r"]), None) if share else None
    if group:
        r = group["v"]
    else:
        rs = [x for x in (default_radius(sk, q) for q in corners) if x]
        if not rs:
            return [], "Fillet: the lines are parallel"
        r = min(rs)
    arcs = [a for a in (fillet_corner_s(sk, q, r) for q in corners) if a]
    if not arcs:
        return [], "Fillet: the lines are parallel"
    if group:
        group["r"] = group["r"] + arcs
    else:
        sk.cons.append({"k": "FILLET_C", "r": list(arcs), "v": sk.ents[arcs[0]]["r"]})
    sk.gc()
    return arcs, "Filleted %d corner(s). Ctrl+click joins the last fillet's radius; Fillet constraint merges groups" % len(arcs)


def unfillet(sk, cur, tol, whole_group=False):
    """Quita el fillet bajo el cursor (o todo su grupo) y devuelve la esquina viva. Devuelve (cantidad, mensaje)."""
    aid = sk.nearest(cur, tol * 1.5, ("A",))
    links = _links(sk)
    if aid:                                                      # una copia sincronizada: se trabaja sobre su original
        aid = next((l[2] for l in links if l[3] == aid), aid)
    grp = next((c for c in sk.cons if c["k"] == "FILLET_C" and aid in c["r"]), None) if aid else None
    if not grp:
        return 0, "Unfillet: click an arc made with Fillet"
    arcs = list(grp["r"]) if whole_group else [aid]
    arcs += [l[3] for a in list(arcs) for l in links if l[2] == a]       # y se quitan también los de sus copias
    n = sum(1 for a in arcs if a in sk.ents and _restore_corner(sk, a))
    sk.gc()
    return n, "Removed %d fillet(s)" % n


def _restore_corner(sk, arc):
    """Alarga las dos líneas hasta su cruce y borra el arco. False si no se puede (líneas paralelas...)."""
    s, e = sk.ref_pos(arc + ".s"), sk.ref_pos(arc + ".e")
    tol = 1e-6 * max(1.0, sk.extent())
    ends = []
    for pos in (s, e):
        for o, ent in sk.ents.items():
            if ent["t"] == "L":
                for k in ("a", "b"):
                    if geom.dist(sk.pts[ent[k]], pos) <= tol:
                        ends.append((o, k))
                        break
    if len(ends) < 2 or ends[0][0] == ends[1][0]:
        from . import fillet_curve                         # fillet entre arcos / elipses / línea y curva
        return fillet_curve.unfillet(sk, arc)
    (l1, k1), (l2, k2) = ends[0], ends[1]
    a1, b1 = sk.line_ends(l1)
    a2, b2 = sk.line_ends(l2)
    hit = geom.line_line(a1, b1, a2, b2)
    if not hit:
        return False
    corner = geom.lerp(a1, b1, hit[0])
    q = sk.connect(corner)
    sk.ents[l1][k1] = q
    sk.ents[l2][k2] = q
    for c in sk.cons:
        if c["k"] == "FILLET_C" and arc in c["r"]:
            c["r"] = [a for a in c["r"] if a != arc]
    del sk.ents[arc]
    return True


def _stale(c, e1, e2, P):
    """¿Esta restricción dejó de cumplirse al acortar las líneas?"""
    k, r = c["k"], c["r"]
    if k == "EQUAL":
        return e1 in r or e2 in r
    if k in C.DIM_KINDS:
        return e1 in r or e2 in r or P in r
    return False


def _alive(sk, q):
    """¿La esquina (id de punto o extremo de arco 'a5.s') sigue existiendo?"""
    try:
        sk.ref_pos(q)
        return True
    except KeyError:
        return False


def fillet_many(sk, corners, radius=None, shared=True):
    """Redondea varias esquinas a la vez. shared: un solo grupo (una cota, mismo radio); si no, cada una su grupo.
    radius=None usa el radio automático. Devuelve (arcos creados, mensaje)."""
    corners = [q for q in dict.fromkeys(corners) if _alive(sk, q)]
    auto = {q: default_radius(sk, q) for q in corners}
    corners = [q for q in corners if auto[q]]
    if not corners:
        return [], "Fillet: nothing to round (pick corners where two curves meet)"
    made = []
    if shared:
        r = radius or min(auto[q] for q in corners)
        arcs = [a for a in (fillet_corner_s(sk, q, r) for q in corners) if a]
        if arcs:
            sk.cons.append({"k": "FILLET_C", "r": list(arcs), "v": sk.ents[arcs[0]]["r"]})
        made = arcs
    else:
        for q in corners:
            a = fillet_corner_s(sk, q, radius or auto[q])
            if a:
                sk.cons.append({"k": "FILLET_C", "r": [a], "v": sk.ents[a]["r"]})
                made.append(a)
    sk.gc()
    return made, "Filleted %d corner(s)" % len(made)
