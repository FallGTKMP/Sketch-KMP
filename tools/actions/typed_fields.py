# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Campos que se teclean (Tab): longitud, ángulo, radio, barrido y valor de dimensiones."""

from __future__ import annotations

import math

from .click_tools import draw_click
from ... import tools
from ...core import session
from ...core import constants as C
from ...properties import settings


def next_field(S):
    """Tab: pasa al siguiente campo que se puede teclear."""
    if S.edit_dim is not None or S.edit_seg:
        return False
    names = tools.fields(S.cur_tool(), S.ts) if S.tool not in session.NO_TOOL_PREVIEW else []
    if not names:
        return False
    if S.field is not None:
        store_typed(S, names[S.field % len(names)])
    S.field = 0 if S.field is None else (S.field + 1) % len(names)
    S.buf = ""
    return True


def parse_value(S, name, text):
    """Convierte el texto escrito en un número (con unidades)."""
    text = text.strip()
    if not text:
        return None
    if name == "factor":
        try:
            v = float(text.replace(",", "."))
            return abs(v) if v else None
        except ValueError:
            return None
    if name in ("angle", "sweep"):
        try:
            return math.radians(float(text.replace(",", ".")))
        except ValueError:
            return None
    return S.parse(text)


def store_typed(S, name):
    """Guarda el valor escrito del campo actual."""
    v = parse_value(S, name, S.buf)
    if v is not None:
        S.typed[name] = v
    elif S.buf.strip():
        S.msg = "Could not read '%s'" % S.buf


def field_event(S, event, value):
    """Teclas mientras se escribe en un campo."""
    if value != 'PRESS':
        return {'RUNNING_MODAL'}
    t = event.type
    if t == 'ESC':
        S.field, S.buf, S.edit_dim, S.edit_seg = None, "", None, False
        if S.pbox:
            S.pbox["edit"] = False
    elif t in {'RET', 'NUMPAD_ENTER'}:
        commit_field(S)
    elif t == 'BACK_SPACE':
        S.buf = S.buf[:-1]
        if S.pbox:
            S.pbox["fresh"] = False
    elif settings.is_dim_key(event):
        next_field(S)
    elif S.edit_dim is not None and _dim_letter(S, event):
        pass
    elif event.unicode and len(event.unicode) == 1 and event.unicode.isprintable():
        if S.pbox and S.pbox.get("fresh") and S.pbox.get("edit"):
            S.buf = ""                                  # el valor que se mostraba está "seleccionado": la primera tecla lo reemplaza
        if S.pbox:
            S.pbox["fresh"] = False
        S.buf += event.unicode
    S.area.tag_redraw()
    return {'RUNNING_MODAL'}


def _dim_letter(S, event):
    """D / R / L mientras se escribe una cota de curva: cambia el tipo de valor (diámetro, radio, largo)."""
    from ...core import dim_mode
    ch = (event.unicode or "").lower()
    if ch not in dim_mode.KEYS or S.edit_dim >= len(S.sketch.cons):
        return False
    c = S.sketch.cons[S.edit_dim]
    if dim_mode.KEYS[ch] not in dim_mode.letters(c):
        return False
    if dim_mode.switch(c, dim_mode.KEYS[ch]):
        S.msg = "Value type: %s" % {"D": "Diameter", "R": "Radius", "L": "Length"}[dim_mode.KEYS[ch]]
    S.buf = ""
    return True


def commit_field(S):
    """Enter: aplica el valor escrito."""
    if S.pbox and S.pbox.get("edit"):
        from .modify_action import commit_radius
        commit_radius(S)
        return
    if S.edit_seg:
        S.edit_seg, S.field = False, None
        try:
            eid = next(iter(S.sel), None)
            idx = getattr(S, "seg_curve", None)
            if eid in S.sketch.ents and S.sketch.ents[eid]["t"] == "S" and idx is not None:
                S.set_span_segments(eid, idx, int(float(S.buf)))        # una curva de la spline
            else:
                S.set_segments(int(float(S.buf)))
            settings.sync_segments(S)
        except ValueError:
            S.msg = "Segments must be a number"
        S.buf = ""
        return
    if S.edit_dim is not None:
        idx = S.edit_dim
        kind = S.sketch.cons[idx]["k"] if idx < len(S.sketch.cons) else "LENGTH"
        v = parse_value(S, "angle" if kind in C.ANGLE_KINDS else "len", S.buf)
        S.edit_dim, S.field = None, None
        if v is not None:
            if idx < len(S.sketch.cons) and S.sketch.cons[idx]["k"] in ("RADIUS", "DIAMETER", "ELLIPSE_A", "ELLIPSE_B", "SPLINE_LEN"):
                from ...core import dim_mode
                v = dim_mode.stored(S.sketch.cons[idx], v)
            S.set_dim(idx, v)
        elif S.buf.strip():
            S.msg = "Could not read '%s'" % S.buf
        S.buf = ""
        return
    names = tools.fields(S.cur_tool(), S.ts)
    if names:
        store_typed(S, names[S.field % len(names)])
    S.field, S.buf = None, ""
    if S.cursor is not None:
        draw_click(S, None)
