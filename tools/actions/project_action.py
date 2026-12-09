# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Project: proyecta una arista o un vértice del modelo sobre el plano del sketch como geometría de referencia fija."""

from __future__ import annotations

from ...core import geometry_2d as geom


def _fix(sk, pid):
    """Deja el punto fijo donde está (si no lo estaba ya)."""
    if not any(c["k"] == "FIX" and c["r"] == [pid] for c in sk.cons):
        sk.cons.append({"k": "FIX", "r": [pid], "v": list(sk.pts[pid])})


def project_click(S):
    """Clic con Project: la arista (línea) o el vértice (punto) señalado se proyecta perpendicular al plano."""
    g = S.geo
    if not g:
        S.msg = "Project: point at an edge or a vertex of the model"
        return
    if g["kind"] == "EDGE":
        a, b = S.plane.to_2d(g["a"]), S.plane.to_2d(g["b"])
        if geom.dist(a, b) < 1e-9:
            S.msg = "That edge is seen end-on from this plane: nothing to project"
            return

        def add(sk):
            for e in sk.ents.values():                  # ya proyectada: no se duplica
                if e["t"] == "L" and e.get("pj"):
                    p, q = sk.pts[e["a"]], sk.pts[e["b"]]
                    if (geom.dist(p, a) + geom.dist(q, b) < 1e-7) or (geom.dist(p, b) + geom.dist(q, a) < 1e-7):
                        return
            eid = sk.add_line(a, b)
            sk.ents[eid]["pj"] = True
            for pid in (sk.ents[eid]["a"], sk.ents[eid]["b"]):
                _fix(sk, pid)
    else:
        p2 = S.plane.to_2d(g["p"])

        def add(sk):
            eid = sk.add_point_ent(p2)
            sk.ents[eid]["pj"] = True
            _fix(sk, sk.ents[eid]["p"])
    S.commit(add)
    S.msg = "Projected (fixed reference geometry)"
