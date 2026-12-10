# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""La SESIÓN: todo lo que recuerda el sketch mientras lo editas (herramienta, selección, plano...). USA BLENDER."""

from __future__ import annotations

import bpy

from .session_history import SessionHistoryMixin
from .session_view import SessionViewMixin
from .sketch import Sketch
from .tool_state import ToolState
from . import constants as C
from . import units

from .constants import NO_TOOL_PREVIEW  # noqa: F401  (otros módulos lo leen desde session)


S = None          # sesión activa o None


class Session(SessionViewMixin, SessionHistoryMixin):
    """Estado de la sesión de sketch (hay una sola a la vez)."""

    def __init__(self, context, area, region, rv3d):
        """Prepara todo lo que recuerda la sesión (herramienta, selección, historial...)."""
        self.scene = context.scene
        self.area, self.region, self.rv3d = area, region, rv3d
        self.sketch = Sketch()
        self.base = self.plane = None
        self.marks = []                  # [(tipo, Vector del mundo)] puntos medios de la cara
        self.plane_half = 1.0
        self.stage = 'PLANE'             # PLANE -> DRAW -> POST
        self.tool, self.subs = 'SELECT', dict(C.DEFAULT_SUB)
        self.ts = ToolState()
        self.cons_kind, self.picks, self.dim_first, self.last_dim = None, [], None, None
        self.mouse, self.cursor, self.snap = (0, 0), None, None
        self.hover_face, self.face = None, None
        self.mfaces, self.mhover = [], None   # Multiple Planes: caras elegidas y la que señalas
        self.pick_mode, self.geo, self.geo_sel, self.plane_spin = 'FACE', None, [], 0
        self.infer = None                   # (tipo 'H'/'V', punto de inicio) mientras el cursor se pega a una horizontal/vertical
        self.dim_place = None               # cota que se está colocando con el cursor: {'first','second','c'}
        self.pbox = None                    # cuadro flotante de Mirror / Fillet
        self.hide = set()                   # entidades que no se dibujan (las copias de un array mientras se edita)
        self.cn_mode = False                # modo construcción: lo nuevo que se dibuja nace como construcción
        self.dimdrag = None                 # cota que se está arrastrando
        self.rigid = False                  # Pick Edge/Vertex Rigid: un clic, 45° fijos, centro de la arista      # qué se elige para el plano: FACE, EDGE o VERT
        self.field, self.buf, self.typed, self.edit_dim, self.edit_seg = None, "", {}, None, False
        self.dialog = None
        self.history, self.redo_stack, self.sel, self.msg = [], [], set(), ""
        self.rev, self._cache, self._anch, self.preview = 0, (-1, None), (-1, set()), []
        self.label_rects = []            # etiquetas de cota (clic para editar o arrastrar)
        self.livecut = None              # corte vivo eligiendo profundidad: {"ob","p0","n","buf","dups"}
        self.dialog_choice = None        # opción elegida en el menú nativo de una elección (la aplica la sesión)
        self.dialog_shown = None         # elección cuyo menú ya se mostró
        self.ring_tool = None            # herramienta cuyas variantes muestra el pie de variantes
        self.key_hold = None             # tecla de herramienta mantenida (toque = herramienta, mantener = variantes)
        self.drag = None                 # arrastre rígido de geometría libre
        self.trim_path, self.trim_lit = [], []
        self.sel_cons, self.cons_rects, self.box = set(), [], None   # selección de restricciones y rectángulo de selección
        self.targets, self.obj, self.editing = [], None, False
        self.saved_toolbar, self.timer, self.ui_sig = None, None, None
        self.begin_mode, self.mesh_ob, self.last_pick, self._fill = 'OBJECT', None, 0.0, (-1, [])

    def unit_info(self):
        us = self.scene.unit_settings
        return us.scale_length, units.display_unit(us.system, us.length_unit)

    def fmt(self, bu):
        scale, sym = self.unit_info()
        return units.fmt(bu, scale, sym)

    def parse(self, text):
        scale, sym = self.unit_info()
        return units.parse(text, scale, sym)

    def set_base(self, base, marks):
        """Fija el plano base y calcula el tamaño del recuadro azul."""
        self.base, self.marks = base, marks
        s = getattr(bpy.context.window_manager, C.PROP)      # un plano nuevo empieza limpio: sin offset ni giros de antes
        s.plane_offset, s.tilt_u, s.tilt_v, s.tilt_n, s.flip = 0.0, 0.0, 0.0, 0.0, False
        pts = [m[1] for m in marks]
        far = max([(p - base.o).length for p in pts] + [0.0])
        self.plane_half = far * 1.25 if far > 1e-9 else max(self.rv3d.view_distance * 0.35, 1e-6)
        self.refresh_plane()

    def refresh_plane(self):
        """Recalcula el plano con el desplazamiento, la inclinación y la inversión de los ajustes."""
        if self.base is None:
            return
        s = getattr(bpy.context.window_manager, C.PROP)
        self.plane = self.base.derive(s.plane_offset, s.tilt_u, s.tilt_v, s.flip, s.tilt_n)
        self.sketch.marks = [list(self.plane.to_2d(w)) for _k, w in self.marks]       # sirven como el punto central
        self.rev += 1

    def cur_tool(self):
        return self.subs.get(self.tool, self.tool)

    def set_tool(self, name):
        """Cambia de herramienta y limpia lo que había a medias."""
        self.tool, self.ts = name or 'SELECT', ToolState()
        self.ts.sides = getattr(bpy.context.window_manager, C.PROP).polygon_sides
        from ..tools.actions.modify_action import new_pbox
        self.pbox = new_pbox(name, self.subs.get(name))
        self.hide = set()
        self.cons_kind, self.picks, self.dim_first, self.dim_place = None, [], None, None
        self.field, self.buf, self.typed, self.edit_dim, self.edit_seg = None, "", {}, None, False
        self.preview, self.trim_path, self.trim_lit, self.drag = [], [], [], None
        self.sel_cons, self.box, self.geo, self.infer = set(), None, None, None
        self.select(set())

    def set_constraint(self, kind):
        """Activa una restricción para elegir sus elementos."""
        self.set_tool('CONSTRAIN')
        self.cons_kind = kind
        self.msg = "Constrain %s: pick %d element(s)" % (C.CONS_INFO[kind][1], len(C.CONS_INFO[kind][2]))

    def select(self, eids):
        """Cambia la selección y actualiza los segmentos mostrados."""
        from ..properties import settings
        self.sel = set(eids)
        settings.sync_segments(self)

    def changed(self):
        """Avisa de que el sketch cambió (redibuja y actualiza las dimensiones)."""
        from ..properties import settings
        self.rev += 1
        self.sel_cons = set()            # los índices de restricciones cambian al editar
        settings.sync_dims(self.sketch)


def start(context, area, region, rv3d):
    """Abre una sesión nueva de sketch."""
    global S
    S = Session(context, area, region, rv3d)
    return S


def end():
    global S
    S = None
