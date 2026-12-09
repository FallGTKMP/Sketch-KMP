# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""El despachador de eventos: decide qué hace cada tecla y cada clic (y bloquea las teclas peligrosas)."""

from __future__ import annotations

import time

from .dialogs import dialog_event
from .pie_menu import open_pie, open_tool_ring, pie_event
from ...live_cut.drag import live_event
from .commands import run as run_command, search_event
from .plane_pick import confirm_edges, confirm_multi, spin_plane, undo_multi, undo_pick
from .pointer import on_mouse_move
from .ribbon_buttons import mouse_press, mouse_release
from .screen_zones import over_ui, over_viewcube, toggle_sidebar
from .select_drag import delete_selected, escape
from .spline_action import drawing as spline_drawing, finish_drawing as finish_spline
from .session_flow import end_session
from .modify_action import pbox_ok
from .typed_fields import field_event, next_field
from ...core import constants as C
from ...core import session
from ...properties import settings


NAV_EVENTS = {'MIDDLEMOUSE', 'WHEELUPMOUSE', 'WHEELDOWNMOUSE', 'WHEELINMOUSE', 'WHEELOUTMOUSE',
        'TRACKPADPAN', 'TRACKPADZOOM', 'MOUSEROTATE', 'NDOF_MOTION'}
MOUSE_EVENTS = {'LEFTMOUSE', 'RIGHTMOUSE', 'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'} | NAV_EVENTS
MODIFIER_KEYS = {'LEFT_CTRL', 'RIGHT_CTRL', 'LEFT_SHIFT', 'RIGHT_SHIFT', 'LEFT_ALT', 'RIGHT_ALT', 'OSKEY', 'HOME', 'NONE'}


def handle_event(op, context, event):
    """Recibe CADA evento de teclado y ratón mientras el sketch está abierto y decide qué hacer. Bloquea las teclas peligrosas."""
    S = session.S
    if S is None:
        return {'CANCELLED'}
    try:
        S.area.type
    except ReferenceError:
        return end_session(context)
    if event.type == 'TIMER':
        kh = getattr(S, "key_hold", None)
        if kh and not kh["ring"] and time.time() - kh["t"] >= C.LONG_PRESS and not (S.pie or S.dialog or S.search):
            open_tool_ring(S, kh["cid"])                      # tecla mantenida: anillo con sus variantes
            kh["ring"] = True
        if (S.press_btn and S.press_btn["kind"] == "tool" and S.press_btn["id"] in C.SUBTOOLS and not S.drop
                and time.time() - S.press_t >= C.LONG_PRESS):
            S.drop, S.just_opened = S.press_btn["id"], True
            S.area.tag_redraw()
        from ...ui import anim
        if anim.busy():                     # algo de la interfaz se está animando: otro fotograma
            S.area.tag_redraw()
        sig = S.ui_signature()
        if sig != S.ui_sig:                 # barra lateral abierta/cerrada/redimensionada: recolocar cinta y cubo
            S.ui_sig = sig
            S.area.tag_redraw()
        return {'PASS_THROUGH'}
    mx, my = event.mouse_x - S.region.x, event.mouse_y - S.region.y
    m = (mx, my)
    inside = (0 <= mx < S.region.width and 0 <= my < S.region.height
              and not over_ui(S, event.mouse_x, event.mouse_y))
    busy = S.field is not None or S.dialog or S.pie
    if (event.type in ('WHEELUPMOUSE', 'WHEELDOWNMOUSE') and event.shift and inside and S.stage == 'PLANE'
            and S.pick_mode in ('EDGE', 'VERT')):           # Shift + rueda: otra solución del plano
        spin_plane(S, 1 if event.type == 'WHEELUPMOUSE' else -1)
        return {'RUNNING_MODAL'}
    if event.value == 'PRESS' and event.type in NAV_EVENTS:
        S.mod_tap = None
    if event.type in NAV_EVENTS or (event.type.startswith('NUMPAD_') and S.field is None):
        return {'PASS_THROUGH'}
    if S.livecut:                                           # eligiendo hasta dónde corta
        return live_event(op, context, S, event, m, inside)
    if event.type == 'MOUSEMOVE':
        if inside:
            on_mouse_move(S, m)
        return {'PASS_THROUGH'}
    value = 'PRESS' if event.value == 'DOUBLE_CLICK' else event.value
    kh = getattr(S, "key_hold", None)
    if kh and event.type == kh["type"]:                     # la tecla de una herramienta con variantes (L, R, C, A, S, P, W, D...)
        if value == 'RELEASE':
            S.key_hold = None
            if not kh["ring"]:
                run_command(S, kh["cid"])                   # toque corto: la herramienta, como siempre
            elif S.pie and S.pie.get("sector") is not None:
                from ...ui import layout
                from .pie_menu import pie_action
                pid = layout.pie_entries(S)[S.pie["sector"]][0]
                S.pie = None
                pie_action(S, pid)                          # se soltó encima de una variante: queda elegida
            S.area.tag_redraw()
        return {'RUNNING_MODAL'}                            # las repeticiones de la tecla mantenida se ignoran
    in_area = (S.area.x <= event.mouse_x < S.area.x + S.area.width
               and S.area.y <= event.mouse_y < S.area.y + S.area.height)
    if value == 'PRESS' and event.type not in MODIFIER_KEYS:
        S.mod_tap = None                                    # se pulsó otra cosa con el modificador abajo: ya no es un toque solo
    if event.type in MODIFIER_KEYS and in_area and S.stage == 'DRAW' and not (S.pie or S.dialog or S.search or S.field is not None):
        cid = settings.modifier_command(event)
        if cid and value == 'PRESS':
            S.mod_tap = event.type
        elif cid and value == 'RELEASE' and getattr(S, "mod_tap", None) == event.type:
            S.mod_tap = None
            run_command(S, cid)                             # Ctrl (u otra tecla modificadora) pulsado y soltado solo
            return {'RUNNING_MODAL'}
    if event.type == 'TAB' and in_area:                 # Tab nunca cambia de modo con un sketch abierto
        if value == 'PRESS' and settings.is_dim_key(event) and S.stage == 'DRAW' and not (S.pie or S.dialog):
            next_field(S)
        S.area.tag_redraw()
        return {'RUNNING_MODAL'}
    if S.search and event.type not in MOUSE_EVENTS and in_area:
        return search_event(S, event, value)
    if (value == 'PRESS' and in_area and S.stage == 'DRAW' and not (S.pie or S.dialog or S.field is not None)
            and event.type not in MOUSE_EVENTS and event.type not in MODIFIER_KEYS):
        cid = settings.command_for(event)
        if cid and cid in C.SUBTOOLS and C.RING_ON_HOLD:      # se decide al soltar: toque = herramienta, mantener = anillo
            S.key_hold = {"cid": cid, "type": event.type, "t": time.time(), "ring": False}
            return {'RUNNING_MODAL'}
        if cid:
            run_command(S, cid)
            return {'RUNNING_MODAL'}
    if (event.type == 'N' and inside and S.field is None and not (S.pie or S.dialog)
            and not (event.ctrl or event.alt or event.shift or event.oskey)):
        if value == 'PRESS':
            toggle_sidebar(S)
        return {'RUNNING_MODAL'}
    if event.type == 'Z' and (event.ctrl or event.oskey) and in_area:
        return {'RUNNING_MODAL'}
    if event.type in MOUSE_EVENTS:
        if not inside or (over_viewcube(S, mx, my) and not busy):
            return {'PASS_THROUGH'}
    elif not (inside or busy):
        return {'PASS_THROUGH'}
    elif event.type in MODIFIER_KEYS or event.type.startswith('F') and event.type[1:].isdigit():
        if settings.is_dim_key(event) and S.stage == 'DRAW' and not (S.pie or S.dialog) and next_field(S):
            S.area.tag_redraw()
            return {'RUNNING_MODAL'}
        return {'PASS_THROUGH'}
    elif (event.ctrl or event.oskey) and event.type not in {'Z', 'Y'} and not busy:
        return {'PASS_THROUGH'}
    if S.pie:
        return pie_event(S, event, value)
    if S.dialog:
        return dialog_event(op, context, S, event, value, m)
    if S.field is not None and event.type not in MOUSE_EVENTS:
        return field_event(S, event, value)
    if event.type == 'LEFTMOUSE':
        if value == 'PRESS':
            return mouse_press(S, event, m)
        if value == 'RELEASE':
            return mouse_release(S, m)
        return {'RUNNING_MODAL'}
    if event.type == 'RIGHTMOUSE':
        if value == 'PRESS' and spline_drawing(S):
            finish_spline(S)                                  # una spline a medias: el clic derecho la termina
        elif value == 'PRESS' and S.stage == 'DRAW' and S.field is None:
            open_pie(S, m)
        elif value == 'PRESS' and S.stage == 'PLANE' and S.pick_mode == 'EDGE' and not S.rigid:
            confirm_edges(S)
        elif value == 'PRESS' and S.stage == 'PLANE' and S.pick_mode.startswith('MULTI'):
            confirm_multi(S)
        return {'RUNNING_MODAL'}
    if value != 'PRESS':
        return {'RUNNING_MODAL'}              # soltar teclas: se consumen para no filtrarlas al modo activo
    if S.stage == 'PLANE' and S.pick_mode.startswith('MULTI') and event.type in ('RET', 'NUMPAD_ENTER'):
        confirm_multi(S)
    elif S.stage == 'PLANE' and S.pick_mode.startswith('MULTI') and event.type == 'BACK_SPACE':
        undo_multi(S)
    elif S.stage == 'PLANE' and S.pick_mode.startswith('MULTI') and event.type == 'ESC' and S.mfaces:
        S.mfaces, S.msg = [], "Selection cleared"
    elif S.stage == 'PLANE' and S.pick_mode == 'EDGE' and not S.rigid and event.type in ('RET', 'NUMPAD_ENTER'):
        confirm_edges(S)
    elif S.stage == 'PLANE' and S.pick_mode == 'EDGE' and not S.rigid and event.type == 'BACK_SPACE':
        undo_pick(S)
    elif event.type == 'ESC' and S.stage == 'PLANE' and S.geo_sel:
        S.geo_sel = []
    elif event.type == 'ESC':
        escape(S)
    elif event.type in ('RET', 'NUMPAD_ENTER') and spline_drawing(S):
        finish_spline(S)
    elif event.type in ('RET', 'NUMPAD_ENTER') and S.stage == 'DRAW' and S.pbox and pbox_ok(S):
        pass
    # cualquier otra tecla se consume sin hacer nada
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}
