# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""El botón 'Sketch KMP' de la cabecera del viewport y, con un sketch abierto, el menú Sketch."""

from __future__ import annotations

from ..core import session


def header_button(self, context):
    """Botón 'Sketch KMP' de la cabecera del viewport."""
    if context.space_data.type != 'VIEW_3D':
        return
    self.layout.operator("architect.sketch", text="Sketch KMP", icon='GREASEPENCIL',
                         depress=session.S is not None)
    if session.S is not None:                     # con un sketch abierto: el menú Sketch (también lo encuentra F3)
        self.layout.menu("ARCH_MT_sketch")
