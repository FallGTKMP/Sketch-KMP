# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Clics en el visor: etiquetas de cota, elegir plano y dibujar (las herramientas se eligen en la barra T)."""

from __future__ import annotations

from . import dim_drag
from ... import tools
from .box_select import end_box
from .click_tools import draw_click
from .modify_action import pbox_hit, pbox_press
from .plane_pick import pick_plane
from .screen_zones import ui_scale
from .select_drag import drag_end
from .trim_action import trim_end
from ...ui import layout


def mouse_press(S, event, m):
    """Clic izquierdo pulsado: etiquetas de cota, elegir plano o dibujar."""
    sc = ui_scale()
    if S.stage == 'DRAW' and S.pbox and S.pbox.get("edit") and S.field is not None:
        from .modify_action import commit_radius
        commit_radius(S)                      # un clic en otra parte aplica el número que se estaba escribiendo (sin necesitar Enter)
    if S.stage == 'DRAW' and S.pbox:
        hit = pbox_hit(S, m, sc)
        if hit:
            if hit != "panel":
                pbox_press(S, hit)
            return {'RUNNING_MODAL'}
    if S.stage == 'DRAW':
        if not S.ts.pts and S.tool not in ('SELECT', 'SELECT_CONS', 'SELECT_SPEC'):          # Select normal no toca las cotas
            for i, rect in S.label_rects:
                if layout.inside(rect, *m) and i < len(S.sketch.cons):
                    dim_drag.start(S, i, m, event.shift)
                    return {'RUNNING_MODAL'}
    if S.stage == 'PLANE':
        return pick_plane(S)
    if S.stage == 'DRAW' and S.cursor is not None:
        draw_click(S, event)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def mouse_release(S, m):
    """Clic izquierdo soltado: termina un arrastre, un trim o una selección por caja."""
    if S.pbox and S.pbox.get("drag"):
        S.pbox["drag"], S.pbox["_dg"] = None, None
        S.msg = ""
    elif S.box:
        end_box(S)
    elif S.dimdrag:
        dim_drag.end(S)
    elif S.drag:
        drag_end(S)
    elif S.trim_path:
        trim_end(S)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def toggle_construction(S):
    """Construcción: con algo elegido lo vuelve construcción (o lo devuelve a normal si ya lo era todo);
    sin selección activa o apaga el modo construcción para lo que dibujes a continuación."""
    ids = [e for e in S.sel if e in S.sketch.ents]
    if not ids:
        S.cn_mode = not S.cn_mode
        S.msg = "Construction mode %s (new geometry %s)" % (("ON", "will be construction") if S.cn_mode else ("OFF", "is normal"))
        return
    make_cn = not all(S.sketch.ents[e].get("cn") for e in ids)

    def flip(sk):
        for e in ids:
            if make_cn:
                sk.ents[e]["cn"] = True
            else:
                sk.ents[e].pop("cn", None)
    S.commit(flip)
    S.msg = "%d element(s) %s" % (len(ids), "turned into construction" if make_cn else "turned back to normal")


def toggle_mirror_sync(S):
    """Sync: sincroniza o suelta los Mirror elegidos (con Select Constraints, o tocando algo que reflejaron)."""
    sk = S.sketch
    kinds = ("MIRROR_C", "CLONE_C")
    idx = [i for i in S.sel_cons if i < len(sk.cons) and sk.cons[i]["k"] in kinds]
    if not idx:
        idx = [i for i, c in enumerate(sk.cons) if c["k"] in kinds and S.sel & set(c["r"])]
    if not idx:
        S.msg = "Sync: pick a mirror mark (Select Constraints) or any mirrored item first"
        return
    new = S.commit(lambda s: tools.toggle_sync(s, idx))
    S.msg = "Mirror is now %s" % ("synchronized" if new else "unsynchronized (the copies are free)")
