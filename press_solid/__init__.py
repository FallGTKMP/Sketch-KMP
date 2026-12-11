# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""PRESS SOLID: las formas cerradas del sketch se extruyen como un SÓLIDO propio, NO destructivo (igual que los booleanos
de live_cut/, pero en vez de cortar crea el objeto):
  - la distancia se elige moviendo el ratón (clic = confirmar, o escribe un número + Enter);
  - el sólido sigue a su sketch: Edit Sketch lo cambia y el sólido se rehace solo;
  - el cuadro 'Edit Press Solid' cambia la extensión (un lado, simétrico, dos lados), la distancia y los biseles
    (chamfer / fillet / arco en la arista del lado del sketch; chamfer / fillet en la del otro extremo);
  - 'Make Independent' lo deja como una malla normal cuando tú quieras.
Usa el mismo prisma que los cortadores (live_cut/prism.py) con los biseles hacia dentro."""

from __future__ import annotations

from .props import KMP_Solid
from .edit_modal import ARCH_OT_press_solid_edit
from .ops import ARCH_OT_press_solid_apply, ARCH_OT_press_solid_flip, ARCH_OT_press_solid_sketch_vis
from .panel import ARCH_PT_press_solid

classes = (KMP_Solid, ARCH_OT_press_solid_edit, ARCH_OT_press_solid_flip, ARCH_OT_press_solid_apply,
           ARCH_OT_press_solid_sketch_vis, ARCH_PT_press_solid)
