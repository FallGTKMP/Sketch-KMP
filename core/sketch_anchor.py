# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Anclaje: qué geometría depende del origen (blanca) y cuál es libre (roja y movible)."""

from __future__ import annotations


class AnchorMixin:
    """Geometría anclada o libre."""

    def _groups(self):
        """Agrupa las entidades conectadas y marca cuáles tocan el origen o un punto fijo."""
        parent = {}

        def find(k):
            parent.setdefault(k, k)
            while parent[k] != k:
                parent[k] = parent[parent[k]]
                k = parent[k]
            return k

        def union(a, b):
            parent[find(a)] = find(b)

        key = lambda ref: ("p", ref) if ref in self.pts else ("e", ref.partition(".")[0])
        for eid in self.ents:
            for pid in self.ent_points(eid):
                union(("e", eid), ("p", pid))
        for c in self.cons:
            if c["k"] in ("COINCIDENT", "CONCENTRIC", "MIDPOINT", "ONCIRCLE", "TANGENT", "RECT_C", "POLYGON_C"):
                refs = [r for r in c["r"] if r in self.pts or r.partition(".")[0] in self.ents]
                for r in refs[1:]:
                    union(key(refs[0]), key(r))
        fixed = {pid for pid, q in self.pts.items() if abs(q[0]) < 1e-12 and abs(q[1]) < 1e-12}
        fixed |= {c["r"][0] for c in self.cons if c["k"] == "FIX" and c["r"][0] in self.pts}
        return find, {find(("p", p)) for p in fixed if p in self.pts}

    def anchored(self):
        """Entidades totalmente restringidas (blancas, no se mueven). El resto tiene libertad y se dibuja en rojo:
        tocar el origen no basta, hace falta darle medida (dimensiones y restricciones) como en SolidCraft."""
        from . import solver
        free = solver.free_entities(self)
        if free is not None:
            return self.mirror_adjust({eid for eid in self.ents if eid not in free})
        find, roots = self._groups()
        return self.mirror_adjust({eid for eid in self.ents if find(("e", eid)) in roots})

    def free_group(self, eid):
        """Entidades conectadas con eid si eid aún tiene libertad, o None si está totalmente restringida."""
        if eid in self.anchored():
            return None
        find, _roots = self._groups()
        g = find(("e", eid))
        return {e for e in self.ents if find(("e", e)) == g}
