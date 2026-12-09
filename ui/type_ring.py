# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Anillo para empezar un sketch (Ctrl+Y fuera del sketch): Sketch Discrete a la izquierda, Sketch Continuous a la derecha,
con burbujas e iconos animados. Al elegir uno empieza el sketch y aparece el anillo de planos (XY, XZ, Pick Face...).

Teclas: ratón + clic (o soltar Y encima), D / 1 = Discrete, C / 2 = Continuous, Esc / clic derecho = cerrar."""

from __future__ import annotations

import math
import time

import bpy
import gpu

from ..core import modes
from . import anim, fx
from . import live_icons as LI
from . import theme as T
from .gpu_draw import ctext, tw

ENTRIES = ((modes.DISCRETE, "Sketch Discrete", "Points and straight segments, ready for meshes", "MODE_DISCRETE", 270.0),
           (modes.CONTINUOUS, "Sketch Continuous", "One smooth curve, kept as true curves", "MODE_CONTINUOUS", 90.0))
KEYS = {'D': 0, 'ONE': 0, 'NUMPAD_1': 0, 'C': 1, 'TWO': 1, 'NUMPAD_2': 1}


class ARCH_OT_type_ring(bpy.types.Operator):
    """Choose the sketch type (Discrete / Continuous), then its plane"""
    bl_idname = "architect.type_ring"
    bl_label = "Start Sketch"
    bl_options = {'REGISTER'}

    @classmethod
    def poll(cls, context):
        from ..core import session
        return session.S is None and context.area is not None and context.area.type == 'VIEW_3D'

    def invoke(self, context, event):
        self.sc = context.preferences.system.ui_scale
        rg = context.region
        self.region_ptr = rg.as_pointer()
        sc = self.sc
        self.rm, self.br = 145 * sc, 34 * sc
        padx, pady = self.rm + self.br + 150 * sc, self.br + 90 * sc
        mx, my = event.mouse_region_x, event.mouse_region_y
        cx = min(max(mx, padx), rg.width - padx) if rg.width > 2 * padx else mx
        cy = min(max(my, pady), rg.height - pady) if rg.height > 2 * pady else my
        self.c, self.mouse = (cx, cy), (mx, my)
        self.hover = None
        self.t0 = time.perf_counter()
        self.sticky = False
        self._h = bpy.types.SpaceView3D.draw_handler_add(self._draw, (None,), 'WINDOW', 'POST_PIXEL')
        self._timer = context.window_manager.event_timer_add(1 / 60, window=context.window)
        context.window_manager.modal_handler_add(self)
        context.area.tag_redraw()
        return {'RUNNING_MODAL'}

    # ------------------------------------------------------------- eventos
    def _cleanup(self, context):
        if getattr(self, "_h", None):
            bpy.types.SpaceView3D.draw_handler_remove(self._h, 'WINDOW')
            self._h = None
        if getattr(self, "_timer", None):
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        if context.area:
            context.area.tag_redraw()

    def cancel(self, context):
        self._cleanup(context)

    def _update(self):
        dx, dy = self.mouse[0] - self.c[0], self.mouse[1] - self.c[1]
        self.hover = None if math.hypot(dx, dy) < 26 * self.sc else (0 if dx < 0 else 1)     # izquierda / derecha

    def _pick(self, context, i):
        self._cleanup(context)
        mode_id = ENTRIES[i][0]
        try:
            bpy.ops.architect.sketch('INVOKE_DEFAULT', sketch_type=mode_id, plane_ring=True)
        except Exception as ex:
            self.report({'WARNING'}, "Could not start the sketch: %s" % ex)
        return {'FINISHED'}

    def modal(self, context, event):
        if context.area:
            context.area.tag_redraw()
        et, ev = event.type, event.value
        if et == 'TIMER':
            return {'RUNNING_MODAL'}
        if et in {'MOUSEMOVE', 'INBETWEEN_MOUSEMOVE'}:
            self.mouse = (event.mouse_region_x, event.mouse_region_y)
            self._update()
            return {'RUNNING_MODAL'}
        if et == 'Y' and ev == 'RELEASE':
            if self.hover is not None:
                return self._pick(context, self.hover)
            self.sticky = True
            return {'RUNNING_MODAL'}
        if et == 'LEFTMOUSE' and ev == 'PRESS':
            if self.hover is not None:
                return self._pick(context, self.hover)
            self._cleanup(context)
            return {'CANCELLED'}
        if et in {'RIGHTMOUSE', 'ESC'} and ev == 'PRESS':
            self._cleanup(context)
            return {'CANCELLED'}
        if ev == 'PRESS' and et in KEYS:
            return self._pick(context, KEYS[et])
        if et in {'MIDDLEMOUSE', 'WHEELUPMOUSE', 'WHEELDOWNMOUSE', 'TRACKPADPAN', 'TRACKPADZOOM'}:
            return {'PASS_THROUGH'}
        return {'RUNNING_MODAL'}

    # ------------------------------------------------------------- dibujo
    def _draw(self, _x):
        try:
            rg = bpy.context.region
            if rg is None or rg.as_pointer() != self.region_ptr:
                return
            anim.frame()
            anim.keep()
            gpu.state.blend_set('ALPHA')
            self._paint()
            gpu.state.blend_set('NONE')
        except ReferenceError:
            pass
        except Exception:
            import traceback
            traceback.print_exc()

    def _paint(self):
        sc = self.sc
        cx, cy = self.c
        t = time.perf_counter() - self.t0
        clk = anim.clock()
        o = anim.ease(t / 0.18) if anim.ENABLED[0] else 1.0
        acc = tuple(T.HOVER[:3])
        hub = 38 * sc

        # fondo: una cápsula transparente que une las dos burbujas
        w = (self.rm + self.br + 18 * sc) * (0.7 + 0.3 * o)
        fx.rbox((cx - w, cy - self.br - 18 * sc, cx + w, cy + self.br + 18 * sc), (0.03, 0.035, 0.05, 0.18 * o),
                self.br + 18 * sc)

        # centro
        fx.disc(cx, cy, hub, (*T.BG[:3], 0.6 * o), 56)
        fx.arc(cx, cy, hub, (*T.EDGE[:3], 0.9 * o), 1.3 * sc, n=56)
        if self.hover is not None:
            a = math.radians(180.0 if self.hover == 0 else 0.0)
            hh = anim.follow(("tr_ptr",), 1.0)
            fx.arc(cx, cy, hub, (*acc, 0.95 * o), (3.0 + 2.0 * hh) * sc, a - 0.75, a + 0.75, 20)
        name = ENTRIES[self.hover][1] if self.hover is not None else "Sketch KMP"
        desc = "Click: start, then pick its plane" if self.hover is not None else "Choose the type of sketch"
        px = 13 * sc
        while tw(name, px) > hub * 1.85 and px > 9 * sc:
            px -= 0.5 * sc
        ctext(cx, cy + 2 * sc, name, px, (*T.TXT[:3], o))
        d = desc if tw(desc, 9.5 * sc) < hub * 2.2 else desc[:24] + "…"
        ctext(cx, cy - 14 * sc, d, 9.5 * sc, (*T.DIMC[:3], o))

        # burbujas
        for i, (mid, label, info, icon, ang) in enumerate(ENTRIES):
            ai = anim.back((t - 0.05 - i * 0.06) / 0.22) if anim.ENABLED[0] else 1.0
            if ai <= 0.001:
                continue
            h = anim.follow(("tr_h", i), 1.0 if self.hover == i else 0.0, 14.0)
            sx = math.sin(math.radians(ang))
            x = cx + sx * self.rm * (0.55 + 0.45 * ai)
            y = cy
            br = self.br * (1.0 + 0.18 * h) * max(0.0, 0.55 + 0.45 * ai)
            col = LI.color_of(icon, acc)
            fx.glow_disc(x, y, br, acc, h * min(1.0, ai), 4, 4.0 * sc)
            fx.ripple(x, y, br, acc, h, clk, 18 * sc, 2 * sc)
            base = fx.mix(T.TILE_TOP[:3], tuple(c * 0.34 for c in acc), h)
            fx.disc(x, y, br, (*base, 0.95 * min(1.0, ai)), 48)
            fx.arc(x, y, br, (*acc, (0.4 + 0.6 * h) * min(1.0, ai)), (1.4 + 1.3 * h) * sc, n=48)
            LI.draw(icon, x, y, br * 0.58, clk, max(h, 0.0), min(1.0, ai), 1.9 * sc, col)
            # etiqueta y descripción bajo la burbuja
            ly = y - br - 24 * sc
            fx.pill_text(x, ly, label, 13 * sc * (1.0 + 0.05 * h), (*fx.mix((0.85, 0.86, 0.9), (1, 1, 1), h), min(1.0, ai)),
                         (*T.BG[:3], (0.6 + 0.3 * h) * min(1.0, ai)), 6 * sc)
            if h > 0.02:
                ctext(x, ly - 18 * sc, info, 10 * sc, (*T.DIMC[:3], h * min(1.0, ai)))
            key = "D" if i == 0 else "C"
            fx.disc(x + br * 0.75, y + br * 0.75, 8 * sc, (*acc, 0.9 * min(1.0, ai)), 16)
            ctext(x + br * 0.75, y + br * 0.75 - 4 * sc, key, 9.5 * sc, (0.05, 0.05, 0.06, min(1.0, ai)))


classes = (ARCH_OT_type_ring,)
