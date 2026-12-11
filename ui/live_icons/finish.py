# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos animados de las ventanas de cierre (Finish sketch, Boolean modes, Press solid) y de los cuadros Edit Boolean
y Edit Press Solid (modos, extensiones y biseles). f(t, h): t = reloj, h = 0..1 ratón encima."""

from __future__ import annotations

import math

from .prims import D, F, L, arc, arrow_head, circle, loop, partial, quad_tris, rect
from .planes import iso

TAU = math.tau


def _ping(t, h, s=0.6):
    """0..1 que va y vuelve (suave) solo con el ratón encima; en reposo = 1 (estado final)."""
    return 1.0 - h + h * (0.5 - 0.5 * math.cos(TAU * s * t))


# ----------------------------------------------------------------- Finish sketch
def fin_yes(t, h):
    f = 1.0 - h + h * min(1.0, loop(t, 0.6) * 1.5)
    return [L(circle(0, 0, 0.88, 36), "main", 1.1), L(partial([(-0.48, 0.0), (-0.12, -0.38), (0.55, 0.42)], f), "ink", 1.6)]


def fin_keep(t, h):
    w = 9 * h * math.sin(TAU * 0.9 * t)
    from .prims import rot
    pen = rot([(-0.5, -0.5), (0.6, 0.6)], w, -0.5, -0.5)
    return [L([(-0.95, -0.82), (0.9, -0.82)], "ghost", 0.8), L(pen, "main", 2.2), F(arrow_head((-0.66, -0.66), (-0.35, -0.35), 0.28), "hot")]


def fin_discard(t, h):
    lid = 0.12 * h * abs(math.sin(TAU * 1.0 * t))
    body = [(-0.55, 0.45), (-0.45, -0.85), (0.45, -0.85), (0.55, 0.45)]
    return [L([(-0.7, 0.55 + lid), (0.7, 0.55 + lid)], "main", 1.3), L([(-0.2, 0.55 + lid), (-0.15, 0.75 + lid), (0.15, 0.75 + lid), (0.2, 0.55 + lid)], "main", 1.0),
            L(body, "main", 1.1), L([(-0.18, 0.25), (-0.15, -0.6)], "ink", 0.8), L([(0.18, 0.25), (0.15, -0.6)], "ink", 0.8)]


def fin_curve(t, h):
    """Continuous: la salida es una curva de Blender: curva Bézier con sus asas que se mecen."""
    sw = 0.25 * h * math.sin(TAU * 0.7 * t)
    p0, p3 = (-0.9, -0.45), (0.9, 0.35)
    p1, p2 = (-0.35, 0.75 + sw), (0.3, -0.75 - sw)
    curve = []
    for i in range(25):
        u = i / 24
        a = ((1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3)
        curve.append((a[0] * p0[0] + a[1] * p1[0] + a[2] * p2[0] + a[3] * p3[0], a[0] * p0[1] + a[1] * p1[1] + a[2] * p2[1] + a[3] * p3[1]))
    out = [L([p0, p1], "ghost", 0.8), L([p3, p2], "ghost", 0.8), L(curve, "main", 1.4), D(*p0, 0.1, "ink"), D(*p3, 0.1, "ink"),
           D(*p1, 0.08, "hot"), D(*p2, 0.08, "hot")]
    if h > 0.01:
        from .prims import point_at
        out.append(D(*point_at(curve, loop(t, 0.5)), 0.12, "hot"))
    return out


def fin_sketch(t, h):
    """Sketch object: el dibujo se levanta como un objeto propio (con su origen)."""
    up = 0.14 * h * math.sin(TAU * 0.7 * t)
    shape = [(x, y + up) for x, y in rect(-0.85, -0.35, 0.3, 0.55)]
    circ = [(x, y + up) for x, y in circle(0.42, -0.1, 0.42, 26)]
    return [L([(-0.95, -0.85), (0.95, -0.85)], "ghost", 0.8), L(shape, "main", 1.1), L(circ, "main", 1.1),
            D(-0.85, -0.35 + up, 0.09), D(0.3, 0.55 + up, 0.09), D(-0.1, 0.1 + up, 0.12, "hot")]


def fin_face(t, h):
    """Face sketch: la figura cerrada se rellena; la línea suelta se queda como línea."""
    f = _ping(t, h)
    sq = rect(-0.85, -0.6, 0.35, 0.6)
    s = 0.15 + 0.85 * f
    inner = quad_tris(-0.25 - 0.6 * s, -0.6 * s, -0.25 + 0.6 * s, 0.6 * s)
    return [F(inner, "soft"), L(sq, "main", 1.2), L([(0.55, -0.6), (0.95, 0.55)], "ink", 1.0), D(0.55, -0.6, 0.08), D(0.95, 0.55, 0.08)]


def fin_boolean(t, h):
    """Boolean modes: un cuadrado y un círculo que se cruzan; la parte común late."""
    dx = 0.12 * h * math.sin(TAU * 0.6 * t)
    return [L(rect(-0.9, -0.6, 0.25 + dx * 0.5, 0.6), "main", 1.1), L(circle(0.35 - dx, 0, 0.58, 30), "hot", 1.1),
            F(quad_tris(-0.23 - dx * 0.5, -0.55, 0.25 + dx * 0.5, 0.55), "soft")]


def fin_newface(t, h):
    """Create new face: una cara nueva aparece en la malla."""
    f = _ping(t, h)
    out = [L(rect(-0.9, -0.75, 0.9, 0.75), "ghost", 0.8), L([(0, -0.75), (0, 0.75)], "ghost", 0.7), L([(-0.9, 0), (0.9, 0)], "ghost", 0.7)]
    s = 0.2 + 0.8 * f
    cx, cy = 0.45, 0.38
    out += [F(quad_tris(cx - 0.4 * s, cy - 0.33 * s, cx + 0.4 * s, cy + 0.33 * s), "soft"),
            L(rect(cx - 0.4 * s, cy - 0.33 * s, cx + 0.4 * s, cy + 0.33 * s), "main", 1.1)]
    return out


def fin_facecut(t, h):
    """Face cut: el contorno corta la cara (se dibuja solo)."""
    f = 1.0 - h + h * min(1.0, loop(t, 0.6) * 1.4)
    return [F(quad_tris(-0.9, -0.75, 0.9, 0.75), "soft"), L(rect(-0.9, -0.75, 0.9, 0.75), "ink", 0.9),
            L(partial(circle(0, 0, 0.45, 30), f), "main", 1.4)]


# ----------------------------------------------------------------- modos de Boolean (cubo en isométrica)
_S = 0.62


def _box(dz=0.0, role="ink", w=0.9):
    s = _S
    e = [((-s, -s, s), (s, -s, s)), ((s, -s, s), (s, s, s)), ((s, s, s), (-s, s, s)), ((-s, s, s), (-s, -s, s)),
         ((s, -s, s), (s, -s, -s)), ((s, s, s), (s, s, -s)), ((-s, s, s), (-s, s, -s)), ((s, -s, -s), (s, s, -s)),
         ((s, s, -s), (-s, s, -s))]
    return [L([iso(a[0], a[1], a[2] + dz), iso(b[0], b[1], b[2] + dz)], role, w) for a, b in e]


def _ring3(z, r=0.32, n=22):
    return [iso(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z) for i in range(n + 1)]


def bool_cut(t, h):
    """Difference: un cilindro baja y deja su agujero en el cubo."""
    d = 0.9 * _ping(t, h, 0.5)                              # cuánto entró el cortador
    top = _S
    out = _box()
    out.append(L(_ring3(top), "main", 1.2))
    if d > 0.05:
        out.append(L(_ring3(top - min(d, 1.2) * 0.7), "ghost", 0.9))
        for a in (0.0, math.pi):
            x, y = 0.32 * math.cos(a), 0.32 * math.sin(a)
            out.append(L([iso(x, y, top), iso(x, y, top - min(d, 1.2) * 0.7)], "ghost", 0.8))
    lift = (1.0 - _ping(t, h, 0.5)) * 0.6
    out.append(L(_ring3(top + 0.15 + lift), "hot", 1.0))
    return out


def bool_slice(t, h):
    """Slice: un plano corta el cubo y la parte quitada se separa como otro objeto."""
    sep = 0.28 * _ping(t, h, 0.5)
    s = _S
    out = []
    for a, b in (((-s, -s, s), (0.1, -s, s)), ((0.1, -s, s), (0.1, s, s)), ((0.1, s, s), (-s, s, s)), ((-s, s, s), (-s, -s, s)),
                 ((-s, s, s), (-s, s, -s)), ((0.1, s, s), (0.1, s, -s)), ((0.1, s, -s), (-s, s, -s))):
        out.append(L([iso(*a), iso(*b)], "ink", 0.9))
    for a, b in (((0.1, -s, s), (s, -s, s)), ((s, -s, s), (s, s, s)), ((s, s, s), (0.1, s, s)), ((s, -s, s), (s, -s, -s)),
                 ((s, s, s), (s, s, -s)), ((s, -s, -s), (s, s, -s)), ((s, s, -s), (0.1, s, -s)), ((0.1, s, s), (0.1, s, -s))):
        out.append(L([iso(a[0] + sep, a[1] - sep * 0.3, a[2] + sep * 0.4), iso(b[0] + sep, b[1] - sep * 0.3, b[2] + sep * 0.4)], "main", 1.1))
    return out


def bool_intersect(t, h):
    """Intersect: dos círculos; solo queda la parte común (la lente se enciende)."""
    dx = 0.42 + 0.1 * h * math.sin(TAU * 0.6 * t)
    a1 = math.degrees(math.acos(min(1.0, dx / 0.62)))
    lens = arc(-dx, 0, 0.62, -a1, a1, 14) + arc(dx, 0, 0.62, 180 - a1, 180 + a1, 14)
    tris = [((0, 0), lens[i], lens[i + 1]) for i in range(len(lens) - 1)]
    return [L(circle(-dx, 0, 0.62, 32), "ghost", 0.9), L(circle(dx, 0, 0.62, 32), "ghost", 0.9), F(tris, "soft"), L(lens + lens[:1], "main", 1.3)]


def bool_join(t, h):
    """Join: un cuadrado y un círculo que se unen en una sola silueta."""
    f = _ping(t, h, 0.5)
    dx = 0.35 * (1 - f)
    sq = rect(-0.9 - dx, -0.55, 0.15 - dx, 0.55)
    cc = circle(0.38 + dx, 0, 0.55, 30)
    out = [F(quad_tris(-0.9 - dx, -0.55, 0.15 - dx, 0.55), "soft"),
           F([((0.38 + dx, 0), cc[i], cc[i + 1]) for i in range(30)], "soft"), L(sq, "main", 1.1), L(cc, "main", 1.1)]
    return out


def bool_inset(t, h):
    """Inset: un rebaje poco profundo que baja y sube."""
    d = 0.22 * _ping(t, h, 0.6)
    s = _S
    out = _box()
    q = 0.32
    top = [iso(-q, -q, s), iso(q, -q, s), iso(q, q, s), iso(-q, q, s), iso(-q, -q, s)]
    bot = [iso(-q, -q, s - d), iso(q, -q, s - d), iso(q, q, s - d), iso(-q, q, s - d), iso(-q, -q, s - d)]
    out += [L(top, "main", 1.1), L(bot, "hot", 1.0), L([top[0], bot[0]], "ghost", 0.8), L([top[1], bot[1]], "ghost", 0.8),
            L([top[2], bot[2]], "ghost", 0.8)]
    return out


def bool_extract(t, h):
    """Extract: lo que está dentro de la forma sale copiado como un objeto nuevo (sube)."""
    up = 0.4 * _ping(t, h, 0.5)
    s = _S
    out = _box(role="ghost")
    q = 0.28
    pts = [(-q, -q), (q, -q), (q, q), (-q, q), (-q, -q)]
    out.append(L([iso(x, y, s) for x, y in pts], "ink", 0.9))
    out.append(L([iso(x, y, s + up) for x, y in pts], "main", 1.2))
    out.append(L([iso(x, y, s + up + 0.2) for x, y in pts], "main", 1.0))
    for x, y in pts[:3]:
        out.append(L([iso(x, y, s + up), iso(x, y, s + up + 0.2)], "main", 0.9))
    return out


# ----------------------------------------------------------------- biseles del corte (perfil de un rebaje visto de lado)
def _pocket(mouth, floor, w):
    """Perfil del corte: superficie, pared y fondo. mouth/floor: None, 'chamfer', 'fillet' o 'arc'. w: tamaño del bisel."""
    top_y, bot_y, xw = 0.55, -0.55, 0.32

    def toward(p, q, d):
        L_ = math.dist(p, q) or 1.0
        return (p[0] + (q[0] - p[0]) / L_ * d, p[1] + (q[1] - p[1]) / L_ * d)

    def corner(p_from, p_corner, p_to, kind):
        """Esquina p_corner sin bisel, con chaflán (recta), fillet (curva) o arco (curva suave)."""
        if kind is None or w <= 0.01:
            return [p_corner]
        a, b = toward(p_corner, p_from, w), toward(p_corner, p_to, w)
        if kind == "chamfer":
            return [a, b]
        bulge = 1.0 if kind == "fillet" else 0.45
        out = []
        for i in range(9):
            u = i / 8
            lin = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            q = ((1 - u) ** 2 * a[0] + 2 * u * (1 - u) * p_corner[0] + u * u * b[0],
                 (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * p_corner[1] + u * u * b[1])
            out.append((lin[0] + (q[0] - lin[0]) * bulge, lin[1] + (q[1] - lin[1]) * bulge))
        return out

    L0, C1, C2, C3, C4, R0 = (-1.0, top_y), (-xw, top_y), (-xw, bot_y), (xw, bot_y), (xw, top_y), (1.0, top_y)
    pts = [L0] + corner(L0, C1, C2, mouth) + corner(C1, C2, C3, floor) + corner(C2, C3, C4, floor) + corner(C3, C4, R0, mouth) + [R0]
    return pts


def _edge(t, h, mouth, floor, role_on="main"):
    w = 0.22 + 0.1 * h * math.sin(TAU * 0.9 * t)
    plain = _pocket(None, None, 0)
    prof = _pocket(mouth, floor, w)
    solid = [(-1.0, -0.9), (1.0, -0.9)]
    return [L(plain, "ghost", 0.8), L([(-1.0, 0.55), (-1.0, -0.9)] + solid + [(1.0, 0.55)], "ink", 0.7),
            L(prof, role_on, 1.4)]


def edge_chamfer(t, h):
    return _edge(t, h, "chamfer", None)


def edge_fillet(t, h):
    return _edge(t, h, "fillet", None)


def edge_arc(t, h):
    return _edge(t, h, "arc", None)


def edge_fchamfer(t, h):
    return _edge(t, h, None, "chamfer")


def edge_ffillet(t, h):
    return _edge(t, h, None, "fillet")


def edge_depth(t, h):
    """Profundidad: flecha que entra y sale del corte."""
    d = 0.3 + 0.35 * (0.5 + 0.5 * math.sin(TAU * 0.8 * t)) * h + 0.35 * (1 - h)
    prof = [(-1.0, 0.55), (-0.32, 0.55), (-0.32, 0.55 - d * 1.4), (0.32, 0.55 - d * 1.4), (0.32, 0.55), (1.0, 0.55)]
    return [L(prof, "main", 1.3), L([(0.72, 0.55), (0.72, 0.55 - d * 1.4)], "hot", 0.9),
            F(arrow_head((0.72, 0.55 - d * 1.4), (0.72, 0.55), 0.2), "hot")]


def flip(t, h):
    a = 180 * _ping(t, h, 0.5)
    from .prims import rot
    top = rot(arc(0, 0, 0.62, 20, 160, 12), a)
    bot = rot(arc(0, 0, 0.62, 200, 340, 12), a)
    return [L(top, "main", 1.2), F(arrow_head(top[-1], top[-3], 0.28), "main"), L(bot, "hot", 1.2), F(arrow_head(bot[-1], bot[-3], 0.28), "hot")]


# ----------------------------------------------------------------- Press solid (sólido extruido, en isométrica)
_SQ = 0.5


def _prism(z0, z1, role_top="main", role_side="main", fill_top=True, shape=None):
    """Prisma de base cuadrada (o 'shape' [(x, y)] cerrado) entre las alturas z0 y z1, en isométrica."""
    s = _SQ
    pts = shape or [(-s, -s), (s, -s), (s, s), (-s, s)]
    lo = [iso(x, y, z0) for x, y in pts]
    hi = [iso(x, y, z1) for x, y in pts]
    out = []
    if fill_top:
        out.append(F([(hi[0], hi[i], hi[i + 1]) for i in range(1, len(hi) - 1)], "soft"))
        if not shape:                                       # las dos caras de delante, un poco más tenues
            for a, b in ((1, 2), (2, 3)):
                out.append(F([(lo[a], lo[b], hi[b]), (lo[a], hi[b], hi[a])], "soft"))
    if shape:
        out.append(L(lo + lo[:1], "ghost", 0.9))
    else:                                                   # base: delante firme, detrás tenue (oculta)
        out.append(L([lo[1], lo[2], lo[3]], role_side, 1.0))
        out.append(L([lo[3], lo[0], lo[1]], "ghost", 0.8))
    out.append(L(hi + hi[:1], role_top, 1.2))
    vis = range(len(pts)) if shape else (1, 2, 3)          # aristas verticales que se ven (la de atrás no)
    for i in vis:
        out.append(L([lo[i], hi[i]], role_side, 1.0))
    if not shape:
        out.append(L([lo[0], hi[0]], "ghost", 0.7))
    return out


def _plane(z=0.0, r=0.95, role="ghost"):
    return L([iso(-r, -r, z), iso(r, -r, z), iso(r, r, z), iso(-r, r, z), iso(-r, -r, z)], role, 0.8)


def _arrow3(z0, z1, role="hot"):
    """Flecha vertical (en el centro del prisma) de z0 a z1."""
    a, b = iso(0, 0, z0), iso(0, 0, z1)
    if math.dist(a, b) < 0.08:
        return []
    return [L([a, b], role, 1.0), F(arrow_head(b, a, 0.2), role)]


def fin_solid(t, h):
    """Press solid: el dibujo plano se levanta como un sólido (el prisma crece y vuelve)."""
    f = 0.25 + 0.75 * _ping(t, h, 0.55)
    z0 = -0.45
    hgt = 1.05 * f
    return [L([iso(-0.75, -0.75, z0), iso(0.75, -0.75, z0), iso(0.75, 0.75, z0), iso(-0.75, 0.75, z0), iso(-0.75, -0.75, z0)], "ink", 0.8)] \
        + _prism(z0, z0 + hgt) + _arrow3(z0 + hgt, z0 + hgt + 0.34)


def solid_one(t, h):
    """Un lado: el sólido sale del plano del sketch hacia un lado."""
    f = 0.25 + 0.75 * _ping(t, h, 0.55)
    return [_plane(-0.4)] + _prism(-0.4, -0.4 + 1.0 * f) + _arrow3(-0.4 + 1.0 * f, -0.4 + 1.0 * f + 0.3)


def solid_sym(t, h):
    """Simétrico: crece igual a los dos lados del plano."""
    f = 0.25 + 0.75 * _ping(t, h, 0.55)
    d = 0.62 * f
    out = _prism(-d, d)
    out.append(_plane(0.0, 0.95, "hot"))
    out += _arrow3(d, d + 0.28) + _arrow3(-d, -d - 0.28)
    return out


def solid_two(t, h):
    """Dos lados: una distancia a cada lado, cada una la suya."""
    f = _ping(t, h, 0.55)
    up = 0.35 + 0.5 * f
    dn = 0.28 + 0.18 * (1 - f)
    out = _prism(-dn, up)
    out.append(_plane(0.0, 0.95, "hot"))
    out += _arrow3(up, up + 0.26) + _arrow3(-dn, -dn - 0.22, "main")
    return out


def _corner(p_from, p_corner, p_to, kind, w):
    """Esquina sin bisel, con chaflán (recta), fillet (curva) o arco (curva suave)."""
    if kind is None or w <= 0.01:
        return [p_corner]

    def toward(p, q, d):
        L_ = math.dist(p, q) or 1.0
        return (p[0] + (q[0] - p[0]) / L_ * d, p[1] + (q[1] - p[1]) / L_ * d)
    a, b = toward(p_corner, p_from, w), toward(p_corner, p_to, w)
    if kind == "chamfer":
        return [a, b]
    bulge = 1.0 if kind == "fillet" else 0.45
    out = []
    for i in range(9):
        u = i / 8
        lin = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        q = ((1 - u) ** 2 * a[0] + 2 * u * (1 - u) * p_corner[0] + u * u * b[0],
             (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * p_corner[1] + u * u * b[1])
        out.append((lin[0] + (q[0] - lin[0]) * bulge, lin[1] + (q[1] - lin[1]) * bulge))
    return out


def _sedge(t, h, start, end):
    """Perfil del sólido visto de lado: abajo el plano del sketch (inicio), arriba el otro extremo (final).
    Se biselan las esquinas pedidas y el ancho del bisel late con el ratón."""
    w = 0.24 + 0.1 * h * math.sin(TAU * 0.9 * t)
    x0, x1, y0, y1 = -0.55, 0.55, -0.62, 0.62
    BL, BR, TR, TL = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
    prof = (_corner(TL, BL, BR, start, w) + _corner(BL, BR, TR, start, w)
            + _corner(BR, TR, TL, end, w) + _corner(TR, TL, BL, end, w))
    prof.append(prof[0])
    plain = [BL, BR, TR, TL, BL]
    tris = [(prof[0], prof[i], prof[i + 1]) for i in range(1, len(prof) - 2)]
    return [F(tris, "soft"), L(plain, "ghost", 0.8), L([(-0.98, y0), (0.98, y0)], "ink", 0.8), L(prof, "main", 1.4)]


def sedge_chamfer(t, h):
    return _sedge(t, h, "chamfer", None)


def sedge_fillet(t, h):
    return _sedge(t, h, "fillet", None)


def sedge_arc(t, h):
    return _sedge(t, h, "arc", None)


def sedge_echamfer(t, h):
    return _sedge(t, h, None, "chamfer")


def sedge_efillet(t, h):
    return _sedge(t, h, None, "fillet")


ICONS = {"FIN_YES": fin_yes, "FIN_KEEP": fin_keep, "FIN_DISCARD": fin_discard,
         "FIN_SKETCH": fin_sketch, "FIN_CURVE": fin_curve, "FIN_FACE": fin_face, "FIN_BOOLEAN": fin_boolean,
         "FIN_NEWFACE": fin_newface, "FIN_FACECUT": fin_facecut,
         "BOOL_CUT": bool_cut, "BOOL_SLICE": bool_slice, "BOOL_INTERSECT": bool_intersect, "BOOL_JOIN": bool_join,
         "BOOL_INSET": bool_inset, "BOOL_EXTRACT": bool_extract,
         "EDGE_CHAMFER": edge_chamfer, "EDGE_FILLET": edge_fillet, "EDGE_ARC": edge_arc,
         "EDGE_FCHAMFER": edge_fchamfer, "EDGE_FFILLET": edge_ffillet, "EDGE_DEPTH": edge_depth, "EDGE_FLIP": flip,
         "FIN_SOLID": fin_solid, "SOLID_ONE": solid_one, "SOLID_SYM": solid_sym, "SOLID_TWO": solid_two,
         "SEDGE_CHAMFER": sedge_chamfer, "SEDGE_FILLET": sedge_fillet, "SEDGE_ARC": sedge_arc,
         "SEDGE_ECHAMFER": sedge_echamfer, "SEDGE_EFILLET": sedge_efillet}
