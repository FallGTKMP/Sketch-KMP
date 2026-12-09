# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Iconos como imágenes PNG suaves (assets/icons). Si algo falla se usan los iconos de líneas de icons.py."""

from __future__ import annotations

import os

import bpy
import gpu
from gpu_extras.batch import batch_for_shader

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "icons")
_tex = {}            # nombre -> (imagen, textura), o False si no existe / no se pudo cargar
_shader = [None]


def _get_shader():
    if _shader[0] is None:
        for name in ("IMAGE", "2D_IMAGE"):
            try:
                _shader[0] = gpu.shader.from_builtin(name)
                break
            except Exception:
                continue
        if _shader[0] is None:
            _shader[0] = False
    return _shader[0]


def texture(name):
    """Textura del PNG. La imagen de Blender se conserva mientras el addon esté activo (así la textura no se vacía)."""
    if name in _tex:
        return _tex[name]
    held = False
    path = os.path.join(ASSETS, name + ".png")
    if os.path.exists(path):
        try:
            img = bpy.data.images.load(path, check_existing=True)
            img.name = "am_" + name
            held = (img, gpu.texture.from_image(img))
        except Exception:
            held = False
    _tex[name] = held
    return held


def quad(name, cx, cy, half):
    """Dibuja el PNG como un cuadrado centrado en (cx, cy). Devuelve False si no se pudo dibujar."""
    held, sh = texture(name), _get_shader()
    if not held or not sh:
        return False
    try:
        gpu.state.blend_set('ALPHA')
        sh.bind()
        sh.uniform_sampler("image", held[1])
        batch_for_shader(sh, 'TRIS', {
            "pos": ((cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half),
                    (cx - half, cy - half), (cx + half, cy + half), (cx - half, cy + half)),
            "texCoord": ((0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1))}).draw(sh)
        return True
    except Exception:
        _tex[name] = False
        return False


def draw(tid, cx, cy, k, lit):
    """Icono suave: con lit=True (activo o bajo el ratón) usa la versión con brillo de neón."""
    return quad(tid + ("_a" if lit else ""), cx, cy, 1.55 * k)


def clear():
    """Quita las imágenes cargadas (al desactivar el addon)."""
    for held in _tex.values():
        if held:
            try:
                bpy.data.images.remove(held[0])
            except Exception:
                pass
    _tex.clear()
    _shader[0] = None
