# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""La tecla para recorrer las medidas (Tab por defecto, se reasigna en Preferencias)."""

from __future__ import annotations

import bpy

from ..core import constants


def dim_key_item(context=None):
    """Elemento del keymap que define la tecla de los campos numéricos (la versión del usuario si existe)."""
    wm = (context or bpy.context).window_manager
    for kc in (wm.keyconfigs.user, wm.keyconfigs.addon):
        km = kc.keymaps.get(constants.KEYMAP_NAME) if kc else None
        if km:
            for kmi in km.keymap_items:
                if kmi.idname == constants.KEY_OP:
                    return kmi
    return None


def is_dim_key(event, context=None):
    """¿Esta tecla es la de las medidas?"""
    kmi = dim_key_item(context)
    typ, val = (kmi.type, kmi.value) if kmi else (constants.DEFAULT_DIM_KEY, 'PRESS')
    if event.value != val:
        return False
    same = {'LEFT_CTRL': {'LEFT_CTRL', 'RIGHT_CTRL'}, 'RIGHT_CTRL': {'LEFT_CTRL', 'RIGHT_CTRL'},
            'LEFT_ALT': {'LEFT_ALT', 'RIGHT_ALT'}, 'RIGHT_ALT': {'LEFT_ALT', 'RIGHT_ALT'},
            'LEFT_SHIFT': {'LEFT_SHIFT', 'RIGHT_SHIFT'}, 'RIGHT_SHIFT': {'LEFT_SHIFT', 'RIGHT_SHIFT'}}
    return event.type in same.get(typ, {typ})


_FAMILY = {'LEFT_CTRL': 'ctrl', 'RIGHT_CTRL': 'ctrl', 'OSKEY': 'ctrl', 'LEFT_SHIFT': 'shift', 'RIGHT_SHIFT': 'shift',
           'LEFT_ALT': 'alt', 'RIGHT_ALT': 'alt'}


def _same_key(kmi_type, ev_type):
    """¿Son la misma tecla? (Ctrl izquierdo y derecho cuentan como la misma, igual Shift y Alt.)"""
    a, b = _FAMILY.get(kmi_type), _FAMILY.get(ev_type)
    return kmi_type == ev_type or (a is not None and a == b)


def modifier_command(event, context=None):
    """Comando que va en una tecla modificadora sola (por defecto Ctrl = menú de tipos de sketch), o None.
    Se usa al SOLTAR la tecla si no se pulsó nada más mientras estaba abajo (así Ctrl+Z, Ctrl+clic... no lo disparan)."""
    from ..core import commands
    fam = _FAMILY.get(event.type)
    if fam is None:
        return None

    def flags_ok(ctrl, shift, alt):
        return ((fam == 'ctrl' or bool(ctrl) == bool(event.ctrl or event.oskey)) and (fam == 'shift' or bool(shift) == bool(event.shift))
                and (fam == 'alt' or bool(alt) == bool(event.alt)))
    try:
        wm = (context or bpy.context).window_manager
        seen = False
        for kc in (wm.keyconfigs.user, wm.keyconfigs.addon):
            km = kc.keymaps.get(constants.KEYMAP_NAME) if kc else None
            if not km:
                continue
            for kmi in km.keymap_items:
                if kmi.idname != constants.CMD_OP:
                    continue
                seen = True
                if kmi.active and _same_key(kmi.type, event.type) and flags_ok(kmi.ctrl or kmi.oskey, kmi.shift, kmi.alt):
                    return kmi.properties.cmd
            if seen:
                return None
    except Exception:
        pass
    for cid, spec in commands.DEFAULTS.items():
        if _same_key(spec[0], event.type) and flags_ok(*spec[1:]):
            return cid
    return None


def command_for(event, context=None):
    """Id del comando cuya tecla es la del evento, o None. Si el keymap no existe se usan los atajos por defecto."""
    from ..core import commands
    if event.value != 'PRESS' or event.type in _FAMILY:
        return None
    typ = event.type
    try:
        wm = (context or bpy.context).window_manager
        seen = False
        for kc in (wm.keyconfigs.user, wm.keyconfigs.addon):
            km = kc.keymaps.get(constants.KEYMAP_NAME) if kc else None
            if not km:
                continue
            for kmi in km.keymap_items:
                if kmi.idname != constants.CMD_OP:
                    continue
                seen = True
                if kmi.active and kmi.type == typ and bool(kmi.ctrl or kmi.oskey) == bool(event.ctrl or event.oskey) \
                        and bool(kmi.shift) == bool(event.shift) and bool(kmi.alt) == bool(event.alt):
                    return kmi.properties.cmd
            if seen:
                return None
    except Exception:
        pass
    for cid, spec in commands.DEFAULTS.items():
        if commands.matches(spec, typ, event.ctrl or event.oskey, event.shift, event.alt):
            return cid
    return None
