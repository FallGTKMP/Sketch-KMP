# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""El SKETCH: los datos (puntos, líneas, círculos, arcos y restricciones) y cómo crearlos, buscarlos y borrarlos."""

from __future__ import annotations

import json
import math

from .sketch_anchor import AnchorMixin
from .sketch_clone import CloneMixin
from .sketch_mirror import MirrorMixin
from .sketch_regions import RegionsMixin
from .sketch_sampling import SamplingMixin
from . import geometry_2d as geom


ORIGIN = "o0"        # punto fijo del origen del plano


def is_ref(pid):
    """¿Es un punto de referencia fijo (el origen "o0" o un punto de la proyección "rmN")?"""
    return pid == ORIGIN or (pid.startswith("rm") and pid[2:].isdigit())


class Sketch(SamplingMixin, AnchorMixin, MirrorMixin, CloneMixin, RegionsMixin):
    """Todo lo que se dibuja. Las áreas, el muestreo de curvas y el anclaje están en archivos aparte (mixins)."""

    def __init__(self):
        """Sketch vacío: puntos, entidades y restricciones."""
        self.pts = {}        # id -> [x, y]
        self.ents = {}       # id -> {"t": "L"/"C"/"A"/"P", ...}
        self.cons = []       # {"k": tipo, "r": [refs], "v": valor opcional}
        self.n = 0
        self.res = 32        # segmentos por circunferencia completa
        self.mode = "DISCRETE"   # modo del sketch: DISCRETE / CONTINUOUS (ver core/modes.py)
        self.marks = []      # puntos de la proyección (puntos medios de la cara), en 2D: sirven como el centro

    def to_dict(self):
        return {"pts": self.pts, "ents": self.ents, "cons": self.cons, "n": self.n, "res": self.res, "marks": self.marks, "mode": self.mode}

    def to_json(self):
        return json.dumps(self.to_dict())

    @classmethod
    def from_dict(cls, d):
        """Reconstruye un sketch desde sus datos guardados."""
        sk = cls()
        d = json.loads(json.dumps(d))
        sk.pts, sk.ents, sk.cons = d.get("pts", {}), d.get("ents", {}), d.get("cons", [])
        sk.n, sk.res = d.get("n", 0), d.get("res", 32)
        sk.marks = d.get("marks", [])
        sk.mode = d.get("mode", "DISCRETE")
        return sk

    @classmethod
    def from_json(cls, text):
        return cls.from_dict(json.loads(text))

    def clone(self):
        return Sketch.from_dict(self.to_dict())

    def nid(self, prefix):
        self.n += 1
        return "%s%d" % (prefix, self.n)

    def ref_pos(self, ref):
        """Posición de una referencia: id de punto, o 'idArco.s' / 'idArco.e' para sus extremos."""
        if ref in self.pts:
            return tuple(self.pts[ref])
        eid, _, w = ref.partition(".")
        e = self.ents[eid]
        if w == "m" and e["t"] == "L":                       # punto medio de una línea (para acotar hasta el medio)
            return geom.lerp(tuple(self.pts[e["a"]]), tuple(self.pts[e["b"]]), 0.5)
        if w.startswith("q") and w[1:].isdigit():            # extremos (cantos) de círculo, arco o elipse
            return self.quad_pos(eid, int(w[1:]))
        if e["t"] == "A":
            return geom.polar(tuple(self.pts[e["c"]]), e["r"], e["a0"] if w == "s" else e["a1"])
        if e["t"] in ("L", "E") and "a" in e:               # línea, o tramo de elipse (sus extremos son puntos)
            return tuple(self.pts[e["a" if w == "s" else "b"]])
        raise KeyError(ref)

    def quad_pos(self, eid, k):
        """Extremo k (0..3) de un círculo/arco (ejes del plano) o de una elipse (sus ejes): derecha, arriba, izquierda, abajo."""
        e = self.ents[eid]
        c = tuple(self.pts[e["c"]])
        if e["t"] == "E":
            r, ang = (e["rx"], e["rot"]) if k % 2 == 0 else (e["ry"], e["rot"] + math.pi / 2)
            return geom.polar(c, r if k < 2 else -r, ang)
        return geom.polar(c, e["r"], k * math.pi / 2)

    def quad_refs(self):
        """(referencia, posición) de los extremos de todas las curvas: la cota puede tomarlos."""
        out = []
        for eid, e in self.ents.items():
            if e["t"] in ("C", "A", "E") and "a" not in e and eid in self.ents:
                for k in range(4):
                    out.append(("%s.q%d" % (eid, k), self.quad_pos(eid, k)))
            elif e["t"] == "L":
                out.append(("%s.m" % eid, self.ref_pos("%s.m" % eid)))
        return out

    def line_ends(self, eid):
        e = self.ents[eid]
        return tuple(self.pts[e["a"]]), tuple(self.pts[e["b"]])

    def center_radius(self, eid):
        e = self.ents[eid]
        return tuple(self.pts[e["c"]]), e["r"]

    def ent_points(self, eid):
        e = self.ents[eid]
        return [e[k] for k in ("a", "b", "c", "p") if k in e] + list(e.get("ps", []))

    def used_points(self):
        """Puntos que usa alguna entidad."""
        used = set()
        for eid in self.ents:
            used.update(self.ent_points(eid))
        return used

    def extent(self):
        """Tamaño aproximado del sketch."""
        if not self.pts:
            return 1.0
        xs = [p[0] for p in self.pts.values()]
        ys = [p[1] for p in self.pts.values()]
        return max(max(xs) - min(xs), max(ys) - min(ys), 1e-12)

    def connect(self, pos, tol=1e-9):
        """Devuelve el punto situado en pos, reutilizando uno existente (así la geometría queda conectada)."""
        ref, rpos = self._ref_at(pos, tol)
        for pid, q in self.pts.items():
            if not is_ref(pid) and abs(q[0] - pos[0]) <= tol and abs(q[1] - pos[1]) <= tol:
                return pid
        pid = self.nid("p")
        self.pts[pid] = [float(pos[0]), float(pos[1])]
        if ref:                                             # el origen y los puntos de la proyección son puntos fijos; lo que
            if ref not in self.pts:                         # los toca queda unido con una restricción COINCIDENT
                self.pts[ref] = list(rpos)                  # (sigue roja hasta que se le da medida)
                self.cons.append({"k": "FIX", "r": [ref], "v": list(rpos)})
            self.cons.append({"k": "COINCIDENT", "r": [pid, ref]})
        for eid, e in self.ents.items():
            if e["t"] == "A":
                for w in ("s", "e"):
                    ref = "%s.%s" % (eid, w)
                    if geom.dist(self.ref_pos(ref), pos) <= tol:
                        self.cons.append({"k": "COINCIDENT", "r": [pid, ref]})
        return pid

    def _ref_at(self, pos, tol):
        """(id, posición) del punto de referencia fijo que está en pos (origen o punto de la proyección), o (None, None)."""
        if abs(pos[0]) <= tol and abs(pos[1]) <= tol:
            return ORIGIN, (0.0, 0.0)
        for i, m in enumerate(self.marks):
            if abs(m[0] - pos[0]) <= 1e-7 * max(1.0, abs(m[0])) and abs(m[1] - pos[1]) <= 1e-7 * max(1.0, abs(m[1])):
                return "rm%d" % i, (float(m[0]), float(m[1]))
        return None, None

    def add_line_ids(self, a, b):
        """Línea entre dos puntos que ya existen."""
        eid = self.nid("l")
        self.ents[eid] = {"t": "L", "a": a, "b": b}
        return eid

    def add_line(self, p, q):
        return self.add_line_ids(self.connect(p), self.connect(q))

    def add_circle(self, c, r):
        """Círculo con su centro y radio."""
        eid = self.nid("c")
        self.ents[eid] = {"t": "C", "c": self.connect(c), "r": float(r)}
        return eid

    def add_spline(self, kind, positions, closed=False):
        """Spline FIT / CP con sus puntos (se unen a los que ya existen en esa posición). None si quedan menos de 2."""
        ids = []
        for p in positions:
            q = self.connect(p)
            if not ids or ids[-1] != q:
                ids.append(q)
        if closed and len(ids) > 1 and ids[0] == ids[-1]:
            ids.pop()
        if len(ids) < 2 or (closed and len(ids) < 3):
            return None
        eid = self.nid("s")
        self.ents[eid] = {"t": "S", "k": kind, "ps": ids, "cl": bool(closed)}
        return eid

    def add_con(self, c):
        """Añade una restricción si no existe ya una igual (mismo tipo y mismas referencias)."""
        key = (c["k"], sorted(c["r"]))
        if any((o["k"], sorted(o["r"])) == key for o in self.cons):
            return False
        self.cons.append(c)
        return True

    def add_arc_ids(self, cid, r, a0, a1):
        """Arco con centro, radio y ángulos (antihorario de a0 a a1)."""
        eid = self.nid("a")
        self.ents[eid] = {"t": "A", "c": cid, "r": float(r), "a0": float(a0), "a1": float(a1)}
        self._tie_arc(eid)
        return eid

    def _tie_arc(self, eid, tol=1e-9):
        """Los extremos del arco que caen sobre un punto existente (el final de una línea, por ejemplo) quedan
        unidos a él: si luego cambia una dimensión, la forma cerrada no se abre."""
        e = self.ents[eid]
        for w in ("s", "e"):
            ref = "%s.%s" % (eid, w)
            pos = self.ref_pos(ref)
            for pid, q in self.pts.items():
                if pid != e["c"] and abs(q[0] - pos[0]) <= tol and abs(q[1] - pos[1]) <= tol:
                    self.add_con({"k": "COINCIDENT", "r": [pid, ref]})

    def add_arc(self, c, r, a0, a1):
        return self.add_arc_ids(self.connect(c), r, a0, a1)

    def add_point_ent(self, p):
        """Punto suelto."""
        eid = self.nid("q")
        self.ents[eid] = {"t": "P", "p": self.connect(p)}
        return eid

    def delete_entity(self, eid):
        self.ents.pop(eid, None)
        self.gc()

    def valid(self, c, used):
        """¿La restricción apunta a algo que todavía existe?"""
        for r in c["r"]:
            base = r.partition(".")[0]
            if base not in self.ents and base not in used:
                return False
        return True

    def gc(self):
        """Quita puntos huérfanos y restricciones que quedaron apuntando a algo que ya no existe."""
        used = self.used_points()
        used.update(pid for pid in self.pts if is_ref(pid))
        for c in self.cons:                                 # un grupo de fillets sigue existiendo aunque desaparezca algún arco
            if c["k"] == "FILLET_C":
                c["r"] = [a for a in c["r"] if a in self.ents]
        self.cons = [c for c in self.cons if c["k"] != "FILLET_C" or c["r"]]
        for c in self.cons:                                 # rectángulo cuyo punto centro se borró: sigue siendo rectángulo, sin centro
            if c["k"] == "RECT_C" and len(c["r"]) > 4 and c["r"][4] not in used:
                c["r"] = c["r"][:4]
            if c["k"] == "POLYGON_C":                         # polígono cuyo centro se borró: sigue regular, sin centro
                c["r"] = [x for x in c["r"] if x in self.ents or x in used]
        self.prune_mirrors()
        self.prune_clones()
        self.cons = [c for c in self.cons if self.valid(c, used)]
        for pid in [p for p in self.pts if p not in used]:
            del self.pts[pid]

    def translate_entity(self, eid, delta):
        """Mueve todos los puntos de una entidad."""
        for pid in set(self.ent_points(eid)):
            self.pts[pid][0] += delta[0]
            self.pts[pid][1] += delta[1]

    def dist_to(self, eid, pos):
        """Distancia de una posición a una entidad."""
        e = self.ents[eid]
        t = e["t"]
        if t == "L":
            a, b = self.line_ends(eid)
            return geom.dist_point_segment(pos, a, b)
        if t == "P":
            return geom.dist(self.pts[e["p"]], pos)
        if t == "S":
            from . import spline
            return spline.closest(self.spline_poly(eid, closed_loop=True), pos)[0]
        c = tuple(self.pts[e["c"]])
        if t == "E":                                   # elipse: distancia a su contorno muestreado
            if "t0" in e:
                pl = geom.ellipse_arc_points(c, e["rx"], e["ry"], e["rot"], 96, e["t0"], e["t1"])
                return min(geom.dist_point_segment(pos, pl[i], pl[i + 1]) for i in range(len(pl) - 1))
            pl = geom.ellipse_points(c, e["rx"], e["ry"], e["rot"], 96)
            return min(geom.dist_point_segment(pos, pl[i], pl[(i + 1) % len(pl)]) for i in range(len(pl)))
        if t == "A" and not geom.in_arc(geom.angle_of(c, pos), e["a0"], e["a1"]):
            return min(geom.dist(pos, self.ref_pos(eid + ".s")), geom.dist(pos, self.ref_pos(eid + ".e")))
        return abs(geom.dist(c, pos) - e["r"])

    def spline_poly(self, eid, closed_loop=False):
        """Polilínea de una spline (con el primer punto repetido al final si es cerrada y closed_loop=True)."""
        from . import spline
        e = self.ents[eid]
        pl = spline.sample(e["k"], [tuple(self.pts[p]) for p in e["ps"]], e.get("cl", False), self.spline_counts(eid))
        return pl + [pl[0]] if closed_loop and e.get("cl") and pl else pl

    def spline_per(self, e):
        """Segmentos por tramo si no se cambió ninguno por separado."""
        return int(e.get("n", max(6, min(48, self.res // 2))))

    def spline_spans(self, eid):
        """Cuántas curvas (tramos) detecta la spline."""
        from . import spline
        e = self.ents[eid]
        return spline.span_count(e["k"], len(e["ps"]), bool(e.get("cl")))

    def spline_counts(self, eid):
        """Segmentos de cada tramo de la spline: 'ns' (uno por tramo) si se cambiaron por separado, si no el mismo número en todos."""
        e = self.ents[eid]
        base, ns = self.spline_per(e), e.get("ns") or []
        return [int(ns[i]) if i < len(ns) else base for i in range(max(1, self.spline_spans(eid)))]

    def nearest(self, pos, tol, kinds=("L", "C", "A", "P", "E", "S")):
        """Entidad más cercana dentro de una tolerancia."""
        best, bd = None, tol
        for eid, e in self.ents.items():
            if e["t"] in kinds:
                d = self.dist_to(eid, pos)
                if d <= bd:
                    best, bd = eid, d
        return best

    def nearest_point(self, pos, tol, quad=False):
        """Referencia del punto (o extremo de arco) más cercano a pos dentro de tol.
        Con quad=True también cuentan los cantos de círculos/arcos/elipses y el medio de las líneas."""
        best, bd = None, tol
        cand = [(p, tuple(self.pts[p])) for p in self.used_points()]
        if quad:
            cand += self.quad_refs()
        for eid, e in self.ents.items():
            if e["t"] == "A":
                cand += [("%s.%s" % (eid, w), self.ref_pos("%s.%s" % (eid, w))) for w in ("s", "e")]
        for ref, q in cand:
            d = geom.dist(q, pos)
            if d <= bd:
                best, bd = ref, d
        for ref, q in [(ORIGIN, (0.0, 0.0))] + [("rm%d" % i, tuple(m)) for i, m in enumerate(self.marks)]:
            d = geom.dist(q, pos)                    # el origen y los puntos de la proyección también se pueden elegir
            if d < bd - 1e-12 or (best is None and d <= bd):
                best, bd = ref, d
        if best and is_ref(best) and best not in self.pts:
            q = (0.0, 0.0) if best == ORIGIN else tuple(self.marks[int(best[2:])])
            self.pts[best] = [float(q[0]), float(q[1])]
            self.cons.append({"k": "FIX", "r": [best], "v": [float(q[0]), float(q[1])]})
        return best

    def line_dir_at(self, pos, tol=1e-7):
        """Dirección unitaria (desde pos hacia el otro extremo) de la última línea que termina en pos, o None."""
        for eid in reversed(list(self.ents)):
            e = self.ents[eid]
            if e["t"] != "L" or e.get("cn"):
                continue
            a, b = self.line_ends(eid)
            for p, q in ((a, b), (b, a)):
                if geom.dist(p, pos) <= tol and geom.dist(p, q) > 1e-12:
                    return geom.unit(geom.sub(q, p))
        return None

    def snap_points(self):
        """Puntos magnéticos: (tipo, posición)."""
        out = [("point", tuple(self.pts[p])) for p in self.used_points()]
        for eid, e in self.ents.items():
            if e["t"] == "L":
                a, b = self.line_ends(eid)
                out.append(("mid", geom.lerp(a, b, 0.5)))
            elif e["t"] == "A":
                out += [("point", self.ref_pos(eid + ".s")), ("point", self.ref_pos(eid + ".e"))]
        return out

    def point_positions(self):
        return [tuple(self.pts[e["p"]]) for e in self.ents.values() if e["t"] == "P" and not e.get("cn")]      # el centro de construcción de un rectángulo/ranura no sale
