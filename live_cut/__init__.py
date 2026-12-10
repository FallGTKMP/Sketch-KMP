# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""LIVE CUT: cortes booleanos NO destructivos con profundidad dinámica (carpeta aparte de Face cut y de cut_modes).

La forma cerrada del sketch pasa a ser un objeto 'cortador' que guarda su sketch. La malla recibe un modificador Boolean que
apunta a ese cortador, así que nada se pierde:
  - la profundidad se elige moviendo el ratón (clic = confirmar, o escribe un número + Enter) y se puede cambiar después
    en el panel 'Live Boolean' de la barra lateral o en la ventana Edit Boolean;
  - el cortador se puede volver a abrir con Edit Sketch y el corte se actualiza solo;
  - el corte va en UN solo lado (hacia dentro de la superficie); para el otro lado se refleja a mano;
  - el borde del corte (chamfer / fillet / arco) es opcional y se pide a mano: el cortador se ensancha en la boca, así solo cambia el borde del corte;
  - 'Apply' hornea el modificador cuando tú quieras.
Código propio de Sketch KMP; solo se inspira en la idea general de los cortadores no destructivos."""

from __future__ import annotations

from .props import KMP_Cut
from .ops import ARCH_OT_live_cut_apply, ARCH_OT_live_cut_flip
from .panel import ARCH_PT_live_cut
from .edit_popup import ARCH_OT_live_cut_edit
from .visibility import ARCH_OT_vis_edit, ARCH_OT_vis_toggle

classes = (KMP_Cut, ARCH_OT_live_cut_apply, ARCH_OT_live_cut_flip, ARCH_OT_live_cut_edit, ARCH_OT_vis_toggle, ARCH_OT_vis_edit, ARCH_PT_live_cut)
late_classes = ()
