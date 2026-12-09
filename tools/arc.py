# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Herramientas de arco: tres puntos, centro, dinámico (sigue al cursor) y tangente (termina tangente a otra curva)."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom


def make_arc_3pt(sk, st, pts):
    """1.º inicio, 2.º final, 3.º un punto del arco (la curvatura)."""
    res = geom.arc_3pts(pts[0], pts[2], pts[1])
    if res is None:
        return False
    sk.add_arc(*res)
    return True


def make_arc_center(sk, st, pts):
    """1.º centro, 2.º inicio (radio), 3.º barrido que sigue al cursor (horario o antihorario)."""
    a = pts[0]
    r, a_s = geom.dist(a, pts[1]), geom.angle_of(a, pts[1])
    if r < 1e-9 or abs(st.sweep) < 1e-6:
        return False
    sk.add_arc(a, r, a_s if st.sweep > 0 else a_s + st.sweep, a_s + st.sweep if st.sweep > 0 else a_s)
    return True


def arc_tangent_start(sk, st, cur, tol):
    """Primer clic del arco tangente / dinámico: el extremo de una línea o de un arco, del que sale la tangente."""
    best, bd = None, tol
    for eid, e in sk.ents.items():
        if e["t"] == "L":
            a, b = sk.line_ends(eid)
            for pid, p, other in ((e["a"], a, b), (e["b"], b, a)):
                d = geom.dist(p, cur)
                if d <= bd:
                    best, bd = (p, geom.unit(geom.sub(p, other)), pid, eid), d
        elif e["t"] == "A":
            c, _r = sk.center_radius(eid)
            for w in ("s", "e"):
                p = sk.ref_pos("%s.%s" % (eid, w))
                d = geom.dist(p, cur)
                if d <= bd:
                    t = geom.perp(geom.unit(geom.sub(p, c)))
                    best, bd = (p, t if w == "e" else (-t[0], -t[1]), "%s.%s" % (eid, w), eid), d
    if best:
        st.pts, st.ref = [best[0]], [best[1:]]
        st.msg = ""
    else:
        st.msg = "Click the end of a line or arc to start a tangent arc"
    return False


def make_arc_dynamic(sk, st, pts):
    """Arco dinámico: sale tangente de un extremo y termina donde haces clic, con tangencia y unión automáticas."""
    end = pts[-1]
    s, (t, src, src_eid) = st.pts[0], st.ref[0]
    n, d = geom.perp(t), geom.sub(end, s)
    den = 2.0 * geom.dot(n, d)
    if abs(den) < 1e-12:                           # el final está sobre la tangente: no hay arco
        return False
    k = geom.dot(d, d) / den
    c = (s[0] + n[0] * k, s[1] + n[1] * k)
    a_s, a_e = geom.angle_of(c, s), geom.angle_of(c, end)
    ccw = k > 0
    eid = sk.add_arc(c, abs(k), a_s if ccw else a_e, a_e if ccw else a_s)
    sk.add_con({"k": "COINCIDENT", "r": [src, eid + (".s" if ccw else ".e")]})
    con = {"k": "TANGENT", "r": [src_eid, eid]}
    if sk.ents[src_eid]["t"] == "A":                # arco con arco: tangencia exterior o interior según el caso
        (c1, r1), (c2, r2) = sk.center_radius(src_eid), sk.center_radius(eid)
        dd = geom.dist(c1, c2)
        con["m"] = "int" if abs(dd - abs(r1 - r2)) < abs(dd - (r1 + r2)) else "ext"
    sk.add_con(con)
    return True


def _tangent_mode(sk, e1, e2):
    """'int' o 'ext' según cómo se tocan dos círculos o arcos ahora mismo."""
    (c1, r1), (c2, r2) = sk.center_radius(e1), sk.center_radius(e2)
    d = geom.dist(c1, c2)
    return "int" if abs(d - abs(r1 - r2)) < abs(d - (r1 + r2)) else "ext"


def _candidates_circle(s, n, C, R):
    """Centros (k) de arcos que salen de s con normal n y son tangentes al círculo (C, R)."""
    w = geom.sub(s, C)
    out = []
    for sg in (1, -1):
        for eps in (1, -1):
            den = 2 * (sg * eps * R - geom.dot(w, n))
            if abs(den) < 1e-12:
                continue
            k = (geom.dot(w, w) - R * R) / den
            if abs(k) < 1e-9 or (k > 0) != (eps > 0):
                continue
            c = (s[0] + n[0] * k, s[1] + n[1] * k)
            u = geom.unit(geom.sub(c, C))
            ts = [geom.add(c, geom.mul(u, abs(k))), geom.sub(c, geom.mul(u, abs(k)))]
            t = min(ts, key=lambda q: abs(geom.dist(q, C) - R))
            out.append((k, t))
    return out


def _candidates_line(sk, s, n, line):
    """Lo mismo para una línea (recta infinita) como objetivo."""
    q, q2 = sk.line_ends(line)
    m = geom.perp(geom.unit(geom.sub(q2, q)))
    sm, nm = geom.dot(geom.sub(s, q), m), geom.dot(n, m)
    out = []
    for eta in (1, -1):
        for eps in (1, -1):
            den = eta * eps - nm
            if abs(den) < 1e-12:
                continue
            k = sm / den
            if abs(k) < 1e-9 or (k > 0) != (eps > 0):
                continue
            c = (s[0] + n[0] * k, s[1] + n[1] * k)
            out.append((k, geom.sub(c, geom.mul(m, eta * abs(k)))))
    return out


def arc_tangent_end(sk, st, cur, tol):
    """Segundo clic del arco tangente: una línea, círculo o arco. El arco sale tangente del extremo elegido y
    termina tangente al objetivo (en el punto de tangencia más cercano al clic)."""
    s, (t, src, src_eid) = st.pts[0], st.ref[0]
    target = sk.nearest(cur, tol, ("L", "C", "A"))
    if not target or target == src_eid:
        st.msg = "Click the line, circle or arc the new arc must end tangent to"
        return False
    n = geom.perp(t)
    if sk.ents[target]["t"] == "L":
        cand = _candidates_line(sk, s, n, target)
    else:
        C, R = sk.center_radius(target)
        cand = _candidates_circle(s, n, C, R)
    if not cand:
        st.msg = "No tangent arc reaches that object from here"
        return False
    def score(kt):
        k0, t0 = kt
        c0 = (s[0] + n[0] * k0, s[1] + n[1] * k0)
        sweep = geom.span(geom.angle_of(c0, s), geom.angle_of(c0, t0)) if k0 > 0 else geom.span(geom.angle_of(c0, t0), geom.angle_of(c0, s))
        return (sweep > math.pi + 1e-6, geom.dist(t0, cur))     # primero arcos de media vuelta o menos, luego el más cercano al clic
    k, end = min(cand, key=score)
    c = (s[0] + n[0] * k, s[1] + n[1] * k)
    a_s, a_e = geom.angle_of(c, s), geom.angle_of(c, end)
    ccw = k > 0
    eid = sk.add_arc(c, abs(k), a_s if ccw else a_e, a_e if ccw else a_s)
    sk.add_con({"k": "COINCIDENT", "r": [src, eid + (".s" if ccw else ".e")]})
    for other in (src_eid, target):
        con = {"k": "TANGENT", "r": [other, eid]}
        if sk.ents[other]["t"] != "L":
            con["m"] = _tangent_mode(sk, other, eid)
        sk.add_con(con)
    st.reset()
    return True
