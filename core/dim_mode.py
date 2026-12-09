# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Tipo de valor de una cota de curva: al teclear D (diámetro) o R (radio) cambia lo que se muestra y se escribe.

Círculo/arco/ranura: la cota pasa de RADIUS a DIAMETER (y al revés) sin mover la geometría.
Elipse: el valor guardado es el eje completo ('v'); con c["m"] = "R" se muestra y teclea el semieje.
Spline: el valor guardado es el largo; D/R es el de un círculo de igual largo (L = pi·D), L vuelve al largo.
"""

from __future__ import annotations

import math

KEYS = {"d": "D", "r": "R", "l": "L"}


def letters(c):
    """Letras que esta cota acepta."""
    k = c["k"]
    if k in ("RADIUS", "DIAMETER"):
        return ("D", "R")
    if k in ("ELLIPSE_A", "ELLIPSE_B"):
        return ("D", "R")
    if k == "SPLINE_LEN":
        return ("D", "R", "L")
    return ()


def mode(c):
    k = c["k"]
    if k == "RADIUS":
        return "R"
    if k == "DIAMETER":
        return "D"
    if k in ("ELLIPSE_A", "ELLIPSE_B"):
        return c.get("m", "D")
    if k == "SPLINE_LEN":
        return c.get("m", "L")
    return ""


def _factor(c):
    """Valor guardado = valor mostrado * factor."""
    m = mode(c)
    if c["k"] == "SPLINE_LEN":
        return {"D": math.pi, "R": 2 * math.pi}.get(m, 1.0)
    if c["k"] in ("ELLIPSE_A", "ELLIPSE_B"):
        return 2.0 if m == "R" else 1.0
    return 1.0


def shown(c):
    return c["v"] / _factor(c)


def stored(c, typed):
    return typed * _factor(c)


def prefix(c):
    k, m = c["k"], mode(c)
    if k in ("RADIUS", "DIAMETER"):
        return "R" if k == "RADIUS" else "Ø"
    if k in ("ELLIPSE_A", "ELLIPSE_B"):
        return ("R" if m == "R" else "Ø") + ("a " if k[-1] == "A" else "b ")
    if k == "SPLINE_LEN":
        return {"D": "Ø≈ ", "R": "R≈ "}.get(m, "⌒ ")
    return ""


def switch(c, letter):
    """Cambia el tipo de valor de la cota c (en el sitio). True si cambió."""
    letter = letter.upper()
    if letter not in letters(c) or letter == mode(c):
        return False
    k = c["k"]
    if k in ("RADIUS", "DIAMETER"):
        c["k"] = "RADIUS" if letter == "R" else "DIAMETER"
        c["v"] = c["v"] / 2 if letter == "R" else c["v"] * 2
    else:
        c["m"] = letter
    return True
