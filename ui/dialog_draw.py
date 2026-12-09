# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibuja las ventanas de confirmación (Finish, Exit, Finish sketch, Boolean modes) con tarjetas animadas:
entran escalonadas, la del ratón se levanta con halo del color del tema y su icono se mueve."""

from __future__ import annotations

from . import anim, fx
from . import live_icons as LI
from .gpu_draw import ctext, fill, tw
from .theme import BG, DIMC, EDGE, HOVER, PANEL_TOP, TILE_TOP, TXT
from . import layout
from .layout.dialogs import card_of
from ..i18n import tr


def draw_dialog(S, sc):
    """Dibuja la ventana de confirmación."""
    w, h = S.region.width, S.region.height
    title, hint, btns, bx = layout.dialog(w, h, S.dialog, sc)
    t = anim.since(("dlg", S.dialog))
    o = anim.ease(t / 0.2)
    clk = anim.clock()
    acc = tuple(HOVER[:3])
    fill([(0, 0), (w, 0), (w, h), (0, h)], (0, 0, 0, 0.35 * o))
    cx = (bx[0] + bx[2]) / 2
    dy = (1.0 - o) * 14 * sc
    r = (bx[0], bx[1] - dy, bx[2], bx[3] - dy)
    for k in range(4, 0, -1):                                   # sombra suave
        g = k * 3 * sc
        fx.rbox((r[0] - g, r[1] - g - 3 * sc, r[2] + g, r[3] + g - 3 * sc), (0, 0, 0, 0.07 * o), 14 * sc + g)
    fx.rbox(r, (*BG[:3], 0.97 * o), 14 * sc)
    fx.rbox((r[0], r[3] - 3 * sc, r[2], r[3]), (*acc, 0.9 * o), 1.5 * sc)            # filo del color del tema arriba
    ctext(cx, r[3] - 30 * sc, title, 16 * sc, (*TXT[:3], o))
    hint = tr(hint)
    hpx = 11 * sc
    while tw(hint, hpx) > r[2] - r[0] - 30 * sc and hpx > 8.5 * sc:   # en idiomas más largos la letra se achica un poco
        hpx -= 0.5 * sc
    ctext(cx, r[3] - 48 * sc, hint, hpx, (*DIMC[:3], o))
    for i, (bid, label, rect) in enumerate(btns):
        ai = anim.back((t - 0.06 - i * 0.045) / 0.22)
        if ai <= 0.001:
            anim.keep()
            continue
        a1 = min(1.0, ai)
        hov = S.hover_item == "dlg_" + bid
        hh = anim.follow(("dlg_h", S.dialog, bid), 1.0 if hov else 0.0, 16.0)
        if hh > 0.01:
            anim.keep()
        icon, desc = card_of(S.dialog, bid)
        x0, y0, x1, y1 = rect
        lift = 3 * sc * hh
        grow = 2 * sc * hh
        y0, y1 = y0 - dy + lift - (1 - ai) * 10 * sc, y1 - dy + lift - (1 - ai) * 10 * sc
        cr = (x0 - grow, y0 - grow, x1 + grow, y1 + grow)
        fx.glow_box(cr, acc, hh * a1, 10 * sc, 3, 4 * sc)
        base = fx.mix(TILE_TOP[:3], PANEL_TOP[:3], 0.3)
        fx.rbox(cr, (*fx.mix(base, tuple(c * 0.45 for c in acc), hh), 0.97 * a1), 10 * sc)
        fx.rbox_line(cr, (*fx.mix(EDGE[:3], acc, hh), (0.5 + 0.5 * hh) * a1), 10 * sc, (1.0 + 0.8 * hh) * sc)
        bcx = (x0 + x1) / 2
        has_icon = icon and LI.has(icon)
        if has_icon:
            ih = (y1 - y0)
            icy = y1 - ih * 0.34
            k_ = ih * (0.23 if ih > 100 * sc else 0.2)
            col = LI.color_of(icon, acc)
            fx.disc(bcx, icy, k_ * 1.3, (*fx.mix((0.0, 0.0, 0.0), col, 0.12 + 0.1 * hh), 0.55 * a1), 36)
            LI.draw(icon, bcx, icy, k_ * (1.0 + 0.08 * hh), clk, hh, a1, 1.9 * sc, col)
        ly = y0 + (y1 - y0) * (0.22 if has_icon else 0.42)
        label, room = tr(label), (x1 - x0) - 12 * sc
        lpx = 13.5 * sc * (1.0 + 0.04 * hh)
        while tw(label, lpx) > room and lpx > 9 * sc:
            lpx -= 0.5 * sc
        ctext(bcx, ly, label, lpx, (*fx.mix(TXT[:3], (1, 1, 1), hh), a1))
        if desc and has_icon:
            d, dpx = tr(desc), 10 * sc
            while tw(d, dpx) > room and dpx > 8 * sc:
                dpx -= 0.5 * sc
            if tw(d, dpx) > room:
                while len(d) > 4 and tw(d + "\u2026", dpx) > room:
                    d = d[:-1]
                d += "\u2026"
            ctext(bcx, ly - 16 * sc, d, dpx, (*DIMC[:3], (0.75 + 0.25 * hh) * a1))
