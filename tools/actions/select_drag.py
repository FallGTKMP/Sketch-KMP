# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Seleccionar, borrar con Delete, Esc y arrastrar la geometría libre (roja)."""

from __future__ import annotations

import math

from .box_select import start_box
from ...core.sketch import Sketch, is_ref
from ...core import geometry_2d as geom
from ...core import plane as plane_mod
from ...core import solver


def escape(S):
    """Tecla Esc: cancela lo pendiente, vuelve a Select o pide salir."""
    if S.box:
        S.box = None
    elif S.dim_place:
        S.dim_place, S.dim_first = None, None
    elif S.drag or S.trim_path:
        S.drag, S.trim_path, S.trim_lit = None, [], []
    elif S.sel_cons:
        S.sel_cons = set()
    elif S.tool in ('MOVE', 'ROTATE', 'SCALE') and S.pbox and (S.ts.pts or S.pbox["go"]):
        from .modify_action import xform_back
        xform_back(S)
        S.preview, S.typed = [], {}
    elif S.ts.pts or S.picks or S.dim_first:
        S.ts.reset(), S.picks.clear()
        S.dim_first, S.preview, S.typed = None, [], {}
    elif S.tool != 'SELECT':
        S.set_tool('SELECT')
    elif S.sel:
        S.select(set())
    else:
        S.dialog = 'CANCEL'


def delete_selected(S):
    """Tecla Delete: borra lo seleccionado."""
    if S.tool in ('SELECT_CONS', 'SELECT_DIMS', 'SELECT_SPEC'):
        return delete_constraints(S)
    ids = [e for e in S.sel if e in S.sketch.ents]
    if not ids:
        S.msg = "Select something first (click it), then press Delete"
        return
    S.select(set())

    def drop(sk):
        for e in ids:
            if e in sk.ents:
                sk.delete_entity(e)
    S.commit(drop)
    S.msg = "Deleted %d element(s)" % len(ids)


def delete_constraints(S):
    """Delete con 'Select Constraints': quita las restricciones y cotas elegidas (la geometría se queda)."""
    idx = sorted((i for i in S.sel_cons if i < len(S.sketch.cons)), reverse=True)
    if not idx:
        S.msg = "Select constraints first (click or drag a rectangle), then press Delete"
        return
    S.sel_cons = set()

    def drop(sk):
        for i in idx:
            if sk.cons[i]["k"] == "FILLET_C":              # sin su Fillet, las tangentes del arco vuelven a verse
                arcs = set(sk.cons[i]["r"])
                for c in sk.cons:
                    if c.get("hid") and arcs & set(c["r"]):
                        c.pop("hid")
            del sk.cons[i]
    S.commit(drop)
    S.msg = "Deleted %d constraint(s)" % len(idx)


def _center_hit(sk, cur, tol):
    """Círculo o arco cuyo punto central está bajo el cursor: así se mueve cogiéndolo por el centro."""
    pid = sk.nearest_point(cur, tol * 0.8)
    if pid is None or pid not in sk.pts:
        return None
    return next((eid for eid, e in sk.ents.items() if e["t"] in ("C", "A", "E") and e["c"] == pid), None)


def ellipse_handles(S):
    """Los 4 extremos de los ejes de la elipse elegida si todavía es libre: (eid, 'A'|'B', signo, posición)."""
    sk = S.sketch
    one = [e for e in S.sel if e in sk.ents and sk.ents[e]["t"] == "E" and "a" not in sk.ents[e]]
    if len(one) != 1 or len(S.sel) != 1 or one[0] in sk.anchored():
        return []
    out = []
    for w in ("A", "B"):
        p, q = sk.ellipse_axis(one[0], w)
        out += [(one[0], w, -1, p), (one[0], w, 1, q)]
    return out


def select_press(S, event, cur, tol):
    """Clic en modo Select: elige y empieza a arrastrar si la geometría es libre."""
    for eid_, w, sg, pos in ellipse_handles(S):              # extremo de un eje de la elipse: estira su semieje
        if geom.dist(pos, cur) <= tol * 0.8:
            S.drag = {"anchored": False, "start": cur, "moved": False, "snap": S.sketch.to_json(), "orig": {},
                      "ell": (eid_, w, sg), "white": _white(S.sketch)}
            return
    eid = _center_hit(S.sketch, cur, tol) or S.sketch.nearest(cur, tol)
    end = None if _center_hit(S.sketch, cur, tol) or event.shift else _end_hit(S, cur, tol)
    if end:                                           # extremo de una línea: se arrastra solo el punto (lo unido a él sigue)
        pid, line = end
        S.select({line})
        raw = plane_mod.mouse_to_plane(S.region, S.rv3d, S.mouse, S.plane) or cur
        S.drag = {"anchored": False, "start": raw, "moved": False, "snap": S.sketch.to_json(),
                  "orig": {pid: tuple(S.sketch.pts[pid])}, "white": _white(S.sketch)}
        return
    if eid is None:                                   # en vacío: rectángulo de selección
        start_box(S, S.mouse, event.shift)
        return
    if event.shift:
        S.select(S.sel ^ {eid})
        return
    src = S.sketch.mirror_source(eid)                 # la copia de un Mirror sincronizado se arrastra por su original
    if src != eid:
        eid = src
    if eid not in S.sel:
        S.select({eid})
    grp = S.sketch.free_group(eid)
    if grp is None:
        S.drag = {"anchored": True, "start": cur, "moved": False}
        return
    white = {q for e in S.sketch.anchored() for q in S.sketch.ent_points(e)}      # lo ya totalmente medido no se mueve
    pids = {p for e in grp for p in S.sketch.ent_points(e)} - white
    pinned = _pinned(S.sketch, white)
    e0 = S.sketch.ents[eid]
    if e0["t"] == "E" and "a" not in e0 and e0["c"] in pinned and not _center_hit(S.sketch, cur, tol):
        raw = plane_mod.mouse_to_plane(S.region, S.rv3d, S.mouse, S.plane) or cur      # elipse de centro clavado: el borde la estira
        S.drag = {"anchored": False, "start": raw, "moved": False, "snap": S.sketch.to_json(), "orig": {}, "erim": eid, "white": white,
                  "ax": _ellipse_axis_at(S.sketch, eid, raw)}
        return
    if e0["t"] in ("C", "A") and e0["c"] in pinned and not _center_hit(S.sketch, cur, tol):
        raw = plane_mod.mouse_to_plane(S.region, S.rv3d, S.mouse, S.plane) or cur      # centro clavado: el borde cambia el radio
        S.drag = {"anchored": False, "start": raw, "moved": False, "snap": S.sketch.to_json(), "orig": {}, "rad": eid, "white": white}
        return
    if pids & pinned or any(p in white for e in grp for p in S.sketch.ent_points(e)):
        pids = set(S.sketch.ent_points(eid)) - white   # el grupo está clavado (origen, centro fijo...): se arrastra solo lo cogido y
                                                       # el resto se reacomoda (p. ej. un lado de un rectángulo con centro fijo lo estira)
    raw = plane_mod.mouse_to_plane(S.region, S.rv3d, S.mouse, S.plane) or cur
    S.drag = {"anchored": False, "start": raw, "moved": False, "snap": S.sketch.to_json(),
              "orig": {p: tuple(S.sketch.pts[p]) for p in pids}, "white": white}


def _white(sk):
    """Puntos de lo ya totalmente medido (blanco), mirado con todo cumplido (antes de mover nada)."""
    return {q for e in sk.anchored() for q in sk.ent_points(e)}


def _pinned(sk, white):
    """Puntos clavados: los ya medidos (blancos) y los unidos con COINCIDENT al origen o a un punto de la proyección."""
    out = set(white)
    for c in sk.cons:
        if c["k"] == "COINCIDENT" and len(c["r"]) == 2:
            a, b = c["r"]
            if is_ref(b) and a in sk.pts:
                out.add(a)
            elif is_ref(a) and b in sk.pts:
                out.add(b)
    return out


def _end_hit(S, cur, tol):
    """(punto, línea) si el cursor está sobre un extremo libre (rojo) de una línea; si no, None."""
    sk = S.sketch
    pid = sk.nearest_point(cur, tol * 0.8)
    if pid is None or pid not in sk.pts or is_ref(pid):
        return None
    white = {q for e in sk.anchored() for q in sk.ent_points(e)}
    if pid in white:
        return None
    line = next((eid for eid, e in sk.ents.items() if (e["t"] == "L" and pid in (e["a"], e["b"]) or e["t"] == "S" and pid in e["ps"])
                 and sk.mirror_source(eid) == eid), None)
    return (pid, line) if line else None


def drag_move(S, m):
    """Mueve en bloque la geometría libre."""
    d = S.drag
    raw = plane_mod.mouse_to_plane(S.region, S.rv3d, m, S.plane)
    if raw is None:
        return
    delta = (raw[0] - d["start"][0], raw[1] - d["start"][1])
    if not d["moved"] and math.hypot(*delta) * plane_mod.px_per_unit(S.region, S.rv3d, S.plane, raw) < 5:
        return
    d["moved"] = True
    if d["anchored"]:
        return
    if d.get("ell"):                                  # estirar un eje: el semieje sigue al cursor (y gira si es el primero)
        eid, w, sg = d["ell"]
        e = S.sketch.ents.get(eid)
        if e:
            c = S.sketch.pts[e["c"]]
            v = ((raw[0] - c[0]) * sg, (raw[1] - c[1]) * sg)
            if w == "A":
                e["rx"] = max(math.hypot(*v), 1e-6)
                e["rot"] = math.atan2(v[1], v[0])
            else:
                u = (math.cos(e["rot"]), math.sin(e["rot"]))
                e["ry"] = max(abs(-v[0] * u[1] + v[1] * u[0]), 1e-6)
            _live_with(S, [{"k": "ELLIPSE_A" if w == "A" else "ELLIPSE_B", "r": [eid], "v": 2 * (e["rx"] if w == "A" else e["ry"])}])
            S.rev += 1
        return
    if d.get("erim"):                                 # elipse de centro clavado: el eje cogido crece/encoge para pasar por el cursor
        eid = d["erim"]
        e = S.sketch.ents.get(eid)
        if e:
            x, y = _ellipse_local(S.sketch, eid, raw)
            if d["ax"] == "A":
                k = 1.0 - (y / e["ry"]) ** 2
                if k > 0.05:
                    e["rx"] = max(abs(x) / k ** 0.5, 1e-6)
                tmp = {"k": "ELLIPSE_A", "r": [eid], "v": 2 * e["rx"]}
            else:
                k = 1.0 - (x / e["rx"]) ** 2
                if k > 0.05:
                    e["ry"] = max(abs(y) / k ** 0.5, 1e-6)
                tmp = {"k": "ELLIPSE_B", "r": [eid], "v": 2 * e["ry"]}
            _live_with(S, [tmp])
            S.rev += 1
        return
    if d.get("rad"):                                  # círculo/arco de centro clavado: el radio sigue al cursor y lo unido se reacomoda
        e = S.sketch.ents.get(d["rad"])
        if e:
            r = max(geom.dist(tuple(S.sketch.pts[e["c"]]), raw), 1e-6)
            e["r"] = r
            _live_with(S, [{"k": "RADIUS", "r": [d["rad"]], "v": r}])
            S.rev += 1
        return
    for p, (x, y) in d["orig"].items():
        S.sketch.pts[p] = [x + delta[0], y + delta[1]]
    live_solve(S, set(d["orig"]))
    S.sketch.sync_mirrors()
    S.rev += 1


def _live_with(S, tmp):
    """Dinamismo con medidas temporales (radio / eje que sigue al cursor): lo unido (tangencias...) se reacomoda en vivo."""
    S.sketch.cons += tmp
    try:
        live_solve(S, set())
    finally:
        S.sketch.cons = [c for c in S.sketch.cons if not any(c is t for t in tmp)]
    S.sketch.sync_mirrors()


def _ellipse_local(sk, eid, p):
    """Coordenadas de p en los ejes de la elipse."""
    import math as _m
    e = sk.ents[eid]
    c = sk.pts[e["c"]]
    cr, sr = _m.cos(e["rot"]), _m.sin(e["rot"])
    dx, dy = p[0] - c[0], p[1] - c[1]
    return dx * cr + dy * sr, -dx * sr + dy * cr


def _ellipse_axis_at(sk, eid, p):
    """'A' si se cogió la elipse más cerca de los extremos de su eje A, si no 'B'."""
    e = sk.ents[eid]
    x, y = _ellipse_local(sk, eid, p)
    return "A" if abs(x) / e["rx"] >= abs(y) / e["ry"] else "B"


def live_solve(S, held):
    """Dinamismo: mientras arrastras, lo unido por restricciones se reacomoda al instante, como en SolidCraft.
    Lo arrastrado sigue al cursor lo mejor que permitan las restricciones (un círculo tangente cambia de tamaño o
    se desliza sobre la línea), lo demás intenta quedarse donde está y lo anclado al origen no se mueve.
    Las cotas que tú pusiste siguen mandando. Al final se pule con las restricciones exactas."""
    sk = S.sketch
    if len(sk.pts) > 120 or not sk.cons:
        return
    white = (S.drag or {}).get("white")
    if white is None:                                  # lo blanco se mira al empezar el arrastre (con todo cumplido); a mitad del
        white = {p for e in sk.anchored() for p in sk.ent_points(e)}     # arrastre el cálculo podría creer rígido lo que es libre
        if S.drag is not None:
            S.drag["white"] = white
    fixed = set(white) - set(held)
    saved = sk.cons
    strict = saved + [{"k": "FIX", "r": [p], "v": list(sk.pts[p])} for p in fixed if p in sk.pts]
    soft = [{"k": "SOFT", "r": [p], "v": list(q), "w": 0.05 if p in held else 0.004} for p, q in sk.pts.items() if p not in fixed]
    try:
        sk.cons = strict + soft
        solver.solve(sk, max_iter=14, soft=True)
        sk.cons = strict
        solver.solve(sk, max_iter=8)                    # pulido: las restricciones exactas, sin atracciones
    finally:
        sk.cons = saved


def drag_end(S):
    """Suelta lo arrastrado y resuelve las restricciones."""
    d, S.drag = S.drag, None
    if not d["moved"]:
        return
    if d["anchored"]:
        S.msg = "This geometry is fully constrained: change its dimensions or constraints instead"
        return
    S.history.append(d["snap"])
    S.redo_stack.clear()
    ok, _e = solver.solve(S.sketch)
    if not ok:                                         # curvas muestreadas (splines): casi exacto vale, no se devuelve el movimiento por 0.1 %
        _ok, err = solver.solve(S.sketch, max_iter=120, soft=True)
        ok = err <= 3e-3 * max(1.0, S.sketch.extent())
    if not ok:
        S.sketch = Sketch.from_json(S.history.pop())
        S.msg = "Conflicting constraints: move rejected"
    S.changed()
