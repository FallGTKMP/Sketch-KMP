# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""CUT MODES: los nombres y la lista de modos de corte de la ventana 'Boolean modes'. El corte en sí lo hace live_cut/ (no destructivo).

  CUT        resta la forma (Difference)
  INTERSECT  deja solo lo que está dentro de la forma
  JOIN       une la forma a la malla (Union)
  INSET      rebaje poco profundo
  SLICE      corta y conserva la parte quitada como otro objeto
  EXTRACT    copia a otro objeto lo que está dentro de la forma
Sin bisel automático y en un solo lado (el espejo se hace a mano)."""

from __future__ import annotations

OBJECT_MODES = ("CUT", "SLICE", "INTERSECT", "JOIN", "INSET", "EXTRACT")
EDIT_MODES = OBJECT_MODES                     # el corte vivo siempre es no destructivo: en Edit Mode sale a Object Mode y ofrece lo mismo

INFO = {
    "CUT": ("Difference", "Subtract the shape from the mesh"),
    "SLICE": ("Slice", "Cut and keep the removed part as another object"),
    "INTERSECT": ("Intersect", "Keep only what is inside the shape"),
    "JOIN": ("Join", "Add the shape to the mesh"),
    "INSET": ("Inset", "Shallow recess with the chosen depth"),
    "EXTRACT": ("Extract", "Copy what is inside the shape to a new object"),
}

OPERATION = {"CUT": "DIFFERENCE", "SLICE": "DIFFERENCE", "INSET": "DIFFERENCE", "INTERSECT": "INTERSECT", "JOIN": "UNION", "EXTRACT": "INTERSECT"}


def buttons(edit):
    """[(id, texto)] de los botones de la ventana (más Back)."""
    return [(m, INFO[m][0]) for m in (EDIT_MODES if edit else OBJECT_MODES)]        # Esc vuelve a la ventana anterior
