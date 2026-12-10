# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Elecciones del sketch (finalizar, salir y cómo terminar): se eligen en un menú nativo (ui/native/menus.py)."""

from __future__ import annotations

from .finish_sketch import apply_to_mesh, create_object, finish
from .session_flow import end_session


def dialog_event(op, context, S, event, value, m):
    """Eventos con una elección pendiente cuyo menú se cerró sin elegir: un clic lo vuelve a mostrar, Esc vuelve atrás."""
    if event.type in ('LEFTMOUSE', 'RIGHTMOUSE') and value == 'PRESS':
        from ...ui import native
        native.reopen_dialog(S)
    elif event.type == 'ESC' and value == 'PRESS':
        if S.dialog in ('CUTS', 'CUTS_EDIT'):
            S.dialog = 'POST' if S.dialog == 'CUTS' else 'POSTMESH'      # vuelve a la ventana anterior
        else:
            if S.dialog in ('POST', 'POSTMESH'):
                S.stage = 'DRAW'
            S.dialog = None
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def dialog_action(op, context, S, bid):
    """Qué pasa al pulsar un botón de la ventana."""
    kind = S.dialog
    if kind == 'CANCEL':
        if bid == 'YES':
            return end_session(context)
        S.dialog = None
    elif kind == 'FINISH':
        S.dialog = None
        if bid == 'YES':
            return finish(op, context, S)
    elif kind in ('CUTS', 'CUTS_EDIT'):
        return cut_action(op, context, S, bid, kind == 'CUTS_EDIT')
    elif kind == 'POST' and bid == 'CUTS':
        S.dialog = 'CUTS'
    elif kind == 'POSTMESH' and bid == 'CUTS':
        S.dialog = 'CUTS_EDIT'
    elif kind == 'POST':
        return create_object(op, context, S, bid)
    elif kind == 'POSTMESH':
        return apply_to_mesh(op, context, S, bid)
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def cut_action(op, context, S, bid, edit):
    """Botón de la ventana Boolean modes: empieza un corte vivo (no destructivo). Un fallo nunca cierra el sketch."""
    import traceback
    from ...live_cut import create
    if bid == 'BACK':
        S.dialog = 'POSTMESH' if edit else 'POST'
        S.area.tag_redraw()
        return {'RUNNING_MODAL'}
    try:
        ok, msg = create.begin(context, S, bid, edit)
    except Exception:
        traceback.print_exc()
        ok, msg = False, "The cut failed (see the console). Nothing was closed: try another mode or Back"
    S.msg = msg
    if not ok:                                          # el aviso se ve (como los de Blender) y las opciones vuelven a salir
        try:
            op.report({'WARNING'}, msg)
        except Exception:
            pass
        S.dialog_shown = None
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}
