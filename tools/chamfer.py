# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Chamfer: corta la esquina donde se juntan dos líneas con una línea recta (misma distancia en las dos), y Unchamfer."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom
from .fillet import _lines_at, _geometry, _links, synced_op


def default_distance(sk, P):
    """Distancia por defecto: un cuarto de la línea más corta."""
    ids = _lines_at(sk, P) if P in sk.pts else []
    if len(ids) != 2:                                     # unión con arcos / elipses / splines
        from . import fillet_curve
        return fillet_curve.default_distance(sk, P) if fillet_curve.is_corner(sk, P) else None
    g = _geometry(sk, P, ids[:2])
    return 0.25 * min(g[3], g[4]) if g else None


def chamfer_corner(sk, P, dist, order=None):
    """Corta la esquina P a 'dist' de distancia por cada lado (recortada si no cabe). Devuelve el id de la línea nueva o None."""
    ids = _lines_at(sk, P) if P in sk.pts else []
    if len(ids) != 2:
        from . import fillet_curve
        return fillet_curve.chamfer_corner(sk, P, dist) if fillet_curve.is_corner(sk, P) else None
    if order and set(order) == set(ids):                   # las copias cortan en el mismo orden de líneas que el original
        ids = list(order)
    g = _geometry(sk, P, ids)
    if not g:
        return None
    p, u1, u2, l1, l2, _theta = g
    d = min(dist, 0.999 * min(l1, l2))
    e1, e2 = sk.ents[ids[0]], sk.ents[ids[1]]
    k1, k2 = ("a" if e1["a"] == P else "b"), ("a" if e2["a"] == P else "b")
    t1, t2 = geom.add(p, geom.mul(u1, d)), geom.add(p, geom.mul(u2, d))
    q1, q2 = sk.nid("p"), sk.nid("p")
    sk.pts[q1], sk.pts[q2] = [t1[0], t1[1]], [t2[0], t2[1]]
    e1[k1], e2[k2] = q1, q2
    sk.cons = [c for c in sk.cons if not (c["k"] in ("EQUAL",) and (ids[0] in c["r"] or ids[1] in c["r"]))
               and not (c["k"] in ("LENGTH", "DISTANCE", "DISTX", "DISTY") and (ids[0] in c["r"] or ids[1] in c["r"] or P in c["r"]))]
    line = sk.add_line_ids(q1, q2)
    sk.cons.append({"k": "CHAMFER_C", "r": [line, ids[0], ids[1]], "v": d})
    return line


def chamfer_corner_s(sk, P, dist):
    """chamfer_corner que también corta la esquina de las copias sincronizadas."""
    return synced_op(sk, P, lambda s, p: chamfer_corner(s, p, dist), lambda s, p, n, legs: chamfer_corner(s, p, _cval(s, n), legs))


def _cval(sk, line):
    c = next((c for c in sk.cons if c["k"] == "CHAMFER_C" and c["r"][0] == line), None)
    return c["v"] if c else 1.0


def chamfer_many(sk, corners, dist=None):
    """Corta varias esquinas. dist=None usa la distancia automática. Devuelve (líneas creadas, mensaje)."""
    from .fillet import corner_near  # noqa: F401
    from .fillet import _alive
    corners = [q for q in dict.fromkeys(corners) if _alive(sk, q)]
    auto = {q: default_distance(sk, q) for q in corners}
    corners = [q for q in corners if auto[q]]
    if not corners:
        return [], "Chamfer: nothing to cut (pick corners where two curves meet)"
    made = [a for a in (chamfer_corner_s(sk, q, dist or auto[q]) for q in corners) if a]
    sk.gc()
    return made, "Chamfered %d corner(s)" % len(made)


def unchamfer(sk, cur, tol):
    """Quita el chaflán bajo el cursor y devuelve la esquina viva. (cantidad, mensaje)."""
    lid = sk.nearest(cur, tol * 1.5, ("L",))
    links = _links(sk)
    if lid:
        lid = next((l[2] for l in links if l[3] == lid), lid)
    if not lid or not any(c["k"] == "CHAMFER_C" and c["r"][0] == lid for c in sk.cons):
        return 0, "Unchamfer: click a line made with Chamfer"
    todo = [lid] + [l[3] for l in links if l[2] == lid]
    n = sum(1 for x in todo if x in sk.ents and _restore_chamfer(sk, x))
    sk.gc()
    return n, "Removed %d chamfer(s)" % n


def _restore_chamfer(sk, line):
    """Alarga las dos líneas hasta su cruce y borra el chaflán."""
    c = next((c for c in sk.cons if c["k"] == "CHAMFER_C" and c["r"][0] == line), None)
    if not c:
        return False
    _l, l1, l2 = c["r"]
    if l1 not in sk.ents or l2 not in sk.ents:
        return False
    e = sk.ents[line]
    ends = {e["a"], e["b"]}
    k1 = next((k for k in ("a", "b") if sk.ents[l1][k] in ends), None)
    k2 = next((k for k in ("a", "b") if sk.ents[l2][k] in ends), None)
    if not k1 or not k2:
        return False
    a1, b1 = sk.line_ends(l1)
    a2, b2 = sk.line_ends(l2)
    hit = geom.line_line(a1, b1, a2, b2)
    if not hit:
        return False
    q = sk.connect(geom.lerp(a1, b1, hit[0]))
    sk.ents[l1][k1] = q
    sk.ents[l2][k2] = q
    del sk.ents[line]
    sk.cons = [x for x in sk.cons if x is not c]
    return True
