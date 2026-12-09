# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Convierte curvas en polilíneas según su resolución (segmentos). No cambia radios ni centros."""

from __future__ import annotations

import math

from . import geometry_2d as geom


class SamplingMixin:
    """Muestreo de curvas y segmentos por curva."""

    def polylines(self):
        """(id, puntos, cerrada) de cada entidad según la resolución. No modifica ningún dato."""
        out = []
        for eid, e in self.ents.items():
            t = e["t"]
            if t == "L":
                out.append((eid, list(self.line_ends(eid)), False))
            elif t == "C":
                c, r = self.center_radius(eid)
                out.append((eid, geom.circle_points(c, r, e.get("n", self.res)), True))
            elif t == "A":
                c, r = self.center_radius(eid)
                out.append((eid, geom.arc_points(c, r, e["a0"], e["a1"], self._arc_res(e)), False))
            elif t == "S":
                out.append((eid, self.spline_poly(eid), bool(e.get("cl"))))
            elif t == "E":
                c, res = tuple(self.pts[e["c"]]), e.get("n", self.res * 2)
                if "t0" in e:                                  # tramo de elipse (recortada)
                    out.append((eid, geom.ellipse_arc_points(c, e["rx"], e["ry"], e["rot"], res, e["t0"], e["t1"]), False))
                else:
                    out.append((eid, geom.ellipse_points(c, e["rx"], e["ry"], e["rot"], res), True))
        return out

    MIN_ARC_SEGS = 8     # un arco corto nunca se dibuja con menos segmentos (se ve poligonal); "n" propio manda

    def _arc_res(self, e):
        """Segmentos por vuelta completa de un arco: el suyo si lo editaste, o el general con un mínimo por tramo."""
        if "n" in e:
            return e["n"]
        return max(self.res, self.MIN_ARC_SEGS * geom.TAU / max(geom.span(e["a0"], e["a1"]), 1e-6))

    def seg_count(self, eid):
        """Segmentos visibles de un círculo (completo) o de un arco (solo su tramo)."""
        e = self.ents[eid]
        if e["t"] == "S":                                  # spline: segmentos de todos sus tramos
            return sum(self.spline_counts(eid))
        if e["t"] == "A":
            return max(2, int(math.ceil(self._arc_res(e) * geom.span(e["a0"], e["a1"]) / geom.TAU - 1e-9)))
        if e["t"] == "E":
            n = e.get("n", self.res * 2)
            if "t0" in e:
                return max(2, int(math.ceil(n * geom.span(e["t0"], e["t1"]) / geom.TAU - 1e-9)))
            return max(12, int(round(n)))
        n = e.get("n", self.res)
        return max(3, int(round(n)))

    def set_seg_count(self, eid, count):
        """Cambia solo cuántos segmentos dibuja la curva; centro, radio y ángulos no se tocan."""
        e = self.ents[eid]
        if e["t"] == "S":                                  # el total se reparte parejo entre los tramos
            each = max(2, min(128, int(round(count / max(1, self.spline_spans(eid))))))
            e["n"] = each
            e.pop("ns", None)
            return
        if e["t"] == "E":
            count = max(2 if "t0" in e else 12, int(count))
            e["n"] = count * geom.TAU / geom.span(e["t0"], e["t1"]) if "t0" in e else float(count)
            return
        count = max(2 if e["t"] == "A" else 3, int(count))
        e["n"] = count * geom.TAU / geom.span(e["a0"], e["a1"]) if e["t"] == "A" else float(count)

    def set_span_count(self, eid, i, count):
        """Segmentos de una sola curva (tramo i) de una spline."""
        e = self.ents[eid]
        ns = self.spline_counts(eid)
        if 0 <= i < len(ns):
            ns[i] = max(2, min(128, int(count)))
            e["ns"] = ns

    def reset_segments(self):
        for e in self.ents.values():
            e.pop("n", None)
            e.pop("ns", None)
