# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Atajo reasignable de las medidas (Tab)."""

from __future__ import annotations

import bpy

from ..core import commands
from ..core import constants as C


_keymaps = []
_global = []


def register_keymap():
    """Crea el atajo en el keymap del addon (se puede cambiar en Preferencias)."""
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc:
        km = kc.keymaps.new(name=C.KEYMAP_NAME, space_type='VIEW_3D')
        _keymaps.append((km, km.keymap_items.new(C.KEY_OP, C.DEFAULT_DIM_KEY, 'PRESS')))
        for cid, _label in commands.all_commands():       # todos vacíos, salvo los que ya tenían tecla
            typ, ctrl, shift, alt = commands.DEFAULTS.get(cid, ('NONE', False, False, False))
            kmi = km.keymap_items.new(C.CMD_OP, typ, 'PRESS', ctrl=ctrl, shift=shift, alt=alt)
            kmi.properties.cmd = cid
            _keymaps.append((km, kmi))
        # Fuera del sketch: el mismo atajo (Ctrl+Y por defecto, el del comando MODE_MENU) abre el pie de tipos de sketch
        typ, ctrl, shift, alt = commands.DEFAULTS["MODE_MENU"]
        km3 = kc.keymaps.new(name="3D View", space_type='VIEW_3D')
        k3 = km3.keymap_items.new("wm.call_menu_pie", typ, 'PRESS', ctrl=ctrl, shift=shift, alt=alt)
        k3.properties.name = "ARCH_MT_pie_type"                 # pie nativo: Discrete / Continuous
        _global.append((km3, k3))


def unregister_keymap():
    """Quita el atajo."""
    for km, kmi in _keymaps:
        try:
            km.keymap_items.remove(kmi)
        except Exception:
            pass
    _keymaps.clear()
    for km, kmi in _global:
        try:
            km.keymap_items.remove(kmi)
        except Exception:
            pass
    _global.clear()
