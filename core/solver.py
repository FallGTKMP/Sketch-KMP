# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Resolutor: hace que dimensiones y restricciones se cumplan (y rechaza las que chocan entre sí)."""

from __future__ import annotations

import math

from . import geometry_2d as geom


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _pair(sk, r):
    """Los dos puntos de una restricción (de una línea o de un par de puntos)."""
    if len(r) == 1:
        return sk.line_ends(r[0])
    return sk.ref_pos(r[0]), sk.ref_pos(r[1])


def _dir(sk, eid):
    """Dirección y largo de una línea."""
    a, b = sk.line_ends(eid)
    d = geom.sub(b, a)
    return d, max(geom.length(d), 1e-12)


def _size(sk, eid):
    e = sk.ents[eid]
    return geom.length(geom.sub(*reversed(sk.line_ends(eid)))) if e["t"] == "L" else e["r"]


def _joint(sk, e1, e2):
    """Si las dos curvas están unidas por un extremo (restricción COINCIDENT), devuelve ese punto.
    Así la tangencia se exige justo en la unión y no puede 'saltar' a otro punto de contacto."""
    for c in sk.cons:
        if c["k"] != "COINCIDENT":
            continue
        a, b = c["r"]
        for r1, r2 in ((a, b), (b, a)):
            if _owns(sk, e1, r1) and _owns(sk, e2, r2):
                return sk.ref_pos(r1)
    return None


def _owns(sk, eid, ref):
    """¿El extremo 'ref' pertenece a la entidad eid?"""
    if "." in ref:
        return ref.partition(".")[0] == eid
    e = sk.ents[eid]
    return e["t"] == "L" and ref in (e["a"], e["b"])


def poly_points(sk, lines):
    """Vértices (en orden) de un polígono dado por sus lados consecutivos; [] si los lados no se encadenan."""
    n, out = len(lines), []
    for i in range(n):
        e1, e2 = sk.ents.get(lines[i]), sk.ents.get(lines[(i + 1) % n])
        if not e1 or not e2:
            return []
        sh = {e1["a"], e1["b"]} & {e2["a"], e2["b"]}
        if len(sh) == 1:
            out.append(sk.pts[next(iter(sh))])
            continue
        hit = geom.line_line(*sk.line_ends(lines[i]), *sk.line_ends(lines[(i + 1) % n]))    # esquina con fillet/chaflán: el cruce
        if not hit:
            return []
        out.append(geom.lerp(*sk.line_ends(lines[i]), hit[0]))
    return out


def poly_parts(sk, r):
    """(lados, punto centro o None) de una restricción POLYGON_C (el centro va al final de 'r' si el polígono lo tiene)."""
    lines = [x for x in r if x in sk.ents]
    cen = next((x for x in r if x not in sk.ents and x in sk.pts), None)
    return lines, cen


def _poly_center_res(sk, lines, cen, d):
    """Polígono regular con centro: cada vértice es el primero girado 360°/n alrededor del centro.
    Sin condiciones repetidas: le quedan justo 4 libertades (mover x / y, girar y crecer), así se arrastra sin deformarse."""
    pts = poly_points(sk, lines)
    n = len(pts)
    if n < 3:
        return [0.0] * (2 * max(n - 1, 0))
    c = tuple(sk.pts[cen])
    v0 = geom.sub(pts[0], c)
    out = []
    for i in range(1, n):
        a = d * geom.TAU * i / n
        ca, sa = math.cos(a), math.sin(a)
        q = (c[0] + v0[0] * ca - v0[1] * sa, c[1] + v0[0] * sa + v0[1] * ca)
        out += [pts[i][0] - q[0], pts[i][1] - q[1]]
    return out


def _poly_res(sk, lines):
    """Polígono regular: todos los lados iguales y todas las diagonales 'saltando un vértice' iguales (el tamaño queda libre)."""
    pts = poly_points(sk, lines)
    n = len(pts)
    if n < 3:
        return []
    side = [geom.dist(pts[i], pts[(i + 1) % n]) for i in range(n)]
    out = [side[i] - side[0] for i in range(1, n)]
    if n > 3:
        diag = [geom.dist(pts[i], pts[(i + 2) % n]) for i in range(n)]
        out += [diag[i] - diag[0] for i in range(1, n)]
    return out


def _res(sk, c):
    """Residuos de una restricción (0 cuando se cumple)."""
    k, r = c["k"], c["r"]
    if k == "POLYGON_C":
        lines, cen = poly_parts(sk, r)
        return _poly_center_res(sk, lines, cen, c.get("d", 1)) if cen else _poly_res(sk, lines)
    if k in ("MIRROR_C", "CLONE_C"):                                   # la simetría la aplica sync_mirrors(), no el resolutor
        return []
    if k == "RECT_C":                                                  # rectángulo: forma (90°) y centro (core/rect_con.py)
        from . import rect_con
        return rect_con.residual(sk, c)
    P = sk.ref_pos
    if k == "COINCIDENT":
        a, b = P(r[0]), P(r[1])
        return [a[0] - b[0], a[1] - b[1]]
    if k == "CONCENTRIC":
        a, b = tuple(sk.pts[sk.ents[r[0]]["c"]]), tuple(sk.pts[sk.ents[r[1]]["c"]])
        return [a[0] - b[0], a[1] - b[1]]
    if k == "SOFT":                       # atracción débil hacia un objetivo (solo mientras se arrastra)
        p = P(r[0])
        w = c["w"]
        return [w * (p[0] - c["v"][0]), w * (p[1] - c["v"][1])]
    if k == "FIX":
        if r[0] in sk.ents:                              # candado sobre una línea/círculo/arco: todo queda donde está
            e, out = sk.ents[r[0]], []
            for pid in sorted(set(sk.ent_points(r[0]))):
                q = sk.pts[pid]
                v = c["v"][pid]
                out += [q[0] - v[0], q[1] - v[1]]
            for key in ("r", "a0", "a1", "rx", "ry", "rot"):
                if key in e and key in c.get("e", {}):
                    out.append(e[key] - c["e"][key])
            return out
        p = P(r[0])
        return [p[0] - c["v"][0], p[1] - c["v"][1]]
    if k in ("HORIZONTAL", "VERTICAL") and sk.ents.get(r[0], {}).get("t") == "E":      # eje de la elipse horizontal / vertical
        rot = sk.ents[r[0]]["rot"]
        return [math.sin(rot) * min(sk.ents[r[0]]["rx"], sk.ents[r[0]]["ry"])] if k == "HORIZONTAL" else [math.cos(rot) * min(sk.ents[r[0]]["rx"], sk.ents[r[0]]["ry"])]
    if k in ("HORIZONTAL", "VERTICAL"):
        a, b = _pair(sk, r)
        return [a[1] - b[1]] if k == "HORIZONTAL" else [a[0] - b[0]]
    if k in ("PARALLEL", "PERPENDICULAR"):
        d1, l1 = _dir(sk, r[0])
        d2, l2 = _dir(sk, r[1])
        return [geom.cross(d1, d2) / (l1 * l2)] if k == "PARALLEL" else [geom.dot(d1, d2) / (l1 * l2)]
    if k == "TANGENT" and "S" in (sk.ents[r[0]]["t"], sk.ents[r[1]]["t"]):     # spline tangente a línea / círculo / arco / elipse
        from . import spline_tan
        sp, ot = (r[0], r[1]) if sk.ents[r[0]]["t"] == "S" else (r[1], r[0])
        return spline_tan.residual(sk, sp, ot, c.get("end"))
    if k == "TANGENT" and sk.ents[r[0]]["t"] == "E" and sk.ents[r[1]]["t"] == "E":     # elipse tangente a elipse
        from . import ellipse_tan
        return ellipse_tan.residual(sk, r[0], r[1], c.get("m", "ext"))
    if k == "COLLINEAR":                                  # dos líneas sobre la misma recta: los dos extremos de la 2.ª sobre la 1.ª
        a, b = sk.line_ends(r[0])
        p, q = sk.line_ends(r[1])
        d, l = _dir(sk, r[0])
        return [geom.cross(d, geom.sub(p, a)) / l, geom.cross(d, geom.sub(q, a)) / l]
    if k == "TANGENT" and "E" in (sk.ents[r[0]]["t"], sk.ents[r[1]]["t"]) and "L" not in (sk.ents[r[0]]["t"], sk.ents[r[1]]["t"]):
        el, ci = (r[0], r[1]) if sk.ents[r[0]]["t"] == "E" else (r[1], r[0])      # círculo/arco tangente a una elipse
        ee = sk.ents[el]
        cen, rad = sk.center_radius(ci)
        d = geom.ellipse_extreme_dist(tuple(sk.pts[ee["c"]]), ee["rx"], ee["ry"], ee["rot"], cen, c.get("m") == "far")
        return [d - rad]
    if k == "TANGENT" and "E" in (sk.ents[r[0]]["t"], sk.ents[r[1]]["t"]):     # línea tangente a una elipse
        ln, el = (r[0], r[1]) if sk.ents[r[0]]["t"] == "L" else (r[1], r[0])
        a, _b = sk.line_ends(ln)
        d, l = _dir(sk, ln)
        ee = sk.ents[el]
        cen = tuple(sk.pts[ee["c"]])
        n = (-d[1] / l, d[0] / l)
        ex, ey = (math.cos(ee["rot"]), math.sin(ee["rot"])), (-math.sin(ee["rot"]), math.cos(ee["rot"]))
        h = math.hypot(ee["rx"] * geom.dot(n, ex), ee["ry"] * geom.dot(n, ey))
        return [abs(geom.dot(n, geom.sub(cen, a))) - h]
    if k == "TANGENT":
        e1, e2 = sk.ents[r[0]], sk.ents[r[1]]
        joint = _joint(sk, r[0], r[1])
        if joint is not None and not (e1["t"] == "L" and e2["t"] == "L"):
            if e1["t"] == "L" or e2["t"] == "L":                 # línea + arco: el radio es perpendicular a la línea
                ln, ci = (r[0], r[1]) if e1["t"] == "L" else (r[1], r[0])
                d, l = _dir(sk, ln)
                cen, _rad = sk.center_radius(ci)
                v = geom.sub(joint, cen)
                return [geom.dot(d, v) / (l * max(geom.length(v), 1e-12))]
            (c1, _r1), (c2, _r2) = sk.center_radius(r[0]), sk.center_radius(r[1])
            v1, v2 = geom.sub(joint, c1), geom.sub(joint, c2)    # arco + arco: los dos centros y la unión en una recta
            return [geom.cross(v1, v2) / max(geom.length(v1) * geom.length(v2), 1e-12)]
        if e1["t"] == "L" or e2["t"] == "L":
            ln, ci = (r[0], r[1]) if e1["t"] == "L" else (r[1], r[0])
            a, _b = sk.line_ends(ln)
            d, l = _dir(sk, ln)
            cen, rad = sk.center_radius(ci)
            return [abs(geom.cross(d, geom.sub(cen, a))) / l - rad]
        (c1, r1), (c2, r2) = sk.center_radius(r[0]), sk.center_radius(r[1])
        d = geom.dist(c1, c2)
        return [d - (r1 + r2) if c.get("m", "ext") == "ext" else d - abs(r1 - r2)]
    if k == "FILLET_C":                                   # todos los arcos del grupo miden lo mismo (el valor de la cota)
        return [sk.ents[a]["r"] - c["v"] for a in r]
    if k == "CHAMFER_C":                                  # la línea del chaflán empieza a 'v' del cruce de las dos líneas, en cada lado
        a, b = sk.line_ends(r[0])
        a1, b1 = sk.line_ends(r[1])
        a2, b2 = sk.line_ends(r[2])
        hit = geom.line_line(a1, b1, a2, b2)
        if not hit:
            return [0.0, 0.0]
        corner = geom.lerp(a1, b1, hit[0])
        return [geom.dist(a, corner) - c["v"], geom.dist(b, corner) - c["v"]]
    if k == "EQUAL" and sk.ents[r[0]]["t"] == "E":
        e1, e2 = sk.ents[r[0]], sk.ents[r[1]]
        out = [e1["rx"] - e2["rx"], e1["ry"] - e2["ry"]]
        if c.get("same"):                                  # trozos de una misma elipse recortada: también el mismo giro
            out.append(_wrap(e1["rot"] - e2["rot"]) * min(e1["rx"], e1["ry"]))
        return out
    if k == "EQUAL":
        return [_size(sk, r[0]) - _size(sk, r[1])]
    if k == "ONLINE" and sk.ents[r[1]]["t"] == "S":      # punto sobre una spline: distancia con signo a su curva
        from . import spline as spl
        pl = sk.spline_poly(r[1], closed_loop=True)
        p = P(r[0])
        d, s = spl.closest(pl, p)
        i = max(0, min(int(s), len(pl) - 2))
        t = (pl[i + 1][0] - pl[i][0], pl[i + 1][1] - pl[i][1])
        sg = 1.0 if t[0] * (p[1] - pl[i][1]) - t[1] * (p[0] - pl[i][0]) >= 0 else -1.0
        return [sg * d]
    if k == "ONLINE":
        a, b = sk.line_ends(r[1])
        p = P(r[0])
        d = geom.sub(b, a)
        return [geom.cross(d, geom.sub(p, a)) / max(geom.length(d), 1e-12)]
    if k == "SPLINE_LEN":                                  # largo de la curva de una spline
        from . import spline as spl
        return [spl.poly_len(sk.spline_poly(r[0], closed_loop=True)) - c["v"]]
    if k == "ARC_LEN":                                     # largo de un arco
        e = sk.ents[r[0]]
        return [e["r"] * geom.span(e["a0"], e["a1"]) - c["v"]]
    if k == "ARC_ANGLE":                                   # ángulo (barrido) de un arco
        e = sk.ents[r[0]]
        return [geom.span(e["a0"], e["a1"]) - c["v"]]
    if k == "OFFSET_C":                                    # círculo/arco: radio ± distancia; elipse/spline: la rehace offset_link.sync()
        from . import offset_link
        return offset_link.residual(sk, c)
    if k == "LINE_DIST":                                   # distancia entre dos líneas paralelas (medio de la 2.ª a la recta de la 1.ª)
        a, b = sk.line_ends(r[0])
        p, q = sk.line_ends(r[1])
        d, l = _dir(sk, r[0])
        m = geom.lerp(p, q, 0.5)
        return [c.get("s", 1) * geom.cross(d, geom.sub(m, a)) / l - c["v"]]
    if k == "ELLIPSE_A":
        return [2 * sk.ents[r[0]]["rx"] - c["v"]]
    if k == "ELLIPSE_B":
        return [2 * sk.ents[r[0]]["ry"] - c["v"]]
    if k == "MIDPOINT":
        a, b = sk.line_ends(r[1])
        p = P(r[0])
        return [p[0] - (a[0] + b[0]) / 2, p[1] - (a[1] + b[1]) / 2]
    if k == "ONCIRCLE" and sk.ents[r[1]]["t"] == "E":
        ee = sk.ents[r[1]]
        return [geom.ellipse_implicit(tuple(sk.pts[ee["c"]]), ee["rx"], ee["ry"], ee["rot"], P(r[0]))]
    if k == "ONCIRCLE":
        cen, rad = sk.center_radius(r[1])
        return [geom.dist(P(r[0]), cen) - rad]
    if k == "DISTANCE":
        return [geom.dist(P(r[0]), P(r[1])) - c["v"]]
    if k in ("DISTX", "DISTY"):                           # distancia horizontal / vertical entre dos puntos
        a, b = P(r[0]), P(r[1])
        i = 0 if k == "DISTX" else 1
        return [c.get("s", 1) * (b[i] - a[i]) - c["v"]]
    if k == "LENGTH":
        return [_dir(sk, r[0])[1] - c["v"]]
    if k == "RADIUS":
        return [sk.ents[r[0]]["r"] - c["v"]]
    if k == "DIAMETER":
        return [2 * sk.ents[r[0]]["r"] - c["v"]]
    if k == "ANGLE":
        f = c.get("f", [1, 1])
        d1, d2 = geom.mul(_dir(sk, r[0])[0], f[0]), geom.mul(_dir(sk, r[1])[0], f[1])
        return [_wrap(math.atan2(geom.cross(d1, d2), geom.dot(d1, d2)) - c["v"])]
    return []


def residuals(sk):
    """Todos los errores de las restricciones (0 = se cumplen)."""
    out = []
    for c in sk.cons:
        out.extend(_res(sk, c))
    return out


def _slots(sk):
    """Los valores que el resolutor puede mover."""
    s = []
    for pid in sk.pts:
        s += [(sk.pts[pid], 0), (sk.pts[pid], 1)]
    for e in sk.ents.values():
        if e["t"] == "C":
            s.append((e, "r"))
        elif e["t"] == "A":
            s += [(e, "r"), (e, "a0"), (e, "a1")]
        elif e["t"] == "E":
            s += [(e, "rx"), (e, "ry"), (e, "rot")]
    return s


def _gauss(A, b):
    """Resuelve un sistema de ecuaciones (eliminación de Gauss)."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(M[r][i]))
        if abs(M[piv][i]) < 1e-18:
            return None
        M[i], M[piv] = M[piv], M[i]
        for r in range(i + 1, n):
            f = M[r][i] / M[i][i]
            if f:
                for c in range(i, n + 1):
                    M[r][c] -= f * M[i][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


def free_entities(sk):
    """Entidades que aún tienen grados de libertad (set de ids), o None si el sketch es muy grande o no hay numpy.
    Se mira el rango del jacobiano: un punto está 'determinado' si ninguna dirección libre lo mueve."""
    try:
        import numpy as np
    except ImportError:
        return None
    slots = _slots(sk)
    n = len(slots)
    if n == 0 or n > 240:
        return None
    cons = [c for c in sk.cons if c["k"] != "SOFT"]

    def res():
        out = []
        for c in cons:
            try:
                out.extend(_res(sk, c))
            except (KeyError, ZeroDivisionError):
                out.extend([0.0] * _res_len(c, sk))
        return out
    r0 = res()
    scale = max([abs(o[k]) for o, k in slots] + [1.0])
    J = np.zeros((max(len(r0), 1), n))
    for j, (o, k) in enumerate(slots):
        keep = o[k]
        h = 1e-6 * scale if k not in ("a0", "a1", "rot") else 1e-6
        o[k] = keep + h
        r1 = res()
        o[k] = keep
        if len(r1) == len(r0):
            J[:len(r0), j] = (np.array(r1) - np.array(r0)) / h
    _u, s, vt = np.linalg.svd(J)
    rank = int((s > 1e-6 * max(float(s.max()), 1e-12)).sum()) if len(s) else 0
    null = vt[rank:]
    freedom = np.linalg.norm(null, axis=0) if len(null) else np.zeros(n)
    idx, i = {}, 0
    for pid in sk.pts:
        idx[pid] = [i, i + 1]
        i += 2
    ent = {}
    for eid, e in sk.ents.items():
        if e["t"] == "C":
            ent[eid], i = [i], i + 1
        elif e["t"] == "A":
            ent[eid], i = [i, i + 1, i + 2], i + 3
        elif e["t"] == "E":
            ent[eid], i = [i, i + 1, i + 2], i + 3
    free = set()
    for eid, e in sk.ents.items():
        js = list(ent.get(eid, []))
        for pid in sk.ent_points(eid):
            if pid in idx:
                js += idx[pid]
        if any(freedom[j] > 1e-4 for j in js):
            free.add(eid)
    return free


def _res_len(c, sk=None):
    if c["k"] in ("MIRROR_C", "CLONE_C"):
        return 0
    if c["k"] == "OFFSET_C":
        from . import offset_link
        return offset_link.res_len(sk, c) if sk is not None else 0
    if c["k"] == "FILLET_C":
        return len(c["r"])
    if c["k"] == "CHAMFER_C":
        return 2
    if c["k"] == "RECT_C":
        from . import rect_con
        return rect_con.res_len(c, sk)
    if c["k"] == "POLYGON_C" and sk is not None and poly_parts(sk, c["r"])[1]:
        return 2 * (len(poly_parts(sk, c["r"])[0]) - 1)
    if c["k"] == "POLYGON_C":
        n = len([x for x in c["r"] if sk is None or x in sk.ents])
        return (n - 1) * (2 if n > 3 else 1)
    if c["k"] == "TANGENT" and c.get("end") is not None:        # spline tangente justo en uno de sus extremos: posición y dirección
        return 2
    return {"COINCIDENT": 2, "CONCENTRIC": 2, "FIX": 2, "MIDPOINT": 2, "COLLINEAR": 2}.get(c["k"], 1)


def solve(sk, max_iter=60, soft=False):
    """Ajusta el sketch para cumplir todas las restricciones. Devuelve (ok, error).
    Si no converge (conflicto), deja el sketch como estaba. Con soft=True (arrastre en vivo) se queda con el mejor
    compromiso aunque las atracciones débiles no se cumplan del todo."""
    if not sk.cons:
        return True, 0.0
    slots = _slots(sk)
    get = lambda: [o[k] for o, k in slots]

    def put(v):
        for (o, k), x in zip(slots, v):
            o[k] = x

    x0 = get()
    x = x0[:]
    scale = max([abs(v) for v in x0] + [1e-12])
    r = residuals(sk)
    cost = sum(v * v for v in r)
    lam, n = 1e-6, len(x)
    for _ in range(max_iter):
        if math.sqrt(cost) < 1e-12 * scale:
            break
        cols = []
        for j in range(n):
            h = 1e-7 * scale if slots[j][1] not in ("a0", "a1", "rot") else 1e-7
            put(x[:j] + [x[j] + h] + x[j + 1:])
            cols.append([(a - b) / h for a, b in zip(residuals(sk), r)])
        put(x)
        JTJ = [[sum(p * q for p, q in zip(cols[i], cols[j])) for j in range(n)] for i in range(n)]
        g = [-sum(p * q for p, q in zip(cols[i], r)) for i in range(n)]
        accepted = False
        while lam < 1e9:
            A = [row[:] for row in JTJ]
            for i in range(n):
                A[i][i] += lam
            dx = _gauss(A, g)
            if dx is not None:
                xn = [a + b for a, b in zip(x, dx)]
                put(xn)
                rn = residuals(sk)
                cn = sum(v * v for v in rn)
                if cn < cost:
                    x, r, cost, lam, accepted = xn, rn, cn, max(lam * 0.3, 1e-12), True
                    break
            lam *= 10
        put(x)
        if not accepted:
            break
    if soft or math.sqrt(cost) <= 1e-7 * scale:
        sk.sync_mirrors()
        return True, math.sqrt(cost)
    put(x0)
    return False, math.sqrt(cost)
