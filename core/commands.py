# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Comandos con tecla reasignable. Por defecto: Delete, Ctrl+Z, Ctrl+Shift+Z, letras de las herramientas de dibujo, 1-4 para los Select, X para construcción y Ctrl+Y para el menú de tipos de sketch (y Tab para las medidas)."""

from __future__ import annotations

from . import constants as C

CMD_OP = "architect.command"

# Atajos por defecto: id -> (tecla, ctrl, shift, alt)
DEFAULTS = {
    "DELETE": ("DEL", False, False, False),
    "UNDO": ("Z", True, False, False),
    "REDO": ("Z", True, True, False),
    # herramientas de dibujo con una letra (se reasignan en Preferencias > Add-ons > Sketch KMP > keymap)
    "LINE": ("L", False, False, False), "RECTANGLE": ("R", False, False, False), "CIRCLE": ("C", False, False, False),
    "ARC": ("A", False, False, False), "SLOT": ("S", False, False, False), "POLYGON": ("P", False, False, False),
    "SPLINE": ("W", False, False, False),
    # selección: 1 2 3 4 en el mismo orden de la cinta
    "SELECT": ("ONE", False, False, False), "SELECT_CONS": ("TWO", False, False, False),
    "SELECT_DIMS": ("THREE", False, False, False), "SELECT_SPEC": ("FOUR", False, False, False),
    # construcción: elegir y X lo vuelve construcción; elegirlo otra vez y X lo devuelve a normal
    "CONSTRUCTION": ("X", False, False, False),
    # Trim y Sketch Dimension (mantener pulsada D abre el anillo de tipos de cota; L, R, C... el de sus variantes)
    "TRIM": ("T", False, False, False), "DIMENSION": ("D", False, False, False),
    # anillo de tipos de sketch (Discrete / Continuous): Ctrl+Y (dentro del sketch cambia el tipo; fuera, empieza uno)
    "MODE_MENU": ("Y", True, False, False),
}

EXTRA = (("UNDO", "Undo"), ("REDO", "Redo"), ("DELETE", "Delete selected"), ("FINISH", "Finish Sketch"),
         ("SEARCH", "Search tool"), ("PIE", "Radial menu"), ("SELECT_MENU", "Select (choose type)"), ("MODE_MENU", "Sketch type ring (Discrete / Continuous)"))


def all_commands():
    """[(id, texto)] de todo lo que puede tener una tecla."""
    out, seen = [], set()

    def add(cid, label):
        if cid not in seen:
            seen.add(cid)
            out.append((cid, label))
    for it in C.RIBBON_TOP:
        add(*it)
    for _g, items in C.SIDE_GROUPS:
        for it in items:
            add(*it)
    for _g, items in C.RIBBON_GROUPS:
        for it in items:
            add(*it)
    for it in EXTRA:
        add(*it)
    return out


def matches(spec, typ, ctrl, shift, alt):
    """¿La tecla (type, ctrl, shift, alt) coincide con spec?"""
    return spec is not None and spec[0] == typ and bool(spec[1]) == bool(ctrl) and bool(spec[2]) == bool(shift) and bool(spec[3]) == bool(alt)


def search(query):
    """Comandos cuyo texto o id contiene todas las palabras de query (los que empiezan igual primero)."""
    words = query.lower().split()
    res = []
    for cid, label in all_commands():
        hay = (label + " " + cid).lower().replace("_", " ")
        if all(w in hay for w in words):
            res.append((0 if label.lower().startswith(query.lower()) else 1, label, cid))
    res.sort()
    return [(cid, label) for _r, label, cid in res]
