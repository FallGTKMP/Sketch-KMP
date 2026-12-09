# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Fillet, Unfillet y Mirror: el cuadro flotante (elegir, opciones, OK) y los clics en el viewport."""

from __future__ import annotations

import math

from .box_select import start_box
from ... import tools
from ...core import geometry_2d as geom
from ...core.sketch_clone import apply_xf, xf_angle
from ...ui.pbox_draw import pbox_layout
from ...ui import layout


def new_pbox(tool, sub=None):
    """Datos del cuadro flotante de la herramienta (o None si no lleva)."""
    if tool == "MIRROR":
        return {"kind": "MIRROR", "target": "ents", "axes": [], "sync": True}
    if tool == "MIRROR_SYNC":
        return {"kind": "SYNC", "target": "a", "a": [], "b": [], "axes": [], "use_axes": True}
    if tool == "RECTANGULAR":
        return {"kind": "RPAT", "mode": sub or "RPAT_QUAD", "target": "ents", "xdir": "+", "ydir": "+", "n1": 3, "s1": None,
                "n2": 2, "s2": None, "pts": [], "npts": 2, "pi": None, "fill": "outline", "closed": True, "n": 3, "m": None, "line": None, "rev": False,
                "path": [], "follow": True, "rot": 0.0, "spin": 0.0, "smooth": True, "stag": False, "construct": False, "sync": True, "edit": None}
    if tool == "CIRCULAR":
        return {"kind": "CPAT", "mode": sub or "CPAT_POINT", "target": "ents", "center": None, "n": 6, "ang": 2 * math.pi, "rev": False,
                "curve": None, "follow": True, "rot": 0.0, "spin": 0.0, "start": 0.0, "s1": None, "n2": 1, "s2": None, "construct": False,
                "sync": True, "edit": None}
    if tool == "FILLET":
        return {"kind": "FILLET", "corners": [], "radius": None, "shared": True, "edit": False,
                "mode": "CHAMFER" if sub == "CHAMFER" else "FILLET"}
    if tool == "POLYGON":
        return {"kind": "SIDES", "edit": False}
    if tool in ("MOVE", "ROTATE", "SCALE"):
        return {"kind": "XFORM", "op": tool, "go": False, "pts": [], "ref": 0.0, "edit": False}
    return None


def pbox_hit(S, m, sc):
    """Nombre de la fila del cuadro bajo el ratón, 'panel' si es el fondo, o None si está fuera."""
    lay = pbox_layout(S, sc)
    if not lay:
        return None
    for name, _l, rect, _a in lay["rows"]:
        if name != "hint" and layout.inside(rect, *m):
            return name
    return "panel" if layout.inside(lay["panel"], *m) else None


def pbox_press(S, name):
    """Clic en una fila o botón del cuadro."""
    pb = S.pbox
    if pb["kind"] in ("RPAT", "CPAT") and pat_press(S, name):
        S.area.tag_redraw()
        return
    if pb["kind"] == "SYNC" and name == "use_axes":
        pb["use_axes"] = not pb["use_axes"]
        if not pb["use_axes"] and pb["target"] == "axes":
            pb["target"] = "a"
        S.msg = "With mirror lines: B is the reflection of A" if pb["use_axes"] else "No mirror line: B is a copy of A that you can place anywhere"
    elif pb["kind"] == "SYNC" and name in ("a", "b", "axes"):
        pb["target"] = name
        S.msg = {"a": "Click the items of one side", "b": "Click the matching items of the other side",
                 "axes": "Click the mirror line(s)"}[name]
    elif name in ("ents", "axes") and pb["kind"] == "MIRROR":
        pb["target"] = name
        S.msg = "Click the items to mirror" if name == "ents" else "Click the line(s) that act as the mirror axis"
    elif name == "sync":
        pb["sync"] = not pb["sync"]
    elif name == "shared":
        pb["shared"] = not pb["shared"]
    elif name == "radius":
        pb["edit"], S.field, S.buf, pb["fresh"] = True, 0, S.fmt(pb["radius"]) if pb["radius"] else "", True
    elif name == "unsync":
        pbox_unsync(S)
    elif name == "sides":
        pb["edit"], S.field, S.buf, pb["fresh"] = True, 0, str(S.ts.sides), True
    elif name in ("inc", "dec"):
        set_sides(S, S.ts.sides + (1 if name == "inc" else -1))
    elif name == "back":
        xform_back(S)
    elif name == "ok":
        pbox_ok(S)
    elif name == "cancel":
        S.set_tool('SELECT')
    S.area.tag_redraw()


def pbox_ok(S):
    """OK / Enter: aplica lo elegido en el cuadro."""
    pb = S.pbox
    if not pb:
        return False
    if pb["kind"] == "SIDES":
        return False                                    # Enter sigue dibujando (solo se come la tecla al escribir los lados)
    if pb["kind"] == "XFORM":
        return xform_next(S)
    if pb["kind"] in ("RPAT", "CPAT"):
        return pat_ok(S)
    if pb["kind"] == "SYNC":
        picked = pb["a"] + pb["b"] + pb["axes"]
        if not pb["use_axes"] and pb["a"] and pb["b"]:
            n, err = S.commit(lambda sk: tools.pattern.link_free(sk, list(pb["a"]), list(pb["b"]))) or (0, "")
            msg = "Synchronized %d item(s): B now follows the shape of A (place B anywhere)" % n if n else (err or "Could not synchronize")
        elif pb["a"] and pb["b"] and pb["axes"]:
            n = S.commit(lambda sk: tools.link_pairs(sk, list(pb["a"]), list(pb["b"]), list(pb["axes"])))
            msg = ("Synchronized %d pair(s) - side B now follows side A" % n if n and n > 0 else
                   "Side B has different corners than A (one has a fillet / chamfer or a line the other lacks): make them match first" if n == -1
                   else "Nothing on side B matched side A (same kind of shape, mirrored)")
        else:
            n = S.commit(lambda sk: tools.set_sync(sk, picked, True) + tools.pattern.set_clone_sync(sk, picked, True))
            msg = "%d synchronization(s) turned on" % (n or 0) if n else "Choose side A and side B (and the mirror line(s) if used) - or touch an existing synchronization"
        S.set_tool('MIRROR_SYNC')
        S.msg = msg
        return True
    if pb["kind"] == "MIRROR":
        ents, axes = [e for e in S.sel if e in S.sketch.ents], [a for a in pb["axes"] if a in S.sketch.ents]
        if not ents or not axes:
            S.msg = "Mirror: choose the entities and at least one mirror line"
            return True
        n = S.commit(lambda sk: tools.mirror_group(sk, ents, axes, pb["sync"]))
        keep = pb["sync"]
        S.set_tool('MIRROR')
        S.msg = "Mirrored %d element(s)%s" % (n or 0, " - synchronized (M mark)" if keep else "")
    else:
        chamfer = pb.get("mode") == "CHAMFER"
        if not pb["corners"]:
            S.msg = "%s: click the corners first" % ("Chamfer" if chamfer else "Fillet")
            return True
        if chamfer:
            res = S.commit(lambda sk: tools.chamfer_many(sk, list(pb["corners"]), pb["radius"]))
        else:
            res = S.commit(lambda sk: tools.fillet_many(sk, list(pb["corners"]), pb["radius"], pb["shared"]))
        if res is None:
            return True
        arcs, msg = res
        if arcs and S.cn_mode:
            for a in arcs:
                S.sketch.ents[a]["cn"] = True
        radius, shared = pb["radius"], pb["shared"]
        S.set_tool('FILLET')
        S.pbox["radius"], S.pbox["shared"] = radius, shared
        S.msg = msg
    return True


def pbox_unsync(S):
    """Botón Unsync del cuadro Sync: los Mirror que tocan lo elegido quedan sueltos (sin elegir nada: todos)."""
    pb = S.pbox
    picked = pb["a"] + pb["b"] + pb["axes"]
    n = S.commit(lambda sk: tools.set_sync(sk, picked, False) + tools.pattern.set_clone_sync(sk, picked, False))
    S.set_tool('MIRROR_SYNC')
    S.msg = "%d synchronization(s) turned off - the copies are free now" % (n or 0)


def pbox_viewport(S, event, cur, tol):
    """Clic en el viewport con el cuadro abierto: suma o quita elementos de lo que se está eligiendo."""
    pb, sk = S.pbox, S.sketch
    if pb["kind"] in ("RPAT", "CPAT"):
        pat_viewport(S, event, cur, tol)
        return
    if pb["kind"] == "SYNC":
        eid = sk.nearest(cur, tol)
        if eid is None:
            start_box(S, S.mouse, True)                    # en vacío: recuadro para elegir muchos a la vez
            return
        key = pb["target"]
        if key == "axes" and sk.ents[eid]["t"] != "L":
            S.msg = "The mirror axis must be a line"
            return
        pb[key] = [x for x in pb[key] if x != eid] if eid in pb[key] else pb[key] + [eid]
        return
    if pb["kind"] == "MIRROR":
        eid = sk.nearest(cur, tol)
        if pb["target"] == "axes":
            if eid is None or sk.ents[eid]["t"] != "L":
                S.msg = "The mirror axis must be a line"
                return
            pb["axes"] = [a for a in pb["axes"] if a != eid] if eid in pb["axes"] else pb["axes"] + [eid]
            return
        if eid is None:
            start_box(S, S.mouse, True)
            return
        S.select(S.sel ^ {eid})
        S.msg = "%d selected - pick 'Mirror line(s)' next, then OK" % len(S.sel)
        return
    P = tools.corner_near(sk, cur, tol)
    if P is None:
        S.msg = "Fillet: click near a corner where two curves meet (lines, arcs, ellipse arcs, splines)"
        return
    group = tools.chain_corners(sk, P) if event.shift else [P]
    if all(q in pb["corners"] for q in group):
        pb["corners"] = [q for q in pb["corners"] if q not in group]
    else:
        pb["corners"] += [q for q in group if q not in pb["corners"]]


def commit_radius(S):
    """Enter mientras se escribe el radio del cuadro de Fillet."""
    from .typed_fields import parse_value
    pb = S.pbox
    if pb["kind"] in ("RPAT", "CPAT"):
        pat_commit(S)                                  # lee pb["edit"] (la fila que se escribía) y lo limpia él mismo
        return
    pb["edit"], S.field = False, None
    if pb["kind"] == "SIDES":
        try:
            set_sides(S, int(float(S.buf.replace(",", "."))))
        except ValueError:
            S.msg = "Sides must be a whole number (3 or more)"
        S.buf = ""
        return
    v = parse_value(S, "len", S.buf) if S.buf.strip() else None
    pb["radius"] = v if v and v > 0 else None
    S.buf = ""


def unfillet_click(S, event, cur, tol):
    """Clic en un arco de fillet: lo quita y devuelve la esquina. Shift = todo el grupo."""
    if S.cur_tool() == "UNCHAMFER":
        res = S.commit(lambda sk: tools.unchamfer(sk, cur, tol))
    else:
        res = S.commit(lambda sk: tools.unfillet(sk, cur, tol, event.shift))
    if res:
        S.msg = res[1]
        S.select(set())


MAX_SIDES = 1000


def set_sides(S, n):
    """Número de lados del polígono (3 como mínimo): lo usan los tres tipos de polígono."""
    import bpy
    from ...core import constants as C
    n = max(3, min(MAX_SIDES, int(n)))
    S.ts.sides = n
    getattr(bpy.context.window_manager, C.PROP).polygon_sides = n
    S.msg = "Polygon: %d sides" % n


# ---- Mover y Rotar -------------------------------------------------------------------------------------------

def xform_stage(S):
    """'pick' (elegir), 'base' (punto base / pivote) o 'place' (colocar con el cursor)."""
    return "place" if S.ts.pts else ("base" if S.pbox["go"] else "pick")


def xform_items(S):
    """(entidades, vértices) que se van a mover."""
    return [e for e in S.sel if e in S.sketch.ents], [p for p in S.pbox["pts"] if p in S.sketch.pts]


def xform_next(S):
    """Next / Enter en 'elegir': pasa a indicar el punto base (Mover) o el pivote (Rotar)."""
    pb = S.pbox
    if xform_stage(S) != "pick":
        return False
    ents, pts = xform_items(S)
    if not ents and not pts:
        S.msg = "Select an edge, a vertex or several first (click, Shift + click, or drag a box)"
        return True
    pb["go"] = True
    S.msg = {"MOVE": "Click the point you want to move (it snaps to vertices)", "ROTATE": "Click the rotation point (pivot)",
             "SCALE": "Click the base point of the scale (it stays where it is)"}[pb["op"]]
    return True


def xform_back(S):
    """Back: un paso atrás (colocar -> punto base -> elegir)."""
    pb = S.pbox
    if S.ts.pts:
        S.ts.reset()
        S.typed, S.field, S.buf, S.preview = {}, None, "", []
    elif pb["go"]:
        pb["go"] = False
    S.msg = ""


def xform_click(S, event, cur, tol):
    """Clic en el viewport con Mover / Rotar: elegir, indicar el punto base o colocar."""
    pb, sk = S.pbox, S.sketch
    stage = xform_stage(S)
    if stage == "pick":
        ref = sk.nearest_point(cur, tol)
        if ref in sk.pts and ref in sk.used_points():
            pb["pts"] = [p for p in pb["pts"] if p != ref] if ref in pb["pts"] else pb["pts"] + [ref]
        else:
            eid = sk.nearest(cur, tol)
            if eid is None:
                start_box(S, S.mouse, True)
                return
            S.select(S.sel ^ {eid})
        S.msg = "%d edge(s) and %d vertex(es) selected - press Next (or Enter)" % tuple(map(len, xform_items(S)))
        return
    ents, pts = xform_items(S)
    if stage == "base":
        S.ts.pts = [cur]
        S.typed, S.field, S.buf = {}, None, ""
        if pb["op"] == "ROTATE":
            pb["ref"] = tools.xform.ref_angle(sk, ents, pts, cur)
            S.msg = "Move the cursor to turn it (type an angle with Tab), click to place"
        elif pb["op"] == "SCALE":
            pb["ref"] = tools.xform.scale_ref(sk, ents, pts, cur)
            S.msg = "Move the cursor to grow / shrink it (type a factor with Tab, 2 = double), click to place"
        else:
            S.msg = "Move to where it should go (type X / Y with Tab), click to place"
        return
    base = S.ts.pts[0]
    if pb["op"] == "MOVE":
        tgt = tools.effective(S.ts, "MOVE", cur, S.typed)
        delta = geom.sub(tgt, base)
        n = S.commit(lambda s: tools.xform.translate(s, ents, pts, delta))
        done = "Moved by X %s, Y %s (%s)" % (S.fmt(delta[0]), S.fmt(delta[1]), S.fmt(geom.length(delta)))
    elif pb["op"] == "SCALE":
        fac = tools.xform.scale_factor(base, pb["ref"], cur, S.typed)
        n = S.commit(lambda s: tools.xform.scale(s, ents, pts, base, fac))
        done = "Scaled x%.4g" % fac
    else:
        ang = tools.xform.rot_angle(base, pb["ref"], cur, S.typed)
        n = S.commit(lambda s: tools.xform.rotate(s, ents, pts, base, ang))
        done = "Rotated %.2f deg" % math.degrees(ang)
    S.ts.reset()
    S.typed, S.field, S.buf, S.preview = {}, None, "", []
    pb["go"], pb["pts"] = False, []
    S.select(set())
    S.msg = done if n else S.msg


# ---- Rectangular / Circular Pattern ----------------------------------------------------------------------------

def _live(S):
    """Los valores del cuadro, con lo que se está tecleando ya aplicado (la vista previa cambia mientras escribes)."""
    pb = S.pbox
    key = pb.get("edit")
    if not key or not S.buf.strip():
        return pb
    out = dict(pb)
    try:
        if key in ("n1", "n2", "n", "npts"):
            out[key] = max(1, min(1000, int(float(S.buf.replace(",", ".")))))
        else:
            from .typed_fields import parse_value
            v = parse_value(S, "angle" if key in ("ang", "rot", "start", "spin") else "len", S.buf)
            if v and key in ("rot", "start", "spin"):
                out[key] = v
            elif v:
                out[key] = min(abs(v), 2 * math.pi) if key == "ang" else abs(v)
    except (ValueError, ImportError):
        pass
    return out


def _sgn(d):
    return -1.0 if d == "-" else 1.0


def _sym(n):
    """Posiciones (en pasos) de n elementos con el original en el medio: 0, +1, -1, +2... (par: uno más del lado negativo)."""
    lo = -(n // 2)
    return [lo + i for i in range(n)]


def _pose_xfs(sk, pb, ents, smp):
    """Copias sobre puntos de un camino: el centro del objeto va a cada punto, girando con el camino si 'follow' + el giro extra."""
    if not smp:
        return []
    ref, a0, out = tools.pattern.bbox_center(sk, ents), smp[0][1], []
    for q, ang in smp:
        xf = tools.pattern.pose_xf(ref, q, ((ang - a0) if pb["follow"] else 0.0) + pb["rot"])
        if xf[0] == "R" or abs(xf[1]) > 1e-9 or abs(xf[2]) > 1e-9:
            out.append(xf)
    return out[:1500]


def pat_xfs(S):
    """Copias con lo que dice el cuadro: posiciones del modo + giro de cada copia (Rotate) y giro que crece por copia (Spin)."""
    xfs = _pat_xfs_raw(S)
    if not xfs:
        return xfs
    pb, sk = _live(S), S.sketch
    own = pb["kind"] == "CPAT" and pb["mode"] in ("CPAT_CIRCLE", "CPAT_ELLIPSE", "CPAT_ARC", "CPAT_SPLINE") or pb["kind"] == "RPAT" and pb["mode"] == "RPAT_PATH"
    extra, spin = (0.0 if own else pb.get("rot", 0.0)), pb.get("spin", 0.0)
    if abs(extra) < 1e-9 and abs(spin) < 1e-9:
        return xfs
    ents = [e for e in S.sel if e in sk.ents]
    ref = tools.pattern.bbox_center(sk, ents)
    out = []
    for j, xf in enumerate(xfs):
        out.append(tools.pattern.pose_xf(ref, apply_xf(xf, ref), xf_angle(xf) + extra + spin * (j + 1)))
    return out


def _pat_xfs_raw(S):
    """Transformaciones de las copias con lo que dice el cuadro (None si faltan datos, [] si no sale ninguna)."""
    pb, sk = _live(S), S.sketch
    ents = [e for e in S.sel if e in sk.ents]
    if not ents:
        return None
    if pb["kind"] == "CPAT" and pb["mode"] in ("CPAT_POINT", "CPAT_OBJECT"):
        ref, n = tools.pattern.bbox_center(sk, ents), max(2, pb["n"])
        diag = math.hypot(tools.pattern.bbox_along(sk, ents, (1.0, 0.0)), tools.pattern.bbox_along(sk, ents, (0.0, 1.0))) * 1.25
        tot = -pb["ang"] if pb["rev"] else pb["ang"]
        step = tot / n if abs(abs(tot) - geom.TAU) < 1e-6 else tot / (n - 1)
        if pb["mode"] == "CPAT_POINT":
            c = pb["center"] or (0.0, 0.0)
            r0 = geom.dist(ref, c)
            th0 = math.atan2(ref[1] - c[1], ref[0] - c[0]) if r0 > 1e-9 else 0.0
            R0, own = (pb["s1"] or r0), r0
        else:
            c, th0 = ref, pb["start"]
            R0, own = (pb["s1"] or diag), None
        rs = pb["s2"] or diag
        out = []
        for j in range(max(1, pb["n2"])):
            R = R0 + j * rs
            for k in range(n):
                if own is not None and j == 0 and k == 0 and abs(R - own) < 1e-9:
                    continue                                         # el original ya está ahí
                th = th0 + step * k
                xf = tools.pattern.pose_xf(ref, (c[0] + R * math.cos(th), c[1] + R * math.sin(th)), step * k if pb["follow"] else 0.0)
                if xf[0] == "R" or abs(xf[1]) > 1e-9 or abs(xf[2]) > 1e-9:
                    out.append(xf)
        return out[:1500]
    if pb["kind"] == "CPAT":
        ref = tools.pattern.bbox_center(sk, ents)
        if pb["curve"] not in sk.ents:
            return []
        pcs = tools.pattern.curve_pieces(sk, pb["curve"], ref, pb["rev"])
        return _pose_xfs(sk, pb, ents, tools.pattern.path_samples(pcs, pb["n"], None, False))
    mode, bb = pb["mode"], tools.pattern.bbox_along
    if mode in ("RPAT_QUAD", "RPAT_CENTER"):
        s1 = pb["s1"] or bb(sk, ents, (1.0, 0.0)) * 1.5
        s2 = pb["s2"] or bb(sk, ents, (0.0, 1.0)) * 1.5
        if mode == "RPAT_QUAD":
            xs = [i * _sgn(pb["xdir"]) for i in range(max(1, pb["n1"]))]
            ys = [j * _sgn(pb["ydir"]) for j in range(max(1, pb["n2"]))]
        else:
            xs, ys = _sym(max(1, pb["n1"])), _sym(max(1, pb["n2"]))
        return [["T", i * s1, j * s2] for j in ys for i in xs if i or j]
    if mode == "RPAT_LINE":
        ln = pb["line"]
        if ln not in sk.ents:
            return []
        a, b = sk.line_ends(ln)
        L = geom.dist(a, b)
        if L < 1e-12:
            return []
        u = geom.unit(geom.sub(b, a))
        if pb["rev"]:
            u = (-u[0], -u[1])
        n = max(2, pb["n1"])
        s = pb["s1"] or L / (n - 1)
        return [["T", u[0] * s * k, u[1] * s * k] for k in range(1, n)]
    if mode == "RPAT_FILL":
        poly = tools.pattern.area_polygon(sk, [e for e in pb["path"] if e in sk.ents])
        ref = tools.pattern.bbox_center(sk, ents)
        s1 = pb["s1"] or bb(sk, ents, (1.0, 0.0)) * 1.5
        s2 = pb["s2"] or bb(sk, ents, (0.0, 1.0)) * 1.5
        out = []
        for q in tools.pattern.fill_targets(poly, s1, s2, pb["m"] or 0.0, pb["stag"]):
            d = (q[0] - ref[0], q[1] - ref[1])
            if abs(d[0]) > 1e-9 or abs(d[1]) > 1e-9:
                out.append(["T", d[0], d[1]])
        return out[:1500]
    if mode == "RPAT_PATH":
        pcs = tools.pattern.path_pieces(sk, pb["path"], pb["rev"])
        return _pose_xfs(sk, pb, ents, tools.pattern.path_samples(pcs, pb["n1"], pb["s1"], pb["smooth"] and pb["follow"]))
    pts = [tuple(q) for q in pb["pts"]]                  # RPAT_POINTS: el centro del objeto va a cada posición
    if len(pts) < 2:
        return []
    fill = pb["fill"] == "fill"
    s1 = pb["s1"] or bb(sk, ents, (1.0, 0.0)) * 1.5
    s2 = pb["s2"] or bb(sk, ents, (0.0, 1.0)) * 1.5
    ref = tools.pattern.bbox_center(sk, ents)
    out = []
    for q in tools.pattern.point_targets(pts, fill, pb["closed"], pb["n"], pb["m"], s1, s2):
        d = (q[0] - ref[0], q[1] - ref[1])
        if abs(d[0]) > 1e-9 or abs(d[1]) > 1e-9:
            out.append(["T", d[0], d[1]])
    return out[:1500]


def pat_handles(S):
    """Asas para jalar el espaciado: [(clave, origen, dirección, posición)]. Se ven en el visor sobre la primera copia."""
    pb, sk = _live(S), S.sketch
    ents = [e for e in S.sel if e in sk.ents]
    if pb["kind"] == "CPAT" and pb["mode"] == "CPAT_OBJECT" and ents:
        o = tools.pattern.bbox_center(sk, ents)
        r = pb["s1"] or math.hypot(tools.pattern.bbox_along(sk, ents, (1.0, 0.0)), tools.pattern.bbox_along(sk, ents, (0.0, 1.0))) * 1.25
        d = (math.cos(pb["start"]), math.sin(pb["start"]))
        return [("s1", o, d, (o[0] + d[0] * r, o[1] + d[1] * r))]
    if pb["kind"] != "RPAT" or not ents:
        return []
    mode, bb = pb["mode"], tools.pattern.bbox_along
    out = []
    if mode in ("RPAT_QUAD", "RPAT_CENTER"):
        o = tools.pattern.bbox_center(sk, ents)
        for key, nkey, d in (("s1", "n1", (1.0, 0.0)), ("s2", "n2", (0.0, 1.0))):
            if pb[nkey] < 2:
                continue
            if mode == "RPAT_QUAD":
                d = (d[0] * _sgn(pb["xdir"] if key == "s1" else pb["ydir"]), d[1] * _sgn(pb["xdir"] if key == "s1" else pb["ydir"]))
            s_ = pb[key] or bb(sk, ents, d) * 1.5
            out.append((key, o, d, (o[0] + d[0] * s_, o[1] + d[1] * s_)))
    elif mode == "RPAT_LINE" and pb["line"] in sk.ents and pb["n1"] >= 2:
        a, b = sk.line_ends(pb["line"])
        L = geom.dist(a, b)
        if L > 1e-12:
            u = geom.unit(geom.sub(b, a))
            u = (-u[0], -u[1]) if pb["rev"] else u
            s_ = pb["s1"] or L / (pb["n1"] - 1)
            out.append(("s1", a, u, (a[0] + u[0] * s_, a[1] + u[1] * s_)))
    return out


def pat_drag_start(S, m):
    """Si el ratón (en píxeles) está sobre un asa de espaciado, empieza a jalarla. Devuelve True si la tomó."""
    from ...ui.dimension_draw import to_px
    from .screen_zones import ui_scale
    for key, o, d, pos in pat_handles(S):
        px = to_px(S, pos)
        if px and (px[0] - m[0]) ** 2 + (px[1] - m[1]) ** 2 <= (13 * ui_scale()) ** 2:
            S.pbox["drag"], S.pbox["_dg"] = key, (tuple(o), tuple(d))
            return True
    return False


def pat_drag_move(S):
    """Mientras se jala el asa: el espaciado es lo que el cursor avanzó en esa dirección (la vista previa se mueve en vivo)."""
    pb = S.pbox
    o, d = pb["_dg"]
    v = geom.dot(geom.sub(S.cursor, o), d)
    pb[pb["drag"]] = max(1e-4, v)
    S.msg = "%s spacing: %s" % ("X" if pb["drag"] == "s1" else "Y", S.fmt(pb[pb["drag"]]))


def apply_rot(c, p, ang):
    return (c[0] + (p[0] - c[0]) * math.cos(ang) - (p[1] - c[1]) * math.sin(ang),
            c[1] + (p[0] - c[0]) * math.sin(ang) + (p[1] - c[1]) * math.cos(ang))


def pat_press(S, name):
    """Clic en una fila del cuadro de los patrones. Devuelve True si lo atendió."""
    pb = S.pbox
    if name == "ents":
        pb["target"] = "ents"
        S.msg = "Click items, Shift or drag a box to pick many"
    elif name in ("xdir", "ydir"):
        pb[name] = "-" if pb[name] == "+" else "+"
    elif name == "fill":
        pb["fill"] = "fill" if pb["fill"] != "fill" else "outline"
    elif name == "pclear":
        pb["pts"], pb["target"], pb["pi"] = [], "pts", None
        S.msg = "Click the points one by one (they snap to vertices)"
    elif name in ("rev", "sync", "closed"):
        pb[name] = not pb[name]
    elif name.startswith("pt") and name[2:].isdigit():
        i = int(name[2:])
        pb["target"], pb["pi"] = "pts", min(i, len(pb["pts"]))
        S.msg = "Click where point %d goes" % (pb["pi"] + 1)
    elif name == "pathclear":
        pb["path"], pb["target"] = [], "path"
        S.msg = "Click the edges of the path in order (lines, arcs, circles, splines)"
    elif name in ("follow", "smooth", "stag", "construct"):
        pb[name] = not pb[name]
    elif name == "curve":
        pb["target"], pb["pi"] = "curve", None
        S.msg = "Click the %s" % {"CPAT_CIRCLE": "circle", "CPAT_ELLIPSE": "ellipse", "CPAT_ARC": "arc", "CPAT_SPLINE": "spline"}.get(pb.get("mode"), "curve")
    elif name in ("pts", "line", "path"):
        pb["target"], pb["pi"] = name, None
        S.msg = {"pts": "Click the points one by one (they snap to vertices)", "line": "Click the line the copies follow",
                 "path": "Click the edges of the path in order (lines, arcs, circles, splines); click one again to remove it"}[name]
    elif name == "center":
        pb["target"] = "center"
        S.msg = "Click the center point (it snaps to points); right now: %s" % ("origin" if not pb["center"] else "custom")
    elif name in ("n1", "n2", "s1", "s2", "n", "m", "ang", "npts", "rot", "start", "spin"):
        val = pb[name]
        txt = "" if val is None else ("%.4g" % math.degrees(val) if name in ("ang", "rot", "start", "spin") else str(val) if name in ("n1", "n2", "n", "npts") else S.fmt(val))
        pb["edit"], S.field, S.buf, pb["fresh"] = name, 0, txt, True
    else:
        return False
    return True


def pat_commit(S):
    """Enter mientras se escribe un número del cuadro (cantidad, espaciado, margen o ángulo)."""
    from .typed_fields import parse_value
    pb = S.pbox
    key, pb["edit"], S.field = pb["edit"], False, None
    txt = S.buf
    S.buf = ""
    if not isinstance(key, str):
        return
    if key == "npts":
        try:
            pb["npts"] = max(2, min(60, int(float(txt.replace(",", ".")))))
            pb["pts"] = list(pb["pts"][:pb["npts"]])
            pb["pi"] = None
            if len(pb["pts"]) < pb["npts"]:
                pb["target"] = "pts"
                S.msg = "Click point %d (or pick a Point row to place it again)" % (len(pb["pts"]) + 1)
        except ValueError:
            S.msg = "The number of points must be a whole number (2 or more)"
        return
    if key in ("n1", "n2", "n"):
        low = 1 if key == "n2" and pb["kind"] == "CPAT" or pb["kind"] == "RPAT" and pb.get("mode") in ("RPAT_QUAD", "RPAT_CENTER") and key != "n" else 2
        try:
            pb[key] = max(low, min(1000, int(float(txt.replace(",", ".")))))
        except ValueError:
            S.msg = "The count must be a whole number"
    elif key in ("rot", "start", "spin"):
        v = parse_value(S, "angle", txt) if txt.strip() else 0.0
        pb[key] = v if v is not None else 0.0
    elif key == "ang":
        v = parse_value(S, "angle", txt)
        if v and abs(v) > 1e-6:
            pb["ang"] = min(abs(v), 2 * math.pi)
        else:
            S.msg = "Type an angle in degrees (up to 360)"
    else:
        v = parse_value(S, "len", txt) if txt.strip() else None
        pb[key] = abs(v) if v else None


def pat_viewport(S, event, cur, tol):
    """Clic en el viewport con un cuadro de patrón: elegir lo que se copia, los puntos, la línea o el centro."""
    pb, sk = S.pbox, S.sketch
    t = pb["target"]
    if t == "ents" and pat_drag_start(S, S.mouse):
        return
    if t == "curve":
        kind = {"CPAT_CIRCLE": "C", "CPAT_ELLIPSE": "E", "CPAT_ARC": "A", "CPAT_SPLINE": "S"}.get(pb["mode"], "C")
        eid = sk.nearest(cur, tol, (kind,))
        if eid is None:
            S.msg = "Click the %s" % {"C": "circle", "E": "ellipse", "A": "arc", "S": "spline"}[kind]
            return
        pb["curve"], pb["target"] = eid, "ents"
        return
    if t == "path":
        eid = sk.nearest(cur, tol, ("L", "A", "C", "S"))
        if eid is None:
            S.msg = "Click a line, arc, circle or spline"
            return
        pb["path"] = [x for x in pb["path"] if x != eid] if eid in pb["path"] else pb["path"] + [eid]
        S.msg = "Path: %d edge(s) - click the next one, or pick what to repeat" % len(pb["path"])
        return
    if t == "line":
        eid = sk.nearest(cur, tol, ("L",))
        if eid is None:
            S.msg = "Click a line"
            return
        pb["line"], pb["target"] = eid, "ents"
        return
    if t == "pts":
        pts, i = list(pb["pts"]), pb.get("pi")
        if i is not None and i < len(pts):
            pts[i] = tuple(cur)                          # volver a poner ese punto
            nxt = i + 1 if i + 1 < len(pts) else None
            pb["pts"], pb["pi"] = pts, nxt
            S.msg = "Point %d moved" % (i + 1)
            if nxt is None:
                pb["target"] = "pts" if len(pts) < pb["npts"] else "ents"
            return
        if len(pts) < pb["npts"]:
            pb["pts"], pb["pi"] = pts + [tuple(cur)], None
        S.msg = "Point %d of %d placed" % (len(pb["pts"]), pb["npts"])
        if len(pb["pts"]) >= pb["npts"]:
            pb["target"] = "ents"
            S.msg = "All %d points placed - pick what to repeat (if you have not) and press Create" % pb["npts"]
        return
    if t == "center":
        pb["center"], pb["target"] = tuple(cur), "ents"
        return
    eid = sk.nearest(cur, tol)
    if eid is None:
        start_box(S, S.mouse, True)
        return
    S.select(S.sel ^ {eid})
    S.msg = "%d item(s) selected" % len(S.sel)


_SKIP = ("target", "edit", "pi", "fresh", "_g", "_gk", "drag", "_dg", "edit_id")


def pat_ok(S):
    """OK / Enter: crea las copias (o, si se está editando un array, valida los cambios y lo rehace)."""
    pb = S.pbox
    xfs = pat_xfs(S)
    if xfs is None:
        S.msg = "Select what to repeat first (click, Shift, or drag a box)"
        return True
    if not xfs:
        S.msg = "Nothing to create yet (a line / two points are needed, and a count of 2 or more)"
        return True
    ents = [e for e in S.sel if e in S.sketch.ents]
    clean = {k: v for k, v in pb.items() if k not in _SKIP}
    pat = {"pb": clean} if pb["sync"] else None
    eid_ = pb.get("edit_id")
    old_cn = bool(next((c.get("pat", {}).get("pb", {}).get("construct") for c in S.sketch.cons if c["k"] == "CLONE_C" and c.get("pat", {}).get("id") == eid_), False)) if eid_ else False

    def build(sk):
        if eid_:                                        # editar: se quitan las copias viejas y se rehacen con los valores nuevos
            old = next((c for c in sk.cons if c["k"] == "CLONE_C" and c.get("pat", {}).get("id") == eid_), None)
            if old:
                for inst in old["insts"]:
                    for _s, cp in inst["pairs"]:
                        sk.ents.pop(cp, None)
                sk.cons = [c for c in sk.cons if c is not old]
                sk.gc()
        if eid_ and not pb.get("construct") and old_cn:            # al editar: si se apagó "construction", el original vuelve a ser normal
            for e in ents:
                sk.ents[e].pop("cn", None)
        return tools.pattern.make_pattern(sk, ents, xfs, pb["sync"], pat, bool(pb.get("construct")))
    n = S.commit(build)
    keep = {k: v for k, v in pb.items() if k not in _SKIP}
    if eid_:
        S.set_tool('EDIT_ARRAY')
        S.msg = "Array updated (%d copies)%s" % (n or 0, "" if pb["sync"] else " - now unsynchronized: it can no longer be edited")
        return True
    S.set_tool(S.tool)
    S.pbox.update(keep)
    S.msg = "Made %d copies%s" % (n or 0, " - synchronized (S mark), editable with Edit Array" if pb["sync"] and n else "")
    return True


def array_edit_start(S, cur, tol):
    """Edit Array: clic en un array sincronizado (en una copia o en el original) y se abre su cuadro con sus valores."""
    sk = S.sketch
    m = S.mouse
    chip_i = next((i for i, r in getattr(S, "cons_rects", []) if r[0] <= m[0] <= r[2] and r[1] <= m[1] <= r[3]
                   and i < len(sk.cons) and sk.cons[i]["k"] == "CLONE_C" and "pat" in sk.cons[i]), None)
    eid = None if chip_i is not None else sk.nearest(cur, tol)
    c = sk.cons[chip_i] if chip_i is not None else (
        next((c for c in sk.cons if c["k"] == "CLONE_C" and "pat" in c and eid in c["r"]), None) if eid else None)
    if not c:
        S.msg = "Click the RA / CA mark of an array (or one of its shapes) - it must still be synchronized"
        return
    saved = dict(c["pat"]["pb"])
    pb = new_pbox("CIRCULAR" if saved.get("kind") == "CPAT" else "RECTANGULAR", saved.get("mode"))
    pb.update(saved)
    pb.update(target="ents", edit=None, edit_id=c["pat"]["id"])
    if pb.get("center"):
        pb["center"] = tuple(pb["center"])
    pb["pts"] = [tuple(q) for q in pb.get("pts", [])]
    src = sorted({s for inst in c["insts"] for s, _cp in inst["pairs"] if s in sk.ents})
    copies = {cp for inst in c["insts"] for _s, cp in inst["pairs"]}
    tool = "CIRCULAR" if pb["kind"] == "CPAT" else "RECTANGULAR"
    S.subs[tool] = pb["mode"]
    S.set_tool(tool)
    S.pbox = pb
    S.select(set(src))
    S.hide = copies & set(sk.ents)
    S.msg = "Editing the array: change values, drag the handles, then press Validate"
