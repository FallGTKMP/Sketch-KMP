# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Mover y Rotar: lo elegido (entidades enteras o solo vértices) se desplaza o gira alrededor de un punto."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom


def moving_points(sk, ents, pts):
    """Ids de los puntos que se mueven: todos los de las entidades elegidas más los vértices elegidos."""
    out = {p for p in pts if p in sk.pts}
    for e in ents:
        if e in sk.ents:
            out.update(sk.ent_points(e))
    return out


def centroid(sk, pids):
    """Centro de los puntos que se mueven (None si no hay)."""
    q = [sk.pts[p] for p in pids if p in sk.pts]
    return (sum(a[0] for a in q) / len(q), sum(a[1] for a in q) / len(q)) if q else None


def translate(sk, ents, pts, delta):
    """Desplaza lo elegido. Devuelve cuántos puntos se movieron."""
    pids = moving_points(sk, ents, pts)
    for p in pids:
        sk.pts[p][0] += delta[0]
        sk.pts[p][1] += delta[1]
    _hold(sk, [p for p in pts if p in sk.pts])
    return len(pids)


def _hold(sk, vertices):
    """Un vértice movido llega adonde se soltó: se fija un instante mientras el resto (lo que depende de él) se acomoda."""
    if not vertices:
        return
    from ..core import solver
    tmp = [{"k": "FIX", "r": [p], "v": list(sk.pts[p])} for p in vertices]
    sk.cons += tmp
    solver.solve(sk)
    sk.cons = [c for c in sk.cons if not any(c is t for t in tmp)]


def rotate(sk, ents, pts, pivot, ang):
    """Gira lo elegido 'ang' radianes alrededor de 'pivot'. Los arcos y elipses cuyo centro gira también giran sobre sí mismos."""
    pids = moving_points(sk, ents, pts)
    _turn_axis_cons(sk, pids, ang)
    c, s = math.cos(ang), math.sin(ang)
    for p in pids:
        x, y = sk.pts[p][0] - pivot[0], sk.pts[p][1] - pivot[1]
        sk.pts[p][0], sk.pts[p][1] = pivot[0] + x * c - y * s, pivot[1] + x * s + y * c
    for e in sk.ents.values():
        if e["t"] in ("A", "E") and e["c"] in pids:
            if e["t"] == "A":
                e["a0"], e["a1"] = e["a0"] + ang, e["a1"] + ang
            else:
                e["rot"] = e.get("rot", 0.0) + ang
    return len(pids)


SCALE_MIN = 1e-6


def scale(sk, ents, pts, pivot, f):
    """Escala lo elegido el factor 'f' desde 'pivot' (f > 0). Radios de círculos, arcos y elipses crecen igual; las cotas de longitud de
    lo que se escala se multiplican por f (las de lo que queda a medias se quitan, porque ya no valen). Devuelve cuántos puntos se movieron."""
    f = abs(f)
    if f < SCALE_MIN:
        return 0
    pids = moving_points(sk, ents, pts)
    for p in pids:
        sk.pts[p][0] = pivot[0] + (sk.pts[p][0] - pivot[0]) * f
        sk.pts[p][1] = pivot[1] + (sk.pts[p][1] - pivot[1]) * f
    for e in sk.ents.values():
        if e["t"] in ("C", "A", "E") and e.get("c") in pids:
            for k in ("r", "rx", "ry"):
                if k in e:
                    e[k] = e[k] * f
    keep = []
    for c in sk.cons:
        mine, any_in = _cons_inside(sk, c, pids)
        k = c["k"]
        if k in ("DISTANCE", "DISTX", "DISTY", "LENGTH", "RADIUS", "DIAMETER", "FILLET_C", "CHAMFER_C", "ELLIPSE_A", "ELLIPSE_B", "SPLINE_LEN", "ARC_LEN", "OFFSET_C", "LINE_DIST"):
            if mine and isinstance(c.get("v"), (int, float)):
                c = dict(c, v=c["v"] * f)
            elif any_in and not mine:
                continue                                       # la cota unía algo que se escaló con algo que no: ya no vale
        elif k == "FIX" and mine and isinstance(c.get("v"), (list, tuple)) and len(c["v"]) == 2:
            c = dict(c, v=[pivot[0] + (c["v"][0] - pivot[0]) * f, pivot[1] + (c["v"][1] - pivot[1]) * f])
        keep.append(c)
    sk.cons = keep
    return len(pids)


def _cons_inside(sk, c, pids):
    """(todas sus referencias están en lo que se escala, alguna lo está)."""
    flags = []
    for r in c["r"]:
        base = str(r).split(".")[0]
        if base in sk.ents:
            flags.append(all(p in pids for p in sk.ent_points(base)))
        else:
            flags.append(base in pids)
    return (bool(flags) and all(flags)), any(flags)


def scale_ref(sk, ents, pts, pivot):
    """Distancia de referencia: del pivote al centro de lo elegido (si coinciden, el tamaño de lo elegido; nunca cero)."""
    pids = moving_points(sk, ents, pts)
    c = centroid(sk, pids)
    d = geom.dist(c, pivot) if c is not None else 0.0
    if d < 1e-9 and pids:
        d = max(geom.dist(sk.pts[p], pivot) for p in pids)
    return d if d > 1e-9 else 1.0


def scale_factor(pivot, ref, cur, typed=None):
    """Factor que se aplicaría: el tecleado, o (distancia del cursor al pivote) / (distancia de referencia)."""
    if typed and "factor" in typed:
        return abs(typed["factor"]) or 1.0
    return max(geom.dist(pivot, cur) / ref, SCALE_MIN) if ref > 1e-12 else 1.0


def _turn_axis_cons(sk, pids, ang):
    """Girar cambia lo que es 'horizontal' o 'vertical': esas restricciones de lo que gira se quitan
    (con un giro de 90 / 270 grados exactos se cambian por la otra) y las cotas X / Y entre puntos que giran también."""
    q = ang / (math.pi / 2)
    quarter = abs(q - round(q)) < 1e-6
    odd = quarter and int(round(q)) % 2 != 0
    keep = []
    for c in sk.cons:
        k = c["k"]
        if k in ("HORIZONTAL", "VERTICAL", "DISTX", "DISTY"):
            try:
                if len(c["r"]) == 1:
                    ends = sk.ent_points(c["r"][0]) if c["r"][0] in sk.ents else []
                    mine = bool(ends) and all(p in pids for p in ends)
                else:
                    mine = all(r in pids for r in c["r"])
            except KeyError:
                mine = False
            if mine:
                if quarter and k in ("HORIZONTAL", "VERTICAL"):
                    c = dict(c, k=({"HORIZONTAL": "VERTICAL", "VERTICAL": "HORIZONTAL"}[k] if odd else k))
                    keep.append(c)
                elif quarter and not odd:
                    keep.append(c)
                continue
        keep.append(c)
    sk.cons = keep


def rot_angle(pivot, ref, cur, typed=None):
    """Ángulo que se aplicaría: el tecleado, o el que hay entre la referencia y el cursor visto desde el pivote."""
    if typed and "angle" in typed:
        return typed["angle"]
    if geom.dist(pivot, cur) < 1e-9:
        return 0.0
    a = geom.angle_of(pivot, cur) - ref
    return (a + math.pi) % geom.TAU - math.pi


def ref_angle(sk, ents, pts, pivot):
    """Dirección de referencia: del pivote al centro de lo elegido (si coinciden, el eje X)."""
    c = centroid(sk, moving_points(sk, ents, pts))
    if c is None or geom.dist(c, pivot) < 1e-9:
        return 0.0
    return geom.angle_of(pivot, c)


def ghost(sk, ents, pts, op, base, cur, ref=0.0, typed=None):
    """Polilíneas de lo elegido ya movido / girado, para la vista previa."""
    s2 = sk.clone()
    if op == "MOVE":
        translate(s2, ents, pts, geom.sub(cur, base))
    elif op == "SCALE":
        scale(s2, ents, pts, base, scale_factor(base, ref, cur, typed))
    else:
        rotate(s2, ents, pts, base, rot_angle(base, ref, cur, typed))
    pids = moving_points(sk, ents, pts)
    out = []
    for eid, pl, _c in s2.polylines():
        if eid in ents or (eid in s2.ents and pids & set(s2.ent_points(eid))):
            out.append(pl)
    return out
