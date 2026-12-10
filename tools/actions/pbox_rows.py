# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Contenido de las opciones de la herramienta activa (Mirror, Fillet, Polygon, Move / Rotate / Scale, patrones):
título, filas, ayuda y botones. Lo muestran los botones nativos de ui/native/tool_settings.py."""

from __future__ import annotations

import math


def pbox_rows(S):
    """Opciones de la herramienta activa: {'title', 'rows': [(nombre, texto, activo)], 'hint', 'buttons': [(nombre, texto)]} o None.
    Cada fila / botón se pulsa con architect.pbox (lo mismo que antes era hacer clic en el cuadro)."""
    pb = S.pbox
    if not pb:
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
    return {"title": title, "rows": rows + [("hint", hint, False)], "hint": hint, "buttons": buttons}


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
