# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Trim con elipses: dónde cortan las demás curvas a una elipse (o tramo de elipse) y cómo se recorta."""

from __future__ import annotations

from . import geometry_2d as geom

N_SCAN = 720


def frame(sk, eid):
    e = sk.ents[eid]
    return tuple(sk.pts[e["c"]]), e["rx"], e["ry"], e["rot"]


def on_range(e, t, eps=1e-7):
    """¿El parámetro t cae en el tramo de la elipse? (una elipse entera siempre)."""
    return "t0" not in e or (t - e["t0"]) % geom.TAU <= geom.span(e["t0"], e["t1"]) + eps


def line_cut_params(sk, eid, a, b):
    """Parámetros u (0..1 sobre a-b) donde la recta corta a la elipse eid (se ve como círculo al estirar los ejes)."""
    c, rx, ry, rot = frame(sk, eid)
    e = sk.ents[eid]
    cr, sr = geom.math.cos(rot), geom.math.sin(rot)

    def loc(p):
        dx, dy = p[0] - c[0], p[1] - c[1]
        return ((dx * cr + dy * sr) / rx, (-dx * sr + dy * cr) / ry)
    out = []
    for u in geom.line_circle(loc(a), loc(b), (0.0, 0.0), 1.0):
        p = geom.lerp(a, b, u)
        if on_range(e, geom.ellipse_param(c, rx, ry, rot, p)):
            out.append(u)
    return out


def contact(sk, el, oid, far=False):
    """Punto de la elipse el donde la toca tangencialmente la línea / círculo / arco oid."""
    c, rx, ry, rot = frame(sk, el)
    o = sk.ents[oid]
    if o["t"] == "L":
        a, b = sk.line_ends(oid)
        d = geom.unit(geom.sub(b, a))
        n = (-d[1], d[0])
        ex, ey = (geom.math.cos(rot), geom.math.sin(rot)), (-geom.math.sin(rot), geom.math.cos(rot))
        nx, ny = geom.dot(n, ex), geom.dot(n, ey)
        h = max(geom.math.hypot(rx * nx, ry * ny), 1e-12)
        s = 1.0 if geom.dot(n, geom.sub(a, c)) >= 0 else -1.0
        return (c[0] + s * (rx * rx * nx * ex[0] + ry * ry * ny * ey[0]) / h,
                c[1] + s * (rx * rx * nx * ex[1] + ry * ry * ny * ey[1]) / h)
    cen, _r = sk.center_radius(oid)
    return geom.ellipse_at(c, rx, ry, rot, geom.ellipse_extreme_param(c, rx, ry, rot, cen, far))


def implicit_fn(sk, oid):
    """Función que vale 0 sobre la entidad oid (círculo, arco o elipse) y cambia de signo al cruzarla."""
    o = sk.ents[oid]
    if o["t"] == "E":
        c, rx, ry, rot = frame(sk, oid)
        return lambda p: geom.ellipse_implicit(c, rx, ry, rot, p)
    c, r = sk.center_radius(oid)
    return lambda p: geom.dist(p, c) - r


def _in_other(sk, oid, p):
    o = sk.ents[oid]
    if o["t"] == "A":
        return geom.in_arc(geom.angle_of(sk.center_radius(oid)[0], p), o["a0"], o["a1"], 1e-7)
    if o["t"] == "E":
        c, rx, ry, rot = frame(sk, oid)
        return on_range(o, geom.ellipse_param(c, rx, ry, rot, p))
    return True


def scan_roots(fn, point_at, lo, hi, n=N_SCAN):
    """Raíces de fn(point_at(t)) en [lo, hi] (cambios de signo, afinados por bisección)."""
    out = []
    ts = [lo + (hi - lo) * i / n for i in range(n + 1)]
    vs = [fn(point_at(t)) for t in ts]
    for i in range(n):
        v0, v1 = vs[i], vs[i + 1]
        if v0 == 0.0:
            out.append(ts[i])
        elif v0 * v1 < 0:
            a, b, fa = ts[i], ts[i + 1], v0
            for _ in range(48):
                m = (a + b) / 2
                fm = fn(point_at(m))
                if fa * fm <= 0:
                    b = m
                else:
                    a, fa = m, fm
            out.append((a + b) / 2)
    return out


def ellipse_cuts(sk, eid):
    """Parámetros t (0..2pi) donde las otras curvas cortan a la elipse eid (ya dentro de su tramo)."""
    e = sk.ents[eid]
    c, rx, ry, rot = frame(sk, eid)
    at = lambda t: geom.ellipse_at(c, rx, ry, rot, t)      # noqa: E731
    out = []
    for oid, o in sk.ents.items():
        if oid == eid:
            continue
        if o["t"] == "L":
            a, b = sk.line_ends(oid)
            for u in line_cut_params(sk, eid, a, b):
                if -1e-9 <= u <= 1 + 1e-9:
                    out.append(geom.ellipse_param(c, rx, ry, rot, geom.lerp(a, b, u)))
        elif o["t"] in ("C", "A", "E"):
            fn = implicit_fn(sk, oid)
            for t in scan_roots(fn, at, 0.0, geom.TAU):
                if _in_other(sk, oid, at(t)):
                    out.append(t % geom.TAU)
    from .trim_cuts import dedupe, tangent_points
    from .trim_spline import ellipse_params
    out += ellipse_params(sk, eid, c, rx, ry, rot)
    out += [geom.ellipse_param(c, rx, ry, rot, p) for p in tangent_points(sk, eid)]      # contactos tangentes
    out = [t for t in out if on_range(e, t)]
    return dedupe(out, 1e-7)


def cuts_on_round(sk, eid, cen, rad):
    """Ángulos donde las elipses cortan a un círculo / arco (se suman a los de las demás curvas)."""
    out = []
    at = lambda a: geom.polar(cen, rad, a)                    # noqa: E731
    for oid, o in sk.ents.items():
        if o["t"] != "E" or oid == eid:
            continue
        c, rx, ry, rot = frame(sk, oid)
        for a in scan_roots(lambda p: geom.ellipse_implicit(c, rx, ry, rot, p), at, 0.0, geom.TAU):
            if on_range(o, geom.ellipse_param(c, rx, ry, rot, at(a))):
                out.append(a % geom.TAU)
    return out


def trim_ellipse(sk, eid, click):
    """Recorta una elipse o un tramo de elipse: queda un tramo con el mismo centro y semiejes."""
    from .trim import _retarget
    from .trim_cuts import dedupe
    e = sk.ents[eid]
    c, rx, ry, rot = frame(sk, eid)
    cuts = ellipse_cuts(sk, eid)
    tc = geom.ellipse_param(c, rx, ry, rot, click)

    def make(t0, t1):
        new = sk.nid("e")
        sk.ents[new] = {"t": "E", "c": e["c"], "rx": rx, "ry": ry, "rot": rot, "t0": t0 % geom.TAU, "t1": t1 % geom.TAU}
        if "n" in e:
            sk.ents[new]["n"] = e["n"]
        if e.get("cn"):
            sk.ents[new]["cn"] = True
        joins = []
        for key, t in (("a", t0), ("b", t1)):               # los extremos son puntos: se atan a la curva y a lo que cortó
            pos = geom.ellipse_at(c, rx, ry, rot, t)
            before = set(sk.pts)
            q = sk.connect(pos)
            sk.ents[new][key] = q
            sk.cons.append({"k": "ONCIRCLE", "r": [q, new]})
            if q not in before:
                joins.append((q, pos))
        return new, joins

    def finish(spans):
        made = [make(*sp_) for sp_ in spans]
        pieces = [m[0] for m in made]
        _retarget(sk, eid, pieces)
        for p_, q_ in zip(pieces, pieces[1:]):               # los trozos siguen siendo la misma elipse
            sk.cons.append({"k": "EQUAL", "r": [p_, q_], "same": True})
        for _p, joins in made:
            for q, pos in joins:
                from .trim import attach
                attach(sk, q, pos, set(pieces) | {eid})
        del sk.ents[eid]
        sk.gc()
        sk.sync_ellipse_arcs()
    if "t0" not in e:
        if not cuts:
            sk.delete_entity(eid)
            return "Ellipse removed"
        if len(cuts) == 1:                               # un solo punto de contacto: no queda tramo que conservar
            sk.delete_entity(eid)
            return "Ellipse removed (it only touched at one point)"
        prev = max([t for t in cuts if t <= tc] or [cuts[-1]])
        nxt = min([t for t in cuts if t > tc] or [cuts[0]])
        finish([(nxt, prev)])
        return "Ellipse trimmed (center and axes kept)"
    t0, t1 = e["t0"], e["t1"]
    sp = geom.span(t0, t1)
    rel = dedupe([(t - t0) % geom.TAU for t in cuts if 1e-9 < (t - t0) % geom.TAU < sp - 1e-9], 1e-9)
    sc = (tc - t0) % geom.TAU
    if not rel:
        sk.delete_entity(eid)
        return "Ellipse arc removed"
    lo = max([0.0] + [t for t in rel if t <= sc])
    hi = min([sp] + [t for t in rel if t >= sc])
    spans = []
    if lo > 1e-9:
        spans.append((t0, t0 + lo))
    if hi < sp - 1e-9:
        spans.append((t0 + hi, t1))
    finish(spans)
    return "Ellipse arc trimmed"


def ellipse_pieces(sk, eid):
    """Trozos en que las intersecciones dividen la elipse (para el trim por trazo)."""
    e = sk.ents[eid]
    c, rx, ry, rot = frame(sk, eid)
    cuts = ellipse_cuts(sk, eid)
    if "t0" in e:
        t0, sp = e["t0"], geom.span(e["t0"], e["t1"])
        rel = [0.0] + [t for t in sorted((t - t0) % geom.TAU for t in cuts) if 1e-9 < t < sp - 1e-9] + [sp]
        spans = [(t0 + lo, t0 + hi) for lo, hi in zip(rel, rel[1:])]
    elif len(cuts) < 2:
        spans = [(0.0, geom.TAU - 1e-9)]
    else:
        spans = [(cuts[i], cuts[(i + 1) % len(cuts)]) for i in range(len(cuts))]
    out = []
    for lo, hi in spans:
        sp = geom.span(lo, hi)
        out.append({"mid": geom.ellipse_at(c, rx, ry, rot, lo + sp / 2), "poly": geom.ellipse_arc_points(c, rx, ry, rot, 96, lo, hi)})
    return out
