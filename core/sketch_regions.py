# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""ÁREAS: reconoce los objetos cerrados (con huecos y anidados) a partir de líneas y arcos."""

from __future__ import annotations

import math

from . import geometry_2d as geom


class RegionsMixin:
    """Contornos cerrados y áreas."""

    def loops(self):
        """Contornos cerrados (listas de vértices, sin repetir el primero) y cadenas abiertas.

        Los círculos son contornos por sí mismos. El resto de curvas forma un grafo plano cuyas caras acotadas
        son las áreas: así un rectángulo con una diagonal da dos áreas, dos formas que comparten una esquina siguen
        siendo dos, y una línea suelta no estorba. Las curvas que se cruzan sin compartir un extremo son
        independientes (cada forma conserva su área)."""
        tol = 1e-6 * self.extent()
        closed, curves, owners = [], [], []
        for eid, pl, cl in self.polylines():
            if self.ents[eid].get("cn"):               # las líneas de construcción no forman áreas
                continue
            if cl:
                closed.append(list(pl))
            else:
                curves.append(list(pl))
                owners.append(eid)
        curves = self._split_at_touching_ends(curves, owners, tol)
        faces, used = self._faces(curves, tol)
        rest = [c for i, c in enumerate(curves) if i not in used]
        extra, opens = self._chains(rest, tol)
        return closed + faces + extra, opens

    def _split_at_touching_ends(self, curves, owners, tol):
        """Parte una curva donde el extremo de otra termina sobre ella (unión en T, como un arco que acaba sobre una spline
        o una línea que acaba sobre un círculo recortado): así ese punto es un nodo y las áreas que cierran se reconocen.
        Las curvas que solo se cruzan o se tocan sin que un extremo caiga ahí siguen siendo independientes."""
        ends = [(c[0], c[-1]) for c in curves if len(c) > 1]
        if len(curves) < 2:
            return curves
        out = []
        for i, (eid, pl) in enumerate(zip(owners, curves)):
            if len(pl) < 2:
                out.append(pl)
                continue
            lo_x, hi_x = min(p[0] for p in pl) - tol * 10, max(p[0] for p in pl) + tol * 10
            lo_y, hi_y = min(p[1] for p in pl) - tol * 10, max(p[1] for p in pl) + tol * 10
            cuts = []
            for j, other in enumerate(curves):
                if j == i or len(other) < 2:
                    continue
                for q in (other[0], other[-1]):
                    if not (lo_x <= q[0] <= hi_x and lo_y <= q[1] <= hi_y):
                        continue
                    if geom.dist(q, pl[0]) <= tol or geom.dist(q, pl[-1]) <= tol:
                        continue                                   # ya se toca en un extremo: es un nodo normal
                    if self.dist_to(eid, q) > 100 * tol:           # sobre la curva real (la polilínea la corta un poco por dentro)
                        continue
                    best, bk = 1e300, 0
                    for k in range(len(pl) - 1):
                        d = geom.dist_point_segment(q, pl[k], pl[k + 1])
                        if d < best:
                            best, bk = d, k
                    t = geom.seg_param(q, pl[bk], pl[bk + 1])
                    cuts.append((bk + min(max(t, 0.0), 1.0), (q[0], q[1])))
            if not cuts:
                out.append(pl)
                continue
            cuts.sort(key=lambda c: c[0])
            pieces, cur, nxt = [], [pl[0]], 1

            def push(q, cur):
                if geom.dist(q, cur[-1]) > tol:
                    cur.append(q)
            for s, q in cuts:
                k = min(int(s), len(pl) - 2)                      # q cae en el tramo k (entre pl[k] y pl[k+1])
                while nxt <= k:
                    push(pl[nxt], cur)
                    nxt += 1
                push(q, cur)
                if len(cur) > 1:
                    pieces.append(cur)
                cur = [q]
            while nxt < len(pl):
                push(pl[nxt], cur)
                nxt += 1
            if len(cur) > 1:
                pieces.append(cur)
            out.extend(pieces or [pl])
        return out

    @staticmethod
    def _area(poly):
        return 0.5 * sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                         for i in range(len(poly)))

    def _faces(self, curves, tol):
        """Caras acotadas del grafo formado por los extremos de las curvas. Devuelve (caras, índices usados)."""
        nodes = []

        def node(p):
            for i, q in enumerate(nodes):
                if abs(q[0] - p[0]) <= tol and abs(q[1] - p[1]) <= tol:
                    return i
            nodes.append(p)
            return len(nodes) - 1

        ends = [(node(c[0]), node(c[-1])) if len(c) > 1 else (-1, -1) for c in curves]
        alive = {i for i, c in enumerate(curves) if len(c) > 1}
        while True:                                        # poda de curvas colgantes (un extremo libre)
            deg = {}
            for i in alive:
                for n in ends[i]:
                    deg[n] = deg.get(n, 0) + 1
            dead = {i for i in alive if ends[i][0] != ends[i][1] and (deg[ends[i][0]] == 1 or deg[ends[i][1]] == 1)}
            if not dead:
                break
            alive -= dead

        poly = lambda h: curves[h // 2] if h % 2 == 0 else curves[h // 2][::-1]
        src = lambda h: ends[h // 2][h % 2]
        dst = lambda h: ends[h // 2][1 - h % 2]
        out = {}
        for i in alive:
            for h in (2 * i, 2 * i + 1):
                p = poly(h)
                out.setdefault(src(h), []).append((math.atan2(p[1][1] - p[0][1], p[1][0] - p[0][0]), h))
        order = {n: [h for _a, h in sorted(v)] for n, v in out.items()}
        seen, faces, used = set(), [], set()
        eps = 1e-12 * self.extent() ** 2
        for i in sorted(alive):
            for h0 in (2 * i, 2 * i + 1):
                if h0 in seen:
                    continue
                h, cyc = h0, []
                while h not in seen:
                    seen.add(h)
                    cyc.append(h)
                    lst = order[dst(h)]
                    h = lst[(lst.index(h ^ 1) - 1) % len(lst)]      # siguiente curva en sentido horario
                pts = [q for hh in cyc for q in poly(hh)[:-1]]
                if len(pts) >= 3 and self._area(pts) > eps:          # área positiva = cara acotada
                    faces.append(pts)
                    used.update(hh // 2 for hh in cyc)
        return faces, used

    @staticmethod
    def _chains(chains, tol):
        """Une cadenas sueltas por sus extremos (lo que no forma una cara): (contornos cerrados, abiertas)."""
        loops, opens = [], []
        chains = [list(c) for c in chains]
        while chains:
            cur, flipped = chains.pop(), False
            while True:
                if len(cur) > 2 and geom.dist(cur[0], cur[-1]) <= tol:
                    loops.append(cur[:-1])
                    break
                for i, c in enumerate(chains):
                    hit = None
                    if geom.dist(cur[-1], c[0]) <= tol:
                        hit = c
                    elif geom.dist(cur[-1], c[-1]) <= tol:
                        hit = c[::-1]
                    if hit is not None:
                        cur = cur + hit[1:]
                        chains.pop(i)
                        break
                else:
                    if not flipped:
                        cur, flipped = cur[::-1], True
                        continue
                    opens.append(cur)
                    break
        return loops, opens

    @staticmethod
    def nesting(loops):
        """within[j] = índices de los contornos que contienen de verdad al contorno j: todos sus vértices dentro (o
        sobre el borde), alguno estrictamente dentro y ningún cruce. Dos formas que se solapan NO están anidadas."""
        def on_edge(pt, poly, tol):
            return any(geom.dist_point_segment(pt, poly[i], poly[(i + 1) % len(poly)]) <= tol for i in range(len(poly)))

        def inside(pt, poly):
            x, y, hit = pt[0], pt[1], False
            for i in range(len(poly)):
                a, b = poly[i], poly[(i + 1) % len(poly)]
                if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]:
                    hit = not hit
            return hit

        def crosses(A, B):
            for i in range(len(A)):
                a0, a1 = A[i], A[(i + 1) % len(A)]
                for j in range(len(B)):
                    r = geom.line_line(a0, a1, B[j], B[(j + 1) % len(B)])
                    if r and 1e-9 < r[0] < 1 - 1e-9 and 1e-9 < r[1] < 1 - 1e-9:
                        return True
            return False

        n = len(loops)
        xs = [p[0] for lp in loops for p in lp] or [0.0]
        ys = [p[1] for lp in loops for p in lp] or [0.0]
        tol = 1e-9 * max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
        within = [[] for _ in range(n)]
        for j in range(n):
            for i in range(n):
                if i == j or abs(RegionsMixin._area(loops[i])) <= abs(RegionsMixin._area(loops[j])):
                    continue                              # solo un contorno mayor puede contener a otro
                B, A = loops[j], loops[i]
                states = [(on_edge(p, A, tol), inside(p, A)) for p in B]
                if all(e or ins for e, ins in states) and any(ins and not e for e, ins in states) and not crosses(A, B):
                    within[j].append(i)
        return within

    @staticmethod
    def loop_groups(loops):
        """Agrupa contornos cerrados en (exterior, [huecos]) por anidamiento par/impar."""
        return [(o, h) for o, h, _d in RegionsMixin.loop_groups_depth(loops)]

    @staticmethod
    def loop_groups_depth(loops):
        """Como loop_groups pero con la profundidad de cada exterior (0 = no está dentro de nada)."""
        within = RegionsMixin.nesting(loops)
        depth = [len(w) for w in within]
        groups = []
        for i, lp in enumerate(loops):
            if depth[i] % 2 == 0:
                holes = [loops[j] for j in range(len(loops)) if depth[j] == depth[i] + 1 and i in within[j]]
                groups.append((lp, holes, depth[i]))
        return groups

    @staticmethod
    def loop_tree(loops):
        """Cada contorno con los que contiene directamente: (contorno, [hijos], nivel). Nivel 0 = no está dentro de
        nada. Sirve para cortar: cada región entre curvas es una cara (anillo, disco, exterior...)."""
        within = RegionsMixin.nesting(loops)
        parent = [max(w, key=lambda j: len(within[j])) if w else None for w in within]
        return [(loops[i], [loops[j] for j in range(len(loops)) if parent[j] == i], len(within[i]))
                for i in range(len(loops))]
