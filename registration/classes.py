# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Lista ordenada de TODAS las clases de Blender que se registran."""

from __future__ import annotations


from ..properties import classes as property_classes
from ..tools.operators import classes as operator_classes
from ..ui.panels import classes as panel_classes
from ..live_cut import classes as live_classes, late_classes as live_late
from ..ui.native import classes as native_classes

# El orden importa: primero propiedades, luego operadores y al final los paneles.
ALL_CLASSES = tuple(property_classes) + tuple(live_classes[:1]) + tuple(operator_classes) + tuple(live_classes[1:]) + tuple(native_classes) + tuple(panel_classes) + tuple(live_late)
