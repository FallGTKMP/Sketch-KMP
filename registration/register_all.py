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
    from ..press_solid.props import KMP_Solid
    bpy.types.Object.kmp_solid = bpy.props.PointerProperty(type=KMP_Solid)
    bpy.types.VIEW3D_MT_editor_menus.append(header_button)
    register_keymap()
    from ..ui import mode_menu
    mode_menu.load_icons()
    try:                                                           # tema guardado en las preferencias
        from ..properties.preferences import ARCH_Preferences
        from ..ui import theme
        prefs = bpy.context.preferences.addons[ARCH_Preferences.bl_idname].preferences
        theme.apply(prefs.theme)
        from ..ui import anim
        anim.ENABLED[0] = bool(getattr(prefs, "ui_animations", True))
        from ..ui import live_icons
        live_icons.STYLE[0] = getattr(prefs, "icon_style", "FUSION")
        live_icons.CONS_SEL[0] = tuple(getattr(prefs, "cons_highlight", (0.80, 0.22, 0.22)))
        from .. import i18n
        i18n.set_language(getattr(prefs, "language", "EN"))
    except Exception:
        pass


def unregister():
    """Deshace todo lo que hizo register()."""
    ui.remove()
    try:
        from ..ui import icon_images
        icon_images.clear()
    except Exception:
        pass
    session.end()
    unregister_keymap()
    try:
        from ..ui import mode_menu
        mode_menu.free_icons()
    except Exception:
        pass
    try:
        bpy.types.VIEW3D_MT_editor_menus.remove(header_button)
    except Exception:
        pass
    if hasattr(bpy.types.Object, "kmp_cut"):
        del bpy.types.Object.kmp_cut
    if hasattr(bpy.types.Object, "kmp_solid"):
        del bpy.types.Object.kmp_solid
    if hasattr(bpy.types.WindowManager, C.PROP):
        delattr(bpy.types.WindowManager, C.PROP)
    for cls in reversed(ALL_CLASSES):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
