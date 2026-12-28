from human import *
import bmesh
from paths import MODELS

R = random.Random(7)
D = bpy.data


def link(o):
    bpy.context.collection.objects.link(o)
    return o


def N(t, k, **p):
    n = t.nodes.new(k)
    for a, v in p.items():
        setattr(n, a, v)
    return n


def pm(name, color, rough=0.6, metal=0, noise=0, scale=6, bump=0, bscale=60, color2=None, **k):
    """Principled material with two-tone wear and fine relief."""
    m, t, b = mat(name, Roughness=rough, Metallic=metal, **k)
    L = t.links.new
    tc = N(t, "ShaderNodeTexCoord")
    c = hexc(color)
    n = N(t, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 9
    n.inputs["Roughness"].default_value = 0.62
    L(tc.outputs["Object"], n.inputs["Vector"])
    q = N(t, "ShaderNodeMix", data_type="RGBA")
    mr = N(t, "ShaderNodeMapRange")
    L(n.outputs["Fac"], mr.inputs[0])
    mr.inputs[1].default_value = 0.32
    mr.inputs[2].default_value = 0.68
    L(mr.outputs[0], q.inputs["Factor"])
    q.inputs[6].default_value = (*[x * (1 - noise) for x in c], 1)
    q.inputs[7].default_value = (
        *(hexc(color2) if color2 else [min(1, x * (1 + noise * 0.6)) for x in c]),
        1,
    )
    L(q.outputs[2], b.inputs["Base Color"])
    r = N(t, "ShaderNodeMapRange")
    L(n.outputs["Fac"], r.inputs[0])
    r.inputs[3].default_value = max(0.02, rough - 0.14)
    r.inputs[4].default_value = min(1, rough + 0.14)
    L(r.outputs[0], b.inputs["Roughness"])
    if bump:
        n2 = N(t, "ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = bscale
        n2.inputs["Detail"].default_value = 6
        L(tc.outputs["Object"], n2.inputs["Vector"])
        bp = N(t, "ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.02
        L(n2.outputs["Fac"], bp.inputs["Height"])
        L(bp.outputs[0], b.inputs["Normal"])
    return m


def glow(name, color, st):
    m = D.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    e = N(t, "ShaderNodeEmission")
    e.inputs[0].default_value = (*hexc(color), 1)
    e.inputs[1].default_value = st
    o = N(t, "ShaderNodeOutputMaterial")
    t.links.new(e.outputs[0], o.inputs[0])
    return m


def tiles(name, a, b_, size, rough=0.12, grout="#3a2c26", checker=False, vein=True):
    m, t, b = mat(name, Roughness=rough, Coat_Weight=0.35, Coat_Roughness=0.05)
    L = t.links.new
    tc = N(t, "ShaderNodeTexCoord")
    ck = N(t, "ShaderNodeTexBrick")
    ck.offset = 0 if checker else 0.5
    ck.squash = 1
    ck.inputs["Scale"].default_value = 1 / size
    ck.inputs["Brick Width"].default_value = 1
    ck.inputs["Row Height"].default_value = 1
    ck.inputs["Mortar Size"].default_value = 0.012
    ck.inputs["Color1"].default_value = (1, 1, 1, 1)
    ck.inputs["Color2"].default_value = (0.7, 0.7, 0.7, 1)
    ck.inputs["Mortar"].default_value = (0, 0, 0, 1)
    L(tc.outputs["Object"], ck.inputs["Vector"])
    ch = N(t, "ShaderNodeTexChecker")
    ch.inputs["Scale"].default_value = 1 / size
    L(tc.outputs["Object"], ch.inputs["Vector"])
    ch.inputs["Color1"].default_value = (*hexc(a), 1)
    ch.inputs["Color2"].default_value = (*hexc(b_), 1)
    n = N(t, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 2.2
    n.inputs["Detail"].default_value = 12
    n.inputs["Distortion"].default_value = 2.2
    L(tc.outputs["Object"], n.inputs["Vector"])
    rp = N(t, "ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.46
    rp.color_ramp.elements[0].color = (1, 1, 1, 1)
    rp.color_ramp.elements[1].position = 0.54
    rp.color_ramp.elements[1].color = (1, 1, 1, 1)
    e = rp.color_ramp.elements.new(0.5)
    e.color = (0.62, 0.58, 0.55, 1)
    L(n.outputs["Fac"], rp.inputs[0])
    x = N(t, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    x.inputs["Factor"].default_value = 1 if vein else 0
    L(ch.outputs["Color"], x.inputs[6])
    L(rp.outputs[0], x.inputs[7])
    y = N(t, "ShaderNodeMix", data_type="RGBA")
    L(ck.outputs["Fac"], y.inputs["Factor"])
    L(x.outputs[2], y.inputs[6])
    y.inputs[7].default_value = (*hexc(grout), 1)
    L(y.outputs[2], b.inputs["Base Color"])
    return m


def box(p, s, m, bev=0.01, rz=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    if bev:
        bmesh.ops.bevel(
            bm, geom=bm.edges[:], offset=min(bev, min(s) * 0.45), segments=2, affect="EDGES"
        )
    me = D.meshes.new("box")
    bm.to_mesh(me)
    o = link(D.objects.new("box", me))
    o.location = p
    o.rotation_euler[2] = rz
    me.materials.append(m)
    return o


def lathe(p, prof, m, seg=40, s=1):
    """Turned objects: pots, lamps, pillars. prof = [(radius, height)...]"""
    V = [
        (r * s * math.cos(a / seg * 6.28319), r * s * math.sin(a / seg * 6.28319), z * s)
        for r, z in prof
        for a in range(seg)
    ]
    F = [
        (i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j)
        for i in range(len(prof) - 1)
        for j in range(seg)
    ]
    me = D.meshes.new("lathe")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    o = link(D.objects.new("lathe", me))
    o.location = p
    me.materials.append(m)
    return o


def tube(pts, r, m, cyc=False, res=3):
    cu = D.curves.new("t", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = res
    s = cu.splines.new("POLY")
    s.points.add(len(pts) - 1)
    s.points.foreach_set("co", np.c_[np.array(pts, float), np.ones(len(pts))].ravel())
    s.use_cyclic_u = cyc
    o = link(D.objects.new("t", cu))
    cu.materials.append(m)
    return o


_m = {}


def inst(key, make, p, rot=(0, 0, 0), s=1):
    if key not in _m:
        o = make()
        _m[key] = o.data
        D.objects.remove(o)
    o = link(D.objects.new(key, _m[key]))
    o.location = p
    o.rotation_euler = rot
    o.scale = (s, s, s) if not isinstance(s, tuple) else s
    return o


def sph(m, seg=16):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
    me = D.meshes.new("s")
    bm.to_mesh(me)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(m)
    return link(D.objects.new("s", me))


def flower(col, layers=6, n=13, ruffle=0.12):
    """A ruffled marigold, unit radius."""

    def f():
        m, t, b = mat(
            "petal", Roughness=0.65, Subsurface_Weight=0.25, Subsurface_Scale=0.1, Sheen_Weight=0.3
        )
        L = t.links.new
        oi = N(t, "ShaderNodeObjectInfo")
        h = N(t, "ShaderNodeHueSaturation")
        h.inputs["Color"].default_value = (*hexc(col), 1)
        mr = N(t, "ShaderNodeMapRange")
        L(oi.outputs["Random"], mr.inputs[0])
        mr.inputs[3].default_value = 1.0
        mr.inputs[4].default_value = 1.9
        L(mr.outputs[0], h.inputs["Value"])
        mh = N(t, "ShaderNodeMapRange")
        L(oi.outputs["Random"], mh.inputs[0])
        mh.inputs[3].default_value = 0.487
        mh.inputs[4].default_value = 0.512
        L(mh.outputs[0], h.inputs["Hue"])
        L(h.outputs[0], b.inputs["Base Color"])
        V = []
        F = []
        rr = random.Random(3)
        for l in range(layers):
            k = l / (layers - 1)
            el = math.radians(-38 + k * 112)
            rad = 1 - 0.25 * k
            c = max(5, int(n * (1 - 0.5 * k)))
            for i in range(c):
                a = (i + 0.5 * (l % 2)) / c * 6.283 + rr.uniform(-0.1, 0.1)
                w = 3.4 / c * rad
                e = el + rr.uniform(-0.12, 0.12)
                d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
                u = np.array([-math.sin(a), math.cos(a), 0])
                nn = np.cross(d, u)
                b0 = len(V)
                L_ = rad * rr.uniform(0.88, 1.08)
                for q, ww in ((0.25, 0.35), (0.7, 0.95), (1, 0.8)):
                    for x in (-1, -0.33, 0.33, 1):
                        V.append(
                            tuple(
                                d * L_ * q
                                + u * w * ww * x * 0.62
                                + nn
                                * (ruffle * (1 if abs(x) < 0.5 else -0.6) * q)
                                * (1 if q < 1 else rr.uniform(-1.2, 1.2))
                            )
                        )
                F += [
                    (
                        b0 + r_ * 4 + j,
                        b0 + r_ * 4 + j + 1,
                        b0 + (r_ + 1) * 4 + j + 1,
                        b0 + (r_ + 1) * 4 + j,
                    )
                    for r_ in range(2)
                    for j in range(3)
                ]
        me = D.meshes.new("fl")
        me.from_pydata(V, [], F)
        me.polygons.foreach_set("use_smooth", [True] * len(F))
        me.materials.append(m)
        return link(D.objects.new("fl", me))

    return f


OR, YE, WH, RD, PK = (
    ("mo", flower("#f07a08")),
    ("my", flower("#fbb80c")),
    ("mw", flower("#f3e9d8", 5, 9)),
    ("mr", flower("#b3122a", 5, 8, 0.2)),
    ("mp", flower("#e0648a", 5, 8, 0.2)),
)


def fl(kind, p, s=0.04):
    inst(
        kind[0],
        kind[1],
        p,
        (R.uniform(-0.9, 0.9), R.uniform(-0.9, 0.9), R.uniform(0, 6.3)),
        s * R.uniform(0.85, 1.15),
    )


def catenary(a, b, sag, n):
    a, b = np.array(a, float), np.array(b, float)
    t = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * t + np.array([0, 0, -1.0]) * sag * 4 * t * (1 - t)


def garland(a, b, sag, kinds=(OR, YE), s=0.04, dens=1.5, alt=6):
    L_ = np.linalg.norm(np.array(b, float) - np.array(a, float)) + sag * 1.2
    n = max(4, int(L_ / (s * dens)))
    for i, p in enumerate(catenary(a, b, sag, n)):
        fl(kinds[(i // alt) % len(kinds)], p, s)


def strand(p, h, kinds=(OR, YE), s=0.035, alt=5, end=True):
    for i in range(int(h / (s * 1.5))):
        fl(
            kinds[(i // alt) % len(kinds)],
            (p[0] + R.uniform(-0.006, 0.006), p[1] + R.uniform(-0.006, 0.006), p[2] - i * s * 1.5),
            s,
        )
    if end:
        fl(WH, (p[0], p[1], p[2] - h), s * 1.25)


def bulbs(a, b, sag, n, color="#ffb861", st=60, r=0.012, wire=True):
    P = catenary(a, b, sag, n)
    if wire:
        tube(P, 0.0025, _mat("wire", lambda: pm("wire", "#0d0b0a", 0.6)))
    for p in P:
        inst(
            "bulb" + color + str(st),
            lambda: sph(glow("b" + color, color, st), 10),
            (p[0], p[1], p[2] - 0.02),
            s=r,
        )


_mm = {}


def _mat(k, f):
    if k not in _mm:
        _mm[k] = f()
    return _mm[k]


def reset():
    _m.clear()
    _mm.clear()
    R.seed(7)


gold = lambda: _mat(
    "gold", lambda: pm("gold", "#d79a3a", 0.26, 1, noise=0.25, scale=14, bump=0.06, bscale=90)
)
brass = lambda: _mat(
    "brass", lambda: pm("brass", "#b98436", 0.3, 1, noise=0.45, scale=9, bump=0.08, bscale=70)
)
wood = lambda c="#4a2614", k="wood": _mat(k, lambda: woodm(k, c))


def woodm(k, c):
    m, t, b = mat(k, Roughness=0.38, Coat_Weight=0.25, Coat_Roughness=0.18)
    L = t.links.new
    tc = N(t, "ShaderNodeTexCoord")
    mp = N(t, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (9, 9, 1.1)
    L(tc.outputs["Object"], mp.inputs[0])
    n = N(t, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4
    n.inputs["Detail"].default_value = 10
    n.inputs["Distortion"].default_value = 1.4
    L(mp.outputs[0], n.inputs["Vector"])
    r = N(t, "ShaderNodeValToRGB")
    h = hexc(c)
    r.color_ramp.elements[0].position = 0.3
    r.color_ramp.elements[0].color = (*[x * 0.35 for x in h], 1)
    r.color_ramp.elements[1].position = 0.72
    r.color_ramp.elements[1].color = (*[x * 1.5 for x in h], 1)
    L(n.outputs["Fac"], r.inputs[0])
    L(r.outputs[0], b.inputs["Base Color"])
    bp = N(t, "ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.12
    L(n.outputs["Fac"], bp.inputs["Height"])
    L(bp.outputs[0], b.inputs["Normal"])
    return m


def fabric(k, c, sheen=1.0, rough=0.7, trans=0, noise=0.12):
    return _mat(
        k,
        lambda: pm(
            k,
            c,
            rough,
            0,
            noise=noise,
            scale=3,
            bump=0.15,
            bscale=400,
            Sheen_Weight=sheen,
            Sheen_Roughness=0.35,
            **({"Transmission_Weight": trans} if trans else {}),
        ),
    )


def cusped(w, h, spring, n=9, depth=0.09):
    """Outline of a multifoil Mughal arch, from the left foot over the top to the right foot."""
    P = [(-w / 2, 0), (-w / 2, spring)]
    T = np.linspace(math.pi, 0, n * 12 + 1)
    for t in T:
        k = (math.pi - t) / math.pi * n
        f = 1 - depth * (1 - abs(math.sin(k * math.pi))) ** 1.0
        x = math.cos(t) * w / 2 * f
        z = math.sin(t)
        z = (
            spring
            + (h - spring) * (z**0.85 if z > 0 else 0) * f
            + (0.09 * h * max(0, 1 - abs(math.cos(t)) * 5) ** 1.5)
        )
        P.append((x, z))
    P += [(w / 2, spring), (w / 2, 0)]
    return P


def arch_wall(p, W, H, arch, th, m, rz=0, trim=None):
    """A wall with an arch cut out of it."""
    cu = D.curves.new("aw", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = th / 2
    cu.bevel_depth = 0.008
    s = cu.splines.new("POLY")
    pts = [(-W / 2, 0)] + [(x, max(z, 0)) for x, z in arch] + [(W / 2, 0), (W / 2, H), (-W / 2, H)]
    s.points.add(len(pts) - 1)
    s.points.foreach_set("co", np.c_[np.array(pts), np.zeros(len(pts)), np.ones(len(pts))].ravel())
    s.use_cyclic_u = True
    o = link(D.objects.new("aw", cu))
    o.rotation_euler = (math.pi / 2, 0, rz)
    o.location = p
    cu.materials.append(m)
    if trim:
        c, sn = math.cos(rz), math.sin(rz)
        q = [
            (
                p[0] + x * 1.045 * c + (th / 2 + 0.012) * sn,
                p[1] + x * 1.045 * sn - (th / 2 + 0.012) * c,
                p[2] + z * 1.022,
            )
            for x, z in arch
        ]
        tube(q, 0.018, trim)
    return o


def curtain(x0, x1, y, z0, z1, m, folds=9, amp=0.05, gather=0, side=0, ny=40):
    nx = folds * 14
    V = []
    F = []
    for j in range(ny + 1):
        v = j / ny
        for i in range(nx + 1):
            u = i / nx
            g = gather * math.exp(-(((v - 0.42) / 0.2) ** 2))
            uu = u * (1 - g) + side * g
            a = amp * (1 - 0.35 * v) * (1 - 0.4 * g)
            V.append(
                (
                    x0 + (x1 - x0) * uu,
                    y
                    + a * math.sin(u * folds * 6.283 + 0.7 * math.sin(v * 3))
                    + a * 0.35 * math.sin(u * folds * 14.1 + v * 2),
                    z0 + (z1 - z0) * v,
                )
            )
    F = [
        (j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
        for j in range(ny)
        for i in range(nx)
    ]
    me = D.meshes.new("cur")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.materials.append(m)
    return link(D.objects.new("cur", me))


def swag(a, b, sag, m, width=0.55, folds=5, n=50):
    P = catenary(a, b, sag, n)
    V = []
    F = []
    k = 28
    for i, p in enumerate(P):
        t = i / (n - 1)
        w = width * (0.35 + 0.65 * math.sin(t * math.pi))
        for j in range(k + 1):
            v = j / k
            V.append(
                (
                    p[0],
                    p[1] + 0.05 * math.sin(v * folds * 6.283),
                    p[2] - w * (v - 0.5) - 0.12 * math.sin(t * math.pi) * v,
                )
            )
    F = [
        (i * (k + 1) + j, (i + 1) * (k + 1) + j, (i + 1) * (k + 1) + j + 1, i * (k + 1) + j + 1)
        for i in range(n - 1)
        for j in range(k)
    ]
    me = D.meshes.new("sw")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.materials.append(m)
    return link(D.objects.new("sw", me))


def area(p, tgt, size, power, col, spread=None):
    l = D.lights.new("a", "AREA")
    l.size = size
    l.energy = power
    l.color = hexc(col)
    if spread:
        l.spread = math.radians(spread)
    o = link(D.objects.new("a", l))
    o.location = p
    o.rotation_euler = (Vector(tgt) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def point(p, power, col, r=0.04):
    l = D.lights.new("p", "POINT")
    l.energy = power
    l.color = hexc(col)
    l.shadow_soft_size = r
    o = link(D.objects.new("p", l))
    o.location = p
    o.visible_camera = False
    return o


def spot(p, tgt, power, col, deg=30, blend=0.5, r=0.05):
    l = D.lights.new("s", "SPOT")
    l.energy = power
    l.color = hexc(col)
    l.spot_size = math.radians(deg)
    l.spot_blend = blend
    l.shadow_soft_size = r
    o = link(D.objects.new("s", l))
    o.location = p
    o.rotation_euler = (Vector(tgt) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    return o


def sun(d, st, col, ang=1):
    l = D.lights.new("sun", "SUN")
    l.energy = st
    l.color = hexc(col)
    l.angle = math.radians(ang)
    o = link(D.objects.new("sun", l))
    o.rotation_euler = Vector(d).to_track_quat("-Z", "Y").to_euler()
    return o


def diya(p, s=1, lit=True):
    inst(
        "diya",
        lambda: lathe(
            (0, 0, 0),
            [
                (0, 0.0),
                (0.035, 0.002),
                (0.055, 0.02),
                (0.06, 0.034),
                (0.055, 0.034),
                (0.045, 0.02),
                (0, 0.014),
            ],
            _mat("clay", lambda: pm("clay", "#8a3b1d", 0.7, noise=0.3, bump=0.2)),
        ),
        p,
        s=s,
    )
    if lit:
        inst(
            "flame",
            lambda: lathe(
                (0, 0, 0),
                [(0, 0.02), (0.007, 0.028), (0.0085, 0.036), (0.005, 0.052), (0, 0.072)],
                glow("flame", "#ffa63d", 55),
                12,
            ),
            (p[0] + 0.03 * s, p[1], p[2] + 0.004),
            s=s,
        )
        point((p[0] + 0.03 * s, p[1], p[2] + 0.08 * s), 0.5 * s, "#ff9a3c", 0.012)


def lantern(p, s=1, st=30, drop=0):
    inst(
        "lan",
        lambda: lathe(
            (0, 0, 0),
            [
                (0, 0),
                (0.09, 0),
                (0.10, 0.02),
                (0.07, 0.04),
                (0.115, 0.07),
                (0.115, 0.26),
                (0.07, 0.31),
                (0.09, 0.32),
                (0.03, 0.40),
                (0.012, 0.42),
                (0.012, 0.46),
            ],
            _mat("fret", lambda: fret()),
            8,
        ),
        p,
        s=s,
    )
    inst(
        "lanl" + str(st),
        lambda: sph(glow("lg", "#ffa94d", st), 12),
        (p[0], p[1], p[2] + 0.16 * s),
        s=0.045 * s,
    )
    point((p[0], p[1], p[2] + 0.16 * s), 3 * s, "#ff9d45", 0.03)
    if drop:
        tube([(p[0], p[1], p[2] + 0.45 * s), (p[0], p[1], p[2] + 0.45 * s + drop)], 0.004, brass())


def fret():
    """Pierced brass: geometric holes via alpha."""
    m, t, b = mat("fret", Base_Color=hexc("#c08a3a"), Metallic=1, Roughness=0.3)
    L = t.links.new
    tc = N(t, "ShaderNodeTexCoord")
    v = N(t, "ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 34
    v.inputs["Randomness"].default_value = 0.0
    L(tc.outputs["Object"], v.inputs["Vector"])
    g = N(t, "ShaderNodeMath", operation="GREATER_THAN")
    g.inputs[1].default_value = 0.36
    L(v.outputs["Distance"], g.inputs[0])
    L(g.outputs[0], b.inputs["Alpha"])
    return m


def haze(p, s, dens, col="#ffd9b0", an=0.3):
    m = D.materials.new("haze")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    v = N(t, "ShaderNodeVolumeScatter")
    v.inputs["Color"].default_value = (*hexc(col), 1)
    v.inputs["Density"].default_value = dens
    v.inputs["Anisotropy"].default_value = an
    o = N(t, "ShaderNodeOutputMaterial")
    t.links.new(v.outputs[0], o.inputs["Volume"])
    return box(p, s, m, 0)


def world(top, hor, st=1, stars=False, h=0.25):
    W = D.worlds.new("w")
    bpy.context.scene.world = W
    W.use_nodes = True
    t = W.node_tree
    L = t.links.new
    tc = N(t, "ShaderNodeTexCoord")
    sx = N(t, "ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sx.inputs[0])
    r = N(t, "ShaderNodeValToRGB")
    L(sx.outputs[2], r.inputs[0])
    e = r.color_ramp.elements
    e[0].position = 0
    e[0].color = (*hexc(hor), 1)
    e[1].position = h
    e[1].color = (*hexc(top), 1)
    bg = t.nodes["Background"]
    bg.inputs[1].default_value = st
    if stars:
        v = N(t, "ShaderNodeTexVoronoi")
        v.inputs["Scale"].default_value = 190
        L(tc.outputs["Generated"], v.inputs["Vector"])
        q = N(t, "ShaderNodeMath", operation="LESS_THAN")
        q.inputs[1].default_value = 0.055
        L(v.outputs["Distance"], q.inputs[0])
        a = N(t, "ShaderNodeMix", data_type="RGBA", blend_type="ADD")
        a.inputs["Factor"].default_value = 1
        L(r.outputs[0], a.inputs[6])
        w = N(t, "ShaderNodeMath", operation="MULTIPLY")
        w.inputs[1].default_value = 0.9
        L(q.outputs[0], w.inputs[0])
        L(w.outputs[0], a.inputs[7])
        L(a.outputs[2], bg.inputs[0])
    else:
        L(r.outputs[0], bg.inputs[0])


def glb(f, p, s=1, rz=0, drop=()):
    b = set(D.objects)
    bpy.ops.import_scene.gltf(filepath=f"{MODELS}/{f}.glb")
    new = [o for o in D.objects if o not in b]
    e = link(D.objects.new("r", None))
    for o in list(new):
        if any(
            d.lower()
            in (
                o.name
                + (o.data.name if o.data else "")
                + "".join(m.name for m in (o.data.materials if o.type == "MESH" else []) if m)
            ).lower()
            for d in drop
        ):
            new.remove(o)
            D.objects.remove(o)
    print([o.name for o in new])
    for o in new:
        if o.parent is None:
            o.parent = e
    bpy.context.view_layer.update()
    lo = np.array([1e9] * 3)
    hi = -lo
    for o in new:
        if o.type == "MESH":
            for c in o.bound_box:
                w = np.array(o.matrix_world @ Vector(c))
                lo = np.minimum(lo, w)
                hi = np.maximum(hi, w)
    k = s / (hi - lo).max()
    c, sn = math.cos(rz), math.sin(rz)
    mid = (lo + hi) / 2
    e.scale = (k, k, k)
    e.rotation_euler[2] = rz
    e.location = (
        p[0] - k * (mid[0] * c - mid[1] * sn),
        p[1] - k * (mid[0] * sn + mid[1] * c),
        p[2] - k * lo[2],
    )
    return new


def pots(x, y, z=0, s=1):
    return lathe(
        (x, y, z),
        [
            (0, 0),
            (0.10, 0),
            (0.17, 0.08),
            (0.19, 0.16),
            (0.15, 0.25),
            (0.09, 0.29),
            (0.11, 0.32),
            (0.12, 0.33),
            (0.10, 0.33),
            (0.08, 0.29),
            (0, 0.27),
        ],
        brass(),
        40,
        s,
    )


def pillar(x, y, h, m, r=0.13, trim=None):
    q = trim or m
    lathe(
        (x, y, 0),
        [
            (r * 1.7, 0),
            (r * 1.7, 0.10),
            (r * 1.35, 0.13),
            (r * 1.45, 0.2),
            (r * 1.1, 0.26),
            (r, 0.32),
            (r * 0.9, h * 0.45),
            (r * 0.86, h - 0.36),
            (r * 1.1, h - 0.30),
            (r * 1.05, h - 0.26),
            (r * 1.35, h - 0.18),
            (r * 1.6, h - 0.08),
            (r * 1.7, h),
        ],
        m,
        48,
    )
    for z in (0.30, h * 0.33, h * 0.62, h - 0.33):
        lathe(
            (x, y, z),
            [(r * 0.9, -0.02), (r * 1.12, -0.01), (r * 1.12, 0.01), (r * 0.9, 0.02)],
            q,
            48,
        )
