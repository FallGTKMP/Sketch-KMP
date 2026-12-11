# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Posición de las ventanas de confirmación. Los botones son tarjetas: icono animado arriba, nombre y una línea de ayuda."""

from __future__ import annotations

# id de botón -> (icono vivo, descripción corta)
CARD = {
    "YES": ("FIN_YES", "Close the sketch"), "NO": ("FIN_KEEP", "Go back to drawing"),
    "DISCARD": ("FIN_DISCARD", "Lose this sketch"),
    "SKETCH": ("FIN_SKETCH", "Editable sketch object"), "FACE": ("FIN_FACE", "Closed shapes become faces"),
    "CUTS": ("FIN_BOOLEAN", "Live cut, join, slice..."),
    "SOLID": ("FIN_SOLID", "Extruded editable solid"),
    "SOLID:ONE": ("SOLID_ONE", "Out from the sketch"), "SOLID:SYM": ("SOLID_SYM", "Same to both sides"),
    "SOLID:TWO": ("SOLID_TWO", "Own distance each side"),
    "NEWFACE": ("FIN_NEWFACE", "Shape added as new faces"), "CUT": ("FIN_FACECUT", "Shape cut into the face"),
    "BOOL:CUT": ("BOOL_CUT", "Subtract the shape"), "BOOL:SLICE": ("BOOL_SLICE", "Keep the piece apart"),
    "BOOL:INTERSECT": ("BOOL_INTERSECT", "Keep only the inside"), "BOOL:JOIN": ("BOOL_JOIN", "Add the shape"),
    "BOOL:INSET": ("BOOL_INSET", "Shallow recess"), "BOOL:EXTRACT": ("BOOL_EXTRACT", "Copy the inside out"),
}


def _continuous():
    """True si el sketch abierto es Continuous (su salida es una curva: ventana propia)."""
    try:
        from ...core import modes, session
        return session.S is not None and modes.current(session.S) == modes.CONTINUOUS
    except Exception:
        return False


def card_of(kind, bid):
    """(icono, descripción) de un botón; en Boolean modes los ids son los modos de corte."""
    if kind == "FINISH" and bid == "YES" and _continuous():
        return ("FIN_CURVE", "Smooth Blender curve")
    if kind in ("CUTS", "CUTS_EDIT"):
        return CARD.get("BOOL:" + bid, ("", ""))
    if kind in ("SOLIDS", "SOLIDS_EDIT"):
        return CARD.get("SOLID:" + bid, ("", ""))
    if kind == "CANCEL" and bid == "YES":
        return CARD["DISCARD"]
    return CARD.get(bid, ("", ""))


def dialog(w, h, kind, sc):
    """Cuadro centrado: (título, ayuda, [(id, texto, rect)], rect) para FINISH, CANCEL, POST, POSTMESH, CUTS, SOLIDS."""
    if kind == "FINISH" and _continuous():     # Continuous Sketch: su única salida es un objeto curva
        title = "Finish the Continuous Sketch?"
        hint = "It becomes a curve object (in Edit Mode it switches to Object Mode first)"
        btns = (("YES", "Curve object"), ("NO", "Keep working"))
    elif kind == "FINISH":
        title, hint, btns = "Finish the sketch?", "You can keep working without losing anything", (("YES", "Finish"), ("NO", "Keep working"))
    elif kind == "CANCEL":
        title, hint, btns = "Exit and discard the sketch?", "Esc closes this window", (("YES", "Discard & exit"), ("NO", "Keep working"))
    elif kind == "POST":          # Modo Objeto
        title = "Finish sketch"
        hint = "Face sketch only fills closed shapes; lines and points stay as they are"
        btns = (("SKETCH", "Sketch object"), ("FACE", "Face sketch"), ("CUTS", "Boolean modes"), ("SOLID", "Press solid"))
    elif kind in ("CUTS", "CUTS_EDIT"):      # cortes booleanos (cut_modes/), aparte de Face cut
        from ... import cut_modes
        title = "Boolean modes" + (" - leaves Edit Mode" if kind == "CUTS_EDIT" else "")
        hint = "Choosing a mode finishes the sketch (kept in the Sketch folder); then set the depth with the mouse. Esc = back"
        btns = tuple(cut_modes.buttons(kind == "CUTS_EDIT"))
    elif kind in ("SOLIDS", "SOLIDS_EDIT"):  # sólido extruido no destructivo (press_solid/)
        from ...press_solid import modes as solid_modes
        title = "Press solid" + (" - leaves Edit Mode" if kind == "SOLIDS_EDIT" else "")
        hint = "Choosing an extent finishes the sketch (kept in the Sketch folder); then set the distance with the mouse. Esc = back"
        btns = tuple(solid_modes.buttons())
    else:                          # POSTMESH: modo edición u otros, sin crear objetos nuevos
        title = "Finish sketch on the active mesh"
        hint = "Nothing is added to the collection: the mesh itself is changed"
        btns = (("NEWFACE", "Create new face"), ("CUT", "Face cut"), ("CUTS", "Boolean modes"), ("SOLID", "Press solid"))
    small = kind in ("FINISH", "CANCEL")
    bw, bh, gap = (150 if small else 150) * sc, (92 if small else 124) * sc, 12 * sc
    per = min(len(btns), 4)
    while per > 1 and per * bw + (per - 1) * gap > w - 60 * sc:     # en pantallas angostas pasa a otra fila
        per -= 1
    rows_n = -(-len(btns) // per)
    per = -(-len(btns) // rows_n)                                    # filas parejas (6 -> 3 + 3)
    rows = -(-len(btns) // per)
    total = per * bw + (per - 1) * gap
    head = 62 * sc
    box_h = rows * bh + (rows - 1) * gap + head + 22 * sc
    by_top = h / 2 + box_h / 2
    out = []
    for i, (bid, label) in enumerate(btns):
        r, c = divmod(i, per)
        n_row = min(per, len(btns) - r * per)                       # la última fila se centra
        row_w = n_row * bw + (n_row - 1) * gap
        x = (w - row_w) / 2 + c * (bw + gap)
        y1 = by_top - head - r * (bh + gap)
        out.append((bid, label, (x, y1 - bh, x + bw, y1)))
    box_w = max(total, len(hint) * 6.0 * sc, len(title) * 9.0 * sc)     # que el texto de arriba quepa entero
    bx0 = (w - box_w) / 2
    return title, hint, out, (bx0 - 20 * sc, by_top - box_h, bx0 + box_w + 20 * sc, by_top)
