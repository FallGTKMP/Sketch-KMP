# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Sectores del menú circular (anillo): qué entradas hay y cuál queda bajo el ratón."""

from __future__ import annotations

import math

from ...core import constants as C
from ...core import modes


def pie_entries(S):
    """Entradas del anillo en sentido horario desde arriba: [(id, texto, descripción)].
    Con el apartado Sketch Mode abierto el anillo muestra solo los modos del sketch."""
    sub = S.pie.get("sub") if S is not None and S.pie else None
    if sub and sub.startswith("TOOLS:"):
        tool = sub[6:]
        return [("SUB:%s:%s" % (tool, sid), name, desc) for sid, name, desc in C.SUBTOOLS.get(tool, ())]
    if sub == "SELECT":
        return [(pid, label, C.PIE_SELECT_DESC.get(pid, "")) for pid, label in C.PIE_SELECT]
    if sub == "PLANE":
        return [("PLANE:" + ax, name, desc) for ax, name, desc in C.PLANE_RING]
    if sub == "THEME":
        from .. import theme
        return [("THEME:" + k, v[0], "Click to apply") for k, v in theme.THEMES.items()]
    if sub:
        return [("MODE:" + m, modes.INFO[m][0], modes.INFO[m][1]) for m in modes.ORDER]
    return [(pid, label, C.PIE_DESC.get(pid, "")) for pid, label in C.PIE]


def pie_sector(dx, dy, sc, n=None):
    """Sector (0 arriba, sentido horario) del desplazamiento desde el centro, o None dentro de la zona muerta."""
    n = n or len(C.PIE)
    if math.hypot(dx, dy) < C.PIE_DEAD * sc:
        return None
    step = 360.0 / n
    ang = math.degrees(math.atan2(dx, dy)) % 360.0
    return int((ang + step / 2) // step) % n
