# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Simetría paramétrica: las copias de un Mirror sincronizado siguen a lo original y a la línea eje."""

from __future__ import annotations

import math

from . import geometry_2d as geom


class MirrorMixin:
    """Restricción MIRROR_C: {"axes": [líneas], "pairs": [[original, copia, eje], ...], "sync": True/False}."""

    def mirror_cons(self, only_sync=False):
        return [c for c in self.cons if c["k"] == "MIRROR_C" and (c.get("sync", True) or not only_sync)]

    def prune_mirrors(self):
        """Quita de los Mirror lo que ya no existe; si no queda nada, el Mirror desaparece."""
        for c in self.cons:
            if c["k"] == "MIRROR_C":
                c["pairs"] = [p for p in c["pairs"] if all(x in self.ents for x in p)]
                c["axes"] = [a for a in c["axes"] if a in self.ents]
                c["r"] = sorted({x for p in c["pairs"] for x in p} | set(c["axes"]))
        self.cons = [c for c in self.cons if c["k"] != "MIRROR_C" or c["pairs"]]

    def mirror_source(self, eid):
        """Si eid es la copia de un Mirror sincronizado, devuelve su original; si no, el mismo eid."""
        for c in self.mirror_cons(True):
            for s, cp, _ax in c["pairs"]:
                if cp == eid:
                    return s
        return eid

    def mirror_adjust(self, anchored):
        """Una copia sincronizada queda totalmente definida (blanca) solo si su original y su eje lo están."""
        res = set(anchored)
        for c in self.mirror_cons(True):
            for s, cp, ax in c["pairs"]:
                if s in res and ax in res:
                    res.add(cp)
                else:
                    res.discard(cp)
        return self.clone_adjust(res)

    def ellipse_axis(self, eid, which):
        """Extremos del eje 'A' (rx) o 'B' (ry) de una elipse."""
        e = self.ents[eid]
        c = tuple(self.pts[e["c"]])
        r, ang = (e["rx"], e["rot"]) if which == "A" else (e["ry"], e["rot"] + math.pi / 2)
        return geom.polar(c, -r, ang), geom.polar(c, r, ang)

    def sync_ellipse_arcs(self):
        """Un tramo de elipse manda por sus dos extremos (son puntos que pueden estar atados a otra curva):
        de ellos salen los parámetros t0 y t1 con los que se dibuja."""
        for e in self.ents.values():
            if e["t"] == "E" and "a" in e and "b" in e and e["a"] in self.pts and e["b"] in self.pts:
                c = tuple(self.pts[e["c"]])
                e["t0"] = geom.ellipse_param(c, e["rx"], e["ry"], e["rot"], tuple(self.pts[e["a"]]))
                e["t1"] = geom.ellipse_param(c, e["rx"], e["ry"], e["rot"], tuple(self.pts[e["b"]]))

    def sync_mirrors(self):
        """Recoloca las copias de los Mirror sincronizados como reflejo exacto de sus originales."""
        self.sync_ellipse_arcs()
        from . import offset_link
        offset_link.sync(self)                            # paralelas (Offset) de elipses y splines
        for c in self.mirror_cons(True):
            srcp = set()
            for s, _cp, _ax in c["pairs"]:
                if s in self.ents:
                    srcp.update(self.ent_points(s))
            for s, cp, ax in c["pairs"]:
                if s not in self.ents or cp not in self.ents or ax not in self.ents or self.ents[ax]["t"] != "L":
                    continue
                A, B = self.line_ends(ax)
                if geom.dist(A, B) < 1e-12:
                    continue
                u = geom.unit(geom.sub(B, A))
                phi = math.atan2(u[1], u[0])

                def R(p, A=A, u=u):
                    v = geom.sub(p, A)
                    proj = geom.mul(u, geom.dot(v, u))
                    return geom.add(A, geom.sub(geom.mul(proj, 2), v))

                def put(pid, pos, srcp=srcp):
                    if pid not in srcp and not pid.startswith(("o0", "rm")):
                        self.pts[pid] = [float(pos[0]), float(pos[1])]
                es, ec = self.ents[s], self.ents[cp]
                t = es["t"]
                if t == "L" and ec["t"] == "L":
                    put(ec["a"], R(tuple(self.pts[es["a"]])))
                    put(ec["b"], R(tuple(self.pts[es["b"]])))
                elif t in ("C", "A", "E") and ec["t"] == t:
                    put(ec["c"], R(tuple(self.pts[es["c"]])))
                    if t == "E":
                        ec["rx"], ec["ry"], ec["rot"] = es["rx"], es["ry"], 2 * phi - es["rot"]
                        ec.pop("t0", None), ec.pop("t1", None)
                        if "t0" in es:
                            ec["t0"], ec["t1"] = -es["t1"], -es["t0"]
                        if "a" in es and "a" in ec and "b" in es and "b" in ec:
                            put(ec["a"], R(tuple(self.pts[es["b"]])))
                            put(ec["b"], R(tuple(self.pts[es["a"]])))
                    else:
                        ec["r"] = es["r"]
                    if t == "A":
                        ec["a0"], ec["a1"] = 2 * phi - es["a1"], 2 * phi - es["a0"]
                elif t == "P" and ec["t"] == "P":
                    put(ec["p"], R(tuple(self.pts[es["p"]])))
                elif t == "S" and ec["t"] == "S" and len(es["ps"]) == len(ec["ps"]):
                    for ps_, pc_ in zip(es["ps"], ec["ps"]):
                        put(pc_, R(tuple(self.pts[ps_])))
        self.sync_clones()
