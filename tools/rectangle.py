# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Herramientas de rectángulo (dos puntos, desde el centro, tres puntos) y polígono."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom


def make_rect_2pt(sk, st, pts):
    """Rectángulo por dos esquinas opuestas."""
    return _rectangle(sk, pts[0], pts[-1])


def make_rect_center(sk, st, pts):
    """Rectángulo desde el centro (primer clic) hasta una esquina: el centro queda guardado (RECT_C) y se puede estirar sin que se mueva."""
    a, b = pts[0], pts[-1]
    return _rectangle(sk, (2 * a[0] - b[0], 2 * a[1] - b[1]), b, center=a)


def _center_point(sk, pos):
    """Punto centro de construcción (si cae en el origen o en un punto de la proyección queda unido a él con COINCIDENT)."""
    q = sk.add_point_ent(pos)
    sk.ents[q]["cn"] = True
    return sk.ents[q]["p"]


def _rect_con(sk, ln, center=None):
    """La restricción especial del rectángulo: forma (esquinas a 90°) y, si hay, su centro."""
    r = list(ln) + ([_center_point(sk, center)] if center is not None else [])
    sk.cons.append({"k": "RECT_C", "r": r})


def _rectangle(sk, a, b, center=None):
    """Rectángulo con restricciones horizontal y vertical (las 'tensiones') y su restricción especial RECT_C."""
    if abs(b[0] - a[0]) < 1e-9 or abs(b[1] - a[1]) < 1e-9:
        return False
    ids = [sk.connect(q) for q in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]
    ln = []
    for i in range(4):
        eid = sk.add_line_ids(ids[i], ids[(i + 1) % 4])
        ln.append(eid)
        sk.cons.append({"k": "HORIZONTAL" if i % 2 == 0 else "VERTICAL", "r": [eid]})
    _rect_con(sk, ln, center)
    return True


def make_rect_3pt(sk, st, pts):
    """Rectángulo girado: arista (dos puntos) y ancho (tercer punto)."""
    return rect_3pt(sk, "RECT_3PT", pts, axis_infer(st))


def make_rect_3pt_center(sk, st, pts):
    """Rectángulo girado: centro, medio de un lado y esquina."""
    return rect_3pt(sk, "RECT_3PT_CENTER", pts, axis_infer(st))


def axis_infer(st):
    """'H'/'V' si el primer tramo (clic 1 -> clic 2) quedó pegado a la horizontal/vertical (tensión); se usa una sola vez."""
    inf = getattr(st, "ell_infer", None)
    st.ell_infer = None
    return inf


def make_polygon(sk, st, pts):
    """Polígono regular: centro y un vértice; el número de lados sale de los ajustes."""
    a, b = pts[0], pts[-1]
    if geom.dist(a, b) < 1e-9:
        return False
    n, r, a0 = max(3, st.sides), geom.dist(a, b), geom.angle_of(a, b)
    return _regular(sk, a, r, a0, n)


def rect_3pt(sk, tool, pts, infer=None):
    """Rectángulo girado: tres puntos (arista + ancho) o centro + medio de lado + esquina.
    Si el primer tramo quedó horizontal/vertical (infer), los lados llevan H/V; si no, la restricción RECT_C mantiene los 90°."""
    a, b, c = pts
    if tool == "RECT_3PT":
        L = geom.dist(a, b)
        u = geom.unit(geom.sub(b, a))
        n = geom.perp(u)
        h = geom.dot(geom.sub(c, a), n)
        if L < 1e-9 or abs(h) < 1e-9:
            return False
        corners = [a, b, geom.add(b, geom.mul(n, h)), geom.add(a, geom.mul(n, h))]
    else:
        hw = geom.dist(a, b)
        u = geom.unit(geom.sub(b, a))
        n = geom.perp(u)
        hh = abs(geom.dot(geom.sub(c, a), n))
        if hw < 1e-9 or hh < 1e-9:
            return False
        cu, cn = geom.mul(u, hw), geom.mul(n, hh)
        corners = [geom.sub(geom.sub(a, cu), cn), geom.sub(geom.add(a, cu), cn),
                   geom.add(geom.add(a, cu), cn), geom.add(geom.sub(a, cu), cn)]
    ids = [sk.connect(q) for q in corners]
    ln = [sk.add_line_ids(ids[i], ids[(i + 1) % 4]) for i in range(4)]
    if infer in ("H", "V"):                              # lados 0 y 2 siguen al primer tramo; 1 y 3 van a 90°
        other = "V" if infer == "H" else "H"
        name = {"H": "HORIZONTAL", "V": "VERTICAL"}
        for i in range(4):
            sk.cons.append({"k": name[infer if i % 2 == 0 else other], "r": [ln[i]]})
    _rect_con(sk, ln, a if tool == "RECT_3PT_CENTER" else None)
    return True


def _regular(sk, center, r, a0, n):
    """Polígono de n lados: vértices en el círculo (center, r) desde el ángulo a0, con su restricción especial Regular Polygon
    y un punto centro de construcción. Sin cotas sigue siendo dinámico (crece, gira y se mueve al arrastrarlo) pero no se deforma;
    si el centro cayó en el origen o en un punto de la proyección, queda clavado allí."""
    ids = [sk.connect(geom.polar(center, r, a0 + geom.TAU * i / n)) for i in range(n)]
    lines = [sk.add_line_ids(ids[i], ids[(i + 1) % n]) for i in range(n)]
    q = sk.add_point_ent(center)
    sk.ents[q]["cn"] = True
    from ..core.solver import poly_points
    pts = poly_points(sk, lines)
    area = sum(geom.cross(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))
    sk.cons.append({"k": "POLYGON_C", "r": lines + [sk.ents[q]["p"]], "d": 1 if area > 0 else -1})
    return True


def make_polygon_circ(sk, st, pts):
    """Polígono circunscrito: el círculo (centro y punto) toca el medio de cada lado (radio = apotema)."""
    a, b = pts[0], pts[-1]
    ap = geom.dist(a, b)
    if ap < 1e-9:
        return False
    n = max(3, st.sides)
    return _regular(sk, a, ap / math.cos(math.pi / n), geom.angle_of(a, b) - math.pi / n, n)


def make_polygon_side(sk, st, pts):
    """Polígono por un lado: los dos puntos son los extremos de un lado; el polígono queda a su izquierda."""
    p, q = pts[0], pts[-1]
    s = geom.dist(p, q)
    if s < 1e-9:
        return False
    n = max(3, st.sides)
    u = geom.unit(geom.sub(q, p))
    ap = s / (2 * math.tan(math.pi / n))
    c = geom.add(geom.lerp(p, q, 0.5), geom.mul(geom.perp(u), ap))
    return _regular(sk, c, s / (2 * math.sin(math.pi / n)), geom.angle_of(c, p), n)
