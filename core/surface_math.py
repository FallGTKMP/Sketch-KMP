# SPDX-License-Identifier: GPL-3.0-or-later
# Sketch KMP - Copyright (C) 2026 FALL GT KMP (Kreative Mechanic Project)
# This program is free software: see the LICENSE file (GNU GPL v3 or later). It comes with NO WARRANTY.
"""Matemática de 'Multiple Planes' (varias caras continuas de una superficie curva). Sin Blender: solo tuplas.

Un 'parche' son triángulos con dos juegos de coordenadas: los 3D reales (en la superficie) y los 2D del sketch.
 - Unfold: las caras se despliegan una a una alrededor de la arista que comparten (como un patrón de papel).
 - Project: las caras se proyectan sobre su plano promedio (el sketch se dibuja en ese plano y se pega a la superficie).
Pasar de 2D a 3D es siempre una coordenada baricéntrica dentro del triángulo que contiene al punto."""

from __future__ import annotations

import math


# ---------------------------------------------------------------- vectores
def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    return math.sqrt(dot(a, a))


def unit(a):
    n = norm(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 1e-15 else (0.0, 0.0, 1.0)


def newell(ps):
    """Normal de un polígono (puede ser algo alabeado)."""
    n = (0.0, 0.0, 0.0)
    for i, a in enumerate(ps):
        b = ps[(i + 1) % len(ps)]
        n = add(n, cross(a, b))
    return unit(n)


def centroid(ps):
    s = (0.0, 0.0, 0.0)
    for p in ps:
        s = add(s, p)
    return mul(s, 1.0 / len(ps))


# ---------------------------------------------------------------- continuidad
def shared_edge(fa, fb):
    """Los dos índices de vértice de la arista que comparten dos caras (misma malla), o None."""
    ea = {frozenset((fa["vi"][i], fa["vi"][(i + 1) % len(fa["vi"])])) for i in range(len(fa["vi"]))}
    for i in range(len(fb["vi"])):
        e = (fb["vi"][i], fb["vi"][(i + 1) % len(fb["vi"])])
        if frozenset(e) in ea and e[0] != e[1]:
            return e
    return None


def components(faces):
    """Grupos de caras unidas por aristas: [[índices]]. Una sola lista = todas continuas."""
    seen, groups = set(), []
    for s in range(len(faces)):
        if s in seen:
            continue
        stack, grp = [s], []
        seen.add(s)
        while stack:
            i = stack.pop()
            grp.append(i)
            for j in range(len(faces)):
                if j not in seen and shared_edge(faces[i], faces[j]):
                    seen.add(j)
                    stack.append(j)
        groups.append(sorted(grp))
    return groups


def can_attach(faces, new):
    """¿La cara nueva comparte una arista con alguna ya elegida? (la primera siempre vale)"""
    return not faces or any(shared_edge(f, new) for f in faces)


# ---------------------------------------------------------------- triángulos
def _bary2(p, a, b, c):
    d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
    if abs(d) < 1e-18:
        return None
    l1 = ((b[1] - c[1]) * (p[0] - c[0]) + (c[0] - b[0]) * (p[1] - c[1])) / d
    l2 = ((c[1] - a[1]) * (p[0] - c[0]) + (a[0] - c[0]) * (p[1] - c[1])) / d
    return l1, l2, 1.0 - l1 - l2


def _bary3(p, a, b, c):
    """Baricéntricas de p proyectado en el plano del triángulo abc (y distancia al triángulo)."""
    v0, v1, v2 = sub(b, a), sub(c, a), sub(p, a)
    d00, d01, d11, d20, d21 = dot(v0, v0), dot(v0, v1), dot(v1, v1), dot(v2, v0), dot(v2, v1)
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-18:
        return None
    l2 = (d11 * d20 - d01 * d21) / den
    l3 = (d00 * d21 - d01 * d20) / den
    return 1.0 - l2 - l3, l2, l3


def _clamp_dist2(l):
    """Cuánto se sale de la zona 0..1 (para elegir el triángulo más cercano)."""
    return sum(min(0.0, x) ** 2 for x in l)


def _tri_dist3(p, a, b, c):
    """Distancia 3D de p al triángulo abc."""
    l = _bary3(p, a, b, c)
    if l is None:
        return norm(sub(p, a))
    l1, l2, l3 = l
    if min(l) >= 0:
        q = add(add(mul(a, l1), mul(b, l2)), mul(c, l3))
        return norm(sub(p, q))
    best = 1e300
    for u, v in ((a, b), (b, c), (c, a)):
        e = sub(v, u)
        t = max(0.0, min(1.0, dot(sub(p, u), e) / max(dot(e, e), 1e-30)))
        best = min(best, norm(sub(p, add(u, mul(e, t)))))
    return best


def ray_tri(o, d, a, b, c):
    """Möller-Trumbore: (t, baricéntricas) o None."""
    e1, e2 = sub(b, a), sub(c, a)
    h = cross(d, e2)
    det = dot(e1, h)
    if abs(det) < 1e-14:
        return None
    f = 1.0 / det
    s = sub(o, a)
    u = f * dot(s, h)
    if u < -1e-9 or u > 1 + 1e-9:
        return None
    q = cross(s, e1)
    v = f * dot(d, q)
    if v < -1e-9 or u + v > 1 + 1e-9:
        return None
    t = f * dot(e2, q)
    return t, (1.0 - u - v, u, v)


# ---------------------------------------------------------------- parche
class Patch:
    """Triángulos [(P3 (3 puntos), U2 (3 puntos 2D))] y la correspondencia 2D <-> 3D."""

    def __init__(self, tris, frame, flat=False):
        self.tris = tris
        self.frame = frame                       # (origen, u, v, n) del plano base
        self.flat = flat                         # True: pasar de 3D a 2D es proyectar al plano (Project)
        self._cache = {}
        self.face_uv = []
        self.fsz = []                            # vértices de cada cara, en el orden de los triángulos (abanicos)
        ls = [norm(sub(t[0][i], t[0][(i + 1) % 3])) for t in tris for i in range(3)]
        self.step = (sum(ls) / len(ls)) if ls else 1.0
        srt = sorted(l for l in ls if l > 1e-12)         # lado corto típico: el ancho de cara por donde la superficie se curva
        self.fine = max(srt[len(srt) // 5], self.step * 0.02) if srt else self.step
        self.box = [(min(p[0] for p in t[1]), min(p[1] for p in t[1]), max(p[0] for p in t[1]), max(p[1] for p in t[1])) for t in tris]

    # -- guardar / cargar (el cortador del Live Boolean se reconstruye sobre la superficie)
    def to_dict(self):
        return {"tris": [[[list(q) for q in P], [list(q) for q in U]] for P, U in self.tris],
                "frame": [list(q) for q in self.frame], "flat": bool(self.flat), "fsz": list(self.fsz)}

    @classmethod
    def from_dict(cls, d):
        tris = [(tuple(tuple(q) for q in P), tuple(tuple(q) for q in U)) for P, U in d["tris"]]
        pt = cls(tris, tuple(tuple(q) for q in d["frame"]), bool(d.get("flat", False)))
        pt.fsz = list(d.get("fsz", []))
        return pt

    def face_polys(self):
        """Contorno 2D de cada cara original (los abanicos de triángulos se vuelven a juntar). [] si no se sabe."""
        if not self.fsz or sum(n - 2 for n in self.fsz) != len(self.tris):
            return []
        out, t = [], 0
        for n in self.fsz:
            fan = self.tris[t:t + n - 2]
            out.append([fan[0][1][0]] + [tr[1][1] for tr in fan] + [fan[-1][1][2]])
            t += n - 2
        return out

    def projected(self):
        """El mismo parche visto desde su plano medio (como Project). Desplegar una superficie con doble curva
        (esfera) deja huecos o solapes entre caras; proyectada, cada punto tiene un solo sitio: el cortador no se pliega."""
        if self.flat:
            return self
        pr = getattr(self, "_proj", None)
        if pr is None:
            nsum, csum, w = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0
            for P, _U in self.tris:
                a = cross(sub(P[1], P[0]), sub(P[2], P[0]))
                area = norm(a) / 2.0
                nsum, csum, w = add(nsum, mul(a, 0.5)), add(csum, mul(centroid(P), area)), w + area
            n = unit(nsum)
            if dot(n, self.frame[3]) < 0:
                n = mul(n, -1.0)
            o = mul(csum, 1.0 / max(w, 1e-30))
            ref = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
            u = unit(sub(ref, mul(n, dot(ref, n))))
            v = cross(n, u)
            tris = [(P, tuple((dot(sub(q, o), u), dot(sub(q, o), v)) for q in P)) for P, _U in self.tris]
            pr = self._proj = Patch(tris, (o, u, v, n), flat=True)
            pr.fsz = list(self.fsz)
        return pr

    def normal_at(self, p, h=None):
        """Normal hacia fuera de la superficie en el punto 2D p, suavizada sobre unas caras (no salta de cara en cara)."""
        h = h or self.fine * 0.5
        a, b = self.to_world((p[0] + h, p[1])), self.to_world((p[0] - h, p[1]))
        c, d = self.to_world((p[0], p[1] + h)), self.to_world((p[0], p[1] - h))
        n = cross(sub(a, b), sub(c, d))
        if norm(n) < 1e-18:
            n = self.frame[3]
        sign = getattr(self, "_sign", None)
        if sign is None:                          # 2D -> 3D puede estar en espejo: se compara una vez con la normal base
            o = (0.0, 0.0)
            a, b = self.to_world((o[0] + h, o[1])), self.to_world((o[0] - h, o[1]))
            c, d = self.to_world((o[0], o[1] + h)), self.to_world((o[0], o[1] - h))
            sign = self._sign = -1.0 if dot(cross(sub(a, b), sub(c, d)), self.frame[3]) < 0 else 1.0
        return unit(mul(n, sign))

    # -- 2D -> 3D
    def to_world(self, p):
        key = (round(p[0], 9), round(p[1], 9))
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        o, _u, _v, n = self.frame
        best = None
        for k, (P, U) in enumerate(self.tris):
            bx = self.box[k]
            if p[0] < bx[0] - 1e-9 or p[0] > bx[2] + 1e-9 or p[1] < bx[1] - 1e-9 or p[1] > bx[3] + 1e-9:
                continue
            l = _bary2(p, *U)
            if l is not None and min(l) >= -1e-9:
                w = add(add(mul(P[0], l[0]), mul(P[1], l[1])), mul(P[2], l[2]))
                h = abs(dot(sub(w, o), n))
                if best is None or h < best[0]:
                    best = (h, w)
        if best is None:                          # fuera del parche: se prolonga el triángulo más cercano
            cand = None
            for k, (P, U) in enumerate(self.tris):
                l = _bary2(p, *U)
                if l is None:
                    continue
                dd = _clamp_dist2(l)
                if cand is None or dd < cand[0]:
                    cand = (dd, add(add(mul(P[0], l[0]), mul(P[1], l[1])), mul(P[2], l[2])))
            best = (0.0, cand[1] if cand else o)
        if len(self._cache) > 60000:
            self._cache.clear()
        self._cache[key] = best[1]
        return best[1]

    # -- 3D -> 2D
    def to_2d(self, w):
        if self.flat:
            o, u, v, _n = self.frame
            d = sub(w, o)
            return (dot(d, u), dot(d, v))
        best = None
        for P, U in self.tris:
            dist = _tri_dist3(w, *P)
            if best is None or dist < best[0]:
                best = (dist, P, U)
        _d, P, U = best
        l = _bary3(w, *P) or (1.0, 0.0, 0.0)
        return (U[0][0] * l[0] + U[1][0] * l[1] + U[2][0] * l[2], U[0][1] * l[0] + U[1][1] * l[1] + U[2][1] * l[2])

    def ray_to_2d(self, o, d):
        """Dónde toca el rayo la superficie (en 2D); si no la toca, el plano base."""
        best = None
        for P, U in self.tris:
            r = ray_tri(o, d, *P)
            if r is not None and r[0] > 0 and (best is None or r[0] < best[0]):
                best = (r[0], r[1], U)
        if best is not None:
            _t, l, U = best
            return (U[0][0] * l[0] + U[1][0] * l[1] + U[2][0] * l[2], U[0][1] * l[0] + U[1][1] * l[1] + U[2][1] * l[2])
        po, _u, _v, n = self.frame
        den = dot(d, n)
        if abs(den) < 1e-12:
            return None
        t = dot(sub(po, o), n) / den
        return self.to_2d(add(o, mul(d, t)))

    def refine(self, pl, closed=False):
        """Divide los tramos largos para que la curva siga la superficie (no cruce de cuerda)."""
        out = []
        n = len(pl)
        for i in range(n - (0 if closed else 1)):
            a, b = pl[i], pl[(i + 1) % n]
            k = max(1, min(200, int(math.hypot(b[0] - a[0], b[1] - a[1]) / max(self.step * 0.5, 1e-12)) + 1))
            for j in range(k):
                out.append((a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k))
        out.append(pl[0] if closed else pl[-1])
        return out


def _fan(P, U):
    return [((P[0], P[i], P[i + 1]), (U[0], U[i], U[i + 1])) for i in range(1, len(P) - 1)]


def _local(face):
    """Marco plano de una cara: (centro, u, v, coordenadas 2D de sus vértices)."""
    ps = face["p"]
    n, c = newell(ps), centroid(ps)
    u = unit(sub(ps[1], ps[0]))                      # el primer lado de la cara es el eje horizontal
    u = unit(sub(u, mul(n, dot(u, n))))
    v = cross(n, u)
    return c, u, v, [(dot(sub(p, c), u), dot(sub(p, c), v)) for p in ps]


def unfold(faces):
    """Parche desplegado: las caras (continuas) se abren sobre el plano de la primera. None si no son continuas."""
    if not faces or len(components(faces)) != 1:
        return None
    c0, u0, v0, l0 = _local(faces[0])
    placed = {0: l0}
    order, queue = [0], [0]
    while queue:
        i = queue.pop(0)
        for j in range(len(faces)):
            if j in placed:
                continue
            e = shared_edge(faces[i], faces[j])
            if not e:
                continue
            a, b = e
            fi, fj = faces[i], faces[j]
            ua, ub = placed[i][fi["vi"].index(a)], placed[i][fi["vi"].index(b)]
            cj, uj, vj, lj = _local(fj)
            ci = (sum(p[0] for p in placed[i]) / len(placed[i]), sum(p[1] for p in placed[i]) / len(placed[i]))
            for flip in (False, True):
                loc = [(x, -y if flip else y) for x, y in lj]
                la, lb = loc[fj["vi"].index(a)], loc[fj["vi"].index(b)]
                th = math.atan2(ub[1] - ua[1], ub[0] - ua[0]) - math.atan2(lb[1] - la[1], lb[0] - la[0])
                cs, sn = math.cos(th), math.sin(th)
                R = lambda q: (cs * q[0] - sn * q[1], sn * q[0] + cs * q[1])
                ra = R(la)
                T = (ua[0] - ra[0], ua[1] - ra[1])
                pos = [(R(q)[0] + T[0], R(q)[1] + T[1]) for q in loc]
                cen = (sum(p[0] for p in pos) / len(pos), sum(p[1] for p in pos) / len(pos))
                ex, ey = ub[0] - ua[0], ub[1] - ua[1]
                side_i = ex * (ci[1] - ua[1]) - ey * (ci[0] - ua[0])
                side_j = ex * (cen[1] - ua[1]) - ey * (cen[0] - ua[0])
                if side_i * side_j <= 0:          # la cara nueva queda al otro lado de la arista: bien
                    break
            placed[j] = pos
            order.append(j)
            queue.append(j)
    tris = []
    for i in order:
        tris += _fan(faces[i]["p"], placed[i])
    n0 = newell(faces[0]["p"])
    pt = Patch(tris, (c0, u0, v0, n0))
    pt.face_uv = [placed[i] for i in range(len(faces))]   # 2D de los vértices de cada cara (para Face Cut)
    pt.fsz = [len(faces[i]["p"]) for i in order]
    return pt


def project(faces):
    """Parche proyectado: plano promedio de las caras (normal ponderada por área) con los ejes de una dirección dada."""
    if not faces or len(components(faces)) != 1:
        return None
    nsum, csum, w = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 0.0
    for f in faces:
        ps = f["p"]
        a = (0.0, 0.0, 0.0)
        for i in range(1, len(ps) - 1):
            a = add(a, cross(sub(ps[i], ps[0]), sub(ps[i + 1], ps[0])))
        area = norm(a) / 2.0
        nsum = add(nsum, mul(newell(ps), area))
        csum = add(csum, mul(centroid(ps), area))
        w += area
    n = unit(nsum)
    o = mul(csum, 1.0 / max(w, 1e-30))
    ref = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
    u = unit(sub(ref, mul(n, dot(ref, n))))
    v = cross(n, u)
    flat = lambda q: (dot(sub(q, o), u), dot(sub(q, o), v))
    tris, fuv = [], []
    for f in faces:
        ps = f["p"]
        fuv.append([flat(q) for q in ps])
        tris += _fan(ps, fuv[-1])
    pt = Patch(tris, (o, u, v, n), flat=True)
    pt.face_uv = fuv                                       # 2D de los vértices de cada cara (para Face Cut)
    pt.fsz = [len(f["p"]) for f in faces]
    return pt
