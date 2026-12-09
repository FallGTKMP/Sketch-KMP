# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Terminar la spline que se está dibujando (Enter o clic derecho)."""

from __future__ import annotations

from ... import tools
from ...core import solver
from ...core.sketch import Sketch
from ...tools.spline import SPLINE_TOOLS


def drawing(S):
    """¿Hay una spline a medias con al menos 2 puntos?"""
    return S.stage == 'DRAW' and S.cur_tool() in SPLINE_TOOLS and len(S.ts.pts) >= 2 and S.field is None


def finish_drawing(S):
    """Crea la spline con los puntos puestos hasta ahora."""
    S.push()
    changed = tools.spline.finish(S.sketch, S.ts, S.cur_tool())
    S.preview, S.typed = [], {}
    if changed:
        if S.cn_mode:
            last = list(S.sketch.ents)[-1]
            S.sketch.ents[last]["cn"] = True
        ok, _e = solver.solve(S.sketch)
        if not ok:
            S.sketch = Sketch.from_json(S.history.pop())
            S.msg = "Conflicting constraints: change rejected"
        S.changed()
    else:
        S.history.pop()
    S.area.tag_redraw()
