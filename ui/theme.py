# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Colores del addon. Cambia aquí el aspecto.
Superficies oscuras con tinte azulado en 3 niveles (fondo < ficha < ficha elevada), acento naranja Blender y violeta neón
solo para las herramientas de dibujo (Line ... Point)."""

from __future__ import annotations


# --- Temas ---------------------------------------------------------------------------------------------------
# Cada tema: (nombre, panel, ficha, acento (ficha activa), acento suave (ficha bajo el ratón), borde, texto, texto apagado).
# Paletas propias, todas oscuras, con nombres naturales. Los colores del tema se cambian EN SITIO (listas), así que los módulos
# que ya los importaron ven el cambio al instante.
THEMES = {
    "KMP": ("KMP (default)", (0.095, 0.100, 0.112), (0.150, 0.157, 0.175), (0.69, 0.38, 0.14), (0.50, 0.28, 0.11), (0.200, 0.210, 0.232), (0.93, 0.93, 0.95), (0.56, 0.57, 0.62)),
    "VIOLET_NIGHT": ("Violet Night", (0.157, 0.165, 0.212), (0.204, 0.216, 0.275), (0.45, 0.33, 0.72), (0.33, 0.26, 0.52), (0.267, 0.278, 0.353), (0.97, 0.97, 0.95), (0.38, 0.45, 0.64)),
    "MAGENTA_DUSK": ("Magenta Dusk", (0.153, 0.157, 0.133), (0.243, 0.239, 0.196), (0.72, 0.15, 0.38), (0.50, 0.12, 0.28), (0.286, 0.282, 0.243), (0.97, 0.97, 0.95), (0.46, 0.44, 0.37)),
    "GLACIER": ("Glacier", (0.180, 0.204, 0.251), (0.231, 0.259, 0.322), (0.369, 0.506, 0.675), (0.29, 0.40, 0.54), (0.298, 0.337, 0.416), (0.925, 0.937, 0.957), (0.60, 0.66, 0.76)),
    "RUST": ("Rust", (0.157, 0.157, 0.157), (0.235, 0.220, 0.212), (0.84, 0.365, 0.055), (0.62, 0.29, 0.05), (0.314, 0.286, 0.271), (0.922, 0.859, 0.698), (0.66, 0.60, 0.52)),
    "OCEAN_SLATE": ("Ocean Slate", (0.157, 0.173, 0.204), (0.208, 0.231, 0.271), (0.25, 0.47, 0.71), (0.19, 0.34, 0.52), (0.243, 0.267, 0.318), (0.82, 0.85, 0.90), (0.36, 0.39, 0.44)),
    "MIDNIGHT": ("Midnight Blue", (0.102, 0.106, 0.149), (0.141, 0.157, 0.231), (0.24, 0.35, 0.63), (0.18, 0.26, 0.47), (0.231, 0.259, 0.380), (0.753, 0.792, 0.961), (0.34, 0.37, 0.54)),
    "LILAC": ("Lilac Mocha", (0.118, 0.118, 0.180), (0.192, 0.196, 0.267), (0.50, 0.38, 0.78), (0.37, 0.29, 0.58), (0.271, 0.278, 0.353), (0.804, 0.839, 0.957), (0.42, 0.44, 0.53)),
    "DEEP_TEAL": ("Deep Teal", (0.0, 0.169, 0.212), (0.027, 0.212, 0.259), (0.10, 0.45, 0.72), (0.08, 0.34, 0.54), (0.345, 0.431, 0.459), (0.93, 0.91, 0.84), (0.58, 0.63, 0.63)),
    "NEON_PLUM": ("Neon Plum", (0.149, 0.137, 0.208), (0.204, 0.161, 0.310), (0.74, 0.20, 0.62), (0.52, 0.15, 0.44), (0.286, 0.329, 0.584), (0.96, 0.93, 1.0), (0.52, 0.55, 0.74)),
}
THEME_ITEMS = [(k, v[0], "") for k, v in THEMES.items()]

BG, EDGE = [0.14, 0.145, 0.16], [0.30, 0.31, 0.34]
ORANGE = [0.69, 0.38, 0.14]                                      # acento del tema (nombre histórico)
VIOLET = (0.72, 0.40, 0.95)
HOVER, ACT = ORANGE, ORANGE
NEON = ORANGE
TXT, DIMC = [0.93, 0.93, 0.95, 1.0], [0.58, 0.59, 0.64, 1.0]
PANEL_TOP, PANEL_BOT = [0.175, 0.185, 0.205, 0.97], [0.175, 0.185, 0.205, 0.97]
TILE_TOP, TILE_BOT = [0.225, 0.235, 0.26, 1.0], [0.225, 0.235, 0.26, 1.0]
ACT_TOP, ACT_BOT = [0.69, 0.38, 0.14, 1.0], [0.69, 0.38, 0.14, 1.0]
HOVER_FILL = [0.56, 0.31, 0.12, 1.0]
TILE, TILE_HI, TILE_EDGE = TILE_BOT, TILE_TOP, [0.27, 0.28, 0.31, 0.0]
ICON = [0.93, 0.94, 0.96, 1.0]
ICON_ACCENT = ORANGE

INK, FREE, SELC, PREV = (0.95, 0.95, 0.98, 1.0), (1.0, 0.25, 0.22, 1.0), (1.0, 0.72, 0.18, 1.0), (0.35, 0.72, 1.0, 1.0)
GREEN, RED = (0.30, 0.85, 0.45, 1.0), (0.95, 0.35, 0.32, 1.0)
DRAW_TOOLS = ("LINE", "RECTANGLE", "CIRCLE", "ARC", "SLOT", "POLYGON", "SPLINE", "POINT")


def _set(lst, vals):
    lst[:] = list(vals)


CURRENT = ["KMP"]


def apply(name):
    """Pone el tema elegido (cambia los colores en sitio). Si el nombre no existe usa el de Blender."""
    CURRENT[0] = name if name in THEMES else "KMP"
    _lab, panel, tile, acc, soft, edge, txt, dim = THEMES.get(name) or THEMES["KMP"]
    _set(BG, [c * 0.8 for c in panel])
    _set(EDGE, edge)
    _set(ORANGE, acc)
    _set(TXT, (*txt, 1.0))
    _set(DIMC, (*dim, 1.0))
    _set(PANEL_TOP, (*panel, 0.97))
    _set(PANEL_BOT, (*panel, 0.97))
    _set(TILE_TOP, (*tile, 1.0))
    _set(TILE_BOT, (*tile, 1.0))
    _set(ACT_TOP, (*acc, 1.0))
    _set(ACT_BOT, (*acc, 1.0))
    _set(HOVER_FILL, (*soft, 1.0))
    _set(ICON, (*txt, 1.0))


def accent_of(tid):
    """Color de acento de un botón: el acento del tema."""
    return ORANGE
