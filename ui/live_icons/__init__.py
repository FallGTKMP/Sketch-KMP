# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos vivos (vectoriales y animados) con la paleta "Blender x FreeCAD".

    color_of(tid)                         color propio del botón (o el acento del tema, según la preferencia)
    draw(tid, cx, cy, k, t, h, alpha)     dibuja el icono; False si no hay icono vivo (entonces se usa el de siempre)

Estilos (Preferencias > Icon style):
    FUSION   colores Blender (naranja, azul) + FreeCAD (rojo, amarillo, verde), cada botón el suyo
    THEME    todos con el acento del tema elegido
    CLASSIC  los iconos PNG de antes (sin iconos vivos)
"""

from __future__ import annotations

from . import constraints, draw_tools, finish, misc, modify, pattern, planes

# --- paleta Blender x FreeCAD (nombres propios) --------------------------------------------------------------
EMBER = (0.96, 0.57, 0.20)      # naranja tipo Blender
SKY = (0.38, 0.62, 0.97)        # azul tipo Blender
CORAL = (0.94, 0.36, 0.36)      # rojo tipo FreeCAD
AMBER = (1.00, 0.80, 0.30)      # amarillo tipo FreeCAD
LEAF = (0.47, 0.85, 0.44)       # verde tipo FreeCAD (sketch bien definido)
LILAC = (0.70, 0.58, 0.98)      # toque propio KMP
INK = (0.94, 0.95, 0.97)
PALETTE = (EMBER, SKY, CORAL, AMBER, LEAF)

COLOR = {
    # dibujo
    "LINE": EMBER, "RECTANGLE": SKY, "CIRCLE": CORAL, "ARC": AMBER, "SLOT": EMBER, "POLYGON": SKY, "SPLINE": CORAL,
    "POINT": AMBER,
    # restricciones: puntos (amarillo), dirección (azul), forma (rojo), candado (naranja)
    "COINCIDENT": AMBER, "MIDPOINT": AMBER, "ONCIRCLE": AMBER, "ONLINE": AMBER,
    "HORIZONTAL": SKY, "VERTICAL": SKY, "PARALLEL": SKY, "PERPENDICULAR": SKY, "COLLINEAR": SKY,
    "TANGENT": CORAL, "CONCENTRIC": CORAL, "EQUAL": CORAL, "FILLET_C": CORAL, "POLYGON_C": CORAL, "FIX": EMBER,
    # modificar
    "TRIM": CORAL, "MOVE": SKY, "ROTATE": AMBER, "SCALE": LEAF, "FILLET": EMBER, "UNFILLET": EMBER, "OFFSET": SKY,
    "CONSTRUCTION": AMBER,
    # patrones
    "MIRROR": SKY, "MIRROR_SYNC": LEAF, "RECTANGULAR": EMBER, "CIRCULAR": CORAL, "EDIT_ARRAY": AMBER,
    # inspeccionar / referencia / seleccionar
    "DIMENSION": SKY, "PROJECT": LEAF, "SELECT": EMBER, "SELECT_CONS": CORAL, "SELECT_DIMS": SKY, "SELECT_SPEC": AMBER,
    # anillo
    "FINISH": LEAF, "SKETCH_MODE": LILAC, "SEARCH": SKY, "THEMES": LILAC, "SELECT_MENU": EMBER,
    "MODE_DISCRETE": SKY, "MODE_CONTINUOUS": EMBER,
    # planos (anillo al empezar un sketch)
    "PLANE_XY": AMBER, "PLANE_XZ": AMBER, "PLANE_YZ": AMBER, "PLANE_VIEW": SKY, "PLANE_FACE": EMBER,
    "PLANE_EDGE": EMBER, "PLANE_VERT": EMBER, "PLANE_EDGE_R": CORAL, "PLANE_VERT_R": CORAL,
    "PLANE_MULTI_U": LEAF, "PLANE_MULTI_P": LILAC,
    # ventanas de cierre y Edit Boolean
    "FIN_YES": LEAF, "FIN_CURVE": EMBER, "FIN_KEEP": SKY, "FIN_DISCARD": CORAL, "FIN_SKETCH": SKY, "FIN_FACE": AMBER, "FIN_BOOLEAN": EMBER,
    "FIN_NEWFACE": AMBER, "FIN_FACECUT": CORAL,
    "BOOL_CUT": CORAL, "BOOL_SLICE": AMBER, "BOOL_INTERSECT": SKY, "BOOL_JOIN": LEAF, "BOOL_INSET": LILAC, "BOOL_EXTRACT": EMBER,
    "EDGE_CHAMFER": EMBER, "EDGE_FILLET": SKY, "EDGE_ARC": LILAC, "EDGE_FCHAMFER": AMBER, "EDGE_FFILLET": LEAF,
    "EDGE_DEPTH": CORAL, "EDGE_FLIP": SKY,
    # Press solid y Edit Press Solid
    "FIN_SOLID": LILAC, "SOLID_ONE": SKY, "SOLID_SYM": LEAF, "SOLID_TWO": AMBER,
    "SEDGE_CHAMFER": EMBER, "SEDGE_FILLET": SKY, "SEDGE_ARC": LILAC, "SEDGE_ECHAMFER": AMBER, "SEDGE_EFILLET": LEAF,
}
WARM = (EMBER, CORAL, AMBER)

ICONS = {}
PARENT = {}
for _m in (draw_tools, modify, pattern, constraints, misc, planes, finish):
    ICONS.update(_m.ICONS)
    PARENT.update(getattr(_m, "PARENT", {}))
PARENT.update(draw_tools.PARENT)

STYLE = ["FUSION"]              # lo cambia la preferencia "Icon style"
CONS_SEL = [(0.80, 0.22, 0.22)]  # rojo clásico de restricciones (preferencia "Constraint highlight")


def sel_color(is_cons, theme_acc):
    """Color del cuadrito de hover/selección: rojo en restricciones, el acento del tema en todo lo demás.
    Los iconos conservan sus propios colores."""
    return tuple(CONS_SEL[0]) if is_cons else tuple(theme_acc[:3])


def _key(tid):
    k = tid[3:] if tid.startswith("CK_") else tid
    return PARENT.get(k, k)


def color_of(tid, theme_acc=None):
    """Color del botón según el estilo."""
    if STYLE[0] != "FUSION":
        return tuple(theme_acc[:3]) if theme_acc is not None else EMBER
    return COLOR.get(_key(tid), tuple(theme_acc[:3]) if theme_acc is not None else EMBER)


def hot_of(main):
    """Segundo color del icono: los cálidos llevan azul Blender, los fríos naranja Blender."""
    if STYLE[0] != "FUSION":
        return tuple(min(1.0, c * 0.55 + 0.45) for c in main)
    return SKY if main in WARM else EMBER


def has(tid):
    return STYLE[0] != "CLASSIC" and tid in ICONS


def _mix(a, b, f):
    return tuple(a[i] + (b[i] - a[i]) * f for i in range(3))


def draw(tid, cx, cy, k, t, h, alpha=1.0, width=1.8, main=None, on_accent=0.0):
    """Dibuja el icono vivo 'tid' centrado en (cx, cy), medio tamaño k px. on_accent (0..1): la ficha ya está
    pintada del color del botón -> el trazo principal se aclara para que se lea."""
    if not has(tid):
        return False
    from ..gpu_draw import draw_batch, flat, lines3d
    try:
        layers = ICONS[tid](t, h)
    except Exception:
        return False
    main = tuple(main[:3]) if main is not None else color_of(tid)
    hot = hot_of(main)
    m = _mix(_mix(main, (1.0, 1.0, 1.0), 0.18 * h), (1.0, 1.0, 1.0), 0.7 * on_accent)
    cols = {"main": (*m, alpha), "ink": (*INK, alpha), "ghost": (*main, 0.38 * alpha), "dim": (0.55, 0.57, 0.62, alpha),
            "hot": (*_mix(hot, (1.0, 1.0, 1.0), 0.15 * h + 0.35 * on_accent), alpha),
            "soft": (*m, 0.22 * alpha), "ax": (*CORAL, alpha), "ay": (*LEAF, alpha), "az": (*SKY, alpha)}
    for i, c in enumerate(PALETTE):
        cols["c%d" % i] = (*c, alpha)
    segs, tris = {}, {}
    for lay in layers:
        kind, data, role = lay[0], lay[1], lay[2]
        if kind == "L":
            if len(data) < 2:
                continue
            key = (role, round(lay[3] if len(lay) > 3 else 1.0, 2))
            s = segs.setdefault(key, [])
            pts = [(cx + x * k, cy + y * k, 0.0) for x, y in data]
            for i in range(len(pts) - 1):
                s += (pts[i], pts[i + 1])
        elif kind == "F":
            t_ = tris.setdefault(role, [])
            for tri in data:
                t_ += [(cx + x * k, cy + y * k, 0.0) for x, y in tri]
        elif kind == "D":
            x, y, r = data
            from ..fx import circle_pts
            ring = circle_pts(cx + x * k, cy + y * k, max(1.1, r * k), 12)
            t_ = tris.setdefault(role, [])
            c0 = (cx + x * k, cy + y * k, 0.0)
            for i in range(12):
                t_ += [c0, (*ring[i], 0.0), (*ring[i + 1], 0.0)]
    for role, pts in tris.items():
        draw_batch(flat(), 'TRIS', pts, cols.get(role, cols["main"]))
    for (role, w), pts in segs.items():
        lines3d(pts, cols.get(role, cols["main"]), width * w)
    return True
