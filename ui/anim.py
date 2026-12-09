# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Animaciones de la interfaz (cinta y anillo). Solo guarda números que se acercan suave a su objetivo.

Cómo se usa:
    anim.frame()                          una vez por dibujo (lo llama overlay.draw_2d)
    h = anim.follow(("rb", "LINE"), 1)    valor 0..1 que persigue al objetivo (hover, activo...)
    t = anim.since(("drop", "LINE"))      segundos desde que esa cosa apareció (para entradas escalonadas)
    anim.busy()                           True si algo sigue moviéndose -> el temporizador pide otro dibujo
"""

from __future__ import annotations

import time

_val = {}             # clave -> valor actual
_born = {}            # clave -> momento en que apareció
_seen = set()         # claves de 'since' usadas en este dibujo
_state = {"last": time.perf_counter(), "dt": 0.0, "busy": False, "keep": False}
ENABLED = [True]      # lo cambia la preferencia "UI animations"


def now():
    return time.perf_counter()


def frame():
    """Empieza un dibujo: calcula el tiempo desde el anterior y olvida lo que ya no se dibuja."""
    t = now()
    _state["dt"] = min(0.1, t - _state["last"])
    _state["last"] = t
    for k in [k for k in _born if k not in _seen]:
        del _born[k]
    _seen.clear()
    _state["busy"] = _state["keep"]
    _state["keep"] = False


def follow(key, target, speed=14.0):
    """Valor que persigue 'target' (suavizado exponencial)."""
    if not ENABLED[0]:
        _val[key] = target
        return target
    v = _val.get(key, 0.0)
    v += (target - v) * min(1.0, _state["dt"] * speed)
    if abs(target - v) < 0.004:
        v = target
    else:
        _state["busy"] = True
    _val[key] = v
    return v


def glide(key, target, speed=12.0):
    """Como follow pero para posiciones (px); arranca ya en el objetivo la primera vez."""
    if key not in _val or not ENABLED[0]:
        _val[key] = target
        return target
    v = _val[key]
    v += (target - v) * min(1.0, _state["dt"] * speed)
    if abs(target - v) < 0.3:
        v = target
    else:
        _state["busy"] = True
    _val[key] = v
    return v


def since(key):
    """Segundos desde que 'key' empezó a dibujarse (se reinicia si deja de dibujarse un fotograma)."""
    _seen.add(key)
    t = now()
    if key not in _born:
        _born[key] = t
    return (t - _born[key]) if ENABLED[0] else 99.0


def keep():
    """Pide seguir redibujando (algo late o brilla aunque no cambie)."""
    if ENABLED[0]:
        _state["keep"] = True
        _state["busy"] = True


def busy():
    return _state["busy"]


def clock():
    """Tiempo para ciclos (latidos); congelado si las animaciones están apagadas."""
    return now() if ENABLED[0] else 0.0


def ease(x):
    x = 0.0 if x < 0.0 else 1.0 if x > 1.0 else x
    return 1.0 - (1.0 - x) ** 3


def back(x):
    """Entrada con un pequeño rebote (pasa un poco y vuelve)."""
    x = 0.0 if x < 0.0 else 1.0 if x > 1.0 else x
    c = 1.70158
    return 1.0 + (c + 1.0) * (x - 1.0) ** 3 + c * (x - 1.0) ** 2


def reset():
    _val.clear()
    _born.clear()
    _seen.clear()
