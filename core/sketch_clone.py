# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Copias sincronizadas (Sync sin eje de simetría, Rectangular / Circular Pattern): las copias siguen a sus originales."""

from __future__ import annotations

import math

from . import geometry_2d as geom


def apply_xf(xf, p):
    """Mueve el punto p con la transformación xf: ['T', dx, dy] (desplazar) o ['R', cx, cy, ang] (girar)."""
    if xf[0] == "T":
        return (p[0] + xf[1], p[1] + xf[2])
    c, s = math.cos(xf[3]), math.sin(xf[3])
    x, y = p[0] - xf[1], p[1] - xf[2]
    return (xf[1] + x * c - y * s, xf[2] + x * s + y * c)


def xf_angle(xf):
    return xf[3] if xf[0] == "R" else 0.0


class CloneMixin:
    """Restricción CLONE_C: {"insts": [{"pairs": [[original, copia], ...], "xf": ["T", dx, dy] | ["R", cx, cy, a] | ["F"]}],
    "sync": True/False}. 'F' = pose libre: la copia conserva dónde está y cómo está girada, y solo copia la forma."""

    def clone_cons(self, only_sync=False):
        return [c for c in self.cons if c["k"] == "CLONE_C" and (c.get("sync", True) or not only_sync)]

    def prune_clones(self):
        """Quita de las copias lo que ya no existe; si no queda nada, la restricción desaparece."""
        for c in self.cons:
            if c["k"] == "CLONE_C":
                for inst in c["insts"]:
                    inst["pairs"] = [p for p in inst["pairs"] if all(x in self.ents for x in p)]
                c["insts"] = [i for i in c["insts"] if i["pairs"]]
                c["r"] = sorted({x for i in c["insts"] for p in i["pairs"] for x in p})
        self.cons = [c for c in self.cons if c["k"] != "CLONE_C" or c["insts"]]

    def clone_adjust(self, res):
        """Una copia con desplazamiento o giro fijo queda definida (blanca) si su original lo está."""
        for c in self.clone_cons(True):
            for inst in c["insts"]:
                for s, cp in inst["pairs"]:
                    if inst["xf"][0] != "F" and s in res:
                        res.add(cp)
                    else:
                        res.discard(cp)
        return res

    def _fit_pose(self, pairs):
        """Movimiento rígido (giro, desplazamiento) que lleva los puntos de los originales sobre los de las copias."""
        A, B, dang = [], [], []
        for s, cp in pairs:
            es, ec = self.ents[s], self.ents[cp]
            if es["t"] != ec["t"]:
                continue
            for k in ("a", "b", "c", "p"):
                if k in es and k in ec:
                    A.append(tuple(self.pts[es[k]]))
                    B.append(tuple(self.pts[ec[k]]))
            if es["t"] == "S" and len(es.get("ps", [])) == len(ec.get("ps", [])):
                A += [tuple(self.pts[q]) for q in es["ps"]]
                B += [tuple(self.pts[q]) for q in ec["ps"]]
            if es["t"] == "A":
                dang.append(ec["a0"] - es["a0"])
            if es["t"] == "E":
                dang.append(ec["rot"] - es["rot"])
        if not A:
            return None
        ca = (sum(p[0] for p in A) / len(A), sum(p[1] for p in A) / len(A))
        cb = (sum(p[0] for p in B) / len(B), sum(p[1] for p in B) / len(B))
        sx = sum(geom.dot(geom.sub(a, ca), geom.sub(b, cb)) for a, b in zip(A, B))
        sy = sum(geom.cross(geom.sub(a, ca), geom.sub(b, cb)) for a, b in zip(A, B))
        if math.hypot(sx, sy) > 1e-9:
            th = math.atan2(sy, sx)
        elif dang:
            th = dang[0]
        else:
            th = 0.0
        return ["R", ca[0], ca[1], th], cb, ca

    def sync_clones(self):
        """Recoloca las copias sincronizadas como copia exacta de sus originales."""
        for c in self.clone_cons(True):
            srcp = set()
            for inst in c["insts"]:
                for s, _cp in inst["pairs"]:
                    if s in self.ents:
                        srcp.update(self.ent_points(s))
            for inst in c["insts"]:
                pairs = [p for p in inst["pairs"] if p[0] in self.ents and p[1] in self.ents]
                xf = inst["xf"]
                if xf[0] == "F":
                    fit = self._fit_pose(pairs)
                    if fit is None:
                        continue
                    rot, cb, ca = fit
                    th = rot[3]
                    xf = ["R", ca[0], ca[1], th]                  # gira alrededor del centro de los originales...
                    shift = (cb[0] - ca[0], cb[1] - ca[1])        # ...y luego va a donde estaba la copia
                else:
                    shift = (0.0, 0.0)
                da = xf_angle(xf)

                def M(p, xf=xf, shift=shift):
                    q = apply_xf(xf, p)
                    return (q[0] + shift[0], q[1] + shift[1])

                def put(pid, pos, srcp=srcp):
                    if pid not in srcp and not pid.startswith(("o0", "rm")):
                        self.pts[pid] = [float(pos[0]), float(pos[1])]
                for s, cp in pairs:
                    es, ec = self.ents[s], self.ents[cp]
                    t = es["t"]
                    if t != ec["t"]:
                        continue
                    for k in ("a", "b", "c", "p"):
                        if k in es and k in ec:
                            put(ec[k], M(tuple(self.pts[es[k]])))
                    if t == "S" and len(es.get("ps", [])) == len(ec.get("ps", [])):
                        for ps_, pc_ in zip(es["ps"], ec["ps"]):
                            put(pc_, M(tuple(self.pts[ps_])))
                    if t in ("C", "A"):
                        ec["r"] = es["r"]
                    if t == "A":
                        ec["a0"], ec["a1"] = es["a0"] + da, es["a1"] + da
                    if t == "E":
                        ec["rx"], ec["ry"], ec["rot"] = es["rx"], es["ry"], es["rot"] + da
                        ec.pop("t0", None), ec.pop("t1", None)
                        if "t0" in es:
                            ec["t0"], ec["t1"] = es["t0"], es["t1"]
