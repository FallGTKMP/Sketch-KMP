# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Modo del corte (Difference, Slice, Intersect, Join, Inset, Extract) cambiable en cualquier momento desde el panel. USA BLENDER."""

from __future__ import annotations

import json

import bpy

from .. import cut_modes
from .props import MAIN, PART, set_solver


def make_part(cutter, target, mode):
    """Copia del objeto que conserva lo que queda dentro del cortador (Slice y Extract). Sin el corte de este cortador."""
    dup = target.copy()
    dup.data = target.data.copy()
    dup.name = target.name + ("_slice" if mode == "SLICE" else "_extract")
    for c in target.users_collection:
        c.objects.link(dup)
    for m in list(dup.modifiers):
        if m.name.startswith(MAIN + cutter.name) or m.name.startswith(PART + cutter.name):
            dup.modifiers.remove(m)
    m = dup.modifiers.new(PART + cutter.name, 'BOOLEAN')
    m.object, m.operation = cutter, 'INTERSECT'
    set_solver(m, cutter.kmp_cut.solver)
    return dup


OLD_NAMES = ("KMP Cutter",)


def _base(name):
    """Nombre sin el sufijo .001, .002... que pone Blender."""
    head, dot, tail = name.rpartition(".")
    return head if dot and len(tail) == 3 and tail.isdigit() else name


def rename_for_mode(cutter, mode):
    """El cortador se llama como su operación (Difference, Slice...). Si el usuario le puso otro nombre, se respeta.
    Sus modificadores llevan el nombre del cortador: se renombran a la vez para que se sigan encontrando."""
    old = cutter.name
    labels = {v[0] for v in cut_modes.INFO.values()} | set(OLD_NAMES)
    new_base = cut_modes.INFO[mode][0]
    if _base(old) not in labels or _base(old) == new_base:
        return
    head, dot, tail = old.rpartition(".")
    n = int(tail) if dot and len(tail) == 3 and tail.isdigit() else 0
    while "%s.%03d" % (new_base, n) in bpy.data.objects:     # conserva el número (el de su sketch) si está libre
        n += 1
    cutter.name = "%s.%03d" % (new_base, n)
    new = cutter.name
    from .props import booleans_of
    for m in booleans_of(cutter):
        for pre in (MAIN, PART):
            if m.name.startswith(pre + old):
                m.name = pre + new + m.name[len(pre + old):]
                break
    if cutter.data is not None and _base(cutter.data.name) in labels:
        cutter.data.name = new


def _drop(ob):
    me = ob.data
    bpy.data.objects.remove(ob, do_unlink=True)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)


def apply(cutter):
    """Reconfigura el corte para el modo elegido: operación del Boolean, copia Slice/Extract y lado (Join sale hacia fuera)."""
    k = cutter.kmp_cut
    mode = k.mode
    rename_for_mode(cutter, mode)
    prev = cutter.get("kmp_prev_mode", mode)
    cutter["kmp_prev_mode"] = mode
    targets = [bpy.data.objects[n] for n in cutter.get("kmp_targets", []) if n in bpy.data.objects]
    k.operation = cut_modes.OPERATION[mode]
    for t in targets:
        main = t.modifiers.get(MAIN + cutter.name)
        if mode == "EXTRACT":
            if main is not None:
                t.modifiers.remove(main)
        elif main is None:
            m = t.modifiers.new(MAIN + cutter.name, 'BOOLEAN')
            m.object, m.operation = cutter, k.operation
            set_solver(m, k.solver)
    dups = json.loads(cutter.get("kmp_dups", "{}"))
    keep = mode in ("SLICE", "EXTRACT")
    for t in targets:
        d = bpy.data.objects.get(dups.get(t.name, ""))
        if keep and d is None:
            dups[t.name] = make_part(cutter, t, mode).name
        elif keep:
            d.name = t.name + ("_slice" if mode == "SLICE" else "_extract")
            dups[t.name] = d.name
        elif d is not None:
            _drop(d)
            dups.pop(t.name, None)
    cutter["kmp_dups"] = json.dumps(dups)
    if (mode == "JOIN") != (prev == "JOIN") and (k.depth < 0) != (mode == "JOIN"):
        k.depth = -k.depth                                   # unir sale hacia fuera; los demás modos entran
