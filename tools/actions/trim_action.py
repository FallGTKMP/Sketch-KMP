# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Trim: recortar con un clic o arrastrando un trazo."""

from __future__ import annotations

from ...core.sketch import Sketch
from ... import tools
from ...core import solver
from ...core import trim_path


def trim_end(S):
    """Termina el trim: un trazo recorta varios trozos y un clic recorta uno.
    Con 'Trim Construction' (flechita de Trim, o mantener T) los trozos pasan a construcción en vez de borrarse."""
    path, S.trim_path, S.trim_lit = S.trim_path, [], []
    if S.subs.get("TRIM") == "TRIM_CN":
        from ...core import trim_construction as tc
        if len(path) > 1:
            n = S.commit(lambda sk: tc.trim_path_cn(sk, path))
            if n is not None:
                S.msg = "%d piece(s) turned into construction" % n if n else "The path did not cross anything"
        else:
            box = {}

            def run(sk):
                eid = sk.nearest(path[0], S.tol(), ("L", "C", "A", "E", "S"))
                box["msg"] = tc.trim_cn(sk, eid, path[0])
                return box["msg"]
            if S.commit(run) is not None:
                S.msg = box.get("msg", "")
        return
    if len(path) > 1:
        n = S.commit(lambda sk: trim_path.trim_path(sk, path))
        if n is not None:
            S.msg = "Trimmed %d piece(s)" % n if n else "The path did not cross anything"
    else:
        S.push()
        if tools.click(S.sketch, S.ts, 'TRIM', path[0], S.tol()):
            ok, _e = solver.solve(S.sketch)
            if not ok:
                S.sketch = Sketch.from_json(S.history.pop())
                S.msg = "Conflicting constraints: trim rejected"
            else:
                S.msg = S.ts.msg
            S.changed()
        else:
            S.history.pop()
            S.msg = S.ts.msg
