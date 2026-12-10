# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Sketch KMP: entorno de Sketch CAD paramétrico para Blender (dimensiones, restricciones, trim y tangencias).

Este archivo solo es la PUERTA DE ENTRADA. El código está repartido en carpetas:

    core/          datos y matemática del sketch (el cerebro)
    tools/         lo que hace cada herramienta y cada botón
    properties/    ajustes y valores
    ui/            todo lo que se ve
    registration/  registro en Blender

Mira README.md para el mapa completo.

Créditos: Sketch KMP (Kreative Mechanic Project) - creado por FALL GT KMP. Copyright (C) 2026 FALL GT KMP.
Software libre bajo GNU GPL v3 o posterior (ver LICENSE y NOTICE.md). Sin garantía.
"""

bl_info = {
    "name": "Sketch KMP Lite",
    "author": "FALL GT KMP (Kreative Mechanic Project)",
    "version": (0, 1, 1),
    "blender": (4, 2, 0),
    "location": "3D Viewport > header > Sketch KMP (tools in the toolbar while sketching)",
    "description": "Parametric sketch environment: face midpoints, dimensions, constraints, trim and tangents",
    "category": "3D View",
}

import importlib
import sys


def _clean_old_modules():
    """Olvida TODO lo que Blender tenga cargado de este addon en memoria.

    Si actualizas el addon sin reiniciar Blender, la versión anterior sigue en memoria y Blender mezclaría su código
    con el nuevo (por ejemplo un tools.py viejo en vez de la carpeta tools/). Así siempre se carga el código actual.
    """
    prefix = __name__ + "."
    for name in [n for n in sys.modules if n.startswith(prefix)]:
        del sys.modules[name]
    for attr in ("core", "properties", "tools", "ui", "registration"):
        globals().pop(attr, None)


_clean_old_modules()
registration = importlib.import_module(".registration", __name__)


def register():
    registration.register()


def unregister():
    registration.unregister()
