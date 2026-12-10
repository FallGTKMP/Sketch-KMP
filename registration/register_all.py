# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""register() y unregister(): lo único que Blender llama al activar o desactivar el addon."""

from __future__ import annotations

import bpy

from ..properties.settings import ARCH_Settings
from .classes import ALL_CLASSES
from .keymap import register_keymap, unregister_keymap
from ..ui.header_button import header_button
from .. import ui
from ..core import constants as C
from ..core import session


def register():
    """Registra clases, propiedades, el botón de la cabecera y el atajo."""
    for cls in ALL_CLASSES:
        bpy.utils.register_class(cls)
    setattr(bpy.types.WindowManager, C.PROP, bpy.props.PointerProperty(type=ARCH_Settings))
    from ..live_cut.props import KMP_Cut
    bpy.types.Object.kmp_cut = bpy.props.PointerProperty(type=KMP_Cut)
    bpy.types.VIEW3D_MT_editor_menus.append(header_button)
    register_keymap()
    from .. import i18n
    i18n.register()                                                # traducciones (sistema de Blender)
    try:                                                           # tema guardado en las preferencias
        from ..properties.preferences import ARCH_Preferences
        from ..ui import theme
        prefs = bpy.context.preferences.addons[ARCH_Preferences.bl_idname].preferences
        theme.apply(prefs.theme)
    except Exception:
        pass


def unregister():
    """Deshace todo lo que hizo register()."""
    try:
        from ..ui import native
        if session.S is not None:
            native.on_end(session.S, bpy.context)
    except Exception:
        pass
    ui.remove()
    session.end()
    unregister_keymap()
    try:
        from .. import i18n
        i18n.unregister()
    except Exception:
        pass
    try:
        bpy.types.VIEW3D_MT_editor_menus.remove(header_button)
    except Exception:
        pass
    if hasattr(bpy.types.Object, "kmp_cut"):
        del bpy.types.Object.kmp_cut
    if hasattr(bpy.types.WindowManager, C.PROP):
        delattr(bpy.types.WindowManager, C.PROP)
    for cls in reversed(ALL_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
