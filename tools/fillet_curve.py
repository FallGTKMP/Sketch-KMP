# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Fillet en cualquier unión de dos curvas (como en un CAD): línea, arco, tramo de elipse y spline, en cualquier combinación.
(Dos líneas que comparten punto las sigue haciendo fillet.py, que es exacto.)

Una 'esquina' es un sitio donde terminan exactamente dos curvas. Su llave es el id del punto que hay allí,
o la referencia del extremo de un arco ('a5.s') si allí no hay ningún punto.
El centro del fillet se busca con números (a distancia r de las dos curvas, fillet_spline.solve) y luego
las restricciones (tangencias + uniones) lo dejan exacto con el resolutor."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom
from ..core import spline as spl
from ..core import trim_spline as ts

N = 160          # puntos con los que se recorre un arco / tramo de elipse para buscar el centro


def _ends(sk):
    """[(llave, entidad, qué extremo, posición)] de todos los extremos de curvas abiertas (no de construcción)."""
    out = []
    for eid, e in sk.ents.items():
        if e.get("cn"):
            continue
        t = e["t"]
        if t == "L":
            out += [(e["a"], eid, "a", tuple(sk.pts[e["a"]])), (e["b"], eid, "b", tuple(sk.pts[e["b"]]))]
        elif t == "A":
            out += [(eid + ".s", eid, "s", sk.ref_pos(eid + ".s")), (eid + ".e", eid, "e", sk.ref_pos(eid + ".e"))]
        elif t == "E" and "a" in e and "b" in e and e["a"] in sk.pts and e["b"] in sk.pts:
            out += [(e["a"], eid, "a", tuple(sk.pts[e["a"]])), (e["b"], eid, "b", tuple(sk.pts[e["b"]]))]
        elif t == "S" and not e.get("cl"):
            out += [(e["ps"][0], eid, "first", tuple(sk.pts[e["ps"][0]])), (e["ps"][-1], eid, "last", tuple(sk.pts[e["ps"][-1]]))]
    return out


def _tol(sk):
    return 1e-6 * max(1.0, sk.extent())


def corner_ends(sk, key):
    """Los dos extremos que se juntan en la esquina 'key', o None si allí no terminan exactamente dos curvas distintas."""
    try:
        pos = sk.ref_pos(key)
    except KeyError:
        return None
    tol = _tol(sk)
    hit = [x for x in _ends(sk) if geom.dist(x[3], pos) <= tol]
    if len(hit) != 2 or hit[0][1] == hit[1][1]:
        return None
    return hit


def is_corner(sk, key):
    """¿Esquina de curvas que no sean dos líneas con un punto común? (esas las hace fillet.py)."""
    h = corner_ends(sk, key)
    if not h:
        return False
    return not (sk.ents[h[0][1]]["t"] == "L" and sk.ents[h[1][1]]["t"] == "L" and h[0][0] == h[1][0])


def corner_keys(sk):
    """Una llave por esquina (prefiere el id del punto)."""
    seen, out = [], []
    tol = _tol(sk)
    for key, _eid, _w, pos in sorted(_ends(sk), key=lambda x: "." in x[0]):
        if any(geom.dist(pos, q) <= tol for q in seen):
            continue
        seen.append(pos)
        if is_corner(sk, key):
            out.append(key)
    return out


def _poly(sk, eid, which):
    """Polilínea de la curva empezando por el extremo 'which' (la esquina)."""
    e = sk.ents[eid]
    t = e["t"]
    if t == "L":
        a, b = sk.line_ends(eid)
        return [a, b] if which == "a" else [b, a]
    if t == "A":
        c = tuple(sk.pts[e["c"]])
        sp = geom.span(e["a0"], e["a1"])
        pl = [geom.polar(c, e["r"], e["a0"] + sp * i / N) for i in range(N + 1)]
        return pl if which == "s" else pl[::-1]
    if t == "E":
        c = tuple(sk.pts[e["c"]])
        sp = geom.span(e["t0"], e["t1"])
        pl = [geom.ellipse_at(c, e["rx"], e["ry"], e["rot"], e["t0"] + sp * i / N) for i in range(N + 1)]
        return pl if which == "a" else pl[::-1]
    pl = ts._dense(sk, eid)
    return pl if which == "first" else pl[::-1]


def _setup(sk, key, radius):
    from .fillet_spline import _angle
    h = corner_ends(sk, key)
    if not h:
        return None
    p1, p2 = _poly(sk, h[0][1], h[0][2]), _poly(sk, h[1][1], h[1][2])
    L = min(spl.poly_len(p1), spl.poly_len(p2))
    return h, p1, p2, L


def default_radius(sk, key):
    from .fillet_spline import _angle
    s = _setup(sk, key, None)
    if not s:
        return None
    h, p1, p2, L = s
    P = sk.ref_pos(key)
    a, b = _along(p1, 0.1 * L), _along(p2, 0.1 * L)
    u1, u2 = geom.unit(geom.sub(a, P)), geom.unit(geom.sub(b, P))
    th = math.acos(max(-1.0, min(1.0, geom.dot(u1, u2))))
    if th < 1e-2 or th > math.pi - 1e-2:
        return None
    return 0.25 * L * math.tan(th / 2) * 0.8


def _along(poly, d):
    from .fillet_spline import _along as al
    return al(poly, d)


def fillet_corner(sk, key, radius):
    """Redondea la esquina con un arco de ese radio. Devuelve el id del arco o None si no cabe."""
    from .fillet_spline import solve
    s = _setup(sk, key, radius)
    if not s:
        return None
    h, p1, p2, L = s
    P = sk.ref_pos(key)
    r = min(radius, L * 0.45)
    a, b = _along(p1, r), _along(p2, r)
    u1, u2 = geom.unit(geom.sub(a, P)), geom.unit(geom.sub(b, P))
    th = math.acos(max(-1.0, min(1.0, geom.dot(u1, u2))))
    if th < 1e-2 or th > math.pi - 1e-2:
        return None
    sol = solve(p1, p2, P, r, u1, u2, th)
    if sol is None:
        return None
    cen, s1, s2 = sol
    if s1 < 1e-6 or s2 < 1e-6 or s1 > len(p1) - 1.000001 or s2 > len(p2) - 1.000001:
        return None
    T1, T2 = spl.point_at(p1, s1), spl.point_at(p2, s2)
    ang1, ang2 = geom.angle_of(cen, T1), geom.angle_of(cen, T2)
    a0, a1 = (ang1, ang2) if geom.cross(geom.sub(T1, cen), geom.sub(T2, cen)) > 0 else (ang2, ang1)
    arc = sk.add_arc_ids(sk.connect(cen), r, a0, a1)
    end_of = {id(T1): arc + (".s" if a0 == ang1 else ".e"), id(T2): arc + (".e" if a0 == ang1 else ".s")}
    n0 = len(sk.cons)
    made = []
    for (k_, eid, which, _pos), T, poly, sv in ((h[0], T1, p1, s1), (h[1], T2, p2, s2)):
        tip = end_of[id(T)]
        new = _cut(sk, eid, which, k_, T, poly, sv)
        if new is None:
            return None
        made.append(new)
        e = sk.ents[new[0]]
        sk.cons.append({"k": "COINCIDENT", "r": [new[1], tip]})
        tc = {"k": "TANGENT", "r": [new[0], arc]}
        if e["t"] == "A":
            cA, rA = sk.center_radius(new[0])
            tc["m"] = "int" if abs(geom.dist(cA, cen) - abs(rA - r)) < abs(geom.dist(cA, cen) - (rA + r)) else "ext"
        elif e["t"] == "E":
            ce = (tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"], cen)
            tc["m"] = "far" if abs(geom.ellipse_extreme_dist(*ce, far=True) - r) < abs(geom.ellipse_extreme_dist(*ce) - r) else "near"
        if e["t"] != "S":                                  # la spline nueva ya termina tangente (su trozo se rehace)
            sk.cons.append(tc)
    sk.cons = [c for c in sk.cons if not _stale(sk, c, made[0][0], made[1][0], key)]
    for c in sk.cons[n0:]:
        c["hid"] = True
    return arc


def _drop_end_cons(sk, eid, which, key):
    """Quita las uniones que tenía ese extremo en la esquina (ya no está allí)."""
    ref = eid + "." + which if sk.ents[eid]["t"] == "A" else key
    out = []
    for c in sk.cons:
        r = c["r"]
        if c["k"] in ("COINCIDENT", "ONLINE", "ONCIRCLE", "TANGENT") and ref in r and (sk.ents[eid]["t"] == "A" or eid in r or c["k"] == "COINCIDENT"):
            continue
        out.append(c)
    sk.cons = out


def _cut(sk, eid, which, key, T, poly, sv):
    """Acorta la curva eid desde la esquina hasta T. Devuelve (id de la curva, referencia de su nuevo extremo)."""
    e = sk.ents[eid]
    t = e["t"]
    if t == "L":
        q = sk.nid("p")
        sk.pts[q] = [T[0], T[1]]
        e[which] = q
        return eid, q
    if t == "A":
        _drop_end_cons(sk, eid, which, key)
        ang = geom.angle_of(tuple(sk.pts[e["c"]]), T)
        e["a0" if which == "s" else "a1"] = ang
        return eid, eid + "." + which
    if t == "E":
        _drop_end_cons(sk, eid, which, key)
        q = sk.nid("p")
        sk.pts[q] = [T[0], T[1]]
        e[which] = q
        sk.cons.append({"k": "ONCIRCLE", "r": [q, eid]})
        sk.sync_ellipse_arcs()
        return eid, q
    from ..core.trim import _retarget                     # spline: se rehace el trozo que queda
    dense = ts._dense(sk, eid)
    end = len(dense) - 1
    at_start = which == "first"
    lo, hi = (sv, float(end)) if at_start else (0.0, end - sv)
    m = ts._piece(sk, e, dense, lo, hi, end, [], max(6, min(24, sk.res // 2)))
    if m is None:
        return None
    _retarget(sk, eid, [m])
    del sk.ents[eid]
    me = sk.ents[m]
    q = me["ps"][0] if at_start else me["ps"][-1]
    sk.pts[q] = [T[0], T[1]]
    return m, q


def default_distance(sk, key):
    s = _setup(sk, key, None)
    return 0.25 * s[3] if s else None


def chamfer_corner(sk, key, dist):
    """Chaflán entre curvas: corta cada una a 'dist' (medido por la curva) de la esquina y las une con una línea."""
    s = _setup(sk, key, None)
    if not s:
        return None
    h, p1, p2, L = s
    d = min(dist, 0.95 * L)
    if d < 1e-9:
        return None
    T1, T2 = _along(p1, d), _along(p2, d)
    ends = []
    for (k_, eid, which, _pos), T, poly in ((h[0], T1, p1), (h[1], T2, p2)):
        new = _cut(sk, eid, which, k_, T, poly, spl.closest(poly, T)[1])
        if new is None:
            return None
        ends.append(new)
    q1 = ends[0][1] if ends[0][1] in sk.pts else None
    q2 = ends[1][1] if ends[1][1] in sk.pts else None
    a = q1 or sk.connect(T1)
    b = q2 or sk.connect(T2)
    line = sk.add_line_ids(a, b)
    for (eid, ref), q in ((ends[0], a), (ends[1], b)):
        if ref != q:
            sk.cons.append({"k": "COINCIDENT", "r": [q, ref], "hid": True})
    sk.cons = [c for c in sk.cons if not _stale(sk, c, ends[0][0], ends[1][0], key)]
    return line


def _stale(sk, c, e1, e2, key):
    """Medidas que dejan de valer al acortar las curvas: largos / distancias (y 'igual' entre líneas).
    El radio de un arco y los ejes de una elipse no cambian: se quedan."""
    k, r = c["k"], c["r"]
    if k in ("LENGTH", "DISTANCE", "DISTX", "DISTY", "SPLINE_LEN"):
        return e1 in r or e2 in r or key in r
    if k == "EQUAL":
        return any(x in r and sk.ents.get(x, {}).get("t") == "L" for x in (e1, e2))
    return False


# ---------------------------------------------------------------- Unfillet entre curvas
def _joined(sk, arc):
    """[(entidad, qué extremo)] de las dos curvas unidas a los extremos del fillet 'arc'."""
    out = []
    for w in ("s", "e"):
        tip = arc + "." + w
        other = None
        for c in sk.cons:
            if c["k"] == "COINCIDENT" and tip in c["r"]:
                other = c["r"][0] if c["r"][1] == tip else c["r"][1]
                break
        if other is None:
            return None
        hit = None
        for key, eid, which, _pos in _ends(sk):
            if eid != arc and key == other:
                hit = (eid, which)
                break
        if hit is None:
            return None
        out.append(hit)
    return out if out[0][0] != out[1][0] else None


def _param_fn(sk, eid):
    """Curva como función de un parámetro que se puede alargar más allá de sus extremos: (f(u), u del extremo a, u del extremo b)."""
    e = sk.ents[eid]
    if e["t"] == "L":
        a, b = sk.line_ends(eid)
        return (lambda u: geom.lerp(a, b, u)), 0.0, 1.0
    c = tuple(sk.pts[e["c"]])
    if e["t"] == "A":
        return (lambda u: geom.polar(c, e["r"], u)), e["a0"], e["a0"] + geom.span(e["a0"], e["a1"])
    if e["t"] == "E":
        return (lambda u: geom.ellipse_at(c, e["rx"], e["ry"], e["rot"], u)), e["t0"], e["t0"] + geom.span(e["t0"], e["t1"])
    return None


def unfillet(sk, arc):
    """Quita un fillet entre curvas (arco, elipse, línea): alarga las dos hasta que se vuelven a cruzar. False si no se puede."""
    j = _joined(sk, arc)
    if not j:
        return False
    fs = [_param_fn(sk, eid) for eid, _w in j]
    if None in fs:
        return False
    (f1, a1, b1), (f2, a2, b2) = fs
    u = a1 if j[0][1] in ("a", "s") else b1
    v = a2 if j[1][1] in ("a", "s") else b2
    h = 1e-7
    for _ in range(60):                                    # Newton: f1(u) = f2(v)
        p, q = f1(u), f2(v)
        rx, ry = p[0] - q[0], p[1] - q[1]
        if math.hypot(rx, ry) < 1e-12 * max(1.0, sk.extent()):
            break
        pu, qv = f1(u + h), f2(v + h)
        J = ((pu[0] - p[0]) / h, -(qv[0] - q[0]) / h, (pu[1] - p[1]) / h, -(qv[1] - q[1]) / h)
        det = J[0] * J[3] - J[1] * J[2]
        if abs(det) < 1e-14:
            return False
        du = (-rx * J[3] + ry * J[1]) / det
        dv = (-J[0] * ry + J[2] * rx) / det
        u, v = u + du, v + dv
    corner = f1(u)
    if geom.dist(corner, f2(v)) > 1e-6 * max(1.0, sk.extent()):
        return False
    tips = {arc + ".s", arc + ".e"}
    sk.cons = [c for c in sk.cons if not (tips & set(c["r"])) and not (c["k"] == "TANGENT" and arc in c["r"])]
    q = sk.connect(corner)
    for (eid, which), par in ((j[0], u), (j[1], v)):
        e = sk.ents[eid]
        if e["t"] == "L":
            e[which] = q
        elif e["t"] == "A":
            e["a0" if which == "s" else "a1"] = par
            sk.cons.append({"k": "COINCIDENT", "r": [q, eid + "." + which]})
        else:
            old = e[which]
            sk.cons = [c for c in sk.cons if not (c["k"] == "ONCIRCLE" and c["r"] == [old, eid])]
            e[which] = q
            sk.cons.append({"k": "ONCIRCLE", "r": [q, eid]})
    for c in sk.cons:
        if c["k"] == "FILLET_C" and arc in c["r"]:
            c["r"] = [a for a in c["r"] if a != arc]
    del sk.ents[arc]
    sk.sync_ellipse_arcs()
    return True
