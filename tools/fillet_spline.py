# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Fillet en una unión donde termina una spline: arco tangente a las dos curvas (línea-spline o spline-spline).
Se calcula con números (no hay fórmula cerrada para una spline): se busca el centro a distancia r de las dos curvas."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom
from ..core import spline as spl
from ..core import trim_spline as ts


def ends_at(sk, P):
    """Líneas y splines abiertas (no de construcción) que terminan en el punto P."""
    out = []
    for o, e in sk.ents.items():
        if e.get("cn"):
            continue
        if e["t"] == "L" and P in (e["a"], e["b"]):
            out.append(o)
        elif e["t"] == "S" and not e.get("cl") and P in (e["ps"][0], e["ps"][-1]):
            out.append(o)
    return out


def is_corner(sk, P):
    """¿P es una unión de exactamente dos curvas, y alguna es una spline?"""
    ids = ends_at(sk, P)
    return len(ids) == 2 and any(sk.ents[i]["t"] == "S" for i in ids)


def _poly(sk, eid, P):
    """Polilínea de la curva con P al principio."""
    e = sk.ents[eid]
    if e["t"] == "L":
        a, b = sk.line_ends(eid)
        return [a, b] if e["a"] == P else [b, a]
    pl = ts._dense(sk, eid)
    return pl if e["ps"][0] == P else pl[::-1]


def _along(poly, d):
    """Punto a la distancia d (por la curva) desde su principio."""
    d = min(d, spl.poly_len(poly) * 0.999)
    acc = 0.0
    for i in range(len(poly) - 1):
        seg = math.dist(poly[i], poly[i + 1])
        if acc + seg >= d:
            return spl._lerp(poly[i], poly[i + 1], (d - acc) / max(seg, 1e-12))
        acc += seg
    return poly[-1]


def _angle(sk, P, p1, p2, r):
    a, b = _along(p1, r), _along(p2, r)
    p = tuple(sk.pts[P])
    u1, u2 = geom.unit(geom.sub(a, p)), geom.unit(geom.sub(b, p))
    th = math.acos(max(-1.0, min(1.0, geom.dot(u1, u2))))
    return p, u1, u2, th


def default_radius(sk, P):
    ids = ends_at(sk, P)
    p1, p2 = _poly(sk, ids[0], P), _poly(sk, ids[1], P)
    L = min(spl.poly_len(p1), spl.poly_len(p2))
    _p, _u1, _u2, th = _angle(sk, P, p1, p2, 0.1 * L)
    if th < 1e-2 or th > math.pi - 1e-2:
        return None
    return 0.25 * L * math.tan(th / 2) * 0.8


def solve(p1, p2, P, r, u1, u2, th):
    """Centro a distancia r de las dos polilíneas (cerca de la esquina). (centro, s1, s2) o None."""
    bis = geom.unit(geom.add(u1, u2))
    c = geom.add(P, geom.mul(bis, r / max(math.sin(th / 2), 1e-3)))

    def F(c):
        d1, s1 = spl.closest(p1, c)
        d2, s2 = spl.closest(p2, c)
        return (d1 - r, d2 - r), s1, s2
    h = r * 1e-4
    for _ in range(80):
        f, s1, s2 = F(c)
        if abs(f[0]) + abs(f[1]) < 1e-9 * max(r, 1e-9):
            return c, s1, s2
        fx, _a, _b = F((c[0] + h, c[1]))
        fy, _a, _b = F((c[0], c[1] + h))
        J = ((fx[0] - f[0]) / h, (fy[0] - f[0]) / h, (fx[1] - f[1]) / h, (fy[1] - f[1]) / h)
        det = J[0] * J[3] - J[1] * J[2]
        if abs(det) < 1e-14:
            return None
        dx = (-f[0] * J[3] + f[1] * J[1]) / det
        dy = (-J[0] * f[1] + J[2] * f[0]) / det
        step = min(1.0, r * 0.5 / max(math.hypot(dx, dy), 1e-12))
        c = (c[0] + dx * step, c[1] + dy * step)
    return None


def fillet_corner(sk, P, radius):
    """Redondea la unión P con un arco de ese radio. Devuelve el id del arco o None si no cabe."""
    from ..core.trim import _retarget
    from .fillet import _stale
    ids = ends_at(sk, P)
    if len(ids) != 2:
        return None
    p1, p2 = _poly(sk, ids[0], P), _poly(sk, ids[1], P)
    L = min(spl.poly_len(p1), spl.poly_len(p2))
    r = min(radius, L * 0.5)
    p, u1, u2, th = _angle(sk, P, p1, p2, r)
    if th < 1e-2 or th > math.pi - 1e-2:
        return None
    sol = solve(p1, p2, p, r, u1, u2, th)
    if sol is None:
        return None
    cen, s1, s2 = sol
    T1, T2 = spl.point_at(p1, s1), spl.point_at(p2, s2)
    if s1 < 1e-6 or s2 < 1e-6 or s1 > len(p1) - 1.000001 or s2 > len(p2) - 1.000001:
        return None
    new_ids = []
    for eid, T, poly, s in ((ids[0], T1, p1, s1), (ids[1], T2, p2, s2)):
        e = sk.ents[eid]
        if e["t"] == "L":
            q = sk.nid("p")
            sk.pts[q] = [T[0], T[1]]
            e["a" if e["a"] == P else "b"] = q
            new_ids.append(eid)
        else:
            dense = ts._dense(sk, eid)
            end = len(dense) - 1
            at_start = e["ps"][0] == P
            lo, hi = (s, float(end)) if at_start else (0.0, end - s)
            joins = []
            m = ts._piece(sk, e, dense, lo, hi, end, joins, max(6, min(24, sk.res // 2)))
            if m is None:
                return None
            _retarget(sk, eid, [m])
            del sk.ents[eid]
            new_ids.append(m)
    sk.cons = [c for c in sk.cons if not _stale(c, new_ids[0], new_ids[1], P)]
    ang1, ang2 = geom.angle_of(cen, T1), geom.angle_of(cen, T2)
    a0, a1 = (ang1, ang2) if geom.cross(geom.sub(T1, cen), geom.sub(T2, cen)) > 0 else (ang2, ang1)
    n0 = len(sk.cons)
    arc = sk.add_arc_ids(sk.connect(cen), r, a0, a1)
    for eid in new_ids:
        if sk.ents[eid]["t"] == "L":
            sk.cons.append({"k": "TANGENT", "r": [eid, arc]})
    for c in sk.cons[n0:]:
        c["hid"] = True
    return arc
