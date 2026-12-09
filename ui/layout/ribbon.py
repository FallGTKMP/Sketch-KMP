# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Posición de la cinta de botones, su desplegable y las zonas de clic."""

from __future__ import annotations

from ...core import constants as C


TOP_W, TOP_H = 86, 72


CELL_W, CELL_H = 44, 46


GAP = 20


def build(region_w, top, sc, left=0.0, right=None, limit=None):
    """Cinta de dos filas arriba. Devuelve {'items', 'panels', 'captions', 'scale', 'bottom', 'limit'}.

    left / right: bordes de la zona visible de la vista (right = borde izquierdo de la barra lateral N si está abierta).
    limit: borde derecho que la cinta no puede pasar (deja libre el Orbit Gizmo Cube). La cinta se centra en la zona
    visible, se desliza a la izquierda solo lo necesario y se encoge si aun así no cabe."""
    right = region_w if right is None else right
    limit = right - 10 * sc if limit is None else limit
    lo = left + 10 * sc
    top_w = len(C.RIBBON_TOP) * TOP_W
    row2_w = sum(len(g[1]) * CELL_W for g in C.RIBBON_GROUPS) + GAP * (len(C.RIBBON_GROUPS) - 1)
    avail = max(limit - lo, 60 * sc)
    k = max(0.3, min(1.0, avail / ((max(top_w, row2_w) + 16) * sc)))
    s = sc * k

    def place(w):
        x = (left + right) / 2 - w / 2                  # centrada en lo visible...
        x = min(x, limit - 8 * s - w)                   # ...sin pisar el cubo...
        return max(x, lo + 8 * s)                       # ...ni salirse por la izquierda

    items, panels, caps = [], [], []
    w1, h1 = top_w * s, TOP_H * s
    x = place(w1)
    y1 = top - h1
    panels.append((x - 8 * s, y1 - 4 * s, x + w1 + 8 * s, top + 4 * s))
    for i, (tid, label) in enumerate(C.RIBBON_TOP):
        items.append({"id": tid, "kind": "tool", "label": label, "arrow": tid in C.SUBTOOLS,
                      "rect": (x + i * TOP_W * s, y1, x + (i + 1) * TOP_W * s - 2 * s, top)})
    w2, h2 = row2_w * s, (CELL_H + 18) * s
    x2 = place(w2)
    y2 = y1 - 10 * s - h2
    panels.append((x2 - 8 * s, y2 - 4 * s, x2 + w2 + 8 * s, y2 + h2 + 4 * s))
    cx = x2
    for gname, entries in C.RIBBON_GROUPS:
        gx0 = cx
        for tid, label in entries:
            kind = "cons" if tid in C.CONS_INFO else "action" if tid in C.ACTIONS else "tool"
            cw = CELL_W * s
            items.append({"id": tid, "kind": kind, "label": label, "arrow": False,
                          "rect": (cx, y2 + 16 * s, cx + cw - 2 * s, y2 + h2)})
            cx += cw
        caps.append((gname, (gx0 + cx) / 2, y2 + 3 * s))
        cx += GAP * s
    side_right = _side_bar(items, panels, caps, left + 10 * s, y2 - 18 * s, s)
    return {"items": items, "panels": panels, "captions": caps, "scale": s, "bottom": y2, "limit": limit,
            "side_right": side_right, "side_top": y2 - 18 * s}


SIDE_W, SIDE_H, CAP_H = 68, 54, 18


def _side_bar(items, panels, caps, x, top, s):
    """Barra vertical (MODIFY y PATTERN): cada grupo es una columna de botones con su título; si no cabe en alto,
    el siguiente grupo pasa a otra columna. Devuelve el borde derecho que ocupa."""
    cw, ch, cap = SIDE_W * s, SIDE_H * s, CAP_H * s
    y, right = top, x
    for gname, entries in C.SIDE_GROUPS:
        h = cap + len(entries) * ch + 8 * s
        if y - h < 10 * s and y != top:                  # no cabe debajo: nueva columna a la derecha
            x, y = right + 10 * s, top
        panels.append((x - 4 * s, y - h, x + cw + 4 * s, y + 2 * s))
        caps.append((gname, x + cw / 2, y - cap + 2 * s))
        cy = y - cap
        for tid, label in entries:
            kind = "cons" if tid in C.CONS_INFO else "action" if tid in C.ACTIONS else "tool"
            items.append({"id": tid, "kind": kind, "label": label, "arrow": tid in C.SUBTOOLS,
                          "rect": (x, cy - ch, x + cw, cy)})
            cy -= ch
        right = max(right, x + cw + 4 * s)
        y = y - h - 8 * s
    return right


def hit(items, px, py):
    """El botón que hay bajo el ratón."""
    for it in items:
        x0, y0, x1, y1 = it["rect"]
        if x0 <= px <= x1 and y0 <= py <= y1:
            return it
    return None


def dropdown(items, tool, sc, limit=None):
    """Lista vertical de subherramientas debajo del botón: [(id, texto, descripción, rect)].
    Si pasa de 'limit' (borde del cubo) se desplaza a la izquierda."""
    base = next((it for it in items if it["id"] == tool), None)
    if base is None or tool not in C.SUBTOOLS:
        return []
    x0, y0, x1, _ = base["rect"]
    w, h = max(190 * sc, x1 - x0), 34 * sc
    if limit is not None and x0 + w > limit:
        x0 = max(limit - w, 0.0)
    return [(sid, name, desc, (x0, y0 - (i + 1) * h - 4 * sc, x0 + w, y0 - i * h - 4 * sc))
            for i, (sid, name, desc) in enumerate(C.SUBTOOLS[tool])]


def inside(rect, px, py):
    return rect[0] <= px <= rect[2] and rect[1] <= py <= rect[3]
