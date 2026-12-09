# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Trim con splines: dónde cortan las demás curvas a una spline, cómo se recorta, y los cortes que una spline hace a las demás.
Un trozo recortado queda como spline Fit Point que pasa por la forma que tenía (los extremos nuevos se pegan a lo que cortó)."""

from __future__ import annotations

import math

from . import geometry_2d as geom
from . import spline as spl


def _dense(sk, eid):
    """Polilínea densa de la spline (cerrada: con el primer punto repetido al final)."""
    e = sk.ents[eid]
    pl = spl.sample(e["k"], [tuple(sk.pts[p]) for p in e["ps"]], e.get("cl", False), 24)
    return pl + [pl[0]] if e.get("cl") else pl


def _others(sk, eid):
    """Polilíneas de todas las demás entidades (cerradas con el primer punto repetido)."""
    out = []
    for oid, pl, cl in sk.polylines():
        if oid != eid and not sk.ents[oid].get("cn") and len(pl) > 1:
            if sk.ents[oid]["t"] == "E" or sk.ents[oid]["t"] == "C":
                pl = _fine(sk, oid, pl)
            out.append((oid, pl + [pl[0]] if cl else pl))
    return out


def _fine(sk, oid, pl):
    e = sk.ents[oid]
    if e["t"] == "C":
        c, r = sk.center_radius(oid)
        return geom.circle_points(c, r, 180)
    return geom.ellipse_points(tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"], 180) if "t0" not in e else pl


def cut_info(sk, eid):
    """Dónde cortan (o tocan, si son tangentes) las demás curvas a la spline: [(s, id de la curva, punto)], sin contar sus extremos.
    s es el índice + fracción en la polilínea densa."""
    from . import spline_tan
    P = _dense(sk, eid)
    end = len(P) - 1
    found = []
    for oid, Q in _others(sk, eid):
        for s, _u, p in spl.intersections(P, Q):
            if 1e-6 < s < end - 1e-6:
                found.append((s, oid, p))
    closed = bool(sk.ents[eid].get("cl"))
    tol = 1e-3 * max(1.0, sk.extent())
    for c in sk.cons:                                    # tangentes: tocan sin cruzar, la intersección normal no las ve
        if c["k"] != "TANGENT" or eid not in c["r"]:
            continue
        oid = c["r"][1] if c["r"][0] == eid else c["r"][0]
        if oid not in sk.ents or oid == eid or sk.ents[oid]["t"] == "S" or sk.ents[oid].get("cn"):
            continue
        ex = [x for x in spline_tan.extremes(P[:-1] if closed else P, spline_tan.sdf(sk, oid), closed) if abs(x[0]) <= tol]
        if ex:
            _v, s, p = min(ex, key=lambda x: abs(x[0]))
            if 1e-6 < s < end - 1e-6:
                found.append((s, oid, p))
    out = []
    for item in sorted(found, key=lambda x: x[0]):
        if not out or item[0] - out[-1][0] > 1e-4:
            out.append(item)
    return out


def spline_cuts(sk, eid):
    """Parámetros s (índice + fracción en la polilínea densa) donde otras curvas cortan o tocan la spline, sin contar sus extremos."""
    return [s for s, _o, _p in cut_info(sk, eid)]


def snap_to(sk, oid, p):
    """Punto de la curva oid más cercano a p (el corte de dos polilíneas casi nunca cae exacto sobre la curva real)."""
    e = sk.ents.get(oid)
    if not e:
        return p
    if e["t"] == "L":
        a, b = sk.line_ends(oid)
        return geom.lerp(a, b, min(1.0, max(0.0, geom.seg_param(p, a, b))))
    if e["t"] in ("C", "A"):
        c, r = sk.center_radius(oid)
        return geom.polar(c, r, geom.angle_of(c, p)) if geom.dist(c, p) > 1e-12 else p
    if e["t"] == "E":
        c = tuple(sk.pts[e["c"]])
        t = geom.ellipse_extreme_param(c, e["rx"], e["ry"], e["rot"], p)
        return geom.ellipse_at(c, e["rx"], e["ry"], e["rot"], t)
    if e["t"] == "S":
        pl = sk.spline_poly(oid, closed_loop=True)
        return spl.point_at(pl, spl.closest(pl, p)[1])
    return p


def cuts_on(sk, eid, polyline, closed=False):
    """Cruces de las splines con una polilínea ajena (la de una línea, círculo...): [(parámetro en ella, punto)]."""
    out = []
    for sid, e in sk.ents.items():
        if e["t"] != "S" or sid == eid or e.get("cn"):
            continue
        out += [(s, p) for s, _u, p in spl.intersections(polyline, _dense(sk, sid))]
    return out


def line_params(sk, eid):
    """Parámetros (0..1) donde las splines cortan a la línea eid."""
    a, b = sk.line_ends(eid)
    return [u for u, _p in cuts_on(sk, eid, [a, b])]


def round_angles(sk, eid, cen, rad):
    """Ángulos donde las splines cortan al círculo / arco eid."""
    out = []
    for _u, p in cuts_on(sk, eid, geom.circle_points(cen, rad, 360) + [geom.polar(cen, rad, 0.0)]):
        out.append(geom.angle_of(cen, p) % geom.TAU)
    return out


def ellipse_params(sk, eid, c, rx, ry, rot):
    out = []
    pl = geom.ellipse_points(c, rx, ry, rot, 360)
    for _u, p in cuts_on(sk, eid, pl + [pl[0]]):
        out.append(geom.ellipse_param(c, rx, ry, rot, p))
    return out


def pieces(sk, eid):
    """Trozos en que las intersecciones dividen la spline (para el trim por trazo y el resaltado)."""
    e = sk.ents[eid]
    P = _dense(sk, eid)
    end = len(P) - 1
    cuts = spline_cuts(sk, eid)
    if e.get("cl"):
        spans = [(cuts[i], cuts[(i + 1) % len(cuts)]) for i in range(len(cuts))] if len(cuts) > 1 else [(0.0, float(end))]
    else:
        b = [0.0] + cuts + [float(end)]
        spans = list(zip(b, b[1:]))
    out = []
    for lo, hi in spans:
        poly = spl_cut(P, lo, hi, end)
        out.append({"mid": poly[len(poly) // 2], "poly": poly})
    return out


def spl_cut(P, lo, hi, end):
    if hi >= lo:
        return spl.cut(P, lo, hi)
    return spl.cut(P, lo, float(end)) + spl.cut(P, 0.0, hi)[1:]            # tramo que pasa por el principio (cerrada)


def _piece(sk, e, P, lo, hi, end, joins, per, ends=None):
    """Crea un trozo [lo, hi] como spline Fit; reutiliza los puntos extremos originales si el trozo llega al extremo.
    ends: {s: (curva que cortó, punto exacto sobre ella)}: los extremos nuevos se colocan justo ahí y se pegan a esa curva."""
    ends = ends or {}
    poly = spl_cut(P, lo, hi, end)
    L = spl.poly_len(poly)
    unit = max(spl.poly_len(P) / max(end, 1) * per, 1e-9)
    m = max(3, int(round(L / unit)) + 1)
    pos = spl.resample(poly, m)
    for k, s in ((0, lo), (m - 1, hi)):
        if s in ends:
            pos[k] = ends[s][1]
    ids = []
    for k, p in enumerate(pos):
        if k == 0 and lo <= 1e-9 and not e.get("cl"):
            ids.append(e["ps"][0])
        elif k == m - 1 and hi >= end - 1e-9 and not e.get("cl"):
            ids.append(e["ps"][-1])
        else:
            before = set(sk.pts)
            q = sk.connect(p)
            ids.append(q)
            if k in (0, m - 1) and q not in before:
                joins.append((q, p, ends.get(lo if k == 0 else hi, (None,))[0]))
    clean = [q for i, q in enumerate(ids) if i == 0 or q != ids[i - 1]]
    if len(clean) < 2:
        return None
    eid = sk.nid("s")
    sk.ents[eid] = {"t": "S", "k": "FIT", "ps": clean, "cl": False}
    if "n" in e:
        sk.ents[eid]["n"] = e["n"]
    if e.get("cn"):
        sk.ents[eid]["cn"] = True
    return eid


def trim_spline(sk, eid, click):
    from .trim import _retarget, attach
    e = sk.ents[eid]
    P = _dense(sk, eid)
    end = len(P) - 1
    per = max(6, min(24, sk.res // 2))
    info = cut_info(sk, eid)
    cuts = [s for s, _o, _p in info]
    ends = {s: (o, snap_to(sk, o, p)) for s, o, p in info}
    if not cuts:
        sk.delete_entity(eid)
        return "Spline removed"
    sc = spl.closest(P, click)[1]
    spans = []
    if e.get("cl"):
        if len(cuts) == 1:
            sk.delete_entity(eid)
            return "Spline removed (it only touched at one point)"
        prev = max([t for t in cuts if t <= sc] or [cuts[-1]])
        nxt = min([t for t in cuts if t > sc] or [cuts[0]])
        spans.append((nxt, prev))
    else:
        lo = max([0.0] + [t for t in cuts if t <= sc])
        hi = min([float(end)] + [t for t in cuts if t >= sc])
        if lo > 1e-9:
            spans.append((0.0, lo))
        if hi < end - 1e-9:
            spans.append((hi, float(end)))
    joins, made = [], []
    for lo, hi in spans:
        m = _piece(sk, e, P, lo, hi, end, joins, per, ends)
        if m:
            made.append(m)
    if made:
        _retarget(sk, eid, made)
    for q, pos, cutter in joins:                          # los extremos nuevos quedan sobre lo que cortó
        attach(sk, q, pos, set(made) | {eid}, cutter)
    _drop_lost_tangents(sk, made)
    del sk.ents[eid]
    sk.gc()
    return "Spline trimmed (the kept part is a Fit Point spline)"


def _drop_lost_tangents(sk, made):
    """Un trozo recortado conserva la tangencia si todavía toca a la curva: dentro del trozo o justo en uno de sus extremos
    (el corte se hizo en el punto de tangencia). Si ya no la toca, pierde esa restricción (si no, no se podría cumplir)."""
    from . import spline_tan
    tol = 1e-3 * max(1.0, sk.extent())
    keep = []
    for c in sk.cons:
        if c["k"] == "TANGENT" and any(x in made for x in c["r"]):
            sp = c["r"][0] if c["r"][0] in made else c["r"][1]
            ot = c["r"][1] if sp == c["r"][0] else c["r"][0]
            if sk.ents[ot]["t"] != "S":
                c.pop("end", None)
                if abs(spline_tan.tangent_value(sk, sp, ot)) > tol or _only_end_touch(sk, sp, ot, tol):
                    for end in (0, -1):
                        v = spline_tan.end_state(sk, sp, ot, end)
                        if abs(v[0]) <= tol:
                            c["end"] = end
                            break
                    else:
                        continue
        keep.append(c)
    sk.cons = keep


def _only_end_touch(sk, sp, ot, tol):
    """¿La spline toca a ot solo en un extremo (no hay contacto tangente dentro)?"""
    from . import spline_tan
    P, closed = spline_tan.spline_points(sk, sp)
    ex = spline_tan.extremes(P, spline_tan.sdf(sk, ot), closed)
    return not any(abs(v) <= tol for v, _s, _p in ex)
