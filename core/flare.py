# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Borde del corte (chamfer / fillet / arco) sin tocar nada más: en vez de biselar la malla cortada (que muerde también sus otras aristas),
el propio cortador se ensancha en la boca (como un embudo). Así el Boolean solo cambia el borde del corte.

Perfil: lista de (o, u): 'o' = cuánto se separa el contorno del sketch hacia fuera y 'u' = cuánto baja desde la superficie.
Empieza en (W, 0) en la superficie y acaba en (0, W) en la pared recta. Los tres biseles se encadenan de fuera hacia dentro
(chamfer, fillet, arco), cada uno con su ancho, así no se pisan. Puro Python, sin Blender."""

from __future__ import annotations

import math


def _piece(o_hi, u_hi, w, n, s):
    """Tramo de ancho w desde (o_hi, u_hi) hasta (o_hi - w, u_hi + w) en n pasos. s=0 recto; s=1 redondeo convexo; s<0 cóncavo (arco hacia dentro)."""
    out = []
    for k in range(1, n + 1):
        t = k / n
        a_l, b_l = w * (1 - t), w * t                       # punto de la recta (chamfer)
        phi = math.radians(-90.0 - 90.0 * t)                # círculo de centro (w, w) y radio w
        a_c, b_c = w + w * math.cos(phi), w + w * math.sin(phi)
        a, b = a_l + s * (a_c - a_l), b_l + s * (b_c - b_l)
        out.append((o_hi - w + a, u_hi + b))
    return out


def profile(chamfer=0.0, fillet=0.0, fillet_seg=4, arc=0.0, arc_seg=6, arch=0.2, limit=None, chamfer_seg=1):
    """Devuelve (puntos, W). 'limit' = hondo máximo (el ensanche total no pasa de ahí). Sin biseles: ([], 0)."""
    ws = [max(chamfer, 0.0), max(fillet, 0.0), max(arc, 0.0)]
    total = sum(ws)
    if total <= 0:
        return [], 0.0
    f = 1.0
    if limit is not None and total > limit:
        f = limit / total
    ws = [w * f for w in ws]
    total *= f
    s_arc = max(-1.0, min(1.0, (arch - 0.5) / 0.45))
    o, u = total, 0.0
    pts = [(o, u)]
    for w, n, s in ((ws[0], max(int(chamfer_seg), 1), 0.0), (ws[1], max(int(fillet_seg), 2), 1.0), (ws[2], max(int(arc_seg), 2), s_arc)):
        if w <= 0:
            continue
        seg = _piece(o, u, w, n, s)
        pts += seg
        o, u = o - w, u + w
    return pts, total


def signed_area(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))


def offset_loop(pts, o, outer):
    """Contorno desplazado 'o' hacia fuera de la forma cortada (un hueco se encoge). Mismo número de vértices, mismo orden."""
    n = len(pts)
    if o == 0 or n < 3:
        return [tuple(p) for p in pts]
    right = (signed_area(pts) > 0) == bool(outer)
    out = []
    for i in range(n):
        p0, p, p1 = pts[i - 1], pts[i], pts[(i + 1) % n]
        ns = []
        for a, b in ((p0, p), (p, p1)):
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = dy / ln, -dx / ln
            ns.append((nx, ny) if right else (-nx, -ny))
        bx, by = ns[0][0] + ns[1][0], ns[0][1] + ns[1][1]
        bl = math.hypot(bx, by)
        if bl < 1e-9:
            bx, by, bl = ns[0][0], ns[0][1], 1.0
        bx, by = bx / bl, by / bl
        k = 1.0 / max(bx * ns[0][0] + by * ns[0][1], 0.35)     # esquina en inglete, con tope para no dispararse
        out.append((p[0] + bx * o * k, p[1] + by * o * k))
    return out


def floor_profile(chamfer=0.0, chamfer_seg=1, fillet=0.0, fillet_seg=4, limit=None):
    """Borde del FONDO del corte (donde acaba la extrusión): el cortador se redondea o se corta en su esquina de abajo, y en la
    pieza queda el rincón del fondo biselado. Devuelve (puntos, W): 'o' negativo = el contorno se mete hacia dentro, 'u' relativo a
    la pared (0 = donde empieza el bisel). El chamfer va primero (junto a la pared) y el fillet después."""
    ws = [max(chamfer, 0.0), max(fillet, 0.0)]
    total = sum(ws)
    if total <= 0:
        return [], 0.0
    if limit is not None and total > limit:
        ws = [w * limit / total for w in ws]
        total = limit
    o, u, pts = 0.0, 0.0, []
    for w, n, circ in ((ws[0], max(int(chamfer_seg), 1), False), (ws[1], max(int(fillet_seg), 2), True)):
        if w <= 0:
            continue
        for k in range(1, n + 1):
            t = k / n
            if circ:
                th = math.radians(90.0 * t)
                pts.append((o - w + w * math.cos(th), u + w * math.sin(th)))
            else:
                pts.append((o - w * t, u + w * t))
        o, u = o - w, u + w
    return pts, total
