# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Extensión del sólido (ventana 'Press solid' y cuadro Edit Press Solid). Puro Python, sin Blender.

  ONE  un lado: del plano del sketch hasta la distancia
  SYM  simétrico: la distancia total repartida mitad a cada lado del plano
  TWO  dos lados: la distancia a un lado y otra distancia propia al otro"""

from __future__ import annotations

MODES = ("ONE", "SYM", "TWO")

INFO = {
    "ONE": ("One side", "From the sketch plane to the distance", "SOLID_ONE"),
    "SYM": ("Symmetric", "Half the distance to each side of the plane", "SOLID_SYM"),
    "TWO": ("Two sides", "A distance to each side, each its own", "SOLID_TWO"),
}

CARD_DESC = {"ONE": "Out from the sketch", "SYM": "Same to both sides", "TWO": "Own distance each side"}


def buttons():
    """[(id, texto)] de los botones de la ventana Press solid."""
    return [(m, INFO[m][0]) for m in MODES]


def extents(mode, depth, depth2):
    """(front, back): 'front' con signo (como la profundidad de un corte: > 0 hacia -Z del plano) y 'back' = cuánto sale
    hacia el lado contrario (>= 0)."""
    if mode == "SYM":
        return depth / 2.0, abs(depth) / 2.0
    if mode == "TWO":
        return depth, max(depth2, 0.0)
    return depth, 0.0
