# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Une las formas que se tocan por sus extremos en curvas continuas (puro Python, sin Blender).

Un rectángulo sale como UNA curva cerrada de 4 tramos; una línea + arco + línea unidos, como una sola curva abierta.
Donde se junta más de dos formas (una 'T') la curva se corta: cada rama queda como su propia curva.
Resultado: [(tramos, cerrada)], cada tramo (p0, h0, h1, p1) ya puesto en el sentido de recorrido."""

from __future__ import annotations

from ...core import geometry_2d as geom
from . import bezier


def _rev(seg):
    return (seg[3], seg[2], seg[1], seg[0])


def _key(p, tol):
    return (round(p[0] / tol), round(p[1] / tol))


def build(sk):
    """Todas las curvas del sketch."""
    tol = 1e-6 * max(1.0, sk.extent())
    out, pieces = [], []
    for eid in sk.ents:
        segs, closed = bezier.entity(sk, eid)
        if not segs:
            continue
        if closed:
            out.append((segs, True))
        else:
            pieces.append(segs)
    ends = {}                                            # extremo -> [(pieza, es su inicio)]
    for i, segs in enumerate(pieces):
        for at_start, p in ((True, segs[0][0]), (False, segs[-1][3])):
            ends.setdefault(_key(p, tol), []).append((i, at_start))
    used = set()

    def neighbours(i, at_start):
        p = pieces[i][0][0] if at_start else pieces[i][-1][3]
        lst = ends.get(_key(p, tol), [])
        return [x for x in lst if x[0] != i] if len(lst) == 2 else []

    for i in range(len(pieces)):
        if i in used:
            continue
        used.add(i)
        chain = list(pieces[i])
        cur, at_start = i, False                         # hacia delante desde el final de la pieza
        while True:
            nb = neighbours(cur, at_start)
            if not nb or nb[0][0] in used:
                break
            j, j_start = nb[0]
            used.add(j)
            chain += pieces[j] if j_start else [_rev(s) for s in reversed(pieces[j])]
            cur, at_start = j, not j_start
        cur, at_start = i, True                          # y hacia atrás desde su inicio
        while True:
            nb = neighbours(cur, at_start)
            if not nb or nb[0][0] in used:
                break
            j, j_start = nb[0]
            used.add(j)
            chain = ([_rev(s) for s in reversed(pieces[j])] if j_start else list(pieces[j])) + chain
            cur, at_start = j, not j_start
        closed = len(chain) > 1 and geom.dist(chain[0][0], chain[-1][3]) <= tol
        out.append((chain, closed))
    return out
