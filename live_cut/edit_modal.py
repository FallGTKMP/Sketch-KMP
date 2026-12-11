# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""EDIT BOOLEAN: el cuadro del corte vivo. Sale al terminar el sketch (después de elegir la profundidad) y también con el botón
'Edit Boolean' del panel Live Boolean. Tiene la profundidad y tres biseles opcionales (Chamfer, Fillet, Arc Chamfer), cada uno con su
interruptor y sus propios números; pueden estar activos varios a la vez sin estorbarse (cada uno es su propio modificador). USA BLENDER."""

from __future__ import annotations

import math

import bpy
import gpu
from bpy_extras import view3d_utils
from mathutils import Vector

from ..core import units
from ..ui import anim, fx
from ..ui import live_icons as LI
from ..ui.gpu_draw import ctext, text, tw
from ..ui.gpu_draw import fill as _fill
from ..i18n import tr as _tr
from ..ui.theme import BG, DIMC, EDGE, HOVER, PANEL_TOP, TILE_TOP, TXT

ROW = 28.0
W = 340.0
_POS = {"x": None, "top": None, "min": False}      # dónde dejó el cuadro el usuario (se recuerda) y si está minimizado
TOGGLES = (("CHAMFER", "Chamfer"), ("FILLET", "Fillet"), ("ARC", "Arc chamfer"), ("FCHAMFER", "Floor chamfer"), ("FFILLET", "Floor fillet"))
TOGGLE_ICON = {"CHAMFER": "EDGE_CHAMFER", "FILLET": "EDGE_FILLET", "ARC": "EDGE_ARC", "FCHAMFER": "EDGE_FCHAMFER", "FFILLET": "EDGE_FFILLET"}
MODES = (("CUT", "Difference", "BOOL_CUT"), ("SLICE", "Slice", "BOOL_SLICE"), ("INTERSECT", "Intersect", "BOOL_INTERSECT"),
         ("JOIN", "Join", "BOOL_JOIN"), ("INSET", "Inset", "BOOL_INSET"), ("EXTRACT", "Extract", "BOOL_EXTRACT"))
ROWS = (TOGGLES[:3], TOGGLES[3:])          # fila de la boca (donde empieza el corte) y fila del fondo (donde acaba)
# campo: (propiedad, texto, tipo)  tipo: 'len' longitud, 'int' entero, 'num' decimal, 'ang' ángulo en grados
FIELDS = {
    "depth": ("depth", "Depth", "len"),
    "chamfer_width": ("chamfer_width", "Chamfer width", "len"),
    "chamfer_segments": ("chamfer_segments", "Chamfer segments", "int"),
    "fchamfer_width": ("fchamfer_width", "Floor chamfer width", "len"),
    "fchamfer_segments": ("fchamfer_segments", "Floor chamfer segments", "int"),
    "ffillet_width": ("ffillet_width", "Floor fillet width", "len"),
    "ffillet_segments": ("ffillet_segments", "Floor fillet segments", "int"),
    "fillet_width": ("fillet_width", "Fillet width", "len"),
    "fillet_segments": ("fillet_segments", "Fillet segments", "int"),
    "arc_width": ("arc_width", "Arc width", "len"),
    "arc_segments": ("arc_segments", "Arc segments", "int"),
    "arc_profile": ("arc_profile", "Arch (0.5 = straight)", "num"),
}
ORDER = {"CHAMFER": ("chamfer_width", "chamfer_segments"), "FCHAMFER": ("fchamfer_width", "fchamfer_segments"), "FFILLET": ("ffillet_width", "ffillet_segments"), "FILLET": ("fillet_width", "fillet_segments"), "ARC": ("arc_width", "arc_segments", "arc_profile")}


def depth_along(region, rv3d, p0, n, m):
    """Profundidad según el ratón: punto de la normal (por p0) más cercano al rayo del ratón. Hacia dentro = positivo."""
    o = view3d_utils.region_2d_to_origin_3d(region, rv3d, m)
    d = view3d_utils.region_2d_to_vector_3d(region, rv3d, m)
    w0 = p0 - o
    b, c, dd, e = n.dot(d), d.dot(d), n.dot(w0), d.dot(w0)
    den = c - b * b
    if abs(den) < 1e-6:
        return None
    return -((b * e - c * dd) / den)


def unit_info(scene):
    us = scene.unit_settings
    return us.scale_length, units.display_unit(us.system, us.length_unit)


def field_text(k, fid, scene, fields=None):
    prop, _label, kind = (fields or FIELDS)[fid]
    v = getattr(k, prop)
    if kind == "len":
        scale, sym = unit_info(scene)
        return units.fmt(abs(v) if fid == "depth" else v, scale, sym)
    if kind == "int":
        return str(int(v))
    if kind == "ang":
        return units.fmt_angle(v)
    return ("%.2f" % v).rstrip("0").rstrip(".")


def parse_field(k, fid, txt, scene, fields=None):
    """Lee lo escrito y lo guarda; devuelve False si no se entiende."""
    prop, _label, kind = (fields or FIELDS)[fid]
    t = txt.strip().replace(",", ".")
    try:
        if kind == "len":
            scale, sym = unit_info(scene)
            v = units.parse(t, scale, sym)
            if v is None:
                return False
            if fid == "depth" and k.depth < 0:
                v = -abs(v)
        elif kind == "int":
            v = int(float(t))
        elif kind == "ang":
            v = math.radians(float(t.rstrip("° d")))
        else:
            v = float(t)
        setattr(k, prop, v)
    except (ValueError, TypeError):
        return False
    return True


class ARCH_OT_live_cut_edit(bpy.types.Operator):
    """Edit Boolean: operation (Difference, Slice...), depth and optional chamfer / fillet / arc chamfer on the edge of the cut"""
    bl_idname = "architect.live_cut_edit"
    bl_label = "Edit Boolean"
    bl_options = {'REGISTER', 'UNDO'}

    # lo que cambia entre cuadros (el de Press solid hereda este y cambia solo esto)
    PROP = "kmp_cut"                                  # propiedad del objeto con sus valores
    TITLE = "Edit Boolean"
    MODES_LABEL = "Operation"
    MODES_ = MODES
    TOGGLES_ = TOGGLES
    TOGGLE_ICON_ = TOGGLE_ICON
    ROWS_ = (("Edge (mouth of the cut)", TOGGLES[:3]), ("Floor (where it ends)", TOGGLES[3:]))
    FIELDS_ = FIELDS
    ORDER_ = ORDER

    def props(self, ob=None):
        return getattr(ob if ob is not None else self.cutter, self.PROP)

    def extra_fields(self, k):
        """Campos que van justo debajo de la profundidad (según el modo)."""
        return []

    def drag_set(self, k, v):
        """El ratón eligió la profundidad v (distancia al plano por su normal)."""
        k.depth = v

    def depth_suffix(self, k):
        return " (out)" if k.depth < 0 else ""

    @classmethod
    def _find_cutter(cls, context):
        """El cortador elegido, o el del objeto / sketch elegido (el cortador suele estar oculto)."""
        ob = context.active_object
        if ob is not None and getattr(ob, "kmp_cut", None) is not None and ob.kmp_cut.is_cutter:
            return ob
        from .visibility import cutters_for
        cs = cutters_for(context)
        if not cs and ob is not None:                          # el sketch de un corte: su cortador lo sigue
            cs = [o for o in bpy.data.objects if getattr(o, "kmp_cut", None) is not None and o.kmp_cut.is_cutter
                  and o.kmp_cut.source is ob]
        return cs[-1] if cs else None

    @classmethod
    def poll(cls, context):
        return context.area is not None and context.area.type == 'VIEW_3D' and cls._find_cutter(context) is not None

    # ------------------------------------------------------------------ diseño del cuadro (sirve para dibujar y para pulsar)
    def box_layout(self, sc):
        """[(tipo, id, rect)] desde arriba; coordenadas de la región. Tipos: title, label, mode, field, toggle, button."""
        k = self.props()
        x0, top = self.box_pos(sc)
        w, rh, g = W * sc, ROW * sc, 6 * sc
        items, y = [], top
        items.append(("title", "", (x0, y - 34 * sc, x0 + w, y)))
        items.append(("button", "MIN", (x0 + w - 28 * sc, y - 31 * sc, x0 + w - 2 * sc, y - 5 * sc)))
        if _POS["min"]:                                     # minimizado: solo la barra del título
            return items
        y -= 34 * sc + 4 * sc
        items.append(("label", self.MODES_LABEL, (x0, y - 16 * sc, x0 + w, y)))
        y -= 16 * sc + 2 * sc
        cw, ch = (w - 2 * g) / 3, 62 * sc
        for i, (mid, _n, _ic) in enumerate(self.MODES_):
            r, c = divmod(i, 3)
            a_ = x0 + c * (cw + g)
            yy = y - r * (ch + g)
            items.append(("mode", mid, (a_, yy - ch, a_ + cw, yy)))
        y -= -(-len(self.MODES_) // 3) * (ch + g) + 4 * sc
        for fid in ["depth"] + list(self.extra_fields(k)):
            items.append(("field", fid, (x0, y - rh, x0 + w, y)))
            y -= rh + 3 * sc
        y -= 5 * sc
        for title, row in self.ROWS_:
            items.append(("label", title, (x0, y - 16 * sc, x0 + w, y)))
            y -= 16 * sc + 2 * sc
            n = 3
            tw_ = (w - (n - 1) * g) / n
            th = 56 * sc
            for i, (kind, _l) in enumerate(row):
                a_ = x0 + i * (tw_ + g)
                items.append(("toggle", kind, (a_, y - th, a_ + tw_, y)))
            y -= th + 6 * sc
        for kind, _l in self.TOGGLES_:
            if getattr(k, kind.lower() + "_on"):
                for fid in self.ORDER_[kind]:
                    items.append(("field", fid, (x0, y - rh, x0 + w, y)))
                    y -= rh + 3 * sc
        y -= 4 * sc
        hw = (w - g) / 2
        items.append(("button", "FLIP", (x0, y - 32 * sc, x0 + hw, y)))
        items.append(("button", "DONE", (x0 + hw + g, y - 32 * sc, x0 + w, y)))
        return items

    def fields_in_order(self, sc):
        return [i[1] for i in self.box_layout(sc) if i[0] == "field"]

    def box_pos(self, sc):
        """Esquina de arriba a la izquierda del cuadro: la que dejó el usuario o, la primera vez, a la derecha de la
        barra de herramientas de Blender (T) para no taparla. Siempre dentro del visor."""
        if _POS["x"] is None:
            tools = next((r for r in self.area.regions if r.type == 'TOOLS'), None)
            tw_ = tools.width if tools is not None and tools.width > 1 else 0
            _POS["x"] = tw_ + 18 * sc
            _POS["top"] = self.region.height - 56 * sc
        w = W * sc
        x = min(max(_POS["x"], 4 * sc), max(4 * sc, self.region.width - w - 4 * sc))
        top = min(max(_POS["top"], 60 * sc), self.region.height - 4 * sc)
        return x, top

    def _in_box(self, m, sc):
        """¿El ratón está sobre el cuadro (aunque no sobre un botón)?"""
        items = self.box_layout(sc)
        r0, r1 = items[0][2], items[-1][2]
        return r0[0] - 12 * sc <= m[0] <= r0[2] + 12 * sc and r1[1] - 34 * sc <= m[1] <= r0[3] + 10 * sc

    def hit(self, m, sc):
        title = None
        for kind, ident, r in self.box_layout(sc):
            if kind == "label":
                continue
            if r[0] <= m[0] <= r[2] and r[1] <= m[1] <= r[3]:
                if kind == "title":
                    title = (kind, ident)                     # el título va después de su botón de minimizar
                    continue
                return kind, ident
        return title or (None, None)

    # ------------------------------------------------------------------ dibujo
    def draw_box(self):
        ctx = bpy.context
        if ctx.area is None or ctx.area.as_pointer() != self.area_ptr:
            return
        cutter = self._cutter()
        if cutter is None:
            return
        try:
            anim.frame()
            gpu.state.blend_set('ALPHA')
            self._paint(ctx, cutter)
            gpu.state.blend_set('NONE')
        except Exception:
            import traceback
            traceback.print_exc()

    def _card(self, r, key, on, hov, icon, label, sc, clk, acc, sub=""):
        """Tarjeta animada: halo y elevación al pasar el ratón, del color del tema si está activa."""
        hh = anim.follow(("lc_h", key), 1.0 if hov else 0.0, 16.0)
        aa = anim.follow(("lc_a", key), 1.0 if on else 0.0, 12.0)
        if hh > 0.01:
            anim.keep()
        g = 1.5 * sc * hh
        rr = (r[0] - g, r[1] - g + 1.5 * sc * hh, r[2] + g, r[3] + g + 1.5 * sc * hh)
        fx.glow_box(rr, acc, max(hh, aa * 0.6), 8 * sc, 3, 3 * sc)
        base = fx.mix(TILE_TOP[:3], tuple(c * 0.45 for c in acc), hh * 0.8)
        base = fx.mix(base, acc, aa * 0.75)
        fx.rbox(rr, (*base, 1.0), 8 * sc)
        fx.rbox_line(rr, (*fx.mix(EDGE[:3], acc, max(hh, aa)), 0.5 + 0.5 * max(hh, aa)), 8 * sc, (1.0 + 0.6 * hh) * sc)
        cx = (rr[0] + rr[2]) / 2
        hgt = rr[3] - rr[1]
        col = LI.color_of(icon, acc)
        LI.draw(icon, cx, rr[3] - hgt * 0.4, hgt * 0.24 * (1.0 + 0.08 * hh), clk, hh, 1.0, 1.7 * sc, col, aa * 0.75)
        label = _tr(label)
        lpx = 11.5 * sc
        while tw(label, lpx) > (rr[2] - rr[0]) - 8 * sc and lpx > 8 * sc:    # idiomas largos: letra un poco menor
            lpx -= 0.5 * sc
        ctext(cx, rr[1] + 6 * sc, label, lpx, (*fx.mix(TXT[:3], (1, 1, 1), max(hh, aa)), 1.0))
        if aa > 0.5:                                           # marca de activo
            fx.disc(rr[2] - 8 * sc, rr[3] - 8 * sc, 3.5 * sc, (1, 1, 1, aa), 12)

    def _paint(self, ctx, cutter):
        k = self.props(cutter)
        sc = ctx.preferences.system.ui_scale
        clk = anim.clock()
        acc = tuple(HOVER[:3])
        t = anim.since(("lc_box", self.area_ptr))
        o = anim.ease(t / 0.2)
        items = self.box_layout(sc)
        r0, r1 = items[0][2], items[-1][2]
        mini = _POS["min"]
        box_r = (r0[0] - 12 * sc - (1 - o) * 20 * sc, r1[1] - (8 if mini else 34) * sc, r0[2] + 12 * sc - (1 - o) * 20 * sc, r0[3] + 10 * sc)
        for kk in range(4, 0, -1):
            gg = kk * 3 * sc
            fx.rbox((box_r[0] - gg, box_r[1] - gg - 3 * sc, box_r[2] + gg, box_r[3] + gg - 3 * sc), (0, 0, 0, 0.07 * o), 14 * sc + gg)
        fx.rbox(box_r, (*BG[:3], 0.96 * o), 14 * sc)
        fx.rbox((box_r[0], box_r[3] - 3 * sc, box_r[2], box_r[3]), (*acc, 0.9 * o), 1.5 * sc)
        if t < 0.3:
            anim.keep()
        for kind, ident, r in items:
            hover = (kind, ident) == self.hover
            if kind == "title":
                gh = anim.follow(("lc_grip",), 1.0 if (hover or self.moving) else 0.0, 16.0)
                for gx in range(2):                            # agarradera: se puede arrastrar el cuadro
                    for gy in range(3):
                        fx.disc(r[0] + (5 + gx * 5) * sc, r[1] + (11 + gy * 5) * sc, 1.4 * sc,
                                (*fx.mix(DIMC[:3], acc, gh), o), 8)
                text(r[0] + 18 * sc, r[1] + 10 * sc, self.TITLE, 16 * sc, (*TXT[:3], o))
                nm = cutter.name
                text(r[2] - tw(nm, 11 * sc) - 36 * sc, r[1] + 11 * sc, nm, 11 * sc, (*DIMC[:3], o))
            elif kind == "label":
                text(r[0] + 2 * sc, r[1] + 3 * sc, ident, 10.5 * sc, (*DIMC[:3], o))
            elif kind == "mode":
                name, icon = next((n, ic) for m, n, ic in self.MODES_ if m == ident)
                self._card(r, "m" + ident, k.mode == ident, hover, icon, name, sc, clk, acc)
            elif kind == "toggle":
                on = getattr(k, ident.lower() + "_on")
                self._card(r, "t" + ident, on, hover, self.TOGGLE_ICON_[ident], dict(self.TOGGLES_)[ident], sc, clk, acc)
            elif kind == "field":
                sel = ident == self.sel
                hh = anim.follow(("lc_f", ident), 1.0 if (hover or sel) else 0.0, 16.0)
                fx.rbox(r, (*fx.mix(PANEL_TOP[:3], tuple(c * 0.35 for c in acc), hh * 0.6), 1.0), 7 * sc)
                fx.rbox_line(r, (*fx.mix(EDGE[:3], acc, 1.0 if sel else hh), 0.5 + 0.5 * hh), 7 * sc, (1.0 + 0.6 * hh) * sc)
                label = self.FIELDS_[ident][1]
                if ident == "depth":
                    LI.draw("EDGE_DEPTH", r[0] + 14 * sc, (r[1] + r[3]) / 2, 8 * sc, clk, hh, 1.0, 1.5 * sc)
                    if hh > 0.01:
                        anim.keep()
                    label += self.depth_suffix(k)
                    if self.dragging:
                        label += "  - move the mouse, click to set"
                lx = r[0] + (28 if ident == "depth" else 10) * sc
                val = (self.buf + "|") if (sel and self.buf) else field_text(k, ident, bpy.context.scene, self.FIELDS_)
                text(lx, r[1] + 9 * sc, label, 12 * sc, TXT if sel else DIMC)
                scrub = self.scrub is not None and self.scrub["fid"] == ident and self.scrub["moved"]
                ah = anim.follow(("lc_arr", ident), 1.0 if (hover or scrub) and not (sel and self.buf) else 0.0, 16.0)
                vw = tw(val, 12.5 * sc)
                vx = r[2] - vw - (10 + 12 * ah) * sc
                text(vx, r[1] + 9 * sc, val, 12.5 * sc, TXT)
                if ah > 0.02:                                 # ◂ ▸ : mantener y arrastrar cambia el valor
                    cy_ = (r[1] + r[3]) / 2
                    col = (*fx.mix(DIMC[:3], acc, 1.0 if scrub else 0.4), ah)
                    for sgn, x_ in ((-1, vx - 6 * sc), (1, r[2] - 9 * sc)):
                        _fill([(x_ + sgn * 3.5 * sc, cy_), (x_ - sgn * 1.5 * sc, cy_ + 4 * sc), (x_ - sgn * 1.5 * sc, cy_ - 4 * sc)], col)
            elif kind == "button" and ident == "MIN":         # minimizar / mostrar
                hh = anim.follow(("lc_b", ident), 1.0 if hover else 0.0, 16.0)
                cx_, cy_ = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
                fx.disc(cx_, cy_, 11 * sc * (1 + 0.1 * hh), (*fx.mix(TILE_TOP[:3], acc, 0.25 + 0.6 * hh), o), 24)
                rot = anim.follow(("lc_minrot",), 1.0 if mini else 0.0, 14.0)
                L_ = 5 * sc
                fx.rbox((cx_ - L_, cy_ - 1 * sc, cx_ + L_, cy_ + 1 * sc), (1, 1, 1, o), 1 * sc)
                if rot > 0.01:                                 # "+" cuando está minimizado
                    v = L_ * rot
                    fx.rbox((cx_ - 1 * sc, cy_ - v, cx_ + 1 * sc, cy_ + v), (1, 1, 1, o), 1 * sc)
            elif kind == "button":
                hh = anim.follow(("lc_b", ident), 1.0 if hover else 0.0, 16.0)
                done = ident == "DONE"
                fx.glow_box(r, acc, hh, 8 * sc, 2, 3 * sc)
                fill = fx.mix(TILE_TOP[:3], acc, (0.55 if done else 0.0) + 0.35 * hh)
                fx.rbox(r, (*fill, 1.0), 8 * sc)
                label = "Flip side" if ident == "FLIP" else "Done (Enter)"
                cx = (r[0] + r[2]) / 2
                if not done:
                    LI.draw("EDGE_FLIP", r[0] + 18 * sc, (r[1] + r[3]) / 2, 8 * sc, clk, hh, 1.0, 1.5 * sc)
                    if hh > 0.01:
                        anim.keep()
                ctext(cx + (8 * sc if not done else 0), r[1] + 10 * sc, label, 12.5 * sc, (*fx.mix(TXT[:3], (1, 1, 1), hh), 1.0))
        if not mini:
            hint, hpx = _tr("Drag a value left / right to change it · click to type"), 10.5 * sc
            while tw(hint, hpx) > (box_r[2] - box_r[0]) - 24 * sc and hpx > 8 * sc:
                hpx -= 0.5 * sc
            text(box_r[0] + 12 * sc, box_r[1] + 12 * sc, hint, hpx, (*DIMC[:3], o))

    # ------------------------------------------------------------------ vida del modal
    def invoke(self, context, event):
        if context.region is None or context.region.type != 'WINDOW':     # lanzado desde la barra lateral: el cuadro va en la región del visor
            reg = next((r for r in context.area.regions if r.type == 'WINDOW'), None)
            if reg is None:
                return {'CANCELLED'}
            with context.temp_override(region=reg):
                getattr(bpy.ops.architect, self.bl_idname.split(".", 1)[1])('INVOKE_DEFAULT')
            return {'FINISHED'}
        self.cutter = self._find_cutter(context)
        if self.cutter is not context.active_object:           # se eligió la pieza o el sketch: se edita su cortador
            try:
                self.cutter.hide_set(False)
                context.view_layer.objects.active = self.cutter
            except RuntimeError:
                pass
        self.cut_name = self.cutter.name          # (no 'self.name': ese nombre ya lo usa Blender en los operadores)
        self.area, self.region, self.rv3d = context.area, context.region, context.region_data
        self.area_ptr = context.area.as_pointer()
        self.sel, self.buf, self.hover = None, "", (None, None)
        self.moving = None
        self.scrub = None                                   # arrastrando un valor: {fid, x0, v0, moved}
        self.cursor_x = False
        self.dragging = bool(self.cutter.get("kmp_fresh", False))
        if self.dragging:
            self.sel = "depth"
            self.cutter["kmp_fresh"] = False
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self.draw_box, (), 'WINDOW', 'POST_PIXEL')
        self.timer = context.window_manager.event_timer_add(1 / 60, window=context.window)   # animaciones del cuadro
        context.window_manager.modal_handler_add(self)
        self.area.tag_redraw()
        return {'RUNNING_MODAL'}

    def _cutter(self):
        """El cortador aunque haya cambiado de nombre (al cambiar de operación se llama Difference, Slice...)."""
        try:
            if self.cutter is not None and self.cutter.name:
                self.cut_name = self.cutter.name
                return self.cutter
        except ReferenceError:
            pass
        self.cutter = bpy.data.objects.get(self.cut_name)
        return self.cutter

    def scrub_to(self, context, m, event):
        """Valor según cuánto se movió el ratón desde el clic (como los campos de Blender). Shift = fino."""
        sc_ = self.scrub
        dx = m[0] - sc_["x0"]
        if not sc_["moved"] and abs(dx) < 4:
            return
        sc_["moved"] = True
        prop, _label, kind = self.FIELDS_[sc_["fid"]]
        v0 = sc_["v0"]
        fine = 0.1 if event.shift else 1.0
        if kind == "int":
            v = int(round(v0 + dx / 10.0 * fine))
        elif kind == "num":
            v = min(0.95, max(0.05, v0 + dx * 0.004 * fine))
        else:                                                # longitudes: el paso crece con el tamaño del valor
            step = 0.004 * max(abs(v0), 0.02) * fine
            v = v0 + dx * step
            if sc_["fid"] != "depth":
                v = max(0.0, v)
        try:
            setattr(self.props(), prop, v)
        except Exception:
            pass
        self.area.tag_redraw()

    def finish(self, context):
        try:
            context.window.cursor_modal_restore()
        except Exception:
            pass
        try:
            bpy.types.SpaceView3D.draw_handler_remove(self.handle, 'WINDOW')
        except Exception:
            pass
        try:
            context.window_manager.event_timer_remove(self.timer)
        except Exception:
            pass
        try:
            self.hide_after(context)
        except Exception:
            import traceback
            traceback.print_exc()
        try:
            self.area.tag_redraw()
            bpy.ops.ed.undo_push(message=self.TITLE)
        except Exception:
            pass
        return {'FINISHED'}

    def hide_after(self, context):
        """Con 'Hide sketches and booleans after the operation' el cortador y su sketch se ocultan y vuelve a quedar elegida la pieza cortada."""
        from ..core import constants as C
        cutter = self._cutter()
        if cutter is None or not getattr(context.window_manager, C.PROP).auto_hide_cuts:
            return
        targets = [bpy.data.objects[n] for n in cutter.get("kmp_targets", []) if n in bpy.data.objects]
        if not targets:
            return
        from .visibility import _show
        for o in context.view_layer.objects:
            if o.select_get():
                o.select_set(False)
        _show(cutter, False)
        if cutter.kmp_cut.source is not None:
            _show(cutter.kmp_cut.source, False)
        for t in targets:
            try:
                t.select_set(True)
            except RuntimeError:
                pass
        context.view_layer.objects.active = targets[0]

    def commit(self, context):
        """Guarda lo escrito en el campo elegido."""
        if not self.buf:
            return True
        ok = parse_field(self.props(), self.sel, self.buf, context.scene, self.FIELDS_)
        if ok:
            self.buf = ""
        return ok

    def modal(self, context, event):
        cutter = self._cutter()
        if cutter is None or context.area != self.area:
            return self.finish(context)
        k = self.props(cutter)
        if event.type == 'TIMER':
            if anim.busy():
                self.area.tag_redraw()
            return {'PASS_THROUGH'}
        sc = context.preferences.system.ui_scale
        m = (event.mouse_region_x, event.mouse_region_y)
        t = event.type
        if t in {'MIDDLEMOUSE', 'NDOF_MOTION', 'TRACKPADPAN', 'TRACKPADZOOM'} or t.startswith('NUMPAD_') and not self.sel:
            return {'PASS_THROUGH'}
        if t in {'WHEELUPMOUSE', 'WHEELDOWNMOUSE'}:
            return {'PASS_THROUGH'}
        if self.scrub is not None:                          # arrastrando un valor a izquierda / derecha
            if t == 'MOUSEMOVE':
                self.scrub_to(context, m, event)
                return {'RUNNING_MODAL'}
            if t == 'LEFTMOUSE' and event.value == 'RELEASE':
                sc_ = self.scrub
                self.scrub = None
                if not sc_["moved"]:                         # fue un clic: se elige el campo para escribir (como antes)
                    self.sel, self.buf = sc_["fid"], ""
                    self.dragging = sc_["fid"] == "depth"
                self.area.tag_redraw()
                return {'RUNNING_MODAL'}
            if t in {'ESC', 'RIGHTMOUSE'} and event.value == 'PRESS':     # cancelar: vuelve el valor de antes
                setattr(k, self.FIELDS_[self.scrub["fid"]][0], self.scrub["v0"])
                self.scrub = None
                self.area.tag_redraw()
                return {'RUNNING_MODAL'}
        if self.moving is not None:                         # moviendo el cuadro
            if t == 'MOUSEMOVE':
                _POS["x"], _POS["top"] = m[0] - self.moving[0], m[1] - self.moving[1]
                self.area.tag_redraw()
                return {'RUNNING_MODAL'}
            if t == 'LEFTMOUSE' and event.value == 'RELEASE':
                self.moving = None
                x0, top = self.box_pos(sc)
                _POS["x"], _POS["top"] = x0, top                 # se queda dentro del visor
                self.area.tag_redraw()
                return {'RUNNING_MODAL'}
        if t == 'MOUSEMOVE':
            self.hover = self.hit(m, sc)
            want = self.hover[0] == "field"
            if want != self.cursor_x:                        # flechas ↔ sobre los campos: se pueden arrastrar
                try:
                    if want:
                        context.window.cursor_modal_set('SCROLL_X')
                    else:
                        context.window.cursor_modal_restore()
                except Exception:
                    pass
                self.cursor_x = want
            if self.dragging and self.hover[0] is None and not self.buf and not self._in_box(m, sc):
                mw = cutter.matrix_world
                p0, n = mw.translation.copy(), (mw.to_3x3() @ Vector((0, 0, 1))).normalized()
                v = depth_along(self.region, self.rv3d, p0, n, m)
                if v is not None:
                    self.drag_set(k, v)
            self.area.tag_redraw()
            return {'PASS_THROUGH'}
        if event.value != 'PRESS':
            return {'RUNNING_MODAL'}
        if t == 'LEFTMOUSE':
            kind, ident = self.hit(m, sc)
            if kind == "title":                               # agarrar el cuadro
                x0, top = self.box_pos(sc)
                self.moving = (m[0] - x0, m[1] - top)
                return {'RUNNING_MODAL'}
            if kind == "button" and ident == "MIN":
                _POS["min"] = not _POS["min"]
                self.area.tag_redraw()
                return {'RUNNING_MODAL'}
            if kind == "mode":
                if k.mode != ident:
                    k.mode = ident                                  # su update cambia el modificador y el nombre
                    self._cutter()
            elif kind == "toggle":
                attr = ident.lower() + "_on"
                setattr(k, attr, not getattr(k, attr))
            elif kind == "field":
                if self.buf and not self.commit(context):
                    return {'RUNNING_MODAL'}
                prop = self.FIELDS_[ident][0]                 # mantener y arrastrar = cambiar el valor; clic = escribirlo
                self.scrub = {"fid": ident, "x0": m[0], "v0": getattr(k, prop), "moved": False}
                self.sel, self.dragging = None, False
            elif kind == "button":
                if ident == "FLIP":
                    k.depth = -k.depth
                else:
                    return self.finish(context)
            elif self.dragging:                                  # clic fuera del cuadro: queda fija la profundidad
                self.dragging = False
            self.area.tag_redraw()
            return {'RUNNING_MODAL'}
        if t in {'RET', 'NUMPAD_ENTER'}:
            if self.buf:
                self.commit(context)
            elif self.dragging:
                self.dragging = False
            else:
                return self.finish(context)
        elif t in {'ESC', 'RIGHTMOUSE'}:
            if self.buf:
                self.buf = ""
            elif self.dragging:
                self.dragging = False
            else:
                return self.finish(context)
        elif t == 'TAB':
            if self.buf:
                self.commit(context)
            ids = self.fields_in_order(sc)
            if not ids:                                        # minimizado: no hay campos
                return {'RUNNING_MODAL'}
            self.sel = ids[(ids.index(self.sel) + 1) % len(ids)] if self.sel in ids else ids[0]
            self.buf, self.dragging = "", False
        elif t == 'BACK_SPACE' and self.sel:
            self.buf = self.buf[:-1]
        elif self.sel and event.unicode and len(event.unicode) == 1 and event.unicode.isprintable():
            self.buf += event.unicode
            self.dragging = False
        else:
            return {'PASS_THROUGH'}
        self.area.tag_redraw()
        return {'RUNNING_MODAL'}
