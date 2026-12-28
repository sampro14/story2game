"""Builds the cast from the CC0 MakeHuman base mesh. Coordinates: metres, Z up, face towards -Y."""

import bpy, json, math, os, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from paths import MH, MP

_c = {}


def base():
    if "b" in _c:
        return _c["b"]
    V = []
    VT = []
    F = []
    FT = []
    G = {}
    g = None
    for l in open(MH + "/3dobjs/base.obj"):
        p = l.split()
        if not p:
            continue
        if p[0] == "v":
            V.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            VT.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            g = p[1]
        elif p[0] == "f":
            q = [x.split("/") for x in p[1:]]
            G.setdefault(g, []).append(len(F))
            F.append([int(x[0]) - 1 for x in q])
            FT.append([int(x[1]) - 1 for x in q])
    _c["b"] = (np.array(V), np.array(VT), F, FT, G)
    return _c["b"]


def target(name):
    if name in _c:
        return _c[name]
    p = f"{MH}/targets/{name}.target"
    I = []
    D = []
    for l in open(p):
        if l[0] == "#" or not l.strip():
            continue
        a = l.split()
        I.append(int(a[0]))
        D.append([float(x) for x in a[1:4]])
    _c[name] = (np.array(I, int), np.array(D, float).reshape(-1, 3))
    return _c[name]


def both(n, w):
    return {n.replace("l-", "l-", 1): w, n.replace("/l-", "/r-"): w}


def weights():
    if "w" in _c:
        return _c["w"]
    d = json.load(open(MP + "/rigs/standard/weights.default.json"))["weights"]
    n = len(base()[0])
    W = {}
    for k, v in d.items():
        a = np.zeros(n)
        for i, w in v:
            a[int(i)] = w
        W[k] = a
    _c["w"] = W
    return W


def group_verts(*names):
    V, VT, F, FT, G = base()
    s = set()
    for g in names:
        for f in G[g]:
            s.update(F[f])
    return np.array(sorted(s))


def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return {
        "x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]),
        "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
        "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]),
    }[axis]


def morph(shape, expr=None):
    V = base()[0].copy()
    for n, w in list(shape.items()) + list((expr or {}).items()):
        if abs(w) < 1e-4:
            continue
        i, d = target(n)
        V[i] += d * w
    return V


def pose(V, arms=38, head=(0, 0, 0), big=1.10, slim=0.93):
    """MakeHuman axes: x left, y up, z front. head=(pitch down,yaw,roll)."""
    W = weights()
    out = V.copy()

    def turn(keys, pivot, R):
        nonlocal out
        w = sum(W[k] for k in W if any(k.startswith(p) for p in keys))
        w = np.clip(w, 0, 1)[:, None]
        out = out * (1 - w) + ((out - pivot) @ R.T + pivot) * w

    for s, sg in (("l", 1), ("r", -1)):
        pv = V[group_verts(f"joint-{s}-shoulder")].mean(0)
        side = ".L" if s == "l" else ".R"
        keys = [
            k
            for k in W
            if k.endswith(side)
            and any(
                x in k for x in ("upperarm", "lowerarm", "wrist", "finger", "metacarpal", "hand")
            )
        ]
        w = np.clip(sum(W[k] for k in keys), 0, 1)[:, None]
        R = rot("z", -arms * sg)
        out = out * (1 - w) + ((out - pv) @ R.T + pv) * w
    pv = V[group_verts("joint-neck")].mean(0)
    below = np.clip((pv[1] - 0.2 - out[:, 1]) / 1.2, 0, 1)[:, None]
    out = out * np.array([1, 1, 1]) * (1 - below) + out * np.array([slim, 1, 1]) * below
    R = big * rot("y", head[1]) @ rot("x", head[0]) @ rot("z", head[2])
    hk = [
        k
        for k in W
        if k.startswith(
            (
                "head",
                "jaw",
                "eye",
                "oris",
                "levator",
                "temporalis",
                "orbicularis",
                "tongue",
                "risorius",
                "special",
                "oculi",
            )
        )
    ]
    nk = [k for k in W if k.startswith("neck")]
    w = np.clip(sum(W[k] for k in hk), 0, 1)
    wn = np.clip(sum(W[k] for k in nk), 0, 1) * 0.45
    # helpers (hair cap, lashes, eyes, teeth) follow the head
    for g in (
        "helper-hair",
        "helper-l-eye",
        "helper-r-eye",
        "helper-l-eyelashes-1",
        "helper-l-eyelashes-2",
        "helper-r-eyelashes-1",
        "helper-r-eyelashes-2",
        "helper-upper-teeth",
        "helper-lower-teeth",
        "helper-tongue",
    ):
        gv = group_verts(g)
        w[gv] = 1
        wn[gv] = 0
    w = np.clip(w + wn, 0, 1)[:, None]
    out = out * (1 - w) + ((out - pv) @ R.T + pv) * w
    return out


def B(V):
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1) * 0.1


def mesh(name, V, faces, uv=None, fuv=None, mat=None, smooth=True, sub=0):
    used = sorted({i for f in faces for i in f})
    m = {v: i for i, v in enumerate(used)}
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(V[i]) for i in used], [], [[m[i] for i in f] for f in faces])
    if uv is not None:
        l = me.uv_layers.new(name="UV")
        l.data.foreach_set(
            "uv", np.array([uv[t] for f in fuv for t in f], dtype=np.float32).ravel()
        )
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    if sub:
        s = o.modifiers.new("s", "SUBSURF")
        s.levels = s.render_levels = sub
    return o, used


class Surf:
    """Points glued to the body so brows, lashes and hair follow every expression."""

    def __init__(s, V, faces):
        s.tri = []
        for f in faces:
            s.tri.append((f[0], f[1], f[2]))
            s.tri.append((f[0], f[2], f[3])) if len(f) == 4 else None
        s.T = np.array(s.tri)
        s.V = V
        s.bvh = BVHTree.FromPolygons([tuple(v) for v in V], s.tri)

    def glue(s, p, i):
        a, b, c = s.V[s.T[i]]
        v0, v1, v2 = b - a, c - a, np.array(p) - a
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
        dn = d00 * d11 - d01 * d01 or 1e-12
        v = (d11 * d20 - d01 * d21) / dn
        w = (d00 * d21 - d01 * d20) / dn
        return i, (1 - v - w, v, w)

    def ray(s, o, d):
        h = s.bvh.ray_cast(Vector(o), Vector(d))
        return None if h[0] is None else s.glue(h[0], h[2])

    def at(s, g, V=None):
        V = s.V if V is None else V
        a, b, c = V[s.T[g[0]]]
        p = a * g[1][0] + b * g[1][1] + c * g[1][2]
        n = np.cross(b - a, c - a)
        return p, n / (np.linalg.norm(n) + 1e-12)


def strands(name, curves, r0, r1, mat):
    """curves: list of (k,3) arrays"""
    cu = bpy.data.hair_curves.new(name)
    cu.add_curves([len(c) for c in curves])
    P = np.concatenate(curves).astype(np.float32)
    cu.attributes["position"].data.foreach_set("vector", P.ravel())
    ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set(
        "value", np.concatenate([np.linspace(r0, r1, len(c)) for c in curves]).astype(np.float32)
    )
    o = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(o)
    cu.materials.append(mat)
    return o


# ---------- materials ----------
def mat(name, **k):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    for n, v in k.items():
        n = n.replace("_", " ")
        if n in b.inputs:
            b.inputs[n].default_value = (
                (*v, 1)
                if isinstance(v, tuple) and len(v) == 3 and b.inputs[n].type == "RGBA"
                else v
            )
        else:
            raise KeyError(n)
    return m, m.node_tree, b


def hexc(h):
    c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def hair_mat(name, color, rough=0.34):
    m, t, b = mat(name, Base_Color=hexc(color), Roughness=rough, Specular_IOR_Level=0.55)
    return m
