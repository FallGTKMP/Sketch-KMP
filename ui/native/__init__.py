# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Interfaz NATIVA de Blender para el sketch: herramientas en la barra T, pie menus, menús, opciones de herramienta,
barra de estado y cabecera. Sustituye a la cinta, los anillos y los cuadros que antes se dibujaban a mano.

    on_begin / on_end   al abrir y cerrar un sketch
    tick                en cada evento de la sesión (sincroniza barra, menús y textos)"""

from __future__ import annotations

from . import feedback, menus, ops, tool_settings, toolbar

classes = tuple(ops.classes) + tuple(menus.classes) + tuple(tool_settings.classes)


def on_begin(S, context):
    S.dialog_choice, S.dialog_shown, S.ring_tool = None, None, None
    try:
        toolbar.register(context)
        S.area.spaces.active.show_region_toolbar = True          # la barra T muestra las herramientas del sketch
        toolbar.sync(S, context)
    except Exception as ex:
        print("Sketch KMP: toolbar not ready:", ex)
    feedback.update(S, context)


def on_end(S, context):
    try:
        toolbar.unregister(context)
    except Exception as ex:
        print("Sketch KMP: toolbar cleanup:", ex)
    feedback.clear(S, context)


def tick(op, context, S):
    """Devuelve el resultado del modal si una elección cerró el sketch; si no, None (la sesión sigue)."""
    choice = getattr(S, "dialog_choice", None)
    if choice:
        S.dialog_choice = None
        from ...tools.actions.dialogs import dialog_action
        res = dialog_action(op, context, S, choice)
        from ...core import session
        if session.S is None:
            return res
        if res and 'RUNNING_MODAL' not in res:
            return res
    toolbar.sync(S, context)
    if S.dialog:
        if S.dialog != getattr(S, "dialog_shown", None):
            S.dialog_shown = S.dialog
            menus.call_menu(menus.MENU_DIALOG)
    else:
        S.dialog_shown = None
    feedback.update(S, context)
    return None


def reopen_dialog(S):
    """Vuelve a mostrar el menú de la elección pendiente (el usuario lo cerró sin elegir)."""
    S.dialog_shown = None
