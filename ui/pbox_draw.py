# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Marcas de la herramienta activa dibujadas sobre el sketch (ejes, esquinas, vista previa de patrones)."""

from __future__ import annotations

import math

from .dimension_draw import to_px
from .gpu_draw import draw_square, lines3d, strip, text
from .. import tools

ORANGE = (1.0, 0.6, 0.15, 1.0)
TEAL = (0.2, 0.9, 0.85, 1.0)


def geom_d(S, a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _pat_ghost(S, pb, sc):
    """Vista previa de las copias (en azul) y, en Circular, el centro."""
    from ..tools.actions.modify_action import pat_xfs
    xfs = pat_xfs(S)
    if pb["kind"] == "CPAT":
        if pb.get("mode", "CPAT_POINT") == "CPAT_POINT":
            c = to_px(S, pb["center"] or (0.0, 0.0))
            if c:
                draw_square(c, 5 * sc, TEAL)
        elif pb.get("curve") in S.sketch.ents:
            hilite(S, [pb["curve"]], TEAL)
    elif pb.get("mode") == "RPAT_POINTS":
        px = [to_px(S, q) for q in pb["pts"]]
        if len(px) > 1 and all(px):
            strip(px + ([px[0]] if pb["closed"] and len(px) > 2 else []), (*TEAL[:3], 0.8), 1.2)
        for i, c in enumerate(px):
            if c:
                draw_square(c, 5 * sc, TEAL)
                text(c[0] + 8 * sc, c[1] + 8 * sc, str(i + 1), 12 * sc, TEAL)
    elif pb["mode"] == "RPAT_LINE" and pb["line"] in S.sketch.ents:
        hilite(S, [pb["line"]], TEAL)
    elif pb["mode"] in ("RPAT_PATH", "RPAT_FILL"):
        hilite(S, [e for e in pb["path"] if e in S.sketch.ents], TEAL)
    from ..tools.actions.modify_action import pat_handles
    for key, _o, _d, pos in pat_handles(S):                       # asas: se jalan con el ratón para cambiar el espaciado
        h = to_px(S, pos)
        if h:
            draw_square(h, 7 * sc, ORANGE)
            text(h[0] + 10 * sc, h[1] + 8 * sc, "%s %s" % ("X" if key == "s1" and pb["mode"] in ("RPAT_QUAD", "RPAT_CENTER", "RPAT_POINTS") else "Y" if key == "s2" else "", S.fmt(
                geom_d(S, pos, _o))), 11 * sc, ORANGE)
    if not xfs or len(xfs) > 1500:
        return
    key = (S.rev, tuple(sorted(S.sel)), repr(xfs))
    if pb.get("_gk") != key:
        sk = S.sketch.clone()
        ents = [e for e in S.sel if e in sk.ents]
        before = set(sk.ents)
        tools.pattern.make_pattern(sk, ents, xfs, False)
        pb["_gk"], pb["_g"] = key, [pl for eid, pl, _c in sk.polylines() if eid not in before]
    for pl in pb["_g"]:
        px = [to_px(S, q) for q in pl]
        if all(px):
            strip(px, (0.35, 0.72, 1.0, 0.9), 1.5)


def draw_pbox_marks(S, sc):
    """Marcas de la herramienta activa sobre el sketch: ejes de Mirror, lados de Sync, esquinas de Fillet,
    puntos de Move / Rotate / Scale y la vista previa de los patrones (sus opciones son botones nativos)."""
    pb = S.pbox
    if not pb:
        return
    if pb["kind"] in ("MIRROR", "SYNC"):
        for ax in pb["axes"]:
            if ax in S.sketch.ents:
                a, b = S.sketch.line_ends(ax)
                dashed(S, a, b, TEAL, 2.5)
        if pb["kind"] == "SYNC":
            hilite(S, pb["a"], ORANGE)
            hilite(S, pb["b"], (1.0, 0.35, 0.8, 1.0))
    elif pb["kind"] == "XFORM":
        for q in pb["pts"]:
            try:
                c = to_px(S, S.sketch.ref_pos(q))             # punto, o extremo de un arco ('a5.s')
            except KeyError:
                c = None
            if c:
                draw_square(c, 6 * sc, ORANGE)
    elif pb["kind"] == "SIDES":
        pass
    elif pb["kind"] in ("RPAT", "CPAT"):
        _pat_ghost(S, pb, sc)
    else:
        for q in pb["corners"]:
            try:
                c = to_px(S, S.sketch.ref_pos(q))             # punto, o extremo de un arco ('a5.s')
            except KeyError:
                c = None
            if c:
                draw_square(c, 6 * sc, ORANGE)


def dashed(S, a, b, col, width=1.5, dash=10, gap=6):
    """Línea de trazos entre dos puntos del plano."""
    pa, pb = to_px(S, a), to_px(S, b)
    if not pa or not pb:
        return
    import math
    L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
    if L < 1:
        return
    ux, uy = (pb[0] - pa[0]) / L, (pb[1] - pa[1]) / L
    t = 0.0
    while t < L:
        e = min(t + dash, L)
        lines3d([(pa[0] + ux * t, pa[1] + uy * t), (pa[0] + ux * e, pa[1] + uy * e)], col, width)
        t += dash + gap


def hilite(S, ids, col):
    """Resalta entidades elegidas con un color."""
    ids = set(ids)
    for eid, pl, _closed in S.sketch.polylines():
        if eid in ids:
            px = [to_px(S, q) for q in pl]
            if all(px):
                strip(px, col, 3.0)
