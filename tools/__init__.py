# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""TOOLS: lo que hace cada herramienta al hacer clic (línea, círculo, arco, rectángulo...) y cómo termina el sketch."""

from __future__ import annotations

from ..core.tool_state import ToolState, track  # noqa: F401
from .state import NEEDED, SLOT_ARCS, SLOT_LINEAR, between_angle, fields, effective  # noqa: F401
from .state import _slot_arc_circle as slot_arc_circle  # noqa: F401
from .router import click, simulate  # noqa: F401
from .constraints import pick_for, apply_constraint, closed_loop  # noqa: F401
from .dimension import make_dimension  # noqa: F401
from .offset import distance_of as offset_distance  # noqa: F401
from .chamfer import chamfer_many, unchamfer  # noqa: F401
from .fillet import fillet, fillet_many, unfillet, corner_near, chain_corners  # noqa: F401
from . import xform, pattern  # noqa: F401
from .mirror import link_pairs, mirror_group, set_sync, toggle_sync  # noqa: F401
