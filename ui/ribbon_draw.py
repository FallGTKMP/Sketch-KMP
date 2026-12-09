# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibuja la cinta de botones (herramientas, modificar, restricciones...) y el desplegable de subherramientas.
Estilo vivo: las fichas se iluminan suave al pasar el ratón (halo + icono que crece), la herramienta activa tiene un
indicador que se desliza entre fichas, al elegir sale una onda y el desplegable entra escalonado.
Solo cambia el aspecto: posiciones y zonas de clic siguen saliendo de layout.build / layout.dropdown."""

from __future__ import annotations

import math

from . import anim, fx
from . import live_icons as LI
from .gpu_draw import ctext, fill, gbox, ring, shadow, text
from .icons import ICONS as ICONS_AR, draw_icon
from .theme import (ACT_TOP, DIMC, EDGE, HOVER, HOVER_FILL, ICON, PANEL_BOT, PANEL_TOP, TILE_TOP, TXT, accent_of)
from . import layout
from ..core import constants as C

BIG = 60                                   # una ficha más alta que esto (en px base) lleva etiqueta propia
_last_tool = {"id": None, "rect": None}


def _panel(rect, k):
    """Panel liso con esquinas redondeadas, sombra suave y borde fino."""
    shadow(rect, 11 * k, 2 * k, 3 * k, 0.5)
    gbox(rect, PANEL_TOP, PANEL_BOT, 11 * k)
    ring(rect, 1.0, (*EDGE[:3], 0.8), (*EDGE[:3], 0.8), 11 * k)


def _is_active(S, it):
    tid = it["id"]
    return ((it["kind"] == "tool" and S.tool == tid) or (it["kind"] == "cons" and S.tool == 'CONSTRAIN' and S.cons_kind == tid)
            or (tid == "CONSTRUCTION" and S.cn_mode))


def _fills(sel, is_cons=False):
    """Colores de ficha (bajo el ratón, activa). Las herramientas usan los del tema; las restricciones su rojo."""
    if not is_cons:
        return HOVER_FILL[:3], ACT_TOP[:3]
    return fx.mix(TILE_TOP[:3], sel, 0.45), tuple(sel)


def _tile(tile, k, h, a, acc, press, is_cons=False):
    """Ficha: color que se funde de reposo -> hover -> activo, halo y un pequeño 'levantamiento' al pasar el ratón."""
    r = 7 * k
    g = 1.2 * k * h - 0.8 * k * press                       # crece al apuntar, se hunde un poco al pulsar
    x0, y0, x1, y1 = tile
    rect = (x0 - g, y0 - g, x1 + g, y1 + g)
    fx.glow_box(rect, acc, max(h * 0.9, a * 0.7), r)
    hov_fill, act_fill = _fills(acc, is_cons)
    col = fx.mix(TILE_TOP[:3], hov_fill, h * 0.85)
    col = fx.mix(col, act_fill, a)
    fx.rbox(rect, (*col, 1.0), r)
    if h > 0.02 or a > 0.02:                                 # filo de luz en el borde
        fx.rbox_line(rect, (*fx.mix(acc, (1, 1, 1), 0.25), 0.55 * max(h, a)), r, 1.2 * k)
    return rect


def draw_ribbon(S, sc):
    """Dibuja la cinta de botones y su desplegable de subherramientas."""
    region = S.region
    left, right, top_edge, limit = S.edges(sc)
    top = min(region.height - 10 * sc, top_edge - 10 * sc)
    S.layout = layout.build(region.width, top, sc, left, right, limit)
    S.items = S.layout["items"]
    k = S.layout["scale"]
    clk = anim.clock()
    for rect in S.layout["panels"]:
        _panel(rect, k)
    for name, cx, y in S.layout["captions"]:
        ctext(cx, y, name, 10.5 * k, DIMC)

    press_id = S.press_btn["id"] if getattr(S, "press_btn", None) else None
    act_top = None
    for it in S.items:
        x0, y0, x1, y1 = it["rect"]
        tid = it["id"]
        active = _is_active(S, it)
        hov = S.hover_item == tid
        ok = tid in C.IMPLEMENTED
        is_cons = it["kind"] == "cons"
        sel = LI.sel_color(is_cons, accent_of(tid))           # cuadrito: tema (o rojo en restricciones)
        acc = LI.color_of(tid, accent_of(tid))                # icono: su propio color
        h = anim.follow(("rb_h", tid), 1.0 if (hov and ok) else 0.0, 16.0)
        a = anim.follow(("rb_a", tid), 1.0 if active else 0.0, 12.0)
        p = anim.follow(("rb_p", tid), 1.0 if press_id == tid else 0.0, 22.0)
        tile = _tile((x0 + 2 * k, y0 + 1 * k, x1 - 1 * k, y1 - 1 * k), k, h, a, sel, p, is_cons)
        lit = active or hov
        big = y1 - y0 > BIG * k
        if active and it["kind"] == "tool" and big:
            act_top = (*tile, sel)
        col = (ICON if ok else DIMC)
        icol = (*fx.mix(col[:3], (1.0, 1.0, 1.0), max(h, a) * 0.6), col[3] if len(col) > 3 else 1.0)
        cx = (x0 + x1) / 2
        bob = math.sin(clk * 6.0 + cx * 0.05) * 1.2 * k * h
        grow = 1.0 + 0.13 * h
        on_acc = a * 0.75                                     # sobre la ficha activa el icono se aclara para leerse
        if h > 0.01:
            anim.keep()                                       # el icono bajo el ratón se anima
        if it["kind"] == "cons":
            if LI.draw("CK_" + tid, cx, (y0 + y1) / 2, 12.0 * k * grow, clk, h, 1.0 if ok else 0.45, 1.7 * k,
                       acc, on_acc):
                pass
            elif not draw_icon("CK_" + tid, cx, (y0 + y1) / 2 + bob, 12.5 * k * grow, icol, 1.8, lit):
                ctext(cx, y0 + (y1 - y0) * 0.38, C.CONS_INFO[tid][3], 16 * k, (1.0, 0.72, 0.35, 1.0) if lit else col)
        else:
            iid = S.subs.get(tid, tid) if tid in C.SUBTOOLS and S.subs.get(tid, tid) in ICONS_AR else tid
            if not big and iid in C.SHORT:
                ctext(cx, y0 + 4 * k, C.SHORT[iid], 10 * k, TXT if lit else col)
            iy = (y0 + y1) / 2 + (8 * k if big else 6 * k)
            iid_live = S.subs.get(tid, tid) if tid in C.SUBTOOLS else tid
            if not LI.draw(iid_live, cx, iy, (13.5 if big else 10.5) * k * grow, clk, h, 1.0 if ok else 0.45, 1.7 * k,
                           acc, on_acc):
                draw_icon(iid, cx, iy + bob, (14.5 if big else 11) * k * grow, icol, 1.8, lit)
            if big:
                ctext(cx, y0 + 7 * k, it["label"], 13 * k, TXT if lit else col)
            if it["arrow"]:
                dr = anim.follow(("rb_dr", tid), 1.0 if S.drop == tid else 0.0, 14.0)
                ax, ay, s = x1 - 8.5 * k, y0 + 8.5 * k, 3.5 * k * (1.0 + 0.25 * h)
                ca, sa = math.cos(math.pi * dr), math.sin(math.pi * dr)     # la flechita gira al abrir el desplegable
                tri = [(-s, s * 0.7), (s, s * 0.7), (0, -s * 0.75)]
                pts = [(ax + px * ca - py * sa, ay + px * sa + py * ca) for px, py in tri]
                fill(pts, (*fx.mix(sel, (1, 1, 1), 0.2 + h * 0.4), 1.0))

    # indicador deslizante bajo la herramienta activa (fila de arriba)
    if act_top is not None:
        x0, y0, x1, y1, acc_top = act_top
        w = anim.glide(("rb_ind", "w"), min(30 * k, (x1 - x0) * 0.5))
        cx = anim.glide(("rb_ind", "x"), (x0 + x1) / 2, 14.0)
        fx.rbox((cx - w / 2, y0 + 2.5 * k, cx + w / 2, y0 + 5 * k), (*fx.mix(acc_top, (1.0, 1.0, 1.0), 0.55), 0.95), 1.3 * k)

    # onda al elegir una herramienta nueva
    cur = S.tool
    if cur != _last_tool["id"]:
        _last_tool["id"] = cur
        hit = next((it for it in S.items if it["id"] == cur), None)
        _last_tool["rect"] = hit["rect"] if hit else None
        anim.since(("rb_wave", cur))
    if _last_tool["rect"] is not None:
        tw_ = anim.since(("rb_wave", cur))
        if tw_ < 0.45:
            f = tw_ / 0.45
            x0, y0, x1, y1 = _last_tool["rect"]
            g = f * 9 * k
            wc = tuple(HOVER[:3])
            fx.rbox_line((x0 - g, y0 - g, x1 + g, y1 + g), (*wc, 0.6 * (1.0 - f)), 7 * k + g, 2 * k)
            anim.keep()

    # nombre del botón bajo el ratón (aparece suave)
    hv = next((it for it in S.items if it["id"] == S.hover_item), None)
    show = hv and (hv["kind"] != "tool" or (not hv["arrow"] and hv["rect"][3] - hv["rect"][1] < BIG * k))
    f = anim.follow(("rb_tip",), 1.0 if show else 0.0, 18.0)
    if show:
        _last_tool["tip"] = (hv["label"], (hv["rect"][0] + hv["rect"][2]) / 2)
    if f > 0.02 and _last_tool.get("tip"):
        label, tx = _last_tool["tip"]
        fx.pill_text(tx, S.layout["bottom"] - 20 * sc - (1 - f) * 4 * sc, label, 12.5 * sc, (*TXT[:3], f),
                     (*PANEL_TOP[:3], 0.92 * f), 6 * sc)

    # desplegable de subherramientas: entra escalonado
    if S.drop:
        t = anim.since(("drop", S.drop))
        for i, (sid, name, desc, rect) in enumerate(layout.dropdown(S.items, S.drop, sc, S.layout.get("limit"))):
            ai = anim.ease((t - i * 0.035) / 0.16)
            if ai <= 0.001:
                anim.keep()
                continue
            cur_sub = S.subs[S.drop] == sid
            h = anim.follow(("dd_h", sid), 1.0 if S.hover_item == sid else 0.0, 18.0)
            dy = (1.0 - ai) * 10 * sc
            x0, y0, x1, y1 = rect
            r = (x0 + 1 * sc + h * 3 * sc, y0 + dy + 1 * sc, x1 - 1 * sc, y1 + dy - 1 * sc)
            dsel = tuple(HOVER[:3])                          # cuadrito: tema
            dacc = LI.color_of(sid, HOVER)                   # icono: su color
            fx.glow_box(r, dsel, h * ai, 6 * sc, 2, 3 * sc)
            col = fx.mix(PANEL_TOP[:3], ACT_TOP[:3], h)
            fx.rbox(r, (*col, 0.97 * ai), 6 * sc)
            if cur_sub:
                fx.rbox((r[0] + 3 * sc, r[1] + 7 * sc, r[0] + 6 * sc, r[3] - 7 * sc), (*dsel, ai), 1.5 * sc)
            hl = (*fx.mix(dsel, (1, 1, 1), 0.25), ai) if cur_sub and h < 0.5 else (*TXT[:3], ai)
            if h > 0.01:
                anim.keep()
            if LI.draw(sid, r[2] - 20 * sc, (r[1] + r[3]) / 2, 10.5 * sc * (1.0 + 0.12 * h), anim.clock(), h, ai, 1.6 * sc,
                       dacc, 0.75 * h):
                pass
            elif sid in ICONS_AR:
                draw_icon(sid, r[2] - 20 * sc, (r[1] + r[3]) / 2, 11 * sc * (1.0 + 0.12 * h), (*ICON[:3], ai), 1.6, h > 0.5)
            text(r[0] + 12 * sc, r[3] - 16 * sc, name, 13 * sc, hl)
            text(r[0] + 12 * sc, r[1] + 6 * sc, desc, 10.5 * sc, (*DIMC[:3], ai * (0.8 + 0.2 * h)))
