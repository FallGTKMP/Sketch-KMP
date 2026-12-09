# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""LAYOUT: dónde va cada botón y cada zona de clic (se usa tanto para dibujar como para detectar clics)."""

from __future__ import annotations

from .ribbon import build, hit, dropdown, inside  # noqa: F401
from .dialogs import dialog  # noqa: F401
from .pie import pie_entries, pie_sector  # noqa: F401
