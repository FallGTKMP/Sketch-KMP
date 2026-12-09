# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Herramientas de ranura (slot): dos líneas, dos semicírculos de remate y una línea de centro punteada.

Cinco variantes: Center to Center, Overall, Center Point, Three Point Arc y Center Point Arc.
Cada ranura sale con sus restricciones: tangencias, remates iguales y la línea de centro de construcción."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom

MIN_W = 1e-6


def _construction(sk, eid):
    sk.ents[eid]["cn"] = True
    return eid


def build_straight(sk, a, b, w, infer=None, center=None):
    """Ranura recta con centros a y b y media anchura w.
    infer 'H'/'V': la ranura se dibujó pegada a la horizontal/vertical (tensión) -> sus líneas llevan H/V en vez de paralelas.
    center: punto centro de la ranura (Center Point Slot): queda en el medio de la línea de centro (MIDPOINT)."""
    if geom.dist(a, b) < 1e-9 or w < MIN_W:
        return False
    u = geom.unit(geom.sub(b, a))
    n = geom.perp(u)
    ang = geom.angle_of(a, b)
    top = sk.add_line(geom.add(a, geom.mul(n, w)), geom.add(b, geom.mul(n, w)))
    bot = sk.add_line(geom.sub(b, geom.mul(n, w)), geom.sub(a, geom.mul(n, w)))
    cb = sk.add_arc(b, w, ang - math.pi / 2, ang + math.pi / 2)
    ca = sk.add_arc(a, w, ang + math.pi / 2, ang + 3 * math.pi / 2)
    mid = _construction(sk, sk.add_line(a, b))
    sk.cons += [{"k": "TANGENT", "r": [top, cb]}, {"k": "TANGENT", "r": [top, ca]},
                {"k": "TANGENT", "r": [bot, cb]}, {"k": "TANGENT", "r": [bot, ca]},
                {"k": "EQUAL", "r": [ca, cb]}]
    if infer in ("H", "V"):
        k = "HORIZONTAL" if infer == "H" else "VERTICAL"
        sk.cons += [{"k": k, "r": [top]}, {"k": k, "r": [bot]}, {"k": k, "r": [mid]}]
    else:
        sk.cons += [{"k": "PARALLEL", "r": [top, bot]}, {"k": "PARALLEL", "r": [top, mid]}]
    if center is not None:                               # centro de construcción (unido al origen si se puso allí)
        q = sk.add_point_ent(center)
        sk.ents[q]["cn"] = True
        sk.cons.append({"k": "MIDPOINT", "r": [sk.ents[q]["p"], mid]})
    return True


def _infer(st):
    """'H'/'V' guardado al dar el segundo clic (tensión), se usa una sola vez."""
    inf = getattr(st, "ell_infer", None)
    st.ell_infer = None
    return inf


def build_arc(sk, c, r, a0, a1, w):
    """Ranura curva: arco de centro (c, r) de a0 a a1 (antihorario) y media anchura w."""
    w = min(w, r * 0.999)
    if r < 1e-9 or w < MIN_W or abs(a1 - a0) < 1e-6:
        return False
    outer = sk.add_arc(c, r + w, a0, a1)
    inner = sk.add_arc(c, r - w, a0, a1)
    p0, p1 = geom.polar(c, r, a0), geom.polar(c, r, a1)
    cap_e = sk.add_arc(p1, w, a1, a1 + math.pi)
    cap_s = sk.add_arc(p0, w, a0 + math.pi, a0 + 2 * math.pi)
    _construction(sk, sk.add_arc(c, r, a0, a1))
    sk.cons += [{"k": "TANGENT", "r": [outer, cap_e], "m": "int"}, {"k": "TANGENT", "r": [outer, cap_s], "m": "int"},
                {"k": "TANGENT", "r": [inner, cap_e], "m": "ext"}, {"k": "TANGENT", "r": [inner, cap_s], "m": "ext"},
                {"k": "EQUAL", "r": [cap_s, cap_e]}]
    return True


def width_from_line(a, b, p):
    """Media anchura: distancia del punto p a la línea de centro a-b."""
    u = geom.unit(geom.sub(b, a))
    return abs(geom.cross(u, geom.sub(p, a)))


def make_slot_c2c(sk, st, pts):
    """1.º centro del remate, 2.º centro del otro remate, 3.º anchura."""
    return build_straight(sk, pts[0], pts[1], width_from_line(pts[0], pts[1], pts[2]), _infer(st))


def make_slot_center(sk, st, pts):
    """1.º centro de la ranura, 2.º centro de un remate (el otro es simétrico), 3.º anchura."""
    other = geom.sub(geom.mul(pts[0], 2), pts[1])
    return build_straight(sk, other, pts[1], width_from_line(pts[0], pts[1], pts[2]), _infer(st), center=pts[0])


def make_slot_overall(sk, st, pts):
    """1.º y 2.º puntos: los extremos de toda la ranura (largo total). 3.º anchura."""
    p, q = pts[0], pts[1]
    w = width_from_line(p, q, pts[2])
    L = geom.dist(p, q)
    if L < 2 * w + 1e-9:
        w = L / 2 * 0.999
    u = geom.unit(geom.sub(q, p))
    return build_straight(sk, geom.add(p, geom.mul(u, w)), geom.sub(q, geom.mul(u, w)), w, _infer(st))


def make_slot_arc3(sk, st, pts):
    """1.º y 2.º centros de los remates, 3.º un punto de la línea de centro (curvatura), 4.º anchura."""
    res = geom.arc_3pts(pts[0], pts[2], pts[1])
    if res is None:
        return False
    c, r, a0, a1 = res
    return build_arc(sk, c, r, a0, a1, abs(geom.dist(pts[3], c) - r))


def make_slot_arc_center(sk, st, pts):
    """1.º centro del arco, 2.º centro del primer remate (radio), barrido con el cursor, 3.º anchura."""
    c = pts[0]
    r, a_s = geom.dist(c, pts[1]), geom.angle_of(c, pts[1])
    if abs(st.sweep) < 1e-6:
        return False
    a0, a1 = (a_s, a_s + st.sweep) if st.sweep > 0 else (a_s + st.sweep, a_s)
    return build_arc(sk, c, r, a0, a1, abs(geom.dist(pts[-1], c) - r))
