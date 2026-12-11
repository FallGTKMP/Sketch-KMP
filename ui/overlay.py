# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Capa 2D encima del viewport: puntos, imán, cotas y orden de dibujo de toda la interfaz."""

from __future__ import annotations

import bpy
import gpu
import math

from . import anim
from .dialog_draw import draw_dialog
from .dimension_draw import draw_dim, glyph_pos, to_px
from .icons import draw_icon
from .gpu_draw import box, draw_square, is_this_view, strip, text, tw
from .pbox_draw import dashed, draw_pbox
from .live_draw import draw_fields, draw_live_dims, draw_segments_widget
from .pie_draw import draw_pie
from .search_draw import draw_search
from .livecut_draw import draw_livecut_box
from .ribbon_draw import draw_ribbon
from .theme import GREEN, TXT
from ..core import constants as C
from ..core import plane as plane_mod
from ..core import geometry_2d as geom
from ..core import session


def draw_2d():
    """Dibuja toda la capa 2D: puntos, cotas, cinta, menú y ventanas."""
    S = session.S
    if S is None or not is_this_view(S):
        return
    sc = bpy.context.preferences.system.ui_scale
    anim.frame()
    gpu.state.blend_set('ALPHA')
    if S.livecut:                                           # el sketch ya terminó: solo se ve el corte y su cuadro de profundidad
        draw_hint(S, sc)
        draw_livecut_box(S, sc)
        gpu.state.blend_set('NONE')
        return
    if S.plane is not None:
        draw_points(S)
        draw_annotations(S, sc)
        draw_live_dims(S, sc)
        draw_segments_widget(S, sc)
        draw_fields(S, sc)
        draw_pbox(S, sc)
    draw_ribbon(S, sc)
    draw_hint(S, sc)
    if S.pie:
        draw_pie(S, sc)
    if S.livecut:
        draw_livecut_box(S, sc)
    if S.search:
        draw_search(S, sc)
    if S.dialog:
        draw_dialog(S, sc)
    gpu.state.blend_set('NONE')


def draw_points(S):
    """Puntos del sketch, puntos medios de la cara e imán."""
    s = getattr(bpy.context.window_manager, C.PROP)
    o = to_px(S, (0.0, 0.0))
    if o:
        strip([(o[0] + 7 * math.cos(a * math.pi / 8), o[1] + 7 * math.sin(a * math.pi / 8)) for a in range(17)], (1, 1, 1, 0.9), 1.5)
    if S.stage == 'DRAW' and s.show_marks:
        for _k, w in S.marks:
            c = to_px(S, S.plane.to_2d(w))
            if c:
                draw_square(c, 3.5, (1.0, 0.55, 0.1, 0.95))
    anch = S.anchored()
    for eid, e in S.sketch.ents.items():
        if eid in S.hide:
            continue
        col = (0.97, 0.97, 1.0, 1.0) if eid in anch else (1.0, 0.45, 0.4, 1.0)
        for pid in set(S.sketch.ent_points(eid)):
            c = to_px(S, S.sketch.pts[pid])
            if c:
                draw_square(c, 3.0, col)
    if S.tool == 'DIMENSION':                          # cantos de las curvas y medios de línea: también se pueden acotar
        for _ref, pos in S.sketch.quad_refs():
            c = to_px(S, pos)
            if c:
                draw_square(c, 2.5, (0.35, 0.6, 1.0, 0.8))
    try:                                              # asas de los ejes de la elipse elegida (arrastrar para estirar)
        from ..tools.actions.select_drag import ellipse_handles
        for _e, _w, _s, pos in (ellipse_handles(S) if S.tool == 'SELECT' else []):
            c = to_px(S, pos)
            if c:
                draw_square(c, 4.5, (0.35, 0.85, 1.0, 0.95))
    except Exception:
        pass
    if S.infer and S.stage == 'DRAW' and S.cursor is not None:      # tensión: la línea está pegada a la horizontal/vertical
        a, b = to_px(S, S.infer[1]), to_px(S, S.cursor)
        if a and b:
            strip([a, b], (0.35, 0.85, 1.0, 0.9), 1.2)
            text(b[0] + 14, b[1] + 12, S.infer[0], 13, (0.35, 0.85, 1.0, 1.0))
    if S.snap and S.stage == 'DRAW':
        c = to_px(S, S.snap[1])
        if c:
            strip([(c[0] + 9 * math.cos(a * math.pi / 8), c[1] + 9 * math.sin(a * math.pi / 8)) for a in range(17)], (1.0, 0.85, 0.2, 1.0), 1.5)
            text(c[0] + 12, c[1] + 10, S.snap[0], 11, (1.0, 0.85, 0.2, 1.0))


def _user_off(S, c, at):
    """Distancia en píxeles de una cota lineal arrastrada por el usuario (None = la de siempre)."""
    o = c.get("o")
    if o is None:
        return None
    return o * plane_mod.px_per_unit(S.region, S.rv3d, S.plane, at)


def chip(gx, gy, sym, col, sc, icon=None):
    """Símbolo de restricción dentro de una etiqueta con fondo: se ve claro sobre cualquier cosa. Devuelve su rectángulo."""
    w = (max(tw(sym, 13 * sc), 10 * sc) + 10 * sc) if icon in (None, "LOCK") else 24 * sc
    rect = (gx - 5 * sc, gy - 5 * sc, gx - 5 * sc + w, gy + 17 * sc)
    box(rect, (0.04, 0.05, 0.08, 0.88), (*col[:3], 1.0), 4 * sc)
    if icon:
        draw_icon(icon, (rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, 7 * sc, col, 1.6)
    else:
        text(gx, gy, sym, 13 * sc, col)
    return rect


def fillet_marks(S, i, c, sc):
    """Una 'F' junto a cada arco del grupo de fillets: así se ve dónde está la restricción y se puede elegir/borrar."""
    sk = S.sketch
    col = (1.0, 0.6, 0.15, 1.0) if i in S.sel_cons else GREEN
    for a in c["r"]:
        if a not in sk.ents:
            continue
        cen, rad = sk.center_radius(a)
        e = sk.ents[a]
        mid = e["a0"] + geom.span(e["a0"], e["a1"]) / 2
        p = to_px(S, geom.polar(cen, rad, mid))
        if p:
            S.cons_rects.append((i, chip(p[0] + 10 * sc, p[1] + 8 * sc, "F", col, sc)))


def mirror_marks(S, i, c, sc):
    """El eje de simetría en trazos gruesos con su 'M' y una 'M' en cada original y cada copia
    (turquesa = sincronizado, gris = suelto), para reconocer y borrar el Mirror."""
    sk = S.sketch
    sync = c.get("sync", True)
    col = (0.2, 0.9, 0.85, 1.0) if sync else (0.62, 0.62, 0.62, 1.0)
    if i in S.sel_cons:
        col = (1.0, 0.6, 0.15, 1.0)
    label = "M" if sync else "M~"
    for ax in c["axes"]:
        if ax not in sk.ents:
            continue
        a, b = sk.line_ends(ax)
        dashed(S, a, b, col, 2.2)
        for q in (a, b):
            pq = to_px(S, q)
            if pq:
                draw_square(pq, 3.5 * sc, col)
        p = to_px(S, geom.lerp(a, b, 0.5))
        if p:
            S.cons_rects.append((i, chip(p[0] + 10 * sc, p[1] + 10 * sc, label, col, sc)))
    done = set()
    for s_, cp, _ax in c["pairs"]:
        for eid in (s_, cp):
            if eid in done or eid not in sk.ents:
                continue
            done.add(eid)
            pos = glyph_pos(sk, {"r": [eid]})
            p = to_px(S, pos) if pos else None
            if p:
                S.cons_rects.append((i, chip(p[0] + 6 * sc, p[1] + 6 * sc, "M" if sync else "M~", col, sc)))


def clone_marks(S, i, c, sc):
    """Una 'S' en cada copia sincronizada (turquesa = sincronizada, gris = suelta): sirve para elegirla y borrar la sincronización."""
    sk = S.sketch
    sync = c.get("sync", True)
    col = (1.0, 0.6, 0.15, 1.0) if i in S.sel_cons else ((0.2, 0.9, 0.85, 1.0) if sync else (0.62, 0.62, 0.62, 1.0))
    done = set()
    if "pat" in c:                                        # array creado con Rect. / Circ. Pattern: una sola marca, en el original; con Edit Array se pulsa para editarlo
        from ..tools.pattern import bbox_center
        ids = [x for inst in c["insts"] for pr in inst["pairs"] for x in pr if x in sk.ents]
        pos = bbox_center(sk, ids) if ids else None          # al centro de la figura completa (original + copias)
        p = to_px(S, pos) if pos else None
        if p:
            mode = c["pat"]["pb"].get("mode") or ("CPAT_POINT" if c["pat"]["pb"].get("kind") == "CPAT" else "RPAT_QUAD")
            S.cons_rects.append((i, chip(p[0] - 12 * sc, p[1] - 6 * sc, "CA" if c["pat"]["pb"].get("kind") == "CPAT" else "RA", col, sc, icon=mode)))
        return
    for inst in c["insts"]:
        for _s, cp in inst["pairs"]:
            if cp in done or cp not in sk.ents:
                continue
            done.add(cp)
            pos = glyph_pos(sk, {"r": [cp]})
            p = to_px(S, pos) if pos else None
            if p:
                S.cons_rects.append((i, chip(p[0] + 6 * sc, p[1] + 6 * sc, "S" if sync else "S~", col, sc)))


def rect_marks(S, i, c, sc):
    """Restricción Rectangle: diagonales punteadas hasta el centro y una ficha con el icono del rectángulo en el centro.
    Con centro guardado (Center Point / Three Point Center) las diagonales llevan un cuadrito en el centro."""
    from ..core import rect_con
    sk = S.sketch
    col = (1.0, 0.6, 0.15, 1.0) if i in S.sel_cons else GREEN
    cs = rect_con.corners(sk, c)
    if not cs:
        return
    m = rect_con.center(sk, c)
    if rect_con.center_ref(c) is not None:
        dashed(S, cs[0], cs[2], (*col[:3], 0.55), 1.2)
        dashed(S, cs[1], cs[3], (*col[:3], 0.55), 1.2)
        pm = to_px(S, m)
        if pm:
            draw_square(pm, 3.5 * sc, col)
    p = to_px(S, m)
    if p:
        S.cons_rects.append((i, chip(p[0] + 8 * sc, p[1] + 8 * sc, "R", col, sc, icon="RECT_C")))


def draw_annotations(S, sc):
    """Cotas y símbolos de restricciones."""
    sk = S.sketch
    S.label_rects, S.cons_rects = [], []
    seen = {}
    show_cons = S.tool in ("SELECT_CONS", "CONSTRAIN")      # restricciones: solo con Select Constraints / al aplicarlas
    show_tool_marks = S.tool in ("SELECT_SPEC", "EDIT_ARRAY") or bool(S.pbox and S.pbox["kind"] in ("MIRROR", "SYNC", "FILLET"))             # marcas de Mirror y Fillet también mientras se usa su cuadro
    show_dims = S.tool in ("DIMENSION", "SELECT_DIMS") or S.edit_dim is not None
    for i, c in enumerate(sk.cons):
        k = c["k"]
        if k in C.DIM_KINDS:
            if not show_dims and not (k == "FILLET_C" and show_tool_marks):
                continue
        elif k in C.SPECIAL_KINDS:
            if not show_tool_marks:
                continue
        elif not show_cons:
            continue
        if c.get("hid"):                                  # tangentes/uniones internas de un fillet: no ensucian la pantalla
            continue
        try:
            if k == "MIRROR_C":
                mirror_marks(S, i, c, sc)
            elif k == "CLONE_C":
                clone_marks(S, i, c, sc)
            elif k == "RECT_C":
                rect_marks(S, i, c, sc)
            elif k in C.DIM_KINDS:
                if show_dims:
                    draw_dim(S, i, c, sc, S.edit_dim == i)
                if k == "FILLET_C" and show_tool_marks:
                    fillet_marks(S, i, c, sc)
            elif k in C.CONS_INFO:
                a = glyph_pos(sk, c)
                p = to_px(S, a) if a else None
                if p:
                    key = (round(p[0] / 8), round(p[1] / 8))
                    seen[key] = seen.get(key, 0) + 1
                    gx, gy, sym = p[0] + 6 + 14 * (seen[key] - 1) * sc, p[1] - 14 * sc, C.CONS_INFO[k][3]
                    on = i in S.sel_cons
                    col = (1.0, 0.6, 0.15, 1.0) if on else GREEN
                    if k == "FIX":
                        sym = "L"
                        rect = chip(gx, gy, sym, col, sc, icon="LOCK")
                    else:
                        rect = chip(gx, gy, sym, col, sc)
                    S.cons_rects.append((i, rect))
        except KeyError:
            continue
    if S.dim_place and S.dim_place.get("c"):             # la cota que sigue al cursor antes de colocarla
        try:
            draw_dim(S, None, S.dim_place["c"], sc)
        except KeyError:
            pass
    orange = (1.0, 0.6, 0.15, 1.0)
    for i, r in S.label_rects + S.cons_rects:          # restricciones elegidas con 'Select Constraints'
        if i in S.sel_cons:
            box(r, (1.0, 0.6, 0.15, 0.22), orange, 3 * sc)
    if S.box:                                           # rectángulo de selección
        a, b = S.box["a"], S.box["b"]
        r = (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        col = (0.3, 0.9, 0.5) if b[0] < a[0] else (0.35, 0.6, 1.0)      # verde = toca, azul = entero dentro
        box(r, (*col, 0.12), (*col, 0.95), 1)


def draw_hint(S, sc):
    """Línea de ayuda abajo a la izquierda."""
    if S.livecut:
        ob = bpy.data.objects.get(S.livecut["ob"])
        from ..live_cut.props import props_of
        d = props_of(ob).depth if ob is not None else 0.0
        if S.livecut.get("solid"):
            s = "Press solid distance: %s%s    Move the mouse = distance   Click / Enter = confirm   Type a number   Esc = cancel" % (
                S.fmt(abs(d)), " (flipped)" if d > 0 else "")
        else:
            s = "Live boolean depth: %s%s    Move the mouse = depth   Click / Enter = confirm   Type a number   Esc = cancel" % (
                S.fmt(abs(d)), " (outwards)" if d < 0 else "")
        s += ("   [typing: %s]" % S.livecut["buf"] if S.livecut["buf"] else "")
    elif S.stage == 'PLANE' and S.rigid:
        s = "Click one %s: fixed 45 deg plane%s.  Shift + wheel = other solution" % (
            "vertex" if S.pick_mode == 'VERT' else "edge", "" if S.pick_mode == 'VERT' else " at its midpoint")
    elif S.stage == 'PLANE' and S.pick_mode.startswith('MULTI'):
        s = "Multiple Planes (%s): click continuous faces (%d picked).  Click a picked face = deselect.  Enter / right click = create.  Backspace = remove last.  Esc = clear" % (
            "Unfold" if S.pick_mode == 'MULTI_U' else "Project", len(S.mfaces))
    elif S.stage == 'PLANE':
        s = {"FACE": "Pick a face (its midpoints are detected at once)", "EDGE": "Click edges (1, 2, 3 or more; every one counts, 45 deg target).  Enter / right click / click the last one = create.  Backspace = undo last.  Shift + wheel = other solution", "VERT": "Click one vertex: all its edges count (45 deg target).  Shift + wheel = other solution"}.get(S.pick_mode, "Pick") + "  -  or choose a plane in the sidebar > Sketch KMP"
    elif S.stage == 'POST':
        s = "Choose how to finish the sketch"
    else:
        s = "Tab: next measurement   N: sidebar   Right click: radial menu (Finish Sketch)   Esc: close / cancel   Delete: remove (Select / Select Constraints)   Drag in empty space: box select   Ctrl+Z / Ctrl+Shift+Z: undo / redo   Red = free (drag it)"
    if S.msg:
        s = S.msg + "    |    " + s
    text(14 * sc, 16 * sc, s, 12 * sc, (0.95, 0.85, 0.5, 1.0) if S.msg else TXT)
