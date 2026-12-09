# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Unidades de longitud: convierte lo que escribes ('12 mm') a unidades de Blender y al revés."""

from __future__ import annotations

import ast
import math
import operator
import re


UNITS = {"km": 1000.0, "m": 1.0, "cm": 0.01, "mm": 0.001, "um": 1e-6, "\u00b5m": 1e-6,
         "mi": 1609.344, "ft": 0.3048, "in": 0.0254, "thou": 2.54e-5, '"': 0.0254, "'": 0.3048}
_SYMBOL = {'KILOMETERS': "km", 'METERS': "m", 'CENTIMETERS': "cm", 'MILLIMETERS': "mm",
           'MICROMETERS': "\u00b5m", 'MILES': "mi", 'FEET': "ft", 'INCHES': "in", 'THOU': "thou"}
_SYSTEM_OF = {"km": 'METRIC', "m": 'METRIC', "cm": 'METRIC', "mm": 'METRIC', "\u00b5m": 'METRIC',
              "mi": 'IMPERIAL', "ft": 'IMPERIAL', "in": 'IMPERIAL', "thou": 'IMPERIAL'}
_BASE = {'METRIC': "m", 'IMPERIAL': "ft"}
_NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def display_unit(system, length_unit):
    """Símbolo de la unidad con la que la escena muestra longitudes (None si no hay sistema de unidades)."""
    if system not in _BASE:
        return None
    sym = _SYMBOL.get(length_unit)
    return sym if sym and _SYSTEM_OF[sym] == system else _BASE[system]


def to_display(bu, scale, sym):
    return bu if sym is None else bu * (scale or 1.0) / UNITS[sym]


def from_display(v, scale, sym):
    return v if sym is None else v * UNITS[sym] / (scale or 1.0)


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _eval(node):
    """Calcula una cuenta sencilla como 2*6 de forma segura."""
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("expression")


def parse(text, scale=1.0, sym=None):
    """Convierte '12', '12 mm', '1.5in' o '2*6' a unidades de Blender. None si no se entiende."""
    t = text.strip().replace(",", ".")
    if not t:
        return None
    m = re.fullmatch(r"(%s)\s*([a-zA-Z\u00b5\"']*)" % _NUM, t)
    if m:
        v, u = float(m.group(1)), m.group(2)
        if not u:
            return from_display(v, scale, sym)
        u = u.lower() if u.lower() in UNITS else u
        return v * UNITS[u] / (scale or 1.0) if u in UNITS else None
    if re.fullmatch(r"[0-9eE+\-*/(). ]+", t):
        try:
            return from_display(_eval(ast.parse(t, mode="eval")), scale, sym)
        except (ValueError, SyntaxError, ZeroDivisionError):
            return None
    return None


def fmt(bu, scale=1.0, sym=None, prec=4):
    """Texto de una longitud en la unidad de la escena, sin ceros sobrantes."""
    s = ("%.*f" % (prec, to_display(bu, scale, sym))).rstrip("0").rstrip(".")
    if s in ("", "-0"):
        s = "0"
    return s + (" " + sym if sym else "")


def fmt_angle(rad, prec=2):
    s = ("%.*f" % (prec, math.degrees(rad))).rstrip("0").rstrip(".")
    return (s if s not in ("", "-0") else "0") + "\u00b0"
