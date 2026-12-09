# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Splines Fit Point (pasa por los puntos) y Control Point (la gobiernan los puntos de control).
Se dibujan con clics; terminan con Enter, clic derecho, doble clic en el último punto o clic en el primero (cerrada)."""

from __future__ import annotations

from ..core import geometry_2d as geom
from ..core import spline as spl

SPLINE_TOOLS = {"SPLINE_FIT": "FIT", "SPLINE_CP": "CP"}


def finish(sk, st, tool, closed=False):
    """Crea la spline con los puntos puestos. True si el sketch cambió."""
    pts = list(st.pts)
    eid = sk.add_spline(SPLINE_TOOLS[tool], pts, closed)
    st.reset()
    return eid is not None


def click(sk, st, tool, p, tol):
    """Un clic: suma un punto, o cierra / termina si se pulsa el primero / el último."""
    if len(st.pts) >= 3 and geom.dist(p, st.pts[0]) <= tol:
        return finish(sk, st, tool, True)
    if len(st.pts) >= 2 and geom.dist(p, st.pts[-1]) <= tol:
        return finish(sk, st, tool, False)
    if st.pts and geom.dist(p, st.pts[-1]) <= 1e-12:
        return False
    st.pts.append(p)
    return False


def preview(sk, st, tool, cur):
    """Polilíneas de la vista previa: la spline con el cursor como último punto (y el polígono de control en CP)."""
    pts = list(st.pts)
    if not pts:
        return []
    if geom.dist(cur, pts[-1]) > 1e-12:
        pts.append(cur)
    if len(pts) < 2:
        return []
    kind = SPLINE_TOOLS[tool]
    out = [spl.sample(kind, pts, False, max(6, min(24, sk.res // 2)))]
    if kind == "CP":
        out.append(pts)
    return out
