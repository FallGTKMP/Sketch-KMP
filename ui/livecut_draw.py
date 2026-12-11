# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Cuadro de la profundidad del corte vivo: junto al cursor, con el valor y lo que vas escribiendo."""

from __future__ import annotations

import bpy

from .gpu_draw import box, text
from .theme import EDGE, TXT


def draw_livecut_box(S, sc):
    ob = bpy.data.objects.get(S.livecut["ob"])
    if ob is None:
        return
    from ..live_cut.props import props_of
    d = props_of(ob).depth
    typing = S.livecut["buf"]
    if S.livecut.get("solid"):
        label = "Distance" + (" (flipped)" if d > 0 else "")
    else:
        label = "Depth" + (" (out)" if d < 0 else "")
    val = (typing + "|") if typing else S.fmt(abs(d))
    x, y = S.mouse[0] + 22 * sc, S.mouse[1] - 40 * sc
    w, h = 190 * sc, 30 * sc
    box((x, y, x + w, y + h), (0.07, 0.08, 0.11, 0.88), (1.0, 0.6, 0.15, 1.0) if typing else (*EDGE, 1.0), 4 * sc)
    text(x + 10 * sc, y + 9 * sc, "%s: %s" % (label, val), 14 * sc, TXT)
    text(x, y - 16 * sc, "type a number + Enter for an exact value", 11 * sc, (0.7, 0.72, 0.78, 1.0))
