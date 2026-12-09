# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Offset: copia paralela de una línea, un arco, un círculo o una cadena de ellos, a la distancia que marca el cursor.
Elipses y splines: ver offset_curve.py (la paralela sale como spline)."""

from __future__ import annotations

from ..core import geometry_2d as geom

KINDS = ("L", "A")


def _ends(sk, eid):
    e = sk.ents[eid]
    if e["t"] == "L":
        return sk.line_ends(eid)
    return sk.ref_pos(eid + ".s"), sk.ref_pos(eid + ".e")


def chain_of(sk, eid):
    """Cadena de líneas y arcos unidos por sus extremos que contiene a eid: ([(id, adelante)], cerrada)."""
    tol = 1e-7 * max(1.0, sk.extent())
    pool = [o for o, e in sk.ents.items() if e["t"] in KINDS and not e.get("cn")]
    if eid not in pool:
        return [], False
    used, chain = {eid}, [(eid, True)]

    def find(pos):
        for o in pool:
            if o in used:
                continue
            s, e = _ends(sk, o)
            if geom.dist(s, pos) <= tol:
                return o, True
            if geom.dist(e, pos) <= tol:
                return o, False
        return None
    while True:                                        # hacia delante
        s, e = _ends(sk, chain[-1][0])
        nxt = find(e if chain[-1][1] else s)
        if not nxt:
            break
        used.add(nxt[0])
        chain.append(nxt)
    while True:                                        # hacia atrás
        s, e = _ends(sk, chain[0][0])
        nxt = find(s if chain[0][1] else e)
        if not nxt:
            break
        used.add(nxt[0])
        chain.insert(0, (nxt[0], not nxt[1]))
    a = _trav(sk, chain[0])
    b = _trav(sk, chain[-1])
    closed = len(chain) > 2 and geom.dist(a[0], b[1]) <= tol
    return chain, closed


def _trav(sk, item):
    """(inicio, fin) de la entidad recorrida en el sentido de la cadena."""
    s, e = _ends(sk, item[0])
    return (s, e) if item[1] else (e, s)


def signed_distance(sk, chain, k, cur):
    """Distancia con signo del cursor a la entidad k de la cadena: positiva a la izquierda del recorrido."""
    eid, fwd = chain[k]
    e = sk.ents[eid]
    s, t = _trav(sk, chain[k])
    if e["t"] == "L":
        return geom.cross(geom.unit(geom.sub(t, s)), geom.sub(cur, s))
    c, r = sk.center_radius(eid)
    d = geom.dist(cur, c)
    return (r - d) if fwd else (d - r)            # arco antihorario: la izquierda mira al centro


def make_offset(sk, st, cur, typed=None):
    """Segundo clic de Offset: crea la copia a la distancia del cursor (o la tecleada). True si cambió el sketch."""
    eid = st.ref[0]
    if eid not in sk.ents:
        st.reset()
        return False
    e = sk.ents[eid]
    typed = typed or {}
    if e["t"] == "C":
        c, r = sk.center_radius(eid)
        d = geom.dist(cur, c)
        nr = (r + (1 if d >= r else -1) * typed["distance"]) if "distance" in typed else d
        if nr < 1e-9:
            st.msg = "Offset too large"
            return False
        new = sk.add_circle(c, nr)
        if sk.ents[new]["c"] != sk.ents[eid]["c"]:
            sk.cons.append({"k": "CONCENTRIC", "r": [eid, new]})
        sk.cons.append({"k": "OFFSET_C", "r": [eid, new], "v": abs(nr - r), "s": 1 if nr > r else -1})   # distancia acotable
        st.reset()
        return True
    if e["t"] in ("E", "S"):                              # elipse / spline: la paralela sale como spline (como en AutoCAD)
        from . import offset_curve
        sd = offset_curve.signed_distance(sk, eid, cur)
        if "distance" in typed:
            sd = typed["distance"] * (1.0 if sd >= 0 else -1.0)
        if offset_curve.make(sk, eid, sd) is None:
            st.msg = "Offset too large for this curve"
            return False
        st.reset()
        return True
    chain, closed = chain_of(sk, eid)
    if not chain:
        st.reset()
        return False
    k = next(i for i, it in enumerate(chain) if it[0] == eid)
    sd = signed_distance(sk, chain, k, cur)
    if "distance" in typed:
        sd = typed["distance"] * (1.0 if sd >= 0 else -1.0)
    if abs(sd) < 1e-9:
        return False
    built = _build(sk, chain, closed, sd)
    if not built:
        st.msg = "Offset too large for this shape"
        return False
    st.reset()
    return True


def _curve(sk, item, sd):
    """Curva desplazada de una entidad de la cadena: ('L', p0, u) o ('A', c, r')."""
    eid, fwd = item
    s, t = _trav(sk, item)
    if sk.ents[eid]["t"] == "L":
        u = geom.unit(geom.sub(t, s))
        n = geom.perp(u)
        return ("L", geom.add(s, geom.mul(n, sd)), u)
    c, r = sk.center_radius(eid)
    nr = r - sd if fwd else r + sd
    return ("A", c, nr)


def _end_point(sk, item, cv, at_end):
    """Extremo de la curva desplazada, en el inicio o en el fin del recorrido."""
    s, t = _trav(sk, item)
    base = t if at_end else s
    if cv[0] == "L":
        return geom.add(base, geom.mul(geom.perp(cv[2]), geom.dot(geom.sub(cv[1], s), geom.perp(cv[2]))))
    return geom.polar(cv[1], cv[2], geom.angle_of(cv[1], base))


def _joint(sk, item_i, cv_i, item_j, cv_j, orig):
    """Punto de unión de dos curvas desplazadas (el más cercano a la unión original)."""
    cands = []
    if cv_i[0] == "L" and cv_j[0] == "L":
        r = geom.line_line(cv_i[1], geom.add(cv_i[1], cv_i[2]), cv_j[1], geom.add(cv_j[1], cv_j[2]))
        if r:
            cands = [geom.add(cv_i[1], geom.mul(cv_i[2], r[0]))]
    elif cv_i[0] == "A" and cv_j[0] == "A":
        cands = geom.circle_circle(cv_i[1], cv_i[2], cv_j[1], cv_j[2])
    else:
        ln, ci = (cv_i, cv_j) if cv_i[0] == "L" else (cv_j, cv_i)
        for t in geom.line_circle(ln[1], geom.add(ln[1], ln[2]), ci[1], ci[2]):
            cands.append(geom.add(ln[1], geom.mul(ln[2], t)))
    if not cands:
        return None
    return min(cands, key=lambda q: geom.dist(q, orig))


def _build(sk, chain, closed, sd):
    """Crea las entidades desplazadas de la cadena. False si la forma no admite esa distancia."""
    curves = []
    for it in chain:
        cv = _curve(sk, it, sd)
        if cv[0] == "A" and cv[2] < 1e-9:
            return False
        curves.append(cv)
    n = len(chain)
    starts, ends = [None] * n, [None] * n
    for i in range(n):
        j = (i + 1) % n
        if i == n - 1 and not closed:
            ends[i] = _end_point(sk, chain[i], curves[i], True)
            continue
        orig = _trav(sk, chain[i])[1]
        pt = _joint(sk, chain[i], curves[i], chain[j], curves[j], orig)
        pt = pt or _end_point(sk, chain[i], curves[i], True)
        ends[i], starts[j] = pt, pt
    if not closed:
        starts[0] = _end_point(sk, chain[0], curves[0], False)
    new = []
    for i, it in enumerate(chain):
        cv, p, q = curves[i], starts[i], ends[i]
        if geom.dist(p, q) < 1e-9 and cv[0] == "L":
            return False
        if cv[0] == "L":
            new.append(("L", it[0], p, q))
        else:
            a_s, a_e = geom.angle_of(cv[1], p), geom.angle_of(cv[1], q)
            new.append(("A", it[0], cv[1], cv[2], a_s, a_e, it[1]))
    for item in new:
        if item[0] == "L":
            nid = sk.add_line(item[2], item[3])
            sk.cons.append({"k": "PARALLEL", "r": [nid, item[1]]})
        else:
            _k, _old, c, r, a_s, a_e, fwd = item
            if fwd:
                sk.add_arc(c, r, a_s, a_e)
            else:
                sk.add_arc(c, r, a_e, a_s)
    return True


def distance_of(sk, st, cur):
    """Distancia (sin signo) que tendría la copia con el cursor donde está, para mostrarla en vivo."""
    if not st.ref or st.ref[0] not in sk.ents:
        return 0.0
    e = sk.ents[st.ref[0]]
    if e["t"] == "C":
        c, r = sk.center_radius(st.ref[0])
        return abs(geom.dist(cur, c) - r)
    if e["t"] in ("E", "S"):
        from . import offset_curve
        return abs(offset_curve.signed_distance(sk, st.ref[0], cur))
    chain, _closed = chain_of(sk, st.ref[0])
    if not chain:
        return 0.0
    k = next(i for i, it in enumerate(chain) if it[0] == st.ref[0])
    return abs(signed_distance(sk, chain, k, cur))
