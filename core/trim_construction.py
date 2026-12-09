# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Trim Construction: como Trim, pero el trozo NO se borra: se vuelve de construcción (amarillo / morado).

Sirve para dejar líneas de referencia sin que cuenten para las caras: el trozo queda partido igual que con Trim,
unido a los mismos puntos, pero no forma contornos ni sale en la cara / curva final.
Funciona con clic (un trozo) y arrastrando un trazo (todos los que cruza), en líneas, círculos, arcos, elipses y splines."""

from __future__ import annotations

from . import geometry_2d as geom
from . import trim as trim_mod
from . import trim_path as tp


def _piece_at(sk, eid, click):
    pcs = tp.pieces(sk, eid)
    if not pcs:
        return None, 0
    best = min(pcs, key=lambda pc: min(geom.dist(click, q) for q in pc["poly"]))
    return best, len(pcs)


def _add_copy(sk, e, poly):
    """Vuelve a poner el trozo cortado como entidad de construcción (unida a los mismos puntos)."""
    t = e["t"]
    p0, p1 = tuple(poly[0]), tuple(poly[-1])
    if t == "L":
        new = sk.add_line(p0, p1)
    elif t in ("C", "A"):
        c = tuple(sk.pts[e["c"]]) if e["c"] in sk.pts else e["_c"]
        new = sk.add_arc(c, e["r"], geom.angle_of(c, p0), geom.angle_of(c, p1))
    elif t == "E":
        c = e["_c"]
        new = sk.nid("e")
        t0 = geom.ellipse_param(c, e["rx"], e["ry"], e["rot"], p0)
        t1 = geom.ellipse_param(c, e["rx"], e["ry"], e["rot"], p1)
        sk.ents[new] = {"t": "E", "c": sk.connect(c), "rx": e["rx"], "ry": e["ry"], "rot": e["rot"], "t0": t0, "t1": t1,
                        "a": sk.connect(p0), "b": sk.connect(p1)}
        sk.cons += [{"k": "ONCIRCLE", "r": [sk.ents[new]["a"], new]}, {"k": "ONCIRCLE", "r": [sk.ents[new]["b"], new]}]
    else:                                                  # spline: una spline Fit que sigue el trozo
        from . import spline as spl
        k = max(4, min(12, len(poly) // 6))
        pts = spl.resample(list(poly), k)
        new = sk.add_spline("FIT", pts, False)
        if new:
            sk.pts[sk.ents[new]["ps"][0]] = list(p0)
            sk.pts[sk.ents[new]["ps"][-1]] = list(p1)
    if new:
        sk.ents[new]["cn"] = True
    return new


def trim_cn(sk, eid, click):
    """Vuelve de construcción el trozo de eid bajo el clic. Devuelve el mensaje."""
    if not eid or eid not in sk.ents:
        return "Click on a line, circle, arc, ellipse or spline"
    e = sk.ents[eid]
    if e.get("cn"):
        return "That piece is already construction"
    pc, n = _piece_at(sk, eid, click)
    if pc is None:
        return "Nothing to trim here"
    if n <= 1:                                             # nada lo corta: toda la entidad pasa a construcción
        e["cn"] = True
        return "Turned into construction"
    snap = dict(e)
    if e["t"] in ("C", "A", "E"):
        snap["_c"] = tuple(sk.pts[e["c"]])
    msg = trim_mod.trim(sk, eid, pc["mid"])
    if msg and msg.startswith("Nothing"):
        return msg
    _add_copy(sk, snap, pc["poly"])
    return "Piece turned into construction"


def trim_path_cn(sk, path):
    """Todos los trozos que cruza el trazo pasan a construcción. Devuelve cuántos."""
    hits = tp.pieces_hit_by(sk, path) if len(path) > 1 else []
    tol = 1e-6 * max(sk.extent(), 1.0)
    n = 0
    for pc in hits:
        mid = pc["mid"]
        eid = sk.nearest(mid, tol, ("L", "C", "A", "E", "S")) or sk.nearest(mid, 2e-3 * max(sk.extent(), 1.0), ("E", "S"))
        if eid and not sk.ents[eid].get("cn") and not trim_cn(sk, eid, mid).startswith(("Nothing", "Click", "That")):
            n += 1
    return n
