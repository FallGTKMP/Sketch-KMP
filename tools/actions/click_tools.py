# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Un clic en el viewport con la herramienta activa (dibujar, seleccionar, acotar, restringir, trim)."""

from __future__ import annotations

from ...core.sketch import Sketch
from .box_select import cons_press
from .constrain_action import constrain
from .dimension_action import dimension
from .modify_action import array_edit_start, pbox_viewport, unfillet_click, xform_click
from .project_action import project_click
from .select_drag import select_press
from ... import tools
from ...core import constants as C
from ...core import solver


def draw_click(S, event):
    """Un clic en el viewport según la herramienta activa (seleccionar, restricción, dimensión, trim o dibujar)."""
    cur, tol, t = S.cursor, S.tol(), S.tool
    S.msg = ""
    if t == 'SELECT':
        select_press(S, event, cur, tol)
    elif t in ('SELECT_CONS', 'SELECT_DIMS', 'SELECT_SPEC'):
        cons_press(S, event)
    elif t == 'CONSTRAIN':
        constrain(S, cur, tol)
    elif t == 'DIMENSION':
        dimension(S, cur, tol)
    elif t == 'PROJECT':
        project_click(S)
    elif t in ('FILLET', 'MIRROR', 'MIRROR_SYNC', 'RECTANGULAR', 'CIRCULAR'):
        pbox_viewport(S, event, cur, tol)
    elif t == 'EDIT_ARRAY':
        array_edit_start(S, cur, tol)
    elif t in ('MOVE', 'ROTATE', 'SCALE'):
        xform_click(S, event, cur, tol)
    elif t == 'UNFILLET':
        unfillet_click(S, event, cur, tol)
    elif t == 'TRIM':
        S.trim_path = [cur]
    else:
        S.push()
        S.set_refdir()
        S.ts.infer = S.infer[0] if S.infer and not S.typed else None
        if S.cur_tool() in C.AXIS_TOOLS and len(S.ts.pts) == 1:    # la guía H/V del primer tramo (elipse, rectángulo girado, ranura) se guarda para la restricción
            S.ts.ell_infer = S.ts.infer
        tools.track(S.ts, S.cur_tool(), cur)
        n0 = len(S.ts.pts)
        before = set(S.sketch.ents)
        changed = tools.click(S.sketch, S.ts, S.cur_tool(), cur, tol, S.typed)
        if changed and S.cn_mode:
            for eid in set(S.sketch.ents) - before:
                S.sketch.ents[eid]["cn"] = True
        if len(S.ts.pts) != n0 and not changed:          # avanzó de etapa: lo tecleado era de la anterior
            S.typed, S.field, S.buf = {}, None, ""
        if changed:
            ok, _e = solver.solve(S.sketch)
            if not ok:
                S.sketch = Sketch.from_json(S.history.pop())
                S.msg = "Conflicting dimensions / constraints: change rejected"
            S.typed, S.field, S.buf = {}, None, ""
            S.changed()
        else:
            S.history.pop()
        if S.ts.msg:
            S.msg, S.ts.msg = S.ts.msg, ""
    S.update_preview()
