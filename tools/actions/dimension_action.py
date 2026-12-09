# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Poner dimensiones: se eligen los elementos, la cota sigue al cursor (horizontal, vertical o alineada) y un clic la coloca."""

from __future__ import annotations

import math

from . import dim_place
from ... import tools


def dim_type(S):
    """Tipo de cota elegido (Smart, Horizontal, Vertical, Aligned, Angle, Radius, Diameter, Arc Length)."""
    return S.subs.get("DIMENSION", "DIM_SMART")


def dimension(S, cur, tol):
    """Clic con la herramienta Dimension: elige el primer o el segundo elemento, o coloca la cota."""
    if S.dim_place:
        return place(S)
    dt = dim_type(S)
    wants = {"point", "line", "circle", "ellipse", "spline", "quad"}
    if dt in ("DIM_RADIUS", "DIM_DIAMETER"):
        wants = {"circle", "ellipse", "spline"}
    elif dt == "DIM_ARCLEN":
        wants = {"circle", "spline"}
    elif dt == "DIM_ANGLE":
        wants = {"line", "circle"}
    pk = tools.pick_for(S.sketch, cur, tol, wants)
    if S.dim_first is None:
        if pk is None:
            return
        if pk[0] == "circle" and dt in ("DIM_ARCLEN", "DIM_ANGLE"):
            if S.sketch.ents[pk[1]]["t"] != "A":
                S.msg = "Pick an arc (a full circle has no %s)" % ("length to measure along" if dt == "DIM_ARCLEN" else "angle")
                return
            return start_place(S, ("arclen" if dt == "DIM_ARCLEN" else "arcang", pk[1]), None)
        if pk[0] in ("circle", "spline"):
            return start_place(S, pk, None)
        if pk[0] == "ellipse":                                 # el eje que se acota es el más cercano al clic
            e = S.sketch.ents[pk[1]]
            c = S.sketch.pts[e["c"]]
            dx, dy = cur[0] - c[0], cur[1] - c[1]
            u = (math.cos(e["rot"]), math.sin(e["rot"]))
            which = "A" if abs(dx * u[0] + dy * u[1]) * e["ry"] >= abs(-dx * u[1] + dy * u[0]) * e["rx"] else "B"
            return start_place(S, ("ellipse", pk[1], which), None)
        S.dim_first = pk
        S.select({pk[1]} if pk[0] != "point" else set())
        S.msg = ("Click another point for the distance" if pk[0] == "point" else
                 "Click the second line for the angle" if dt == "DIM_ANGLE" else
                 "Click another line (angle, or distance if parallel), or empty space to place its length")
        return
    first = S.dim_first
    if first[0] == "point":
        if pk and pk[0] == "point" and pk[1] != first[1]:
            return start_place(S, first, pk)
        return
    if pk and pk[0] == "line" and pk[1] != first[1]:          # línea + línea: ángulo (o distancia si son paralelas)
        par = _parallel_dim(S.sketch, first[1], pk[1])
        if par and dt != "DIM_ANGLE":
            S.dim_first = None
            S.select(set())
            return add(S, par)
        return make_dim(S, first, pk)
    if dt == "DIM_ANGLE":
        S.msg = "Angle: click a second line"
        return
    start_place(S, first, None)                               # línea + vacío: su longitud, colocada con el cursor


def _parallel_dim(sk, l1, l2):
    """Cota de distancia entre dos líneas paralelas, o None si no lo son."""
    from ...core import geometry_2d as geom
    a, b = sk.line_ends(l1)
    p, q = sk.line_ends(l2)
    d1, d2 = geom.sub(b, a), geom.sub(q, p)
    L1, L2 = geom.length(d1), geom.length(d2)
    if L1 < 1e-12 or L2 < 1e-12 or abs(geom.cross(d1, d2)) / (L1 * L2) > 1e-4:
        return None
    dist = geom.cross(d1, geom.sub(geom.lerp(p, q, 0.5), a)) / L1
    if abs(dist) < 1e-9:
        return None
    return {"k": "LINE_DIST", "r": [l1, l2], "v": abs(dist), "s": 1 if dist > 0 else -1}


def start_place(S, first, second):
    """Ya está elegido lo que se acota: la cota empieza a seguir al cursor."""
    S.dim_first = None
    S.dim_place = {"first": first, "second": second, "c": None}
    S.select(set())
    S.msg = "Move the mouse to choose horizontal / vertical / aligned, then click to place"
    dim_place.update(S, S.mouse)


def place(S):
    """Clic: la cota queda donde está el cursor y se abre su campo para escribir el valor."""
    pl, S.dim_place = S.dim_place, None
    dim = pl.get("c")
    if not dim:
        return
    add(S, dim)


def make_dim(S, first, second):
    """Ángulo entre dos líneas (o dimensión directa): crea la cota y abre su campo."""
    S.dim_first = None
    S.select(set())
    dim = tools.make_dimension(S.sketch, first, second)
    if dim is None:
        S.msg = "Dimension: pick two points, a line, two lines or a circle/arc"
        return
    add(S, dim)


def add(S, dim):
    n = len(S.sketch.cons)
    S.commit(lambda sk: sk.cons.append(dim))
    if len(S.sketch.cons) > n:
        S.last_dim = dim["k"]
        S.edit_dim, S.field, S.buf = n, 0, ""
        S.msg = "Type the new value and press Enter (Enter alone keeps it)"
