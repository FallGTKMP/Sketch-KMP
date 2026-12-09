# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Rectangular Pattern, Circular Pattern y Sync sin eje: copias de lo elegido, sincronizadas con el original o sueltas."""

from __future__ import annotations

import math

from ..core import geometry_2d as geom
from ..core.sketch_clone import apply_xf, xf_angle


def copy_entity(sk, eid, xf):
    """Copia la entidad eid movida / girada con xf. Devuelve el id nuevo o None."""
    e = sk.ents[eid]
    t, da = e["t"], xf_angle(xf)

    def M(pid):
        return apply_xf(xf, tuple(sk.pts[pid]))
    if t == "L":
        new = sk.add_line(M(e["a"]), M(e["b"]))
    elif t == "C":
        new = sk.add_circle(M(e["c"]), e["r"])
    elif t == "A":
        new = sk.add_arc(M(e["c"]), e["r"], e["a0"] + da, e["a1"] + da)
    elif t == "P":
        new = sk.add_point_ent(M(e["p"]))
    elif t == "S":
        new = sk.add_spline(e["k"], [M(p) for p in e["ps"]], e.get("cl", False))
    elif t == "E":
        new = sk.nid("e")
        sk.ents[new] = {"t": "E", "c": sk.connect(M(e["c"])), "rx": e["rx"], "ry": e["ry"], "rot": e["rot"] + da,
                        **({"t0": e["t0"], "t1": e["t1"]} if "t0" in e else {})}
        ellipse_ends(sk, e, new, M(e["a"]) if "a" in e else None, M(e["b"]) if "b" in e else None)
    else:
        return None
    if e.get("cn"):
        sk.ents[new]["cn"] = True
    return new


def ellipse_ends(sk, e, new, pa, pb):
    """Tramo de elipse copiado: sus extremos también son puntos (se unen a lo copiado junto a él) y quedan sobre la curva."""
    if pa is None or pb is None:
        return
    en = sk.ents[new]
    en["a"], en["b"] = sk.connect(pa), sk.connect(pb)
    sk.cons += [{"k": "ONCIRCLE", "r": [en["a"], new]}, {"k": "ONCIRCLE", "r": [en["b"], new]}]
    for k in ("n",):
        if k in e:
            en[k] = e[k]


def bbox_along(sk, eids, u):
    """Largo que ocupa lo elegido en la dirección u (sirve para el espaciado automático)."""
    vals = []
    for e in eids:
        if e in sk.ents:
            vals += [geom.dot(tuple(sk.pts[p]), u) for p in sk.ent_points(e)]
            en = sk.ents[e]
            if en["t"] in ("C", "A"):
                c = geom.dot(tuple(sk.pts[en["c"]]), u)
                vals += [c - en["r"], c + en["r"]]
            elif en["t"] == "E":                          # elipse: su ancho real en esa dirección
                c = geom.dot(tuple(sk.pts[en["c"]]), u)
                ex, ey = (math.cos(en["rot"]), math.sin(en["rot"])), (-math.sin(en["rot"]), math.cos(en["rot"]))
                h = math.hypot(en["rx"] * geom.dot(u, ex), en["ry"] * geom.dot(u, ey))
                vals += [c - h, c + h]
            elif en["t"] == "S":
                vals += [geom.dot(q, u) for q in sk.spline_poly(e)]
    return (max(vals) - min(vals)) if vals else 1.0


def rect_xfs(d1, n1, s1, d2=None, n2=1, s2=0.0):
    """Desplazamientos de cada copia (sin la original): n1 x n2 copias en las direcciones d1 y d2."""
    out = []
    for j in range(n2 if d2 else 1):
        for i in range(n1):
            if i == 0 and j == 0:
                continue
            dx = d1[0] * s1 * i + (d2[0] * s2 * j if d2 else 0.0)
            dy = d1[1] * s1 * i + (d2[1] * s2 * j if d2 else 0.0)
            out.append(["T", dx, dy])
    return out


def circ_xfs(center, n, total):
    """Giros de cada copia (sin la original): n elementos repartidos en 'total' radianes (una vuelta = reparto parejo)."""
    full = abs(abs(total) - geom.TAU) < 1e-6
    step = total / n if full else total / max(n - 1, 1)
    return [["R", center[0], center[1], step * k] for k in range(1, n)]


def make_pattern(sk, eids, xfs, sync, pat=None, construct=False):
    """Crea las copias. Con sync deja una restricción CLONE_C. Devuelve cuántas entidades nuevas hizo.
    construct: lo original pasa a ser construcción (las copias quedan como geometría normal)."""
    eids = sorted((e for e in eids if e in sk.ents), key=lambda x: int("".join(ch for ch in x if ch.isdigit()) or 0))
    insts, made = [], 0
    for xf in xfs:
        pairs = []
        for e in eids:
            new = copy_entity(sk, e, xf)
            if new:
                if construct:
                    sk.ents[new].pop("cn", None)
                pairs.append([e, new])
                made += 1
        if pairs:
            insts.append({"pairs": pairs, "xf": xf})
    if construct:
        for e in eids:
            sk.ents[e]["cn"] = True
    if sync and insts:
        sk.cons.append({"k": "CLONE_C", "r": sorted({x for i in insts for p in i["pairs"] for x in p}),
                        "insts": insts, "sync": True, **({"pat": dict(pat, id=sk.nid("k"))} if pat else {})})
        sk.sync_mirrors()
    return made


def _order(sk, eids):
    return sorted((e for e in eids if e in sk.ents), key=lambda x: int("".join(ch for ch in x if ch.isdigit()) or 0))


def link_free(sk, side_a, side_b):
    """Sync sin eje: la geometría B pasa a ser copia (en otra posición y giro) de la A. Se emparejan por orden de creación.
    Devuelve (pares, mensaje de error o '')."""
    from .mirror import with_centers
    a, b = _order(sk, with_centers(sk, side_a)), _order(sk, with_centers(sk, side_b))
    if not a or len(a) != len(b):
        return 0, "Side A and side B need the same number of items (%d vs %d)" % (len(a), len(b))
    pairs = [[x, y] for x, y in zip(a, b) if sk.ents[x]["t"] == sk.ents[y]["t"]]
    if len(pairs) != len(a):
        return 0, "Side A and side B must have the same kinds of shapes, drawn in the same order"
    from .mirror import orient_pairs
    if not orient_pairs(sk, pairs):
        return 0, "The two sides have different corners (one has a fillet / chamfer or lines the other lacks)"
    sk.cons.append({"k": "CLONE_C", "r": sorted(set(a) | set(b)), "insts": [{"pairs": pairs, "xf": ["F"]}], "sync": True})
    sk.sync_mirrors()
    return len(pairs), ""


def set_clone_sync(sk, ids, value):
    """Sincroniza o suelta las copias (CLONE_C) que tocan esas entidades (sin ids: todas)."""
    n, ids = 0, set(ids)
    for c in sk.cons:
        if c["k"] == "CLONE_C" and (not ids or ids & set(c["r"])):
            c["sync"] = bool(value)
            n += 1
    if value:
        sk.sync_mirrors()
    return n


def bbox_center(sk, eids):
    """Centro de lo que ocupan las entidades (el punto de referencia de un array)."""
    xs, ys = [], []
    for e in eids:
        if e in sk.ents:
            en = sk.ents[e]
            for pid in sk.ent_points(e):
                xs.append(sk.pts[pid][0])
                ys.append(sk.pts[pid][1])
            if en["t"] in ("C", "A"):
                c = sk.pts[en["c"]]
                xs += [c[0] - en["r"], c[0] + en["r"]]
                ys += [c[1] - en["r"], c[1] + en["r"]]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2) if xs else (0.0, 0.0)


def _inside(pt, poly):
    """¿pt está dentro del polígono (o sobre su borde)?"""
    n, hit = len(poly), False
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if geom.dist_point_segment(pt, a, b) < 1e-9:
            return True
        if (a[1] > pt[1]) != (b[1] > pt[1]) and pt[0] < (b[0] - a[0]) * (pt[1] - a[1]) / (b[1] - a[1]) + a[0]:
            hit = not hit
    return hit


def point_targets(pts, fill, closed, n, margin, s1, s2):
    """Posiciones donde irá el centro del objeto, a partir de los puntos que se eligieron.
    fill=False: solo sobre las líneas que unen los puntos (2 puntos = un segmento con 'margin' en las puntas; 3 o más = cada lado
    con n copias, cerrado o abierto). fill=True: rejilla que llena por dentro el polígono (con 2 puntos, el rectángulo que forman)."""
    K = len(pts)
    if K < 2:
        return []
    out = []
    if fill:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        if s1 <= 1e-9 or s2 <= 1e-9:
            return []
        nx, ny = int((x1 - x0 + 1e-9) // s1) + 1, int((y1 - y0 + 1e-9) // s2) + 1
        if nx * ny > 5000:
            return []
        ox, oy = x0 + ((x1 - x0) - (nx - 1) * s1) / 2, y0 + ((y1 - y0) - (ny - 1) * s2) / 2
        for j in range(ny):
            for i in range(nx):
                q = (ox + i * s1, oy + j * s2)
                if K == 2 or _inside(q, pts):
                    out.append(q)
        return out
    if K == 2:
        p1, p2 = pts
        L = geom.dist(p1, p2)
        u = geom.unit(geom.sub(p2, p1))
        m = min(margin or 0.0, L / 2 - 1e-9)
        n = max(2, n)
        return [geom.add(p1, geom.mul(u, m + (L - 2 * m) * k / (n - 1))) for k in range(n)]
    sides = K if closed else K - 1
    n = max(1, n)
    for i in range(sides):
        a, b = pts[i], pts[(i + 1) % K]
        out += [geom.lerp(a, b, k / n) for k in range(n)]
    if not closed:
        out.append(pts[-1])
    return out


# ---------------------------------------------------------------- Path Array (copias a lo largo de aristas)
def _wrap(a):
    return (a + math.pi) % geom.TAU - math.pi


def path_ends(sk, eid):
    """Inicio y fin de una arista que puede servir de camino (línea, arco o círculo), o None."""
    e = sk.ents.get(eid)
    if not e:
        return None
    if e["t"] == "L":
        a, b = sk.line_ends(eid)
        return tuple(a), tuple(b)
    if e["t"] == "A":
        c = tuple(sk.pts[e["c"]])
        return geom.polar(c, e["r"], e["a0"]), geom.polar(c, e["r"], e["a1"])
    if e["t"] == "C":
        c = tuple(sk.pts[e["c"]])
        p = geom.polar(c, e["r"], 0.0)
        return p, p
    if e["t"] == "S":
        pl = sk.spline_poly(eid, closed_loop=True)
        return (tuple(pl[0]), tuple(pl[-1])) if len(pl) > 1 else None
    return None


def _poly_pieces(poly):
    """Una polilínea como tramos rectos {'t': 'L', ...} (para splines y otras curvas muestreadas)."""
    out = []
    for p, q in zip(poly, poly[1:]):
        L = geom.dist(p, q)
        if L > 1e-12:
            out.append({"t": "L", "p": tuple(p), "q": tuple(q), "len": L, "ang": math.atan2(q[1] - p[1], q[0] - p[0])})
    return out


def path_pieces(sk, eids, rev=False):
    """Aristas elegidas -> tramos en orden y con sentido: cada uno {'t','len', ...} (cada arista se une al final de la anterior)."""
    eids = [e for e in dict.fromkeys(eids) if path_ends(sk, e)]
    if not eids:
        return []
    ends = {e: path_ends(sk, e) for e in eids}
    tol = 1e-6 * max(1.0, sk.extent())

    def touch(p, q):
        return geom.dist(p, q) <= tol
    first = eids[0]
    a0, b0 = ends[first]
    others = [e for e in eids[1:] if any(touch(ends[first][k], ends[e][j]) for k in (0, 1) for j in (0, 1))]
    flip0 = bool(others) and not any(touch(b0, ends[e][j]) for e in others for j in (0, 1)) and any(
        touch(a0, ends[e][j]) for e in others for j in (0, 1))
    seq, left = [(first, flip0)], [e for e in eids[1:]]

    def grow(front):
        """Alarga la cadena por el final (front=True) o por el inicio, con la arista que toca ese extremo."""
        while True:
            e0, f0 = seq[-1] if front else seq[0]
            q = ends[e0][0 if f0 else 1] if front else ends[e0][1 if f0 else 0]
            for e in left:
                a, b = ends[e]
                if touch(q, a) or touch(q, b):
                    left.remove(e)
                    f = touch(q, b) and not touch(q, a)          # cadena hacia delante: entra por a; hacia atrás: sale por b
                    f = f if front else not f
                    seq.append((e, f)) if front else seq.insert(0, (e, f))
                    break
            else:
                return
    grow(True)
    grow(False)
    while left:                                                       # aristas sueltas: se pegan al final por cercanía
        e0, f0 = seq[-1]
        q = ends[e0][0 if f0 else 1]
        e = min(left, key=lambda x: min(geom.dist(q, ends[x][0]), geom.dist(q, ends[x][1])))
        left.remove(e)
        seq.append((e, geom.dist(q, ends[e][1]) < geom.dist(q, ends[e][0])))
    eids, flips = [e for e, _f in seq], [f for _e, f in seq]
    if rev:
        flips = [not f for f in flips]
        eids, flips = eids[::-1], flips[::-1]
    out = []
    for eid, flip in zip(eids, flips):
        e = sk.ents[eid]
        a, b = path_ends(sk, eid)
        if e["t"] == "L":
            p, q = (b, a) if flip else (a, b)
            L = geom.dist(p, q)
            if L > 1e-12:
                out.append({"t": "L", "p": p, "q": q, "len": L, "ang": math.atan2(q[1] - p[1], q[0] - p[0])})
            continue
        if e["t"] == "S":
            pl = sk.spline_poly(eid, closed_loop=True)
            out += _poly_pieces(pl[::-1] if flip else pl)
            continue
        c = tuple(sk.pts[e["c"]])
        if e["t"] == "C":
            a0, sw = 0.0, geom.TAU
        else:
            a0, sw = e["a0"], geom.span(e["a0"], e["a1"])
        if flip:
            a0, sw = a0 + sw, -sw
        out.append({"t": "A", "c": c, "r": e["r"], "a0": a0, "sw": sw, "len": e["r"] * abs(sw)})
    return out


def _piece_at(pc, t):
    """Posición y dirección (ángulo) de un tramo a la distancia t desde su inicio."""
    if pc["t"] == "L":
        u = t / pc["len"]
        return geom.lerp(pc["p"], pc["q"], u), pc["ang"]
    a = pc["a0"] + pc["sw"] * t / pc["len"]
    return geom.polar(pc["c"], pc["r"], a), a + (math.pi / 2 if pc["sw"] > 0 else -math.pi / 2)


def path_samples(pieces, n, s=None, smooth=False):
    """[(punto, ángulo)] a lo largo del camino. n = cantidad; s = separación (si no, reparte parejo todo el largo).
    smooth: cerca de cada esquina el ángulo se acerca a la bisectriz (los objetos no se chocan)."""
    if not pieces:
        return []
    total = sum(p["len"] for p in pieces)
    start, end = _piece_at(pieces[0], 0.0)[0], _piece_at(pieces[-1], pieces[-1]["len"])[0]
    closed = geom.dist(start, end) < 1e-7 * max(1.0, total)
    n = max(2, int(n))
    step = s if s else total / (n if closed else n - 1)
    out = []
    for k in range(n):
        d = k * step
        if d > total + 1e-9:
            break
        acc, i = 0.0, 0
        while i < len(pieces) - 1 and d > acc + pieces[i]["len"] + 1e-12:
            acc += pieces[i]["len"]
            i += 1
        pc = pieces[i]
        t = min(max(d - acc, 0.0), pc["len"])
        q, ang = _piece_at(pc, t)
        if smooth and len(pieces) > 1:
            h = min(step / 2, pc["len"] / 2) or 1e-9
            for near, oi, at_end in ((t, i - 1, True), (pc["len"] - t, i + 1, False)):
                if not 0 <= oi < len(pieces):
                    if not closed:
                        continue
                    oi %= len(pieces)
                if near < h:
                    oa = _piece_at(pieces[oi], pieces[oi]["len"] if at_end else 0.0)[1]
                    ang += _wrap(oa - ang) * 0.5 * (1 - near / h)
        out.append((q, ang))
    return out


def pose_xf(ref, target, a):
    """Transformación que lleva 'ref' a 'target' girando a (radianes) alrededor de ese punto: ['T', ...] o ['R', cx, cy, a]."""
    if abs(a) < 1e-9:
        return ["T", target[0] - ref[0], target[1] - ref[1]]
    c, s = math.cos(a), math.sin(a)
    vx, vy = target[0] - (c * ref[0] - s * ref[1]), target[1] - (s * ref[0] + c * ref[1])
    det = 2 * (1 - c)
    cx = ((1 - c) * vx - s * vy) / det
    cy = (s * vx + (1 - c) * vy) / det
    return ["R", cx, cy, a]


def curve_pieces(sk, eid, ref, rev=False):
    """Un círculo, elipse o arco como camino. Círculo y elipse empiezan en el punto más cercano a 'ref' (así el original cae en una copia)."""
    e = sk.ents.get(eid)
    if not e:
        return []
    if e["t"] in ("A", "S") and not (e["t"] == "S" and e.get("cl")):
        return path_pieces(sk, [eid], rev)
    if e["t"] == "S":                                     # spline cerrada: empieza en el punto más cercano a 'ref'
        P = sk.spline_poly(eid)
        k0 = min(range(len(P)), key=lambda k: geom.dist(P[k], ref))
        P = P[k0:] + P[:k0]
        P = P + [P[0]]
        return _poly_pieces(P[::-1] if rev else P)
    c = tuple(sk.pts[e["c"]])
    if e["t"] == "C":
        a = math.atan2(ref[1] - c[1], ref[0] - c[0])
        return [{"t": "A", "c": c, "r": e["r"], "a0": a, "sw": -geom.TAU if rev else geom.TAU, "len": e["r"] * geom.TAU}]
    if e["t"] != "E":
        return []
    cr, sr = math.cos(e["rot"]), math.sin(e["rot"])

    def P(t):
        x, y = e["rx"] * math.cos(t), e["ry"] * math.sin(t)
        return (c[0] + x * cr - y * sr, c[1] + x * sr + y * cr)
    N = 240
    if "t0" in e:                                         # tramo de elipse (recortada): de un extremo al otro
        sp = geom.span(e["t0"], e["t1"])
        ts = [e["t0"] + sp * (1 - i / N if rev else i / N) for i in range(N + 1)]
        out = []
        for t0, t1 in zip(ts, ts[1:]):
            p, q = P(t0), P(t1)
            L = geom.dist(p, q)
            if L > 1e-12:
                out.append({"t": "L", "p": p, "q": q, "len": L, "ang": math.atan2(q[1] - p[1], q[0] - p[0])})
        return out
    k0 = min(range(N), key=lambda k: geom.dist(P(geom.TAU * k / N), ref))
    ts = [geom.TAU * ((k0 + (-k if rev else k)) % N) / N for k in range(N + 1)]
    out = []
    for t0, t1 in zip(ts, ts[1:]):
        p, q = P(t0), P(t1)
        L = geom.dist(p, q)
        if L > 1e-12:
            out.append({"t": "L", "p": p, "q": q, "len": L, "ang": math.atan2(q[1] - p[1], q[0] - p[0])})
    return out


def area_polygon(sk, eids):
    """Contorno (lista de puntos) de las aristas elegidas encadenadas: líneas rectas y curvas muestreadas."""
    pcs = path_pieces(sk, eids)
    out = []
    for pc in pcs:
        if pc["t"] == "L":
            out += [pc["p"], pc["q"]]
        else:
            n = max(8, int(abs(pc["sw"]) / geom.TAU * 96) + 1)
            out += [geom.polar(pc["c"], pc["r"], pc["a0"] + pc["sw"] * i / n) for i in range(n + 1)]
    clean = []
    for q in out:
        if not clean or geom.dist(q, clean[-1]) > 1e-9:
            clean.append(tuple(q))
    if len(clean) > 2 and geom.dist(clean[0], clean[-1]) < 1e-7:
        clean.pop()
    return clean


def fill_targets(poly, s1, s2, margin=0.0, stagger=False):
    """Puntos de una rejilla (o rejilla alternada) que caen dentro del contorno y a 'margin' o más de su borde."""
    if len(poly) < 3 or s1 <= 1e-9 or s2 <= 1e-9:
        return []
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    nx, ny = int((x1 - x0 + 1e-9) // s1) + 1, int((y1 - y0 + 1e-9) // s2) + 1
    if nx * ny > 20000:
        return []
    ox, oy = x0 + ((x1 - x0) - (nx - 1) * s1) / 2, y0 + ((y1 - y0) - (ny - 1) * s2) / 2
    out = []
    for j in range(ny):
        for i in range(nx + (1 if stagger else 0)):
            q = (ox + i * s1 - (s1 / 2 if stagger and j % 2 else 0.0), oy + j * s2)
            if not _inside(q, poly):
                continue
            if margin > 1e-9 and min(geom.dist_point_segment(q, poly[k], poly[(k + 1) % len(poly)]) for k in range(len(poly))) < margin - 1e-9:
                continue
            out.append(q)
    return out
