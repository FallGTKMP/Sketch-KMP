# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Genera los iconos de la barra de herramientas (T) en el formato de iconos de herramienta de Blender (.dat):
assets/tool_icons/<ID>.dat, a partir de los mismos dibujos vectoriales que los PNG (ui/icons.py y CK de make_icons.py).

Formato .dat de Blender: b"VCO" + versión 0 + ancho, alto (255) + x0, y0 (0), luego las coordenadas de todos los
triángulos (x, y en bytes, y hacia arriba) y después sus colores RGBA (un color por vértice).
Uso:  python3 dev_tools/make_tool_icons.py      (no necesita Blender ni Pillow)"""

import importlib.util
import math
import os
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "assets", "tool_icons")

WHITE = (229, 229, 229, 255)          # trazo, como los iconos de Blender
ACCENT = (117, 255, 175, 255)         # acento verde de los iconos de Blender
SCALE = 96.0                          # -1..1  ->  128 +- 96
WIDTH = 8.0                           # medio grosor del trazo (unidades del icono 0..255)
NODE_R = 15.0                         # radio de los puntos de acento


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


def _load():
    icons, nodes = load_icons()
    return icons, nodes, CK


def _px(p):
    return (128.0 + p[0] * SCALE, 128.0 + p[1] * SCALE)


def _disc(c, r, n=10):
    pts = [(c[0] + r * math.cos(math.tau * i / n), c[1] + r * math.sin(math.tau * i / n)) for i in range(n)]
    return [(c, pts[i], pts[(i + 1) % n]) for i in range(n)]


def _stroke(pl, w):
    """Polilínea -> triángulos: un rectángulo por tramo y un disco pequeño en cada unión (sin huecos)."""
    tris = []
    pts = [_px(p) for p in pl]
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        nx, ny = -dy / L * w, dx / L * w
        q = [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]
        tris += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    for p in pts:
        tris += _disc(p, w, 8)
    return tris


def write_dat(path, tris_cols):
    def b(v):
        return max(0, min(255, int(round(v))))
    coords, cols = bytearray(), bytearray()
    for tri, col in tris_cols:
        for x, y in tri:
            coords += bytes((b(x), b(y)))
        for _ in range(3):
            cols += bytes(col)
    with open(path, "wb") as f:
        f.write(b"VCO" + bytes((0, 255, 255, 0, 0)) + coords + cols)


def make(name, shapes, nodes):
    out = []
    for pl in shapes or []:
        if len(pl) >= 2:
            out += [(t, WHITE) for t in _stroke(pl, WIDTH)]
    for p in nodes or []:
        out += [(t, ACCENT) for t in _disc(_px(p), NODE_R, 12)]
    if out:
        write_dat(os.path.join(OUT, name + ".dat"), out)
        return True
    return False


def main():
    os.makedirs(OUT, exist_ok=True)
    icons, nodes, ck = _load()
    n = 0
    for tid, shapes in icons.items():
        n += make(tid, shapes, nodes.get(tid))
    for cid, (shapes, nd) in ck.items():
        n += make("CK_" + cid, shapes, nd)
    n += make("CK_FIX", icons.get("LOCK"), nodes.get("LOCK"))
    # Point on line / spline: un punto sobre una línea
    n += make("CK_ONLINE", [[(-.9, -.5), (.9, .5)]], [(0.0, 0.0)])
    print("tool icons:", n, "->", OUT)


if __name__ == "__main__":
    main()
