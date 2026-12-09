# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Cuadro de búsqueda de herramientas (rueda > Search Tool): escribes y salen los comandos que coinciden."""

from __future__ import annotations

from ..core import commands
from .gpu_draw import fill, strip, text
from .theme import EDGE, HOVER, TXT


def draw_search(S, sc):
    sr = S.search
    w, h = S.region.width, S.region.height
    bw, rh = 320 * sc, 26 * sc
    x0, y1 = (w - bw) / 2, h * 0.72
    res = commands.search(sr["q"])[:8]
    top = y1 + rh
    bot = y1 - rh * max(len(res), 1) - 6 * sc
    fill([(x0, bot), (x0 + bw, bot), (x0 + bw, top), (x0, top)], (0.07, 0.08, 0.11, 0.82))
    strip([(x0, bot, 0), (x0 + bw, bot, 0), (x0 + bw, top, 0), (x0, top, 0), (x0, bot, 0)], (*EDGE, 1.0), 1.4)
    text(x0 + 10 * sc, y1 + 7 * sc, "Search: " + sr["q"] + "|", 14 * sc, TXT)
    for i, (cid, label) in enumerate(res):
        y = y1 - rh * (i + 1) + 6 * sc
        if i == min(sr["i"], len(res) - 1):
            fill([(x0 + 2, y - 6 * sc), (x0 + bw - 2, y - 6 * sc), (x0 + bw - 2, y + rh - 6 * sc), (x0 + 2, y + rh - 6 * sc)], (*HOVER, 0.7))
        text(x0 + 12 * sc, y + 3 * sc, label, 13 * sc, TXT)
    if not res:
        text(x0 + 12 * sc, y1 - rh + 9 * sc, "No tool matches", 13 * sc, TXT)
    text(x0 + 10 * sc, bot - 16 * sc, "Enter: use   Up/Down: choose   Esc: close", 11 * sc, (0.7, 0.72, 0.78, 1.0))
