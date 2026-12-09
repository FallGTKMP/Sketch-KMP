# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Poner restricciones eligiendo elementos."""

from __future__ import annotations

from ... import tools
from ...core import constants as C


def _wants(kind, picks):
    """Qué hay que elegir en cada paso. Horizontal / Vertical: una línea (o elipse), o dos puntos que quedan alineados."""
    wants = C.CONS_INFO[kind][2]
    if kind in ("HORIZONTAL", "VERTICAL") and picks and picks[0][0] == "point":
        return ({"point"}, {"point"})
    return wants


def constrain(S, cur, tol):
    """Elige un elemento más para la restricción y la crea cuando ya están todos."""
    wants = _wants(S.cons_kind, S.picks)
    pk = tools.pick_for(S.sketch, cur, tol, wants[len(S.picks)])
    if pk is None:
        S.msg = "Nothing to pick there for %s" % C.CONS_INFO[S.cons_kind][1]
        return
    S.picks.append(pk)
    if pk[0] != "point":
        S.sel.add(pk[1])
    wants = _wants(S.cons_kind, S.picks)
    if len(S.picks) < len(wants):
        if S.cons_kind in ("HORIZONTAL", "VERTICAL"):
            S.msg = "Now pick the second point to line them up %s" % ("horizontally" if S.cons_kind == "HORIZONTAL" else "vertically")
        return
    cons, err = tools.apply_constraint(S.sketch, S.cons_kind, S.picks)
    S.picks = []
    S.select(set())
    if err:
        S.msg = err
        return
    S.commit(lambda sk: sk.cons.append(cons))
    S.msg = S.msg or "%s added" % C.CONS_INFO[cons["k"]][1]
