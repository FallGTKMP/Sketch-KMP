# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Modos de sketch: un solo lugar donde se reconoce en qué modo está trabajando el sketch.

DISCRETE   (Discrete Sketch)   : lo que hay hoy: puntos y segmentos, listo para malla.
CONTINUOUS (Continuous Sketch) : curvas continuas verdaderas. Su código vive aparte, en la carpeta continuous_mode/.
(El modo IGES salió de Sketch KMP: las superficies/IGES se trabajan en el addon Solids & Surfaces.)

Cada modo es una clase con ganchos (on_enter, on_exit, on_finish) que por defecto no hacen nada: así los tres trabajan en
conjunto sin que uno rompa a los otros. El modo se guarda dentro del sketch (sk.mode), así que Undo y guardar lo respetan.
Los nombres que se ven en pantalla se cambian solo aquí."""

from __future__ import annotations

DISCRETE, CONTINUOUS, IGES = "DISCRETE", "CONTINUOUS", "IGES"
DEFAULT = DISCRETE

# id -> (nombre, descripción corta para el menú radial)
INFO = {
    DISCRETE: ("Discrete Sketch", "Points and segments, ready for meshes"),
    CONTINUOUS: ("Continuous Sketch", "True smooth curves, kept as one"),
}
ORDER = (DISCRETE, CONTINUOUS)          # un sketch viejo guardado como IGES se abre como Discrete (ver valid)


class SketchMode:
    """Base de todos los modos. Los ganchos devuelven un texto para la barra de mensajes (o None)."""
    id = DISCRETE
    implemented = True                     # False: el modo existe en el menú pero todavía se comporta como Discrete

    def on_enter(self, S):
        return None

    def on_exit(self, S):
        return None

    def on_finish(self, S):
        """Antes de terminar el sketch. Devuelve False para impedir que termine."""
        return True


class DiscreteMode(SketchMode):
    id = DISCRETE


def valid(mode_id):
    return mode_id if mode_id in INFO else DEFAULT


def label(mode_id):
    return INFO[valid(mode_id)][0]


def get(mode_id):
    """Instancia del modo. Las carpetas de los modos nuevos se importan solo cuando se piden."""
    mode_id = valid(mode_id)
    if mode_id == CONTINUOUS:
        from ..continuous_mode import MODE
        return MODE
    return DiscreteMode()


def current(S):
    return valid(getattr(S.sketch, "mode", DEFAULT))


def activate(S, mode_id):
    """Cambia el modo del sketch (con aviso). Devuelve el texto que se muestra."""
    mode_id = valid(mode_id)
    old = current(S)
    if mode_id == old:
        return "%s is already active" % label(mode_id)
    try:
        get(old).on_exit(S)
    except Exception:
        pass
    S.sketch.mode = mode_id
    try:
        get(mode_id).on_enter(S)
    except Exception:
        pass
    m = get(mode_id)
    if m.implemented:
        return "%s active" % label(mode_id)
    return "%s selected - its tools are not built yet, the sketch still works as Discrete" % label(mode_id)
