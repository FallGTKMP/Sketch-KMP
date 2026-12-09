# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""PROPERTIES: ajustes y valores del addon (los que ves en la barra lateral y en Preferencias)."""

from __future__ import annotations

from .dimensions import ARCH_Dim
from .settings import ARCH_Settings
from .preferences import ARCH_Preferences

classes = (ARCH_Dim, ARCH_Settings, ARCH_Preferences)
