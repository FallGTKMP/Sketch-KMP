# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Opciones de la herramienta activa (Mirror, Fillet, Polygon, Move / Rotate / Scale, patrones) con botones nativos:
en la cabecera de opciones de herramienta (Tool Settings) y en el panel "Tool" de la barra lateral.

Las filas salen de pbox_rows() (las mismas que tenía el cuadro flotante): cada fila es un botón que hace lo mismo que
hacer clic en ella; los valores numéricos se escriben con el teclado y se ven en la cabecera, como en Blender."""

from __future__ import annotations

from ...core import session


def _rows(S):
    from ...tools.actions.pbox_rows import pbox_rows
    return pbox_rows(S) if S is not None and S.pbox else None


def _button(lay, name, label, active):
    op = lay.operator("architect.pbox", text=label, depress=bool(active), translate=False)
    op.name = name


def draw_header(context, layout, tool):
    """Tool Settings (cabecera): título y botones en una fila."""
    S = session.S
    lay = _rows(S)
    if not lay:
        if S is not None and S.msg:
            layout.label(text=S.msg, translate=False)
        return
    layout.label(text=lay["title"], translate=False)
    for name, label, active in lay["rows"]:
        if name != "hint":
            _button(layout, name, label, active)
    layout.separator()
    for name, label in lay["buttons"]:
        _button(layout, name, label, False)


def draw_panel(layout):
    """Panel lateral: las mismas opciones en columna, con la ayuda."""
    S = session.S
    lay = _rows(S)
    if not lay:
        layout.label(text="This tool has no options")
        return
    layout.label(text=lay["title"], translate=False)
    col = layout.column(align=True)
    for name, label, active in lay["rows"]:
        if name == "hint":
            continue
        _button(col, name, label, active)
    if lay["hint"]:
        layout.label(text=lay["hint"], icon='INFO', translate=False)
    row = layout.row(align=True)
    for name, label in lay["buttons"]:
        _button(row, name, label, False)
