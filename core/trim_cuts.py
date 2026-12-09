# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Trim, paso 1: dónde cortan las demás curvas a una línea, círculo o arco."""

from __future__ import annotations

from . import geometry_2d as geom


def dedupe(vals, eps):
    """Quita valores casi repetidos."""
    out = []
    for v in sorted(vals):
        if not out or abs(v - out[-1]) > eps:
            out.append(v)
    return out


def tangent_points(sk, eid):
    """Puntos donde esta entidad toca a otra según una restricción TANGENT. Una tangencia no cruza, así que
    la intersección normal no la ve; aquí se calcula exacta a partir de centros y radios (el radio no se toca)."""
    out = []
    for c in sk.cons:
        if c["k"] != "TANGENT" or eid not in c["r"]:
            continue
        oid = c["r"][1] if c["r"][0] == eid else c["r"][0]
        if oid not in sk.ents or oid == eid:
            continue
        me, ot = sk.ents[eid], sk.ents[oid]
        if "S" in (me["t"], ot["t"]):                     # spline: el contacto sale de su curva (la spline misma se recorta en trim_spline)
            if me["t"] == "S":
                continue
            from .spline_tan import contact
            p = contact(sk, oid, eid, 1e-3 * max(1.0, sk.extent()))
            if p is not None:
                out.append(p)
            continue
        if "E" in (me["t"], ot["t"]):                     # elipse: el punto de contacto sale de su forma
            if me["t"] == ot["t"]:                        # elipse - elipse: el punto de contacto de su tangencia
                from .ellipse_tan import contact as ee_contact
                from .trim_ellipse import on_range, frame
                p = ee_contact(sk, c["r"][0], c["r"][1], c.get("m", "ext"))
                ec, rx, ry, rot = frame(sk, oid)
                if on_range(ot, geom.ellipse_param(ec, rx, ry, rot, p)):
                    out.append(p)
                continue
            from .trim_ellipse import contact, on_range, frame
            el, other = (eid, oid) if me["t"] == "E" else (oid, eid)
            p = contact(sk, el, other, c.get("m") == "far")
            if ot["t"] == "A" and not geom.in_arc(geom.angle_of(sk.center_radius(oid)[0], p), ot["a0"], ot["a1"], 1e-7):
                continue
            if ot["t"] == "E":
                ec, rx, ry, rot = frame(sk, oid)
                if not on_range(ot, geom.ellipse_param(ec, rx, ry, rot, p)):
                    continue
            out.append(p)
            continue
        if me["t"] == "L" and ot["t"] == "L":
            continue
        if me["t"] == "L":
            a, b = sk.line_ends(eid)
            cen, _r = sk.center_radius(oid)
            t = geom.seg_param(cen, a, b)
            p = geom.lerp(a, b, t)
            if ot["t"] == "A" and not geom.in_arc(geom.angle_of(cen, p), ot["a0"], ot["a1"], 1e-7):
                continue
        elif ot["t"] == "L":
            a, b = sk.line_ends(oid)
            cen, rad = sk.center_radius(eid)
            t = geom.seg_param(cen, a, b)
            if not -1e-9 <= t <= 1 + 1e-9:
                continue
            f = geom.lerp(a, b, t)
            if geom.dist(f, cen) < 1e-12:
                continue
            u = geom.unit(geom.sub(f, cen))
            p = geom.add(cen, geom.mul(u, rad))
        else:
            (c1, r1), (c2, r2) = sk.center_radius(eid), sk.center_radius(oid)
            if geom.dist(c1, c2) < 1e-12:
                continue
            u = geom.unit(geom.sub(c2, c1))
            sign = 1.0 if (c.get("m", "ext") == "ext" or r1 > r2) else -1.0
            p = geom.add(c1, geom.mul(u, sign * r1))
            if ot["t"] == "A" and not geom.in_arc(geom.angle_of(c2, p), ot["a0"], ot["a1"], 1e-7):
                continue
        out.append(p)
    return out


def line_cuts(sk, eid):
    """Dónde cortan las otras curvas a esta línea (de 0 a 1)."""
    a, b = sk.line_ends(eid)
    ts = []
    for oid, o in sk.ents.items():
        if oid == eid:
            continue
        if o["t"] == "L":
            c, d = sk.line_ends(oid)
            r = geom.line_line(a, b, c, d)
            if r and -1e-9 <= r[1] <= 1 + 1e-9:
                ts.append(r[0])
        elif o["t"] == "E":
            from .trim_ellipse import line_cut_params
            ts += [u for u in line_cut_params(sk, oid, a, b)]
        elif o["t"] in ("C", "A"):
            cen, rad = sk.center_radius(oid)
            for t in geom.line_circle(a, b, cen, rad):
                if o["t"] == "A" and not geom.in_arc(geom.angle_of(cen, geom.lerp(a, b, t)), o["a0"], o["a1"], 1e-7):
                    continue
                ts.append(t)
    ts += [geom.seg_param(p, a, b) for p in tangent_points(sk, eid)]       # puntos de tangencia
    from .trim_spline import line_params
    ts += line_params(sk, eid)                                              # splines que cruzan
    return dedupe([t for t in ts if 1e-9 < t < 1 - 1e-9], 1e-7)


def angle_cuts(sk, eid):
    """En qué ángulos cortan las otras curvas a este círculo o arco."""
    cen, rad = sk.center_radius(eid)
    out = []
    for oid, o in sk.ents.items():
        if oid == eid:
            continue
        pts = []
        if o["t"] == "L":
            c, d = sk.line_ends(oid)
            pts = [geom.lerp(c, d, t) for t in geom.line_circle(c, d, cen, rad) if -1e-9 <= t <= 1 + 1e-9]
        elif o["t"] in ("C", "A"):
            c2, r2 = sk.center_radius(oid)
            pts = geom.circle_circle(cen, rad, c2, r2)
            if o["t"] == "A":
                pts = [p for p in pts if geom.in_arc(geom.angle_of(c2, p), o["a0"], o["a1"], 1e-7)]
        out += [geom.angle_of(cen, p) % geom.TAU for p in pts]
    out += [geom.angle_of(cen, p) % geom.TAU for p in tangent_points(sk, eid)]
    from .trim_ellipse import cuts_on_round
    from .trim_spline import round_angles
    out += cuts_on_round(sk, eid, cen, rad)
    out += [a for a in round_angles(sk, eid, cen, rad) if sk.ents[eid]["t"] == "C" or geom.in_arc(a, sk.ents[eid]["a0"], sk.ents[eid]["a1"], 1e-7)]
    return dedupe(out, 1e-7)
