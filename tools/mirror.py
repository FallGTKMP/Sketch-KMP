# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Mirror: copias simétricas de varias entidades respecto a una o más líneas (ejes), con restricción sincronizable."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom


def _reflect_copy(sk, eid, axis_eid):
    """Crea el reflejo de una entidad respecto a la línea eje. Devuelve el id de la copia o None."""
    A, B = sk.line_ends(axis_eid)
    if geom.dist(A, B) < 1e-9:
        return None
    u = geom.unit(geom.sub(B, A))
    phi = math.atan2(u[1], u[0])

    def R(p):
        v = geom.sub(p, A)
        proj = geom.mul(u, geom.dot(v, u))
        return geom.add(A, geom.sub(geom.mul(proj, 2), v))
    e = sk.ents[eid]
    t = e["t"]
    new = None
    if t == "L":
        a, b = sk.line_ends(eid)
        new = sk.add_line(R(a), R(b))
    elif t == "C":
        c, r = sk.center_radius(eid)
        new = sk.add_circle(R(c), r)
    elif t == "A":
        c, r = sk.center_radius(eid)
        new = sk.add_arc(R(c), r, 2 * phi - e["a1"], 2 * phi - e["a0"])
    elif t == "P":
        new = sk.add_point_ent(R(tuple(sk.pts[e["p"]])))
    elif t == "S":
        new = sk.add_spline(e["k"], [R(tuple(sk.pts[p])) for p in e["ps"]], e.get("cl", False))
    elif t == "E":
        new = sk.nid("e")
        sk.ents[new] = {"t": "E", "c": sk.connect(R(tuple(sk.pts[e["c"]]))), "rx": e["rx"], "ry": e["ry"], "rot": 2 * phi - e["rot"],
                        **({"t0": -e["t1"], "t1": -e["t0"]} if "t0" in e else {})}
        if "a" in e and "b" in e:                         # tramo de elipse: el reflejo invierte el sentido (a <-> b)
            from .pattern import ellipse_ends
            ellipse_ends(sk, e, new, R(tuple(sk.pts[e["b"]])), R(tuple(sk.pts[e["a"]])))
    if new and e.get("cn"):
        sk.ents[new]["cn"] = True
    return new


def mirror_group(sk, eids, axes, sync=True):
    """Refleja eids respecto a cada eje y deja UNA restricción Mirror con todo. Devuelve cuántas copias creó."""
    axes = [a for a in axes if a in sk.ents and sk.ents[a]["t"] == "L"]
    pairs = []
    for ax in axes:
        for eid in eids:
            if eid == ax or eid in axes or eid not in sk.ents:
                continue
            new = _reflect_copy(sk, eid, ax)
            if new:
                pairs.append([eid, new, ax])
    if pairs:
        sk.cons.append({"k": "MIRROR_C", "r": sorted({x for p in pairs for x in p} | set(axes)),
                        "axes": list(axes), "pairs": pairs, "sync": bool(sync)})
        sk.sync_mirrors()
    return len(pairs)


def toggle_sync(sk, idxs):
    """Sincroniza o desincroniza los Mirror de esos índices (si todos estaban sincronizados, los suelta)."""
    cs = [sk.cons[i] for i in idxs if i < len(sk.cons) and sk.cons[i]["k"] in ("MIRROR_C", "CLONE_C")]
    if not cs:
        return None
    new = not all(c.get("sync", True) for c in cs)
    for c in cs:
        c["sync"] = new
    return new


def _key(sk, eid):
    """Un punto representativo de la entidad (para emparejar originales con copias)."""
    e = sk.ents[eid]
    if e["t"] == "L":
        a, b = sk.line_ends(eid)
        return geom.lerp(a, b, 0.5)
    if e["t"] == "P":
        return tuple(sk.pts[e["p"]])
    return tuple(sk.pts[e["c"]])


def orient_pairs(sk, pairs, reflect=None):
    """Pone cada línea copia 'en el mismo sentido' que su original (a con a, b con b). Si se dibujó al revés, las dos
    puntas se cruzarían en los vértices compartidos y la copia se rompería. Con reflect (función de reflejo por par)
    elige el sentido por la geometría; si no, por coherencia con los vértices ya emparejados.
    Devuelve True si todo encaja (y aplica los giros), False si las formas no coinciden (no toca nada)."""
    a2b, b2a, flips = {}, {}, []
    for pr in pairs:
        s, cp = pr[0], pr[1]
        es, ec = sk.ents.get(s), sk.ents.get(cp)
        if not es or not ec or es["t"] != "L" or ec["t"] != "L":
            continue
        opts = [(ec["a"], ec["b"], False), (ec["b"], ec["a"], True)]
        if reflect is not None:
            R = reflect(pr)
            if R is not None:
                ra, rb = R(tuple(sk.pts[es["a"]])), R(tuple(sk.pts[es["b"]]))
                straight = geom.dist(ra, sk.pts[ec["a"]]) + geom.dist(rb, sk.pts[ec["b"]])
                swapped = geom.dist(ra, sk.pts[ec["b"]]) + geom.dist(rb, sk.pts[ec["a"]])
                if swapped < straight:
                    opts.reverse()
        for ca, cb, flip in opts:
            if a2b.get(es["a"], ca) == ca and a2b.get(es["b"], cb) == cb and b2a.get(ca, es["a"]) == es["a"] and b2a.get(cb, es["b"]) == es["b"]:
                a2b[es["a"]], a2b[es["b"]], b2a[ca], b2a[cb] = ca, cb, es["a"], es["b"]
                if flip:
                    flips.append(cp)
                break
        else:
            return False
    for cp in flips:
        ec = sk.ents[cp]
        ec["a"], ec["b"] = ec["b"], ec["a"]
    return True


def with_centers(sk, ids):
    """Añade los puntos centro (construcción) de los rectángulos / polígonos / ranuras cuyos lados están en ids:
    así el centro también se sincroniza y no tira de la copia."""
    ids = list(ids)
    have = set(ids)
    for c in sk.cons:
        if c["k"] in ("RECT_C", "POLYGON_C", "MIDPOINT") and any(r in have for r in c["r"]):
            for r in c["r"]:
                if r in sk.pts:
                    q = next((e for e, en in sk.ents.items() if en["t"] == "P" and en["p"] == r), None)
                    if q and q not in have:
                        ids.append(q)
                        have.add(q)
    return ids


def _loop_pairs(sk, side_a, side_b, R):
    """Empareja contornos cerrados de líneas de A con los de B (mismo número de lados): prueba cada giro y los dos sentidos
    del contorno de B y se queda con el que más se parece al reflejo de A. Así un polígono dibujado girado también se sincroniza."""
    from .constraints import closed_loop
    from ..core.solver import poly_points
    out, used_a, used_b = [], set(), set()
    bset = set(side_b)
    loops_b = []
    for b in side_b:
        if b in used_b or b not in sk.ents or sk.ents[b]["t"] != "L":
            continue
        lp = closed_loop(sk, b)
        if lp and set(lp) <= bset:
            loops_b.append(lp)
            used_b.update(lp)
    for a in side_a:
        if a in used_a or a not in sk.ents or sk.ents[a]["t"] != "L":
            continue
        la = closed_loop(sk, a)
        if not la or not set(la) <= set(side_a):
            continue
        used_a.update(la)
        pa = [R(p) for p in poly_points(sk, la)]
        best = None
        for lb in loops_b:
            if len(lb) != len(la):
                continue
            pb = poly_points(sk, lb)
            n = len(lb)
            for rev in (False, True):
                seq = lb[::-1] if rev else lb
                pts = pb[::-1] if rev else pb
                if rev:                                    # al invertir, el vértice i queda entre los lados i e i+1 otra vez
                    pts = pts[1:] + pts[:1]
                for k in range(n):
                    cost = sum(geom.dist(pa[i], pts[(i + k) % n]) for i in range(n))
                    if best is None or cost < best[0]:
                        best = (cost, lb, [seq[(i + k) % n] for i in range(n)])
        if best:
            loops_b.remove(best[1])
            out += list(zip(la, best[2]))
    return out


def link_pairs(sk, side_a, side_b, axes):
    """Une geometría ya dibujada: cada entidad de A se empareja con la de B más parecida a su reflejo (mismo tipo).
    Deja un Mirror sincronizado, así que B pasa a ser exactamente el reflejo de A. Devuelve cuántos pares hizo."""
    axes = [a for a in axes if a in sk.ents and sk.ents[a]["t"] == "L"]
    side_a, side_b = with_centers(sk, side_a), with_centers(sk, side_b)
    pairs, made = [], 0
    for ax in axes:
        A, B = sk.line_ends(ax)
        if geom.dist(A, B) < 1e-9:
            continue
        u = geom.unit(geom.sub(B, A))
        free = [b for b in side_b if b in sk.ents and b != ax]
        R = lambda p, A=A, u=u: geom.add(A, geom.sub(geom.mul(geom.mul(u, geom.dot(geom.sub(p, A), u)), 2), geom.sub(p, A)))   # noqa: E731
        done = set()
        for la, lb in _loop_pairs(sk, side_a, free, R):    # contornos cerrados (rectángulos, polígonos...): lado con lado
            pairs.append([la, lb, ax])
            free.remove(lb)
            done.add(la)
        for a in side_a:
            if a not in sk.ents or a == ax or not free or a in done:
                continue
            v = geom.sub(_key(sk, a), A)
            r = geom.add(A, geom.sub(geom.mul(geom.mul(u, geom.dot(v, u)), 2), v))
            cand = [b for b in free if sk.ents[b]["t"] == sk.ents[a]["t"]]
            if not cand:
                continue
            best = min(cand, key=lambda b: geom.dist(_key(sk, b), r))
            if geom.dist(_key(sk, best), r) > 0.6 * max(sk.extent(), 1e-9):
                continue
            free.remove(best)
            pairs.append([a, best, ax])
    if pairs:
        def reflect(pr):
            A, B = sk.line_ends(pr[2])
            u = geom.unit(geom.sub(B, A))
            return lambda p: geom.add(A, geom.sub(geom.mul(geom.mul(u, geom.dot(geom.sub(p, A), u)), 2), geom.sub(p, A)))
        if not orient_pairs(sk, pairs, reflect):
            return -1                                      # las dos mitades no tienen la misma forma (esquinas distintas)
        sk.cons.append({"k": "MIRROR_C", "r": sorted({x for p in pairs for x in p} | set(axes)),
                        "axes": axes, "pairs": pairs, "sync": True})
        sk.sync_mirrors()
    return len(pairs)


def set_sync(sk, ids, value):
    """Sincroniza (value=True) o suelta los Mirror que tocan alguna de esas entidades (sin ids: todos). Devuelve cuántos."""
    n = 0
    ids = set(ids)
    for c in sk.cons:
        if c["k"] == "MIRROR_C" and (not ids or ids & set(c["r"])):
            c["sync"] = bool(value)
            n += 1
    if value:
        sk.sync_mirrors()
    return n
