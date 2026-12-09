# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""OPERATORS: los botones de Blender (clases) que arrancan el sketch y ejecutan acciones."""

from __future__ import annotations

from .sketch_operator import ARCH_OT_sketch
from .tool_operator import ARCH_OT_tool
from .plane_operator import ARCH_OT_set_plane
from .action_operator import ARCH_OT_action
from .resolution_operator import ARCH_OT_apply_resolution
from .key_placeholder import ARCH_OT_dim_field
from .command_placeholder import ARCH_OT_command

classes = (ARCH_OT_sketch, ARCH_OT_tool, ARCH_OT_set_plane, ARCH_OT_action,
           ARCH_OT_apply_resolution, ARCH_OT_dim_field, ARCH_OT_command)
