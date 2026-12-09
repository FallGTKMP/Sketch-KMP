# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Sesión, historial: deshacer, rehacer y aplicar cambios con el resolutor. USA BLENDER."""

from __future__ import annotations

import bpy
import math

from .sketch import Sketch
from . import solver


class SessionHistoryMixin:
    """Deshacer, rehacer y cambios."""

    def push(self):
        """Guarda una copia del sketch para poder deshacer."""
        self.history.append(self.sketch.to_json())
        del self.history[:-100]
        self.redo_stack.clear()

    def undo(self):
        """Deshace el último cambio."""
        if not self.history:
            self.msg = "Nothing to undo"
            return
        self.redo_stack.append(self.sketch.to_json())
        self.sketch = Sketch.from_json(self.history.pop())
        self.ts.reset()
        self.select(set())
        self.changed()

    def redo(self):
        """Rehace lo que se deshizo."""
        if not self.redo_stack:
            self.msg = "Nothing to redo"
            return
        self.history.append(self.sketch.to_json())
        self.sketch = Sketch.from_json(self.redo_stack.pop())
        self.select(set())
        self.changed()

    def commit(self, fn):
        """Ejecuta fn(sketch) y resuelve. Si las relaciones entran en conflicto se rechaza el cambio."""
        self.push()
        out = fn(self.sketch)
        ok, _err = solver.solve(self.sketch)
        if not ok:
            self.sketch = Sketch.from_json(self.history.pop())
            self.msg = "Conflicting dimensions / constraints: change rejected"
            out = None
        self.changed()
        return out

    def set_dim(self, idx, value):
        """Cambia el valor de una dimensión y resuelve."""
        if 0 <= idx < len(self.sketch.cons):
            def edit(sk):
                c = sk.cons[idx]
                c["v"] = math.copysign(abs(value), c["v"]) if c["k"] == "ANGLE" else value
                c.pop("auto", None)
            self.commit(edit)
            self.redraw()

    def set_segments(self, count):
        """Cambia los segmentos de las curvas seleccionadas."""
        curves = [e for e in self.sel if e in self.sketch.ents and self.sketch.ents[e]["t"] in ("C", "A", "E", "S")]
        if not curves:
            return
        self.push()
        for e in curves:
            self.sketch.set_seg_count(e, count)
        self.changed()
        self.redraw()

    def set_span_segments(self, eid, i, count):
        """Cambia los segmentos de una sola curva (tramo) de una spline."""
        if eid in self.sketch.ents and self.sketch.ents[eid]["t"] == "S":
            self.push()
            self.sketch.set_span_count(eid, i, count)
            self.changed()
            self.redraw()

    def redraw(self):
        """Pide redibujar todas las vistas 3D."""
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                a.tag_redraw()
