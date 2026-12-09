# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Continuous Sketch: el mismo sketch de siempre (TODAS las herramientas: dibujo, Modify, Pattern, restricciones, cotas,
dinamismo...) pero al terminar sale como CURVA de Blender, no como malla, cara ni área.

Carpetas:
    geometry/  puro Python: cada forma a tramos Bézier exactos (bezier.py) y unión en curvas continuas (chains.py)
    output/    el objeto curva de Blender: crearlo y rehacerlo al editar (curve_object.py)
    finish/    cómo termina: siempre curva, en Modo Objeto y en Modo Edición (finish_flow.py)

Cómo se engancha al resto (sin romper el Discrete):
    core/modes.py                  sabe que existe este modo
    tools/actions/finish_sketch.py si el sketch es Continuous, llama a finish/ en vez de abrir la ventana de opciones
    tools/finish/object_output.py  'rebuild' de un objeto curva lo hace output/ (Edit Sketch y Apply Resolution)
    core/session_view.py           en este modo no se pinta el relleno de las áreas (no habrá áreas)
"""

from __future__ import annotations

from ..core import modes


class ContinuousMode(modes.SketchMode):
    id = modes.CONTINUOUS
    implemented = True

    def on_enter(self, S):
        return "Continuous Sketch: every tool works the same; Finish makes a Blender curve (no faces)"

    def on_finish(self, S):
        return True

    def finish(self, op, context, S):
        from .finish import finish
        return finish(op, context, S)


MODE = ContinuousMode()
