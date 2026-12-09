# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Face Cut sobre Multiple Planes (Unfold / Project). USA BLENDER.

La forma está dibujada en el 2D del parche y cada cara elegida tiene su propio 2D (desplegado o proyectado). En una
cara plana ese paso es afín: una recta del sketch es una recta en la cara. Por eso el corte es limpio:
 1. Contornos que cruzan aristas: cada arista se parte UNA vez donde la cruza el contorno (el vértice lo comparten
    las dos caras) y cada tramo dentro de una cara la divide con una sola cadena de aristas (face_split).
    Salen n-gons limpios: sin triángulos, sin abanicos y sin vértices de más.
 2. Contornos que quedan dentro de una sola cara: se cortan igual que en un plano (radios desde las esquinas).
 3. Quedan elegidas las caras de dentro de la forma, como en Face Cut plano."""

from __future__ import annotations

import bmesh
from mathutils import Vector, geometry

from .mesh_output import cut_in_face


# ---------------------------------------------------------------- 2D

def _inside(pt, poly):
    x, y = pt
    ins = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            ins = not ins
    return ins


def _dist_seg(p, a, b):
    ex, ey = b[0] - a[0], b[1] - a[1]
    ll = ex * ex + ey * ey
    t = 0.0 if ll < 1e-30 else max(0.0, min(1.0, ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / ll))
    dx, dy = p[0] - a[0] - ex * t, p[1] - a[1] - ey * t
    return (dx * dx + dy * dy) ** 0.5


def _cross(p, q, a, b):
    """Cruce de los tramos pq y ab: (s en pq, t en ab) o None si son paralelos."""
    rx, ry = q[0] - p[0], q[1] - p[1]
    sx, sy = b[0] - a[0], b[1] - a[1]
    den = rx * sy - ry * sx
    if abs(den) < 1e-20:
        return None
    wx, wy = a[0] - p[0], a[1] - p[1]
    return (wx * sy - wy * sx) / den, (wx * ry - wy * rx) / den


# ---------------------------------------------------------------- caras elegidas

def _region(bm, plane):
    """Caras de la malla que forman el parche y el 2D de sus vértices."""
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    by_set = None
    reg, uv = [], {}
    for idx, vi, fuv in getattr(plane, "faces", []):
        f = bm.faces[idx] if 0 <= idx < len(bm.faces) else None
        if f is None or [v.index for v in f.verts] != vi:
            if by_set is None:
                by_set = {frozenset(v.index for v in g.verts): g for g in bm.faces}
            f = by_set.get(frozenset(vi))
        if f is None or f in reg:
            continue
        m = dict(zip(vi, fuv))
        if not all(v.index in m for v in f.verts):
            continue
        reg.append(f)
        for v in f.verts:
            uv.setdefault(v, tuple(m[v.index]))
    return reg, uv


def _mapper(f, uv):
    """2D del parche -> coordenada en la cara f (afín por triángulos). Se copia todo: sirve aunque f se borre."""
    p2 = [uv[v] for v in f.verts]
    cos = [v.co.copy() for v in f.verts]
    n, c0 = f.normal.copy(), cos[0]
    tris = geometry.tessellate_polygon([[Vector((x, y, 0.0)) for x, y in p2]])

    def bary(p, i, j, k):
        (ax, ay), (bx, by), (cx, cy) = p2[i], p2[j], p2[k]
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-30:
            return None
        l1 = ((by - cy) * (p[0] - cx) + (cx - bx) * (p[1] - cy)) / d
        l2 = ((cy - ay) * (p[0] - cx) + (ax - cx) * (p[1] - cy)) / d
        return l1, l2, 1.0 - l1 - l2

    def to_co(p):
        best = None
        for i, j, k in tris:
            b = bary(p, i, j, k)
            if b is None:
                continue
            out = sum(min(0.0, x) ** 2 for x in b)
            if best is None or out < best[0]:
                best = (out, b, (i, j, k))
                if out == 0.0:
                    break
        if best is None:
            return cos[0].copy()
        (l1, l2, l3), (i, j, k) = best[1], best[2]
        w = cos[i] * l1 + cos[j] * l2 + cos[k] * l3
        return w - n * n.dot(w - c0)                  # exactamente sobre el plano de la cara
    return to_co


def _sample(f, uv):
    """Un punto 2D que está seguro dentro de la cara."""
    p2 = [uv[v] for v in f.verts]
    tris = geometry.tessellate_polygon([[Vector((x, y, 0.0)) for x, y in p2]])
    if not tris:
        return (sum(p[0] for p in p2) / len(p2), sum(p[1] for p in p2) / len(p2))
    i, j, k = max(tris, key=lambda t: abs((p2[t[1]][0] - p2[t[0]][0]) * (p2[t[2]][1] - p2[t[0]][1])
                                         - (p2[t[2]][0] - p2[t[0]][0]) * (p2[t[1]][1] - p2[t[0]][1])))
    return ((p2[i][0] + p2[j][0] + p2[k][0]) / 3.0, (p2[i][1] + p2[j][1] + p2[k][1]) / 3.0)


# ---------------------------------------------------------------- corte

def face_cut_surface(bm, sk, _to_co, plane, quad_sectors=False):
    """Face Cut sobre el parche de Multiple Planes. Devuelve un mensaje (como face_cut)."""
    loops, _opens = sk.loops()
    loops = [lp for lp in loops if len(lp) >= 3]
    if not loops:
        return "Face Cut needs a closed profile"
    reg, uv = _region(bm, plane)
    if not reg:
        return "No face found under the sketch (the mesh changed after picking the faces)"
    allp = [uv[v] for f in reg for v in f.verts]
    size = max(max(p[0] for p in allp) - min(p[0] for p in allp), max(p[1] for p in allp) - min(p[1] for p in allp), 1e-9)
    tol = 1e-6 * size
    cos3 = [v.co for f in reg for v in f.verts]
    weld = max(1e-6 * max((max(c[k] for c in cos3) - min(c[k] for c in cos3)) for k in range(3)), 1e-7)

    # aristas del parche (y las del borde: la forma no puede salir del parche)
    edges = list({e for f in reg for e in f.edges})
    rset = set(reg)
    border = [e for e in edges if sum(1 for g in e.link_faces if g in rset) < 2]

    def in_region(p):
        if any(_inside(p, [uv[v] for v in f.verts]) for f in reg):
            return True
        return any(_dist_seg(p, uv[e.verts[0]], uv[e.verts[1]]) <= tol for e in border)

    good, skipped = [], 0
    for lp in loops:
        if all(in_region(p) for p in lp):
            good.append(lp)
        else:
            skipped += 1
    if not good:
        return "Cut 0 shape(s): the shape must stay inside the picked faces"

    # 1) dónde cruza cada contorno las aristas
    seqs, cuts = [], {}                              # cuts: arista -> [[t, vértice]]
    for lp in good:
        n = len(lp)
        ev = []
        for i in range(n):
            p, q = lp[i], lp[(i + 1) % n]
            on_edge = False
            for e in edges:
                a, b = uv[e.verts[0]], uv[e.verts[1]]
                ex, ey = b[0] - a[0], b[1] - a[1]
                el = max((ex * ex + ey * ey) ** 0.5, 1e-30)
                tt = tol / el
                if _dist_seg(p, a, b) <= tol:        # el punto del sketch cae sobre la arista (también si van paralelas)
                    t = ((p[0] - a[0]) * ex + (p[1] - a[1]) * ey) / (el * el)
                    slot = [min(1.0, max(0.0, t)), None]
                    cuts.setdefault(e, []).append(slot)
                    ev.append((float(i), 0, slot))
                    on_edge = True
                    continue
                r = _cross(p, q, a, b)
                if r is None:
                    continue
                s, t = r
                if 1e-9 <= s < 1.0 - 1e-9 and -tt <= t <= 1.0 + tt:
                    if _dist_seg(q, a, b) <= tol:    # el siguiente punto ya está sobre la arista: lo cuenta él
                        continue
                    slot = [min(1.0, max(0.0, t)), None]
                    cuts.setdefault(e, []).append(slot)
                    ev.append((i + s, 0, slot))
            if not on_edge:
                ev.append((float(i), 1, p))
        ev.sort(key=lambda x: (x[0], x[1]))
        seqs.append((lp, ev))

    # 2) partir cada arista una sola vez por punto de cruce
    for e, slots in cuts.items():
        a, b = e.verts[0], e.verts[1]
        ua, ub = uv[a], uv[b]
        ca, cb = a.co.copy(), b.co.copy()
        el = max(((ub[0] - ua[0]) ** 2 + (ub[1] - ua[1]) ** 2) ** 0.5, 1e-30)
        tt = max(tol / el, 1e-7)
        slots.sort(key=lambda s: s[0])
        mids = []
        for s in slots:
            if s[0] <= tt:
                s[1] = a
            elif s[0] >= 1.0 - tt:
                s[1] = b
            elif mids and s[0] - mids[-1][0][0] <= tt:
                mids[-1].append(s)
            else:
                mids.append([s])
        cur, start, prev = e, a, 0.0
        for grp in mids:
            t = grp[0][0]
            if cur is None:
                break
            _ne, nv = bmesh.utils.edge_split(cur, start, (t - prev) / (1.0 - prev))
            nv.co = ca.lerp(cb, t)
            uv[nv] = (ua[0] + (ub[0] - ua[0]) * t, ua[1] + (ub[1] - ua[1]) * t)
            for s in grp:
                s[1] = nv
            cur, start, prev = bm.edges.get((nv, b)), nv, t

    # 3) cada tramo dentro de una cara: una cadena de aristas que la divide
    rset = set(reg)
    plain = []
    failed = set()
    for li, (lp, ev) in enumerate(seqs):
        seq = []
        for _pos, kind, data in ev:
            item = ('v', data[1]) if kind == 0 else ('p', data)
            if item[0] == 'v' and (item[1] is None or (seq and seq[-1][0] == 'v' and seq[-1][1] is item[1])):
                continue
            seq.append(item)
        while len(seq) > 1 and seq[0][0] == 'v' and seq[-1][0] == 'v' and seq[0][1] is seq[-1][1]:
            seq.pop()
        vs = [i for i, it in enumerate(seq) if it[0] == 'v']
        if len({id(seq[i][1]) for i in vs}) < 2:
            plain.append((li, lp))                   # no cruza ninguna arista: dentro de una sola cara
            continue
        k0 = vs[0]
        seq = seq[k0:] + seq[:k0]
        idx = [i for i, it in enumerate(seq) if it[0] == 'v'] + [len(seq)]
        for a_i, b_i in zip(idx, idx[1:]):
            v1 = seq[a_i][1]
            v2 = seq[b_i % len(seq)][1]
            ps = [it[1] for it in seq[a_i + 1:b_i]]
            if v1 is v2 or (not ps and bm.edges.get((v1, v2)) is not None):
                continue
            first = ps[0] if ps else uv[v2]
            tp = ((uv[v1][0] + first[0]) / 2.0, (uv[v1][1] + first[1]) / 2.0)
            cand = [f for f in v1.link_faces if f in rset and v2 in f.verts]
            f = next((g for g in cand if _inside(tp, [uv[v] for v in g.verts])), cand[0] if len(cand) == 1 else None)
            if f is None:
                failed.add(li)
                continue
            m = _mapper(f, uv)
            cos = [m(p) for p in ps]
            try:
                nf, _nl = bmesh.utils.face_split(f, v1, v2, coords=cos, use_exist=True)
            except (ValueError, RuntimeError):
                failed.add(li)
                continue
            if nf is None:
                failed.add(li)
                continue
            rset.add(nf)
            for v in nf.verts:
                if v not in uv:
                    j = min(range(len(cos)), key=lambda k: (cos[k] - v.co).length_squared) if cos else None
                    if j is not None:
                        uv[v] = ps[j]

    # 4) contornos dentro de una sola cara: como Face Cut plano
    by_face = {}
    for li, lp in plain:
        best = max(rset, key=lambda g: sum(1 for p in lp if _inside(p, [uv[v] for v in g.verts])))
        if not all(_inside(p, [uv[v] for v in best.verts]) for p in lp):
            failed.add(li)
            continue
        by_face.setdefault(best, []).append(lp)
    for f, lps in by_face.items():
        grp = [(o, h, min(d, 1)) for o, h, d in sk.loop_tree(lps)]
        m = _mapper(f, uv)

        def on_vert(v, p):
            uv[v] = tuple(p)
        around = list(f.verts)
        before = set(bm.verts)
        inner, links = cut_in_face(bm, f, grp, m, f.normal.copy(), quad_sectors, on_vert)
        rset.discard(f)
        rset.update(inner)
        rset.update(links)
        fresh = [v for v in bm.verts if v not in before]
        near = [v for v in fresh if any((v.co - w.co).length <= weld for w in around)]
        if near:                                     # la forma toca un vértice o una arista: un solo vértice, no dos
            bmesh.ops.remove_doubles(bm, verts=near + around, dist=weld)
            rset = {g for g in rset if g.is_valid}

    # 5) quedan elegidas las caras de dentro de la forma
    rset = {f for f in rset if f.is_valid and all(v in uv for v in f.verts)}
    for g in list(bm.verts) + list(bm.edges) + list(bm.faces):
        g.select = False
    for f in rset:
        pt = _sample(f, uv)
        if any(_inside(pt, lp) for lp in good):
            f.select = True
    bm.select_flush(True)
    bm.normal_update()
    skipped += len(failed)
    msg = "Cut %d shape(s) into the surface" % (len(good) - len(failed))
    return msg + ("; %d skipped (keep the shape inside the picked faces)" % skipped if skipped else "")
