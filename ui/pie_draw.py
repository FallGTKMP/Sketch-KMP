# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Dibuja el menú circular del clic derecho: burbujas animadas en círculo y, en el centro, el nombre de lo que apuntas.
Solo cambia el aspecto: los sectores (qué opción queda bajo el ratón) siguen saliendo de layout.pie_sector."""

from __future__ import annotations

import math

from ..core import constants as C
from ..core import modes
from . import anim, fx
from . import live_icons as LI
from . import theme as T
from .gpu_draw import ctext, tw
from .icons import draw_icon
from . import layout

ACTIVE = (0.45, 0.85, 0.52)          # verde: lo que ya está en uso (modo actual, tema actual, subherramienta elegida)


def _icon_of(pid):
    if pid.startswith("PLANE:"):
        return "PLANE_" + pid[6:]
    return {"SKETCH_MODE": "SKETCH_MODE", "MODE:DISCRETE": "MODE_DISCRETE", "MODE:CONTINUOUS": "MODE_CONTINUOUS",
            "MODE:IGES": "MODE_IGES", "SELECT_MENU": "SELECT", "SEARCH": "SEARCH", "THEMES": "THEMES"}.get(
        pid, "THEMES" if pid.startswith("THEME:") else pid.split(":")[2] if pid.startswith("SUB:")
        else ("CK_" + pid if pid in C.CONS_INFO else pid))


def _is_active(S, pid, cur, sub):
    return (pid == "MODE:" + cur or pid == "THEME:" + T.CURRENT[0] or (sub == "SELECT" and pid == S.tool)
            or (pid.startswith("SUB:") and S.subs.get(pid.split(":")[1]) == pid.split(":")[2]))


def _center_text(S, entries, sec, sub, cur):
    if sec is not None:
        _pid, label, desc = entries[sec]
    elif sub:
        if sub.startswith("TOOLS:"):
            label = next((l for t, l in C.RIBBON_TOP if t == sub[6:]), sub[6:].title())
            desc = "Release over a type - click here to close"
        else:
            label = {"MODE": "Sketch Mode", "SELECT": "Select", "THEME": "Themes", "PLANE": "Sketch Plane"}.get(sub, "Sketch")
            desc = "Click here to close" if sub == "PLANE" else "Pick one - click here to go back"
    else:
        label, desc = "Sketch", "Move to an option, click to use it"
    return label, desc


def draw_pie(S, sc):
    """Dibuja el anillo de burbujas."""
    cx, cy = S.pie["c"]
    entries = layout.pie_entries(S)
    n = max(1, len(entries))
    sec = S.pie["sector"]
    cur = modes.current(S)
    sub = S.pie.get("sub")
    acc = tuple(T.HOVER[:3])
    anim.keep()
    t = anim.since(("pie", sub or "main"))              # se reinicia al cambiar de apartado: las burbujas vuelven a entrar
    clk = anim.clock()
    o = anim.ease(t / 0.16)

    step = math.tau / n
    rm = max(122.0, n * 46.0 / math.tau) * sc            # radio donde van las burbujas
    br0 = min(26.0 * sc, math.pi * rm / n * 0.72)        # radio de burbuja (se encoge si hay muchas)
    many = n > 8                                         # con muchas opciones la etiqueta sale solo al apuntar
    hub = (C.PIE_INNER - 14) * sc

    # fondo muy suave (el anillo es transparente, no tapa el modelo)
    fx.disc(cx, cy, rm + br0 + 16 * sc, (0.03, 0.035, 0.05, 0.16 * o), 72)
    fx.arc(cx, cy, rm * (0.6 + 0.4 * o), (1, 1, 1, 0.08 * o), 1.4 * sc, n=96)

    # centro
    fx.disc(cx, cy, hub, (*T.BG[:3], 0.55 * o), 64)
    fx.arc(cx, cy, hub, (*T.EDGE[:3], 0.9 * o), 1.3 * sc, n=64)
    if sec is not None:
        h = anim.follow(("pie_h", sub, sec), 1.0)
        a = math.pi / 2 - sec * step                     # sector 0 arriba, sentido horario
        pcol = LI.sel_color(entries[sec][0] in C.CONS_INFO, acc) if sec < len(entries) else acc
        fx.arc(cx, cy, hub, (*pcol, 0.95 * o), (3.0 + 2.0 * h) * sc, a - step * 0.42, a + step * 0.42, 20)

    # burbujas
    for i, (pid, label, _d) in enumerate(entries):
        ai = anim.back((t - i * min(0.022, 0.3 / n)) / 0.2)
        if ai <= 0.001:
            continue
        lit = sec == i
        h = anim.follow(("pie_h", sub, i), 1.0 if lit else 0.0)
        act = _is_active(S, pid, cur, sub)
        ang = i * step
        sx, cy_ = math.sin(ang), math.cos(ang)
        rr = rm * (0.55 + 0.45 * ai)
        x, y = cx + rr * sx, cy + rr * cy_
        br = br0 * (1.0 + 0.22 * h) * max(0.0, 0.55 + 0.45 * ai)
        tid = _icon_of(pid)
        ecol = LI.color_of(tid, acc)                     # icono: su propio color
        scol = LI.sel_color(pid in C.CONS_INFO, acc)    # burbuja/halo: tema (rojo en restricciones)
        ring_col = ACTIVE if act else scol

        # tema: la burbuja ya muestra sus colores (vista previa)
        if pid.startswith("THEME:") and pid[6:] in T.THEMES:
            th = T.THEMES[pid[6:]]
            base, ring_col = th[2], th[3]
        else:
            base = fx.mix(T.TILE_TOP[:3], tuple(c * 0.34 for c in scol), h)

        fx.glow_disc(x, y, br, ring_col, h * ai)
        fx.ripple(x, y, br, ring_col, h, clk, 15 * sc, 2 * sc)
        fx.disc(x, y, br, (*base, 0.93 * min(1.0, ai)), 40)
        fx.arc(x, y, br, (*ring_col, (0.35 + 0.65 * max(h, 1.0 if act else 0.0)) * min(1.0, ai)),
               (1.3 + 1.2 * max(h, 0.5 if act else 0.0)) * sc, n=40)
        if act:
            fx.disc(x + br * 0.72, y + br * 0.72, 4.0 * sc, (*ACTIVE, min(1.0, ai)), 16)

        bob = math.sin(clk * 6.0) * 1.6 * sc * h
        icol = (*fx.mix(T.ICON[:3], (1.0, 1.0, 1.0), h), min(1.0, ai))
        if LI.draw(tid, x, y, br * 0.5 * (1.0 + 0.1 * h), clk, h, min(1.0, ai), 1.6 * sc, ecol):
            pass
        elif not draw_icon(tid, x, y + bob, br * 0.5 * (1.0 + 0.1 * h), icol, 1.6 + 0.5 * h, lit) \
                and pid in C.CONS_INFO:                  # restricción sin icono: su marca en texto
            ctext(x, y - 5 * sc + bob, C.CONS_INFO[pid][3], 12 * sc * (1.0 + 0.1 * h), icol)

        # etiqueta fuera de la burbuja
        if not many or h > 0.05:
            px = (12.0 if not many else 12.5) * sc * (1.0 + 0.06 * h)
            alpha = min(1.0, ai) * (1.0 if not many else h)
            gap = 9 * sc
            if sx > 0.3:
                lx, ly, al = x + br + gap, y - px * 0.39, "left"
            elif sx < -0.3:
                lx, ly, al = x - br - gap, y - px * 0.39, "right"
            else:
                lx, al = x, "center"
                ly = y + br + gap if cy_ > 0 else y - br - gap - px * 0.78
            fx.pill_text(lx, ly, label, px, (*fx.mix((0.82, 0.83, 0.88), (1, 1, 1), h), alpha),
                         (*T.BG[:3], (0.6 + 0.3 * h) * alpha), 5 * sc, al)

    # texto del centro
    label, desc = _center_text(S, entries, sec, sub, cur)
    px = 14 * sc
    while tw(label, px) > hub * 1.8 and px > 9 * sc:
        px -= 0.5 * sc
    ctext(cx, cy + 4 * sc, label, px, (*T.TXT[:3], o))
    d = desc if len(desc) < 30 else desc[:29] + "…"
    ctext(cx, cy - 15 * sc, d, 10.5 * sc, (*T.DIMC[:3], o))
    if sub == "MODE":
        ctext(cx, cy - 32 * sc, "Active: %s" % modes.label(cur), 10.5 * sc, (*ACTIVE, o))
