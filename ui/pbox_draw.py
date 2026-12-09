# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Cuadro flotante de Mirror y Fillet: qué se eligió, opciones y botones OK / Cancel."""

from __future__ import annotations

import math

from .dimension_draw import to_px
from .gpu_draw import box, draw_square, lines3d, strip, text
from .theme import ACT_BOT, EDGE, HOVER, HOVER_FILL, PANEL_BOT, TILE_BOT, TXT
from .. import tools

ORANGE = (1.0, 0.6, 0.15, 1.0)
TEAL = (0.2, 0.9, 0.85, 1.0)


def pbox_layout(S, sc):
    """Rectángulos del cuadro: {'panel': rect, 'title': (x, y), 'rows': [(nombre, texto, rect, activo)]} o None."""
    pb = S.pbox
    if not pb or S.region is None:
        return None
    buttons = [("ok", "OK"), ("cancel", "Cancel")]
    if pb["kind"] == "SYNC":
        rows = [("a", "Side A (original): %d" % len(pb["a"]), pb["target"] == "a"),
                ("b", "Side B (copy): %d" % len(pb["b"]), pb["target"] == "b"),
                ("use_axes", "%s Use mirror line(s)" % ("[x]" if pb["use_axes"] else "[ ]"), False)]
        if pb["use_axes"]:
            rows.append(("axes", "Mirror line(s): %d" % len(pb["axes"]), pb["target"] == "axes"))
        hint = "Click, Shift or drag a box to pick many. B follows A" + ("" if pb["use_axes"] else " (any position)")
        title = "Synchronization"
        buttons = [("ok", "Sync"), ("unsync", "Unsync"), ("cancel", "Cancel")]
    elif pb["kind"] in ("RPAT", "CPAT"):
        rows, hint, title = _pat_rows(S, pb)
        editing = bool(pb.get("edit_id"))
        title = ("Edit: " + title) if editing else title
        buttons = [("ok", "Validate" if editing else "Create"), ("cancel", "Cancel")]
    elif pb["kind"] == "SIDES":
        rows = [("sides", "Sides: %s" % ((S.buf + "|") if pb.get("edit") else S.ts.sides), bool(pb.get("edit")))]
        hint = "Click the number and type it (3 or more), or use - / +"
        title = "Polygon"
        buttons = [("dec", "-"), ("inc", "+")]
    elif pb["kind"] == "XFORM":
        st = _xstage(S)
        mv = pb["op"] == "MOVE"
        sca = pb["op"] == "SCALE"
        ents = len([e for e in S.sel if e in S.sketch.ents])
        rows = [("pick", "Selected: %d edge(s), %d vertex(es)" % (ents, len(pb["pts"])), st == "pick"),
                ("base", ("Point to move" if mv else "Base point" if sca else "Rotation point") + (": set" if st == "place" else ": click it" if st == "base" else ": next"), st == "base")]
        hint = {"pick": "Click, Shift or drag a box; then Next",
                "base": "Click a vertex / point (snaps)" if mv else "Click the base point" if sca else "Click the pivot point",
                "place": "Click to place - Tab: type values"}[st]
        title = "Move" if mv else "Scale" if sca else "Rotate"
        buttons = [("ok", "Next"), ("cancel", "Cancel")] if st == "pick" else [("back", "Back"), ("cancel", "Cancel")]
    elif pb["kind"] == "MIRROR":
        rows = [("ents", "Entities to mirror: %d" % len(S.sel), pb["target"] == "ents"),
                ("axes", "Mirror line(s): %d" % len(pb["axes"]), pb["target"] == "axes"),
                ("sync", "%s Synchronized" % ("[x]" if pb["sync"] else "[ ]"), False)]
        hint = "Click, Shift or drag a box for many"
        title = "Mirror"
    else:
        rv = (S.buf + "|") if pb.get("edit") else (S.fmt(pb["radius"]) if pb["radius"] else "Auto")
        cham = pb.get("mode") == "CHAMFER"
        rows = [("corners", "Corners: %d" % len(pb["corners"]), True),
                ("radius", "%s: %s" % ("Distance" if cham else "Radius", rv), bool(pb.get("edit")))]
        if not cham:
            rows.append(("shared", "%s One shared radius" % ("[x]" if pb["shared"] else "[ ]"), False))
        hint = "Click a corner, Shift = whole chain"
        title = "Chamfer" if cham else "Fillet"
    w, row = 250 * sc, 28 * sc
    x0 = S.layout.get("side_right", 0.0) + 12 * sc
    top = S.layout.get("bottom", S.region.height - 190 * sc) - 40 * sc          # justo debajo de la cinta, nunca tapado por ella
    h = 30 * sc + (len(rows) + 2) * row + 22 * sc
    top = max(top, h + 12 * sc) if h + 12 * sc < S.region.height else top
    out = []
    y = top - 32 * sc
    for name, label, active in rows:
        out.append((name, label, (x0 + 8 * sc, y - row + 4 * sc, x0 + w - 8 * sc, y), active))
        y -= row
    out.append(("hint", hint, (x0 + 8 * sc, y - 18 * sc, x0 + w - 8 * sc, y), False))
    y -= 22 * sc
    bw = (w - 16 * sc) / len(buttons)
    for i, (bn, bl) in enumerate(buttons):
        out.append((bn, bl, (x0 + 8 * sc + i * bw + 1.5 * sc, y - row, x0 + 8 * sc + (i + 1) * bw - 1.5 * sc, y - 2 * sc), False))
    return {"panel": (x0, y - row - 8 * sc, x0 + w, top), "title": (x0 + 10 * sc, top - 22 * sc, title), "rows": out}


def _pat_rows(S, pb):
    """Filas del cuadro de Rectangular / Circular Pattern (como el de FreeCAD: qué, hacia dónde, cuántas, cada cuánto)."""
    def val(key, text, show):
        return ("%s: %s" % (text, (S.buf + "|") if pb["edit"] == key else show), pb["edit"] == key)
    n_ents = len([e for e in S.sel if e in S.sketch.ents])
    rows = [("ents", "Entities to repeat: %d" % n_ents, pb["target"] == "ents" and not pb["edit"])]

    def dname(d, other=False):
        return {"X": "X axis", "Y": "Y axis", "perp": "Perpendicular", "pick": "click a line"}.get(d, "line %s" % d)
    if pb["kind"] == "RPAT":
        mode = pb["mode"]
        pt = lambda q: "click it" if not q else "%s, %s" % (S.fmt(q[0]), S.fmt(q[1]))      # noqa: E731
        if mode in ("RPAT_QUAD", "RPAT_CENTER"):
            quad = mode == "RPAT_QUAD"
            if quad:
                rows.append(("xdir", "X direction: %s" % ("positive (+)" if pb["xdir"] == "+" else "negative (-)"), False))
            t, a = val("n1", "X count", pb["n1"])
            rows.append(("n1", t, a))
            t, a = val("s1", "X spacing", S.fmt(pb["s1"]) if pb["s1"] else "Auto")
            rows.append(("s1", t, a))
            if quad:
                rows.append(("ydir", "Y direction: %s" % ("positive (+)" if pb["ydir"] == "+" else "negative (-)"), False))
            t, a = val("n2", "Y count", pb["n2"])
            rows.append(("n2", t, a))
            t, a = val("s2", "Y spacing", S.fmt(pb["s2"]) if pb["s2"] else "Auto")
            rows.append(("s2", t, a))
            title = "Quadrant Array" if quad else "Centered Array"
            hint = "Counts include the original" + ("" if quad else " (in the middle)")
        elif mode == "RPAT_LINE":
            rows.append(("line", "Line: %s" % ("click it" if pb["line"] not in S.sketch.ents else "picked"), pb["target"] == "line"))
            t, a = val("n1", "Count", pb["n1"])
            rows.append(("n1", t, a))
            t, a = val("s1", "Spacing", S.fmt(pb["s1"]) if pb["s1"] else "Auto (fill the line)")
            rows.append(("s1", t, a))
            rows.append(("rev", "%s Reverse" % ("[x]" if pb["rev"] else "[ ]"), False))
            title, hint = "Line Array", "The original is at the start of the line"
        elif mode == "RPAT_FILL":
            ok = [e for e in pb["path"] if e in S.sketch.ents]
            rows.append(("path", "Area edges: %d%s" % (len(ok), "" if ok else " - click them"), pb["target"] == "path"))
            t, a = val("s1", "Spacing X", S.fmt(pb["s1"]) if pb["s1"] else "Auto")
            rows.append(("s1", t, a))
            t, a = val("s2", "Spacing Y", S.fmt(pb["s2"]) if pb["s2"] else "Auto")
            rows.append(("s2", t, a))
            t, a = val("m", "Margin from the edge", S.fmt(pb["m"]) if pb["m"] else "0")
            rows.append(("m", t, a))
            rows.append(("stag", "%s Staggered rows" % ("[x]" if pb["stag"] else "[ ]"), False))
            rows.append(("pathclear", "Clear the area", False))
            title, hint = "Fill Array", "Click the edges that close the area, then pick what to repeat"
        elif mode == "RPAT_PATH":
            ok = [e for e in pb["path"] if e in S.sketch.ents]
            rows.append(("path", "Path: %d edge(s)%s" % (len(ok), "" if ok else " - click them"), pb["target"] == "path"))
            t, a = val("n1", "Count", pb["n1"])
            rows.append(("n1", t, a))
            t, a = val("s1", "Spacing", S.fmt(pb["s1"]) if pb["s1"] else "Auto (fill the path)")
            rows.append(("s1", t, a))
            rows.append(("follow", "%s Follow the path (turn)" % ("[x]" if pb["follow"] else "[ ]"), False))
            if pb["follow"]:
                rows.append(("smooth", "%s Smooth corners (no collisions)" % ("[x]" if pb["smooth"] else "[ ]"), False))
            t, a = val("rot", "Extra rotation", "%.4g\u00b0" % math.degrees(pb["rot"]))
            rows.append(("rot", t, a))
            rows.append(("rev", "%s Reverse" % ("[x]" if pb["rev"] else "[ ]"), False))
            rows.append(("pathclear", "Clear the path", False))
            title, hint = "Path Array", "The center of the object goes along the path"
        else:
            k, placed = pb["npts"], len(pb["pts"])
            fill = pb["fill"] == "fill"
            t, a = val("npts", "Number of points", k)
            rows.append(("npts", t, a))
            rows.append(("pts", "Points: %d of %d placed - %s" % (placed, k, "click them" if placed < k else "done"), pb["target"] == "pts"))
            pi = pb.get("pi") if pb["target"] == "pts" else None
            nxt = len(pb["pts"]) if pi is None else pi
            for i in range(min(k, 12)):
                q = pb["pts"][i] if i < placed else None
                rows.append(("pt%d" % i, "Point %d: %s" % (i + 1, "%s, %s" % (S.fmt(q[0]), S.fmt(q[1])) if q else "click it"),
                             pb["target"] == "pts" and i == nxt))
            if k > 12:
                rows.append(("pts", "(+%d more: click in order)" % (k - 12), False))
            rows.append(("pclear", "Clear the points", False))
            rows.append(("fill", "Fill: %s" % ("the inside too" if fill else "only along the lines"), False))
            if fill:
                t, a = val("s1", "Spacing X", S.fmt(pb["s1"]) if pb["s1"] else "Auto")
                rows.append(("s1", t, a))
                t, a = val("s2", "Spacing Y", S.fmt(pb["s2"]) if pb["s2"] else "Auto")
                rows.append(("s2", t, a))
            else:
                if k >= 3:
                    rows.append(("closed", "%s Closed (last point joins the first)" % ("[x]" if pb["closed"] else "[ ]"), False))
                t, a = val("n", "Count" + (" per side" if k >= 3 else ""), pb["n"])
                rows.append(("n", t, a))
                if k == 2:
                    t, a = val("m", "Distance from the points", S.fmt(pb["m"]) if pb["m"] else "0 (on the points)")
                    rows.append(("m", t, a))
            title = "Points Array"
            hint = "The center of the object goes on every spot"
    else:
        mode = pb.get("mode", "CPAT_POINT")
        if mode == "CPAT_POINT":
            c = pb["center"]
            rows.append(("center", "Center: %s" % ("origin" if not c else "%s, %s" % (S.fmt(c[0]), S.fmt(c[1]))), pb["target"] == "center"))
            t, a = val("n", "Count", pb["n"])
            rows.append(("n", t, a))
            t, a = val("s1", "Orbit radius", S.fmt(pb["s1"]) if pb["s1"] else "Auto (where the object is)")
            rows.append(("s1", t, a))
            t, a = val("n2", "Rings", pb["n2"])
            rows.append(("n2", t, a))
            if pb["n2"] > 1:
                t, a = val("s2", "Ring spacing", S.fmt(pb["s2"]) if pb["s2"] else "Auto")
                rows.append(("s2", t, a))
            t, a = val("ang", "Angle", "%.4g\u00b0" % math.degrees(pb["ang"]))
            rows.append(("ang", t, a))
            rows.append(("follow", "%s Turn with the array" % ("[x]" if pb["follow"] else "[ ]"), False))
            rows.append(("rev", "%s Reverse" % ("[x]" if pb["rev"] else "[ ]"), False))
            title, hint = "Point Center Array", "360 deg = evenly around; less = from the original on"
        elif mode == "CPAT_OBJECT":
            t, a = val("n", "Count", pb["n"])
            rows.append(("n", t, a))
            t, a = val("s1", "Orbit radius", S.fmt(pb["s1"]) if pb["s1"] else "Auto")
            rows.append(("s1", t, a))
            t, a = val("n2", "Rings", pb["n2"])
            rows.append(("n2", t, a))
            if pb["n2"] > 1:
                t, a = val("s2", "Ring spacing", S.fmt(pb["s2"]) if pb["s2"] else "Auto")
                rows.append(("s2", t, a))
            t, a = val("start", "Start angle", "%.4g\u00b0" % math.degrees(pb["start"]))
            rows.append(("start", t, a))
            t, a = val("ang", "Angle", "%.4g\u00b0" % math.degrees(pb["ang"]))
            rows.append(("ang", t, a))
            rows.append(("follow", "%s Turn outward" % ("[x]" if pb["follow"] else "[ ]"), False))
            rows.append(("rev", "%s Reverse" % ("[x]" if pb["rev"] else "[ ]"), False))
            title, hint = "Object Center Array", "The object stays in the middle; copies go around it"
        else:
            nm = {"CPAT_CIRCLE": "Circle", "CPAT_ELLIPSE": "Ellipse", "CPAT_ARC": "Arc", "CPAT_SPLINE": "Spline"}.get(mode, "Curve")
            rows.append(("curve", "%s: %s" % (nm, "picked" if pb["curve"] in S.sketch.ents else "click it"), pb["target"] == "curve"))
            t, a = val("n", "Count", pb["n"])
            rows.append(("n", t, a))
            rows.append(("follow", "%s Follow the curve (turn)" % ("[x]" if pb["follow"] else "[ ]"), False))
            t, a = val("rot", "Extra rotation", "%.4g\u00b0" % math.degrees(pb["rot"]))
            rows.append(("rot", t, a))
            rows.append(("rev", "%s Reverse" % ("[x]" if pb["rev"] else "[ ]"), False))
            title, hint = "%s Array" % nm, "The center of the object goes on the %s" % nm.lower()
    if not any(r[0] == "rot" for r in rows):
        t, a = val("rot", "Rotate each copy", "%.4g\u00b0" % math.degrees(pb["rot"]))
        rows.append(("rot", t, a))
    t, a = val("spin", "Spin per copy", "%.4g\u00b0" % math.degrees(pb["spin"]))
    rows.append(("spin", t, a))
    rows.append(("construct", "%s Original becomes construction" % ("[x]" if pb["construct"] else "[ ]"), False))
    rows.append(("sync", "%s Synchronized" % ("[x]" if pb["sync"] else "[ ]"), False))
    return rows, hint, title


def _xstage(S):
    pb = S.pbox
    return "place" if S.ts.pts else ("base" if pb["go"] else "pick")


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


def draw_pbox(S, sc):
    """Dibuja el cuadro y las marcas que lo acompañan en el viewport (ejes, esquinas elegidas)."""
    lay = pbox_layout(S, sc)
    if not lay:
        return
    pb = S.pbox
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
    box(lay["panel"], (*PANEL_BOT[:3], 0.97), (*EDGE[:3], 1.0), 8 * sc)
    text(lay["title"][0], lay["title"][1], lay["title"][2], 14 * sc, TXT)
    for name, label, rect, active in lay["rows"]:
        if name == "hint":
            text(rect[0], rect[1] + 4 * sc, label, 10 * sc, (0.7, 0.75, 0.85, 1.0))
            continue
        fill = (*ACT_BOT[:3], 1.0) if active else ((*HOVER_FILL[:3], 1.0) if name in ("ok", "inc", "dec") else (*TILE_BOT[:3], 1.0))
        box(rect, fill, None, 4 * sc)
        text(rect[0] + 8 * sc, rect[1] + 8 * sc, label, 12 * sc, TXT)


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
