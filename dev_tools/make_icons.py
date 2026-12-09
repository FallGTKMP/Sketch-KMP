# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Genera los iconos PNG suaves (con curvas y suavizado) a partir de los datos de ui/icons.py.
Uso:  python3 dev_tools/make_icons.py      (necesita Pillow; solo hace falta al cambiar los iconos)
Cada icono produce  assets/icons/<ID>.png  (reposo) y  <ID>_a.png  (activo, con brillo de neón). Colores por grupo en STYLE."""

import importlib.util
import math
import os
import sys
import types

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "icons")
SS, SIZE = 4, 96                      # supersampling y tamaño final


def load_icons():
    """Carga ICONS y NODES de ui/icons.py sin necesitar Blender (se sustituye el módulo de dibujo)."""
    pkg = types.ModuleType("am"); pkg.__path__ = []
    ui = types.ModuleType("am.ui"); ui.__path__ = []
    gd = types.ModuleType("am.ui.gpu_draw"); gd.strip = gd.draw_square = lambda *a, **k: None
    sys.modules.update({"am": pkg, "am.ui": ui, "am.ui.gpu_draw": gd})
    spec = importlib.util.spec_from_file_location("am.ui.icons", os.path.join(ROOT, "ui", "icons.py"))
    mod = importlib.util.module_from_spec(spec)
    sys.modules["am.ui.icons"] = mod
    spec.loader.exec_module(mod)
    return mod.ICONS, mod.NODES


def to_px(p, k, c):
    return (c + p[0] * k, c - p[1] * k)


DRAW = {"LINE", "RECTANGLE", "CIRCLE", "ARC", "SLOT", "POLYGON", "SPLINE", "POINT"}     # crema con brillo violeta
SELECT = {"SELECT", "SELECT_CONS", "SELECT_DIMS", "SELECT_SPEC"}                                          # naranja
# todo lo demás (Trim ... Circ. Pattern, Inspect, Reference, restricciones) es crema con brillo naranja

STYLE = {   # grupo: (color reposo, color activo, color del brillo, color de los puntos de acento). Todo blanco: el color lo da el tema.
    "draw": ((240, 242, 246), (255, 255, 255), (255, 255, 255), (240, 242, 246)),
    "sel": ((240, 242, 246), (255, 255, 255), (255, 255, 255), (240, 242, 246)),
    "white": ((240, 242, 246), (255, 255, 255), (255, 255, 255), (240, 242, 246)),
}


def _circle(cx, cy, r, a0=0, a1=360, n=40):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# Iconos de las restricciones (CK_<ID>): (líneas, puntos de acento). Coordenadas -1..1 como los demás iconos.
CK = {
    "COINCIDENT": ([_circle(0, 0, .62)], [(0, 0)]),
    "TANGENT": ([[(-.95, .55), (.95, .55)], _circle(0, -.05, .6)], [(0, .55)]),
    "CONCENTRIC": ([_circle(0, 0, .35), _circle(0, 0, .75)], [(0, 0)]),
    "PARALLEL": ([[(-.75, -.75), (.15, .75)], [(-.15, -.75), (.75, .75)]], []),
    "PERPENDICULAR": ([[(-.8, -.7), (.8, -.7)], [(-.1, -.7), (-.1, .8)], [(-.1, -.4), (.2, -.4), (.2, -.7)]], [(-.1, -.7)]),
    "HORIZONTAL": ([[(-.9, 0), (.9, 0)]], [(-.9, 0), (.9, 0)]),
    "COLLINEAR": ([[(-.95, -.55), (-.15, .05)], [(.15, .28), (.95, .88)], [(-.95, -.55), (.95, .88)]][:2], [(-.95, -.55), (-.15, .05), (.15, .28), (.95, .88)]),
    "VERTICAL": ([[(0, -.9), (0, .9)]], [(0, -.9), (0, .9)]),
    "EQUAL": ([[(-.7, .28), (.7, .28)], [(-.7, -.28), (.7, -.28)]], []),
    "MIDPOINT": ([[(-.9, 0), (.9, 0)], [(-.9, -.35), (-.9, .35)], [(.9, -.35), (.9, .35)]], [(0, 0)]),
    "ONCIRCLE": ([_circle(0, 0, .75)], [(.53, .53)]),
    "POLYGON_C": ([_circle(0, 0, .85, 90, 450, 5)[:-1] + [_circle(0, 0, .85, 90, 450, 5)[0]], [(-.3, 0), (.3, 0)], [(-.3, -.2), (.3, -.2)]], []),
    "FILLET_C": ([[(-.85, .85), (-.85, -.1)] + _circle(-.1, -.1, .75, 180, 270, 12) + [(-.1, -.85), (.85, -.85)]], [(-.85, -.1), (-.1, -.85)]),
}


def group_of(tid):
    return "draw" if tid in DRAW else "sel" if tid in SELECT else "white"


def bloom(mask, color, radius, gain):
    """Halo de neón: la máscara desenfocada y reforzada, en el color dado."""
    m = mask.filter(ImageFilter.GaussianBlur(radius * SS)).point(lambda v: min(255, int(v * gain)))
    out = Image.new("RGBA", mask.size, color + (0,))
    out.putalpha(m)
    return out


def make(tid, shapes, nodes):
    """Dos versiones: <ID>.png (reposo) y <ID>_a.png (activo / al pasar el ratón: con brillo de neón)."""
    n = SIZE * SS
    c, k = n / 2, n * 0.34
    line = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(line)
    w = int(SIZE * 0.052 * SS)
    for pl in shapes:
        pts = [to_px(p, k, c) for p in pl]
        if len(pts) > 1:
            d.line(pts, fill=255, width=w, joint="curve")
        for q in (pts[0], pts[-1]) if pts else ():            # puntas redondas
            d.ellipse((q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2), fill=255)
    node = Image.new("L", (n, n), 0)
    if nodes:
        d2 = ImageDraw.Draw(node)
        h = SIZE * 0.07 * SS
        for p in nodes:
            x, y = to_px(p, k, c)
            d2.rounded_rectangle((x - h, y - h, x + h, y + h), radius=h * 0.35, fill=255)
    idle, lit, glow, acc = STYLE[group_of(tid)]
    for suffix, col, halo in (("", idle, False), ("_a", lit, True)):
        out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        if halo:
            both = ImageChops.lighter(line, node)
            out.alpha_composite(bloom(both, glow, 3.0, 0.5))
        core = Image.new("RGBA", (n, n), col + (0,))
        core.putalpha(line)
        out.alpha_composite(core)
        a = Image.new("RGBA", (n, n), acc + (0,))
        a.putalpha(node)
        out.alpha_composite(a)
        out.resize((SIZE, SIZE), Image.LANCZOS).save(os.path.join(OUT, tid + suffix + ".png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    icons, nodes = load_icons()
    for tid, shapes in icons.items():
        make(tid, shapes, nodes.get(tid))
    for cid, (shapes, nd) in CK.items():
        make("CK_" + cid, shapes, nd)
    make("CK_FIX", icons["LOCK"], nodes.get("LOCK"))
    print("iconos:", len(icons) + len(CK) + 1)
