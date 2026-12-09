# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Restricción OFFSET_C: la copia paralela (Offset) queda unida a su original por una cota de distancia que se puede editar.

{"k": "OFFSET_C", "r": [original, copia], "v": distancia, "s": +1 / -1 (lado)}
- Círculo / arco: el resolutor la cumple (radio de la copia = radio del original ± v) y la copia es concéntrica.
- Elipse / spline: la copia es una spline que se rehace desde el original (como la copia de un Mirror), así sigue
  al original al moverlo o estirarlo y cambia al escribir otra distancia."""

from __future__ import annotations

import math

from . import geometry_2d as geom


def _ellipse_samples(sk, eid, n):
    """[(punto, normal hacia fuera)] a lo largo de la elipse (o de su tramo, de t0 a t1)."""
    e = sk.ents[eid]
    c, rx, ry, rot = tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"]
    cr, sr = math.cos(rot), math.sin(rot)
    if "t0" in e:
        sp = geom.span(e["t0"], e["t1"])
        ts = [e["t0"] + sp * i / (n - 1) for i in range(n)]
    else:
        ts = [geom.TAU * i / n for i in range(n)]
    out = []
    for t in ts:
        p = geom.ellipse_at(c, rx, ry, rot, t)
        nx, ny = math.cos(t) / rx, math.sin(t) / ry            # normal de (x/rx)^2 + (y/ry)^2 = 1 en ejes locales
        L = math.hypot(nx, ny)
        nx, ny = nx / L, ny / L
        out.append((p, (nx * cr - ny * sr, nx * sr + ny * cr)))
    return out


def _poly_samples(poly, closed):
    """[(punto, normal a la izquierda)] de una polilínea."""
    n = len(poly)
    out = []
    for i in range(n):
        a = poly[i - 1] if (i > 0 or closed) else poly[i]
        b = poly[(i + 1) % n] if (i < n - 1 or closed) else poly[i]
        t = geom.unit(geom.sub(b, a))
        out.append((poly[i], (-t[1], t[0])))
    return out


def samples(sk, eid):
    """Puntos con normal de la curva, si está cerrada y cuántos puntos de paso tendrá la copia."""
    e = sk.ents[eid]
    if e["t"] == "E":
        closed = "t0" not in e
        return _ellipse_samples(sk, eid, 32 if closed else 17), closed
    poly = sk.spline_poly(eid)
    closed = bool(e.get("cl"))
    k = max(8, min(48, 4 * len(e["ps"])))
    idx = [round(i * (len(poly) - (0 if closed else 1)) / (k if closed else k - 1)) for i in range(k if closed else k)]
    poly = [tuple(poly[min(j, len(poly) - 1)]) for j in idx]
    return _poly_samples(poly, closed), closed


def offsets(sk):
    return [c for c in sk.cons if c["k"] == "OFFSET_C"]


def residual(sk, c):
    src, cp = c["r"]
    if sk.ents[src]["t"] in ("C", "A") and sk.ents[cp]["t"] in ("C", "A"):
        return [sk.ents[cp]["r"] - sk.ents[src]["r"] - c.get("s", 1) * c["v"]]
    return []


def res_len(sk, c):
    try:
        return len(residual(sk, c))
    except KeyError:
        return 0


def sync(sk):
    """Rehace las splines paralelas de elipses y splines (después de resolver, como los Mirror)."""
    for c in offsets(sk):
        src, cp = c["r"]
        if src not in sk.ents or cp not in sk.ents or sk.ents[cp]["t"] != "S" or sk.ents[src]["t"] not in ("E", "S"):
            continue
        sm, _closed = samples(sk, src)
        ps = sk.ents[cp]["ps"]
        if len(sm) != len(ps):
            continue
        sd = c.get("s", 1) * c["v"]
        for pid, (p, n) in zip(ps, sm):
            sk.pts[pid] = [p[0] + n[0] * sd, p[1] + n[1] * sd]


def marker(sk, c):
    """Dos puntos (en el original y en la copia) para dibujar la cota de la distancia."""
    src, cp = c["r"]
    if src not in sk.ents or cp not in sk.ents:
        return None
    e = sk.ents[src]
    if e["t"] in ("C", "A"):
        cen, r = sk.center_radius(src)
        a = 0.7 if e["t"] == "C" else e["a0"] + geom.span(e["a0"], e["a1"]) / 2
        return geom.polar(cen, r, a), geom.polar(cen, sk.ents[cp]["r"], a)
    sm, _closed = samples(sk, src)
    ps = sk.ents[cp]["ps"]
    k = len(sm) // 3
    if k >= len(ps):
        return None
    return sm[k][0], tuple(sk.pts[ps[k]])
