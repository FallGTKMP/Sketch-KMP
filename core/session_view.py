# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Sesión, parte visual: cursor con imán, vista previa, rellenos y zonas de la pantalla. USA BLENDER."""

from __future__ import annotations

import bpy
import math

from .constants import NO_TOOL_PREVIEW
from .sketch import Sketch
from .tool_state import track
from . import constants as C
from . import plane as plane_mod


class SessionViewMixin:
    """Cursor, imán y vista previa."""

    def cube_width(self, sc):
        """Ancho que ocupa el Orbit Gizmo Cube (cubo + margen) pegado al borde derecho; 0 si no está activo."""
        s = getattr(bpy.context.window_manager, "viewcube_nav", None)
        if s is None or not getattr(s, "enabled", False):
            return 0.0
        return s.size * sc * 1.12 + 10 * sc

    def edges(self, sc):
        """(izquierda, derecha, arriba, límite) libres de la región, en píxeles. Se calcula igual que el cubo:
        'derecha' es el borde de la barra lateral N si está abierta y 'límite' deja libre el cubo."""
        region = self.region
        left, right, top = 0.0, float(region.width), float(region.height)
        own = region.as_pointer()
        for r in self.area.regions:
            if r.as_pointer() == own or r.width <= 1 or r.height <= 1:
                continue
            if r.type == 'UI' and r.alignment == 'RIGHT':
                right = min(right, r.x - region.x)
            elif r.type == 'TOOLS' and r.alignment == 'LEFT':
                left = max(left, r.x + r.width - region.x)
            elif r.type in {'HEADER', 'TOOL_HEADER'} and r.alignment == 'TOP':
                top = min(top, r.y - region.y)
        return left, right, top, right - self.cube_width(sc) - 12 * sc

    def ui_signature(self):
        """Cambia cuando se abre, cierra o redimensiona la barra lateral: sirve para redibujar la cinta y el cubo."""
        return tuple((r.type, r.width) for r in self.area.regions if r.type in {'UI', 'TOOLS'})

    def tol(self):
        p = self.cursor or (0.0, 0.0)
        return C.SNAP_PX / plane_mod.px_per_unit(self.region, self.rv3d, self.plane, p)

    def compute_cursor(self, m):
        """Calcula dónde está el cursor sobre el plano, con imán a puntos, puntos medios y rejilla."""
        self.mouse = m
        raw = plane_mod.mouse_to_plane(self.region, self.rv3d, m, self.plane)
        if raw is None:
            return
        s = getattr(bpy.context.window_manager, C.PROP)
        cands = list(self.sketch.snap_points()) + [("origin", (0.0, 0.0))]
        if s.show_marks:
            cands += [(k, self.plane.to_2d(w)) for k, w in self.marks]
        best, bd = None, C.SNAP_PX
        for kind, pos in cands:
            px = plane_mod.to_pixel(self.region, self.rv3d, self.plane, pos)
            if px is None:
                continue
            d = math.hypot(px[0] - m[0], px[1] - m[1])
            if d <= bd:
                best, bd = (kind, pos), d
        self.infer = None
        if best:
            self.snap, self.cursor = best, best[1]
        else:
            self.snap = None
            if s.snap_grid:
                from ..properties import settings
                g = settings.grid_step_bu(self.scene) or 1.0
                raw = (round(raw[0] / g) * g, round(raw[1] / g) * g)
            self.cursor = raw
            self._infer_axis(m, raw)

    def _infer_axis(self, m, raw):
        """Como en SolidCraft: al dibujar una línea, si el cursor pasa cerca de la horizontal o la vertical del punto
        de inicio se 'pega' a ella (tensión) y al hacer clic se añade la restricción Horizontal o Vertical."""
        if not ((self.tool == 'LINE' and self.cur_tool() == 'LINE') or self.cur_tool() in C.AXIS_TOOLS or self.tool in ('MOVE', 'POLYGON')) or len(self.ts.pts) != 1 or self.typed:
            return
        s0 = self.ts.pts[0]
        o = plane_mod.to_pixel(self.region, self.rv3d, self.plane, s0)
        if o is None:
            return
        best = None
        for kind, d in (("H", (1.0, 0.0)), ("V", (0.0, 1.0))):
            e = plane_mod.to_pixel(self.region, self.rv3d, self.plane, (s0[0] + d[0], s0[1] + d[1]))
            if e is None:
                continue
            ux, uy = e[0] - o[0], e[1] - o[1]
            L = math.hypot(ux, uy)
            if L < 1e-9:
                continue
            dist = abs((m[0] - o[0]) * uy - (m[1] - o[1]) * ux) / L          # distancia en píxeles a esa recta
            if dist <= C.INFER_PX and (best is None or dist < best[0]):
                best = (dist, kind)
        if best:
            self.infer = (best[1], s0)
            self.cursor = (raw[0], s0[1]) if best[1] == "H" else (s0[0], raw[1])

    def set_refdir(self):
        """Si la línea nueva empieza donde termina otra, guarda la dirección de esa para medir el ángulo entre ambas."""
        self.ts.refdir = None
        if self.cur_tool() == "LINE" and len(self.ts.pts) == 1:
            self.ts.refdir = self.sketch.line_dir_at(self.ts.pts[0])

    def update_preview(self):
        """Calcula la vista previa de lo que se dibujaría con el siguiente clic."""
        self.preview = []
        if self.cursor is None or self.stage != 'DRAW' or self.tool in NO_TOOL_PREVIEW:
            return
        if self.tool in ('MOVE', 'ROTATE', 'SCALE'):                # vista previa de lo elegido ya movido / girado
            self.preview = []
            if self.pbox and self.ts.pts:
                from ..tools import xform
                ents = [e for e in self.sel if e in self.sketch.ents]
                pts = [p for p in self.pbox["pts"] if p in self.sketch.pts]
                cur = self.cursor
                if self.tool == 'MOVE':
                    from ..tools import effective
                    cur = effective(self.ts, 'MOVE', cur, self.typed)
                self.preview = xform.ghost(self.sketch, ents, pts, self.tool, self.ts.pts[0], cur, self.pbox["ref"], self.typed)
            return
        self.set_refdir()
        track(self.ts, self.cur_tool(), self.cursor)
        from ..tools import simulate      # aquí dentro para no cruzar capas
        self.preview = simulate(self.sketch, self.ts, self.cur_tool(), self.cursor, self.tol(), self.typed)

    def polys(self):
        """Curvas ya muestreadas (solo se recalculan cuando el sketch cambia)."""
        if self._cache[0] != self.rev:
            self._cache = (self.rev, self.sketch.polylines())
        return self._cache[1]

    def fills(self):
        """Triángulos (2D) de los contornos cerrados, con huecos: así el sketch se ve 'sólido'."""
        if getattr(self.sketch, "mode", "") == "CONTINUOUS":     # Continuous Sketch: sale como curva, no hay áreas que rellenar
            return []
        if self._fill[0] != self.rev:
            from mathutils import Vector, geometry
            out = []
            try:
                loops, _o = self.sketch.loops()
                for outer, holes in Sketch.loop_groups(loops):
                    rings = [outer] + holes
                    flat = [p for r in rings for p in r]
                    tris = geometry.tessellate_polygon([[Vector((p[0], p[1], 0.0)) for p in r] for r in rings])
                    out += [(flat[a], flat[b], flat[c]) for a, b, c in tris]
            except Exception:
                out = []
            self._fill = (self.rev, out)
        return self._fill[1]

    def anchored(self):
        """Entidades unidas al origen o a un punto fijo (el resto es geometría libre, en rojo)."""
        if self._anch[0] != self.rev:
            self._anch = (self.rev, self.sketch.anchored())
        return self._anch[1]
