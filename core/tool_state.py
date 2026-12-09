# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Estado de una herramienta a medio dibujar (los puntos ya clicados) y seguimiento del barrido del arco."""

from __future__ import annotations

import math

from . import geometry_2d as geom


class ToolState:
    def __init__(self):
        self.pts, self.ref, self.sides, self.msg = [], [], 6, ""
        self.refdir = None                             # dirección de la línea en la que empieza la nueva (para el ángulo entre líneas)
        self.ell_infer = None
        self.infer = None                              # 'H' o 'V': el cursor está pegado a la horizontal/vertical del inicio
        self.sweep, self.last_ang = 0.0, 0.0          # arco por centro: barrido con signo (+ antihorario)

    def copy(self):
        """Copia del estado (para la vista previa)."""
        t = ToolState()
        t.pts, t.ref, t.sides = list(self.pts), list(self.ref), self.sides
        t.sweep, t.last_ang, t.infer, t.refdir = self.sweep, self.last_ang, self.infer, self.refdir
        t.ell_infer = self.ell_infer
        return t

    def reset(self):
        self.pts, self.ref, self.sweep, self.infer, self.refdir = [], [], 0.0, None, None


def track(st, tool, cur):
    """Arco por centro: el barrido sigue al cursor sin saltos, así el sentido (horario o antihorario) lo decide
    hacia dónde lo mueves y se puede llegar casi a la vuelta completa en cualquiera de los dos."""
    if tool not in ("ARC_CENTER", "SLOT_ARC_CENTER") or len(st.pts) != 2 or geom.dist(st.pts[0], cur) < 1e-12:
        return
    a = geom.angle_of(st.pts[0], cur)
    d = (a - st.last_ang + math.pi) % geom.TAU - math.pi
    st.last_ang = a
    st.sweep = max(-geom.TAU + 1e-3, min(geom.TAU - 1e-3, st.sweep + d))
