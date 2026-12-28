"""The cast: face shapes, hair, clothes and jewellery. build(char, emotion) fills the scene."""

from human import *

rng = np.random.default_rng
FEM = {
    "macrodetails/caucasian-female-young": 0.55,
    "macrodetails/asian-female-young": 0.2,
    "macrodetails/african-female-young": 0.25,
}
MAL = {
    "macrodetails/caucasian-male-young": 0.62,
    "macrodetails/asian-male-young": 0.13,
    "macrodetails/african-male-young": 0.25,
}


def pair(d):
    o = {}
    for k, v in d.items():
        o[k] = v
        if "/l-" in k:
            o[k.replace("/l-", "/r-")] = v
    return o


CHAR = {
    "kavya": dict(
        sex="f",
        shape=pair(
            {
                **FEM,
                "macrodetails/universal-female-young-averagemuscle-minweight": 0.35,
                "head/head-oval": 0.6,
                "eyes/l-eye-scale-incr": 1.0,
                "eyes/l-eye-height2-incr": 0.25,
                "eyes/l-eye-corner2-up": 0.3,
                "nose/nose-scale-horiz-decr": 0.45,
                "nose/nose-point-width-decr": 0.45,
                "nose/nose-volume-decr": 0.2,
                "mouth/mouth-lowerlip-volume-incr": 0.45,
                "mouth/mouth-upperlip-volume-incr": 0.4,
                "mouth/mouth-cupidsbow-incr": 0.4,
                "cheek/l-cheek-bones-incr": 0.35,
                "chin/chin-triangle": 0.35,
                "chin/chin-width-decr": 0.35,
                "chin/chin-height-decr": 0.15,
            }
        ),
        skin="#b9805c",
        lip="#8e2f35",
        lipw=0.8,
        brow="#1d120d",
        eye="#5a3216",
        browt=0.9,
    ),
    "vikram": dict(
        sex="m",
        shape=pair(
            {
                **MAL,
                "macrodetails/universal-male-young-averagemuscle-averageweight": 1,
                "head/head-oval": 0.45,
                "head/head-scale-horiz-decr": 0.35,
                "head/head-fat-decr": 0.5,
                "eyes/l-eye-scale-incr": 0.75,
                "eyes/l-eye-height2-incr": 0.3,
                "nose/nose-scale-horiz-decr": 0.25,
                "nose/nose-hump-incr": 0.2,
                "chin/chin-prominent-incr": 0.35,
                "chin/chin-bones-incr": 0.2,
                "cheek/l-cheek-bones-incr": 0.4,
                "cheek/l-cheek-volume-decr": 0.55,
            }
        ),
        skin="#b17a55",
        lip="#8a5146",
        lipw=0.45,
        brow="#140d0a",
        eye="#4c2c17",
        browt=1.35,
    ),
    "arjun": dict(
        sex="m",
        shape=pair(
            {
                **MAL,
                "macrodetails/universal-male-young-averagemuscle-minweight": 0.6,
                "head/head-oval": 0.45,
                "eyes/l-eye-scale-incr": 0.9,
                "eyes/l-eye-height2-incr": 0.4,
                "nose/nose-scale-vert-decr": 0.2,
                "nose/nose-point-width-decr": 0.2,
                "mouth/mouth-lowerlip-volume-incr": 0.3,
                "chin/chin-triangle": 0.25,
                "cheek/l-cheek-volume-decr": 0.2,
            }
        ),
        skin="#b57d56",
        lip="#8a5146",
        lipw=0.45,
        brow="#17100c",
        eye="#553214",
        browt=1.2,
    ),
}
U = "expression/units/caucasian/"


def E(**k):
    n = dict(
        smile="mouth-corner-puller",
        open="mouth-open",
        part="mouth-part-later",
        parl="mouth-parling",
        purse="mouth-pursing",
        comp="mouth-compression",
        frown="mouth-depression",
        retr="mouth-retraction",
        lipup="mouth-elevation",
        nosew="nose-compression",
        bdl="eyebrows-left-down",
        bdr="eyebrows-right-down",
        bul="eyebrows-left-up",
        bur="eyebrows-right-up",
        bil="eyebrows-left-inner-up",
        bir="eyebrows-right-inner-up",
        bel="eyebrows-left-extern-up",
        ber="eyebrows-right-extern-up",
        cl="eye-left-closure",
        cr="eye-right-closure",
        ol="eye-left-opened-up",
        or_="eye-right-opened-up",
        sl="eye-left-slit",
        sr="eye-right-slit",
        platys="neck-platysma",
    )
    D = {}
    for a, v in k.items():
        for q in {
            "bd": ("bdl", "bdr"),
            "bu": ("bul", "bur"),
            "bi": ("bil", "bir"),
            "be": ("bel", "ber"),
            "c": ("cl", "cr"),
            "o": ("ol", "or_"),
            "s": ("sl", "sr"),
        }.get(a, (a,)):
            D[U + n[q]] = v
    return D


# expression, head (pitch, yaw, roll), gaze (x, z) in degrees
EMO = {
    "neutral": (E(smile=0.12, s=0.08), (0, 0, 0), (0, 0)),
    "happy": (E(smile=1.0, bu=0.25, s=0.22, c=0.05), (-2, 0, 4), (0, 0)),
    "warm": (E(smile=0.55, bu=0.12, s=0.22, bi=0.15), (2, 0, 5), (0, 0)),
    "teasing": (E(smile=0.6, ber=0.65, bul=0.05, s=0.3, bdl=0.15), (3, -6, -7), (5, 1)),
    "sad": (E(frown=0.45, bi=0.7, c=0.18, smile=-0.05), (9, 4, 3), (0, -10)),
    "hurt": (E(frown=0.35, bi=0.85, part=0.15, s=0.12), (4, 8, 4), (-8, -4)),
    "pained": (E(frown=0.45, bi=0.7, bd=0.25, s=0.45, part=0.2, nosew=0.2), (7, -6, -3), (3, -8)),
    "suspicious": (E(bdl=0.65, ber=0.45, bdr=0.15, s=0.5, comp=0.3), (3, 9, -2), (-10, 0)),
    "nervous": (E(bi=0.6, bu=0.15, comp=0.35, o=0.25, retr=0.15), (4, -7, 2), (9, -3)),
    "shocked": (E(bu=0.85, o=0.85, open=0.4, part=0.2), (-3, 0, 0), (0, 1)),
    "determined": (E(bd=0.55, s=0.2, comp=0.35), (4, 0, 0), (0, 3)),
    "angry": (E(bd=0.95, s=0.35, comp=0.35, nosew=0.45, frown=0.25), (6, 3, 0), (-2, 4)),
}


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def attr(me, name, vals):
    a = me.attributes.new(name, "FLOAT", "POINT")
    a.data.foreach_set("value", np.asarray(vals, np.float32))


def N(t, k, **p):
    n = t.nodes.new(k)
    for a, v in p.items():
        setattr(n, a, v)
    return n


def skin_mat(c, sex):
    m, t, b = mat(
        "skin",
        Roughness=0.47,
        Subsurface_Weight=0.2,
        Subsurface_Radius=(1, 0.32, 0.16),
        Subsurface_Scale=0.012,
        Specular_IOR_Level=0.45,
    )
    L = t.links.new
    A = lambda n: N(t, "ShaderNodeAttribute", attribute_name=n)
    pos = N(t, "ShaderNodeTexCoord")
    n1 = N(t, "ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 38
    n1.inputs["Detail"].default_value = 6
    L(pos.outputs["Object"], n1.inputs["Vector"])
    base_ = hexc(c["skin"])
    dark = tuple(x * y for x, y in zip(base_, (0.80, 0.72, 0.70)))
    light = tuple(min(1, x * 1.1) for x in base_)

    def mix(fac, a, bb, mode="MIX"):
        q = N(t, "ShaderNodeMix", data_type="RGBA", blend_type=mode)
        L(fac, q.inputs["Factor"]) if hasattr(fac, "links") else setattr(
            q.inputs["Factor"], "default_value", fac
        )
        for s, v in ((q.inputs[6], a), (q.inputs[7], bb)):
            L(v, s) if hasattr(v, "links") else setattr(s, "default_value", (*v, 1))
        return q.outputs[2]

    col = mix(n1.outputs["Fac"], dark, light)
    col = mix(
        A("blush").outputs["Fac"], col, tuple(x * y for x, y in zip(base_, (1.12, 0.62, 0.58)))
    )
    col = mix(
        A("shade").outputs["Fac"], col, tuple(x * y for x, y in zip(base_, (0.16, 0.12, 0.11)))
    )
    lp = N(t, "ShaderNodeTexImage")
    lp.image = bpy.data.images.load(MP + "/textures/mpfb_lips.jpg", check_existing=True)
    lp.image.colorspace_settings.name = "Non-Color"
    mu = N(t, "ShaderNodeMath", operation="MULTIPLY")
    L(lp.outputs["Color"], mu.inputs[0])
    mu.inputs[1].default_value = c["lipw"]
    col = mix(mu.outputs[0], col, hexc(c["lip"]))
    L(col, b.inputs["Base Color"])
    r = N(t, "ShaderNodeMapRange")
    L(lp.outputs["Color"], r.inputs[0])
    r.inputs[3].default_value = 0.49
    r.inputs[4].default_value = 0.30
    L(r.outputs[0], b.inputs["Roughness"])
    vo = N(t, "ShaderNodeTexVoronoi")
    vo.inputs["Scale"].default_value = 900
    L(pos.outputs["Object"], vo.inputs["Vector"])
    n2 = N(t, "ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 260
    n2.inputs["Detail"].default_value = 4
    L(pos.outputs["Object"], n2.inputs["Vector"])
    ad = N(t, "ShaderNodeMath", operation="ADD")
    L(vo.outputs["Distance"], ad.inputs[0])
    L(n2.outputs["Fac"], ad.inputs[1])
    bp = N(t, "ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.10 if sex == "f" else 0.17
    bp.inputs["Distance"].default_value = 0.0006
    L(ad.outputs[0], bp.inputs["Height"])
    L(bp.outputs[0], b.inputs["Normal"])
    return m


def eye_mat(c):
    m, t, b = mat(
        "eye",
        Roughness=0.25,
        Subsurface_Weight=0.08,
        Subsurface_Scale=0.004,
        Coat_Weight=1.0,
        Coat_Roughness=0.0,
        Coat_IOR=1.45,
    )
    L = t.links.new
    a = N(t, "ShaderNodeAttribute", attribute_name="ang")
    s = N(t, "ShaderNodeAttribute", attribute_name="spoke")
    r = N(t, "ShaderNodeValToRGB")
    e = r.color_ramp
    i = hexc(c["eye"])
    e.elements[0].position = 0
    e.elements[0].color = (0.002, 0.002, 0.002, 1)
    e.elements[1].position = 1
    e.elements[1].color = (0.62, 0.52, 0.47, 1)
    for p, k in (
        (0.128, (0.002, 0.002, 0.002)),
        (0.145, tuple(x * 2.6 for x in i)),
        (0.24, tuple(x * 1.3 for x in i)),
        (0.30, tuple(x * 0.25 for x in i)),
        (0.335, (0.88, 0.84, 0.81)),
        (0.6, (0.84, 0.78, 0.75)),
    ):
        q = e.elements.new(p)
        q.color = (*k, 1)
    L(a.outputs["Fac"], r.inputs[0])
    n = N(t, "ShaderNodeTexNoise", noise_dimensions="2D")
    n.inputs["Scale"].default_value = 1
    n.inputs["Detail"].default_value = 3
    cx = N(t, "ShaderNodeCombineXYZ")
    L(s.outputs["Fac"], cx.inputs[0])
    L(a.outputs["Fac"], cx.inputs[1])
    L(cx.outputs[0], n.inputs["Vector"])
    mr = N(t, "ShaderNodeMapRange")
    L(n.outputs["Fac"], mr.inputs[0])
    mr.inputs[1].default_value = 0.3
    mr.inputs[2].default_value = 0.7
    mr.inputs[3].default_value = 0.55
    mr.inputs[4].default_value = 1.35
    gt = N(t, "ShaderNodeMath", operation="LESS_THAN")
    L(a.outputs["Fac"], gt.inputs[0])
    gt.inputs[1].default_value = 0.31
    q = N(t, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    L(gt.outputs[0], q.inputs["Factor"])
    L(r.outputs[0], q.inputs[6])
    L(mr.outputs[0], q.inputs[7])
    L(q.outputs[2], b.inputs["Base Color"])
    return m


def eyeball(P, side, gaze, mt):
    e = P[group_verts(f"helper-{side}-eye")]
    c = (e.min(0) + e.max(0)) / 2
    R = (e.max(0) - e.min(0)).max() / 2 * 0.985
    nu, nv = 96, 72
    a = np.concatenate([np.linspace(0, 0.42, 40), np.linspace(0.44, math.pi, nv - 40)])
    u = np.linspace(0, 2 * math.pi, nu, endpoint=False)
    A, Uu = np.meshgrid(a, u, indexing="ij")
    bulge = 1 + 0.035 * np.clip(1 - (A / 0.40) ** 2, 0, 1)
    p = (
        np.stack([np.sin(A) * np.cos(Uu), -np.cos(A) * bulge, np.sin(A) * np.sin(Uu)], -1).reshape(
            -1, 3
        )
        * R
    )
    gx, gz = map(math.radians, gaze)
    Rx = np.array([[1, 0, 0], [0, math.cos(gz), math.sin(gz)], [0, -math.sin(gz), math.cos(gz)]])
    Rz = np.array([[math.cos(gx), -math.sin(gx), 0], [math.sin(gx), math.cos(gx), 0], [0, 0, 1]])
    p = p @ (Rz @ Rx).T + c
    F = [
        (i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu)
        for i in range(nv - 1)
        for j in range(nu)
    ]
    o, _ = mesh("eye", p, F, mat=mt)
    attr(o.data, "ang", (A / (math.pi / 2) * 1.0).ravel())
    attr(o.data, "spoke", (np.abs(((Uu / math.pi) % 2) - 1) * 42).ravel())
    return c, R


def march(S, root, n, off, steps, step, field, side, hug=None):
    """Grow one guide strand along a direction field, kept outside the body."""
    p = root + n * 0.001
    out = [p.copy()]
    d = n.copy()
    for k in range(steps):
        g = field(p, k / steps, side)
        d = d * 0.55 + g * 0.45
        d /= np.linalg.norm(d) + 1e-9
        q = p + d * step
        h = S.bvh.find_nearest(Vector(q))
        hp, hn = np.array(h[0]), np.array(h[1])
        v = q - hp
        dist = np.linalg.norm(v)
        s = np.sign(v @ hn) or 1
        want = off * min(1, (k + 1) / 5)
        if s < 0 or dist < want or (hug and hug(q)):
            q = hp + hn * want
        d = q - p
        d /= np.linalg.norm(d) + 1e-9
        p = q
        out.append(p.copy())
    return np.array(out)


def children(guides, count, spread, wave, seed, tip=0.6, clump=6):
    r = rng(seed)
    out = []
    G = len(guides)
    for i in range(count):
        g = guides[r.integers(G)]
        k = len(g)
        t = np.linspace(0, 1, k)[:, None]
        o = r.normal(0, 1, 3) * spread
        o2 = r.normal(0, 1, 3) * spread * 0.35
        ph = np.sum(g[0] * [311, 173, 97]) % 6.28
        w = (
            np.stack(
                [np.sin(t[:, 0] * wave[1] + ph), np.cos(t[:, 0] * wave[1] * 0.9 + ph), 0 * t[:, 0]],
                1,
            )
            * wave[0]
            * np.clip((t - 0.25) / 0.5, 0, 1)
        )
        c = g + o * (1 - tip * t) * np.clip(t * 6 + 0.25, 0, 1) + o2 * np.sin(t * 7 + i) + w
        cut = int(k * r.uniform(0.82, 1))
        out.append(c[: max(cut, 4)])
    return out


def smooth(c, it=2):
    for _ in range(it):
        c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    return c


def scalp(S0, S, L, count, seed, hair):
    """Roots over the cranium; hair(phi, z) decides the hairline."""
    r = rng(seed)
    C = np.array([0, L["cy"], L["ez"] + 0.035])
    out = []
    while len(out) < count:
        d = r.normal(0, 1, 3)
        d /= np.linalg.norm(d)
        if d[2] < -0.75:
            continue
        h = S0.ray(C + d * 0.6, -d)
        if h is None:
            continue
        p, _ = S0.at(h)
        phi = math.degrees(math.atan2(abs(p[0]), -(p[1] - L["cy"])))
        if p[2] - L["ez"] > hair(phi) + r.normal(0, 0.0025) and abs(p[0]) < L["hw"] * 1.02:
            out.append((*S.at(h), phi, p))
    return out


def gold(n="gold", c="#e0a040", r=0.22):
    return mat(n, Base_Color=hexc(c), Metallic=1.0, Roughness=r)[0]


def ball(p, r, m, s=(1, 1, 1), seg=20):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=p)
    o = bpy.context.object
    o.scale = s
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def tor(p, R, r, m, rot=(0, 0, 0), s=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=48,
        minor_segments=12,
        major_radius=R,
        minor_radius=r,
        location=p,
        rotation=rot,
    )
    o = bpy.context.object
    o.scale = s
    bpy.ops.object.shade_smooth()
    o.data.materials.append(m)
    return o


def ring_path(S, z0, tilt, off, n=120, cy=0, a0=0, a1=360):
    """Points around the neck or chest at a height that dips towards the front."""
    out = []
    for a in np.linspace(a0, a1, n, endpoint=(a1 - a0) < 360):
        r = math.radians(a)
        d = np.array([math.sin(r), -math.cos(r), 0])
        z = z0 - tilt * (0.5 + 0.5 * math.cos(r))
        h = S.bvh.ray_cast(Vector((0, cy, z)) + Vector(d) * 0.5, -Vector(d))
        if h[0]:
            q = np.array(h[0]) + np.array(h[1]) * off
            out.append(q)
    return smooth(np.array(out), 6)


def tube(pts, r, m, cyc=False):
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    s = cu.splines.new("POLY")
    s.points.add(len(pts) - 1)
    s.points.foreach_set("co", np.c_[pts, np.ones(len(pts))].ravel())
    s.use_cyclic_u = cyc
    o = bpy.data.objects.new("tube", cu)
    bpy.context.collection.objects.link(o)
    cu.materials.append(m)
    return o


def dense(o, sub):
    s = o.modifiers.new("s", "SUBSURF")
    s.levels = s.render_levels = sub
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o


def co(me):
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(float)


def nor(me):
    a = np.empty(len(me.vertices) * 3, np.float32)
    me.vertex_normals.foreach_get("vector", a)
    return a.reshape(-1, 3).astype(float)


def cloth_mat(
    name, color, trim="#d9a441", rough=0.6, sheen=0.6, pattern=220, pat_w=0.5, weave=1500, cut=True
):
    """Fabric with a zari pattern. Attribute 'edge' is metres from the neckline: <0 is cut away, a thin band is gold."""
    m, t, b = mat(name, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=0.35)
    L = t.links.new
    c = hexc(color)
    g = hexc(trim)
    p = N(t, "ShaderNodeTexCoord")
    e = N(t, "ShaderNodeAttribute", attribute_name="edge")
    vo = N(t, "ShaderNodeTexVoronoi", feature="F1")
    vo.inputs["Scale"].default_value = pattern
    vo.inputs["Randomness"].default_value = 0.0
    sx = N(t, "ShaderNodeSeparateXYZ")
    L(p.outputs["Object"], sx.inputs[0])
    cb = N(t, "ShaderNodeCombineXYZ")
    L(sx.outputs[0], cb.inputs[0])
    L(sx.outputs[2], cb.inputs[1])
    vo.voronoi_dimensions = "2D"
    L(cb.outputs[0], vo.inputs["Vector"])
    dots = N(t, "ShaderNodeMath", operation="LESS_THAN")
    L(vo.outputs["Distance"], dots.inputs[0])
    dots.inputs[1].default_value = 0.27 * pat_w
    v2 = N(t, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    v2.inputs["Scale"].default_value = 360
    L(p.outputs["Object"], v2.inputs["Vector"])
    fil = N(t, "ShaderNodeMath", operation="LESS_THAN")
    L(v2.outputs[0], fil.inputs[0])
    fil.inputs[1].default_value = 0.20
    band = N(t, "ShaderNodeMath", operation="LESS_THAN")
    L(e.outputs["Fac"], band.inputs[0])
    band.inputs[1].default_value = 0.013
    solid = N(t, "ShaderNodeMath", operation="LESS_THAN")
    L(e.outputs["Fac"], solid.inputs[0])
    solid.inputs[1].default_value = 0.0022
    x = N(t, "ShaderNodeMath", operation="MULTIPLY")
    L(band.outputs[0], x.inputs[0])
    L(fil.outputs[0], x.inputs[1])
    y = N(t, "ShaderNodeMath", operation="MAXIMUM")
    L(x.outputs[0], y.inputs[0])
    L(solid.outputs[0], y.inputs[1])
    z = N(t, "ShaderNodeMath", operation="MAXIMUM")
    L(y.outputs[0], z.inputs[0])
    L(dots.outputs[0], z.inputs[1])
    q = N(t, "ShaderNodeMix", data_type="RGBA")
    L(z.outputs[0], q.inputs["Factor"])
    q.inputs[6].default_value = (*c, 1)
    q.inputs[7].default_value = (*g, 1)
    L(q.outputs[2], b.inputs["Base Color"])
    L(z.outputs[0], b.inputs["Metallic"])
    r = N(t, "ShaderNodeMapRange")
    L(z.outputs[0], r.inputs[0])
    r.inputs[3].default_value = rough
    r.inputs[4].default_value = 0.3
    L(r.outputs[0], b.inputs["Roughness"])
    w = N(t, "ShaderNodeTexNoise")
    w.inputs["Scale"].default_value = weave
    L(p.outputs["Object"], w.inputs["Vector"])
    w3 = N(t, "ShaderNodeTexNoise")
    w3.inputs["Scale"].default_value = 14
    w3.inputs["Detail"].default_value = 3
    L(p.outputs["Object"], w3.inputs["Vector"])
    s1 = N(t, "ShaderNodeMath", operation="MULTIPLY_ADD")
    L(z.outputs[0], s1.inputs[0])
    s1.inputs[1].default_value = 0.8
    L(w.outputs["Fac"], s1.inputs[2])
    bp = N(t, "ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.35
    bp.inputs["Distance"].default_value = 0.0008
    L(s1.outputs[0], bp.inputs["Height"])
    b2 = N(t, "ShaderNodeBump")
    b2.inputs["Strength"].default_value = 0.35
    b2.inputs["Distance"].default_value = 0.012
    L(w3.outputs["Fac"], b2.inputs["Height"])
    L(b2.outputs[0], bp.inputs["Normal"])
    L(bp.outputs[0], b.inputs["Normal"])
    if cut:
        k = N(t, "ShaderNodeMath", operation="GREATER_THAN")
        L(e.outputs["Fac"], k.inputs[0])
        k.inputs[1].default_value = 0
        L(k.outputs[0], b.inputs["Alpha"])
    return m


def garment(P, off, sleeves, edge, mt, thick=0.0018, sub=2, zmin=-0.05):
    V, VT, F, FT, G = base()
    T = G["helper-tights"]
    fs = []
    armw = sum(
        weights()[k]
        for k in weights()
        if k.startswith(("lowerarm", "wrist", "finger", "metacarpal"))
    )
    up = sum(weights()[k] for k in weights() if k.startswith("upperarm"))
    for f in T:
        z = P[F[f], 2].min()
        if z < zmin:
            continue
        fs.append(F[f])
    o, used = mesh("garment", P, fs)
    dense(o, sub)
    me = o.data
    c = co(me)
    n = nor(me)
    c = c + n * off
    me.vertices.foreach_set("co", c.astype(np.float32).ravel())
    me.update()
    attr(me, "edge", edge(c))
    me.materials.clear()
    me.materials.append(mt)
    so = o.modifiers.new("t", "SOLIDIFY")
    so.thickness = thick
    so.offset = 1
    return o


def build(ch, emo, seed=3, blink=False):
    c = CHAR[ch]
    ex, hd, gz = EMO[emo]
    f = c["sex"] == "f"
    if emo not in ("shocked", "nervous"):
        ex = {**ex}
        [ex.__setitem__(k, ex.get(k, 0) + (0.17 if f else 0.08)) for k in E(c=1)]
    if blink:
        ex = {k: v for k, v in ex.items() if "opened" not in k and "slit" not in k}
        ex.update(E(c=1.42))
    V0 = pose(morph(c["shape"]), arms=40)
    V1 = pose(morph(c["shape"], ex), arms=40, head=hd)
    P0, P = B(V0), B(V1)
    Vb, VT, F, FT, G = base()
    body = [F[i] for i in G["body"]]
    fuv = [FT[i] for i in G["body"]]
    o, used = mesh("body", P, body, VT, fuv, skin_mat(c, c["sex"]), sub=2)
    u = np.array(used)
    p = P0[u]
    ec = [
        (P0[group_verts(f"helper-{s}-eye")].min(0) + P0[group_verts(f"helper-{s}-eye")].max(0)) / 2
        for s in "lr"
    ]
    ex_, ey, ez = ec[0]
    mz = P0[group_verts("helper-upper-teeth")].mean(0)[2]
    hv = p[(p[:, 2] > ez + 0.02)]
    L = dict(
        ez=ez,
        ex=ex_,
        ey=ey,
        cy=(hv[:, 1].min() + hv[:, 1].max()) / 2,
        hw=np.abs(hv[:, 0]).max(),
        top=hv[:, 2].max(),
        mz=mz,
    )
    g = lambda q, s: np.exp(-(((p - np.array(q)) / np.array(s)) ** 2).sum(1))
    X = np.abs(p)
    pp = np.c_[X[:, 0], p[:, 1:]]
    gg = lambda q, s: np.exp(-(((pp - np.array(q)) / np.array(s)) ** 2).sum(1))
    fy = ey - 0.012
    blush = (1 if f else 0.55) * (
        0.40 * gg((ex_ + 0.016, fy, ez - 0.036), (0.02, 0.05, 0.016))
        + 0.25 * gg((0, fy - 0.02, ez - 0.036), (0.014, 0.04, 0.014))
    )
    shade = 0.30 * gg((ex_ + 0.002, fy, ez + 0.010), (0.02, 0.03, 0.0065)) + (
        0.09 if f else 0.13
    ) * gg((ex_, fy, ez - 0.014), (0.017, 0.03, 0.006))
    if not f:
        shade = shade + 0.17 * np.clip(
            ss(mz + 0.035, mz + 0.004, p[:, 2])
            * ss(mz - 0.075, mz - 0.045, p[:, 2])
            * ss(0.0, -0.035, p[:, 1] - L["cy"] - 0.02),
            0,
            1,
        ) * (1 - gg((0, fy, mz), (0.02, 0.05, 0.007)))
    cr = np.degrees(np.arctan2(np.abs(p[:, 0]), -(p[:, 1] - L["cy"])))
    hl = np.interp(
        cr,
        [0, 25, 50, 72, 88, 105, 130, 180],
        [0.060, 0.057, 0.045, 0.026, 0.012, 0.012, -0.022, -0.05],
    )
    top_ = ss(0.0, 0.010, p[:, 2] - ez - hl - 0.004) * (np.abs(p[:, 0]) < L["hw"] * 0.99)
    shade = np.maximum(shade, top_ * 1.0)
    q1 = P0[np.concatenate([group_verts(f"helper-{s}-eyelashes-2") for s in "lr"])]
    ln_ = np.sqrt(((p[:, None, :] - q1[None]) ** 2).sum(2)).min(1)
    shade = np.maximum(
        shade, (1.0 if f else 0.45) * np.clip(1 - ln_ / (0.0042 if f else 0.003), 0, 1) ** 0.7
    )
    attr(o.data, "blush", blush)
    attr(o.data, "shade", np.clip(shade, 0, 1))
    em = eye_mat(c)
    for s in "lr":
        eyeball(P, s, gz, em)
    for t in ("helper-upper-teeth", "helper-lower-teeth"):
        mesh(
            t,
            P,
            [F[i] for i in G[t]],
            mat=mat(
                "teeth",
                Base_Color=(0.78, 0.72, 0.62),
                Roughness=0.2,
                Subsurface_Weight=0.2,
                Subsurface_Scale=0.004,
            )[0],
            sub=1,
        )
    mesh(
        "tongue",
        P,
        [F[i] for i in G["helper-tongue"]],
        mat=mat("tongue", Base_Color=(0.45, 0.12, 0.11), Roughness=0.3)[0],
        sub=1,
    )
    S0, S = Surf(P0, body), Surf(P, body)
    r = rng(seed)
    M = {"L": L, "P": P, "S": S, "S0": S0, "o": o, "P0": P0}
    # brows
    hm = hair_mat("brow", c["brow"], 0.4)
    cs = []
    for sg in (1, -1):
        for i in range(int(620 * c["browt"])):
            t = r.random() ** 0.85
            x = ex_ - 0.0165 + t * 0.043
            arch = (
                (0.0185 if f else 0.0155)
                + (0.0065 if f else 0.0045) * math.sin(min(1, t * 1.35) * math.pi * 0.62)
                - 0.0075 * max(0, t - 0.62) ** 1.2 * 2.2
            )
            w = (0.0044 if f else 0.0054) * (1 - 0.72 * t) * (0.55 + 0.45 * min(1, t * 7))
            z = ez + arch + r.normal(0, 0.42) * w
            h = S0.ray((sg * x, -1, z), (0, 1, 0))
            if h is None:
                continue
            q, n = S.at(h)
            d = np.array([sg * (0.45 + 0.85 * t), 0.0, 0.95 - 1.25 * t + r.normal(0, 0.18)])
            d -= n * (d @ n)
            d /= np.linalg.norm(d)
            l = r.uniform(0.0055, 0.009) * (1 - 0.3 * t)
            k = np.linspace(0, 1, 5)[:, None]
            cs.append(
                q
                - n * 0.0003
                + (d * k + n * (0.22 * k - 0.18 * k**2)) * l
                + np.array([sg * 0.25, 0, -0.12]) * k**2 * l
            )
    strands("brows", cs, 0.00008, 0.00002, hm)
    # lashes: from the lid margin outwards
    cs = []
    lm = hair_mat("lash", "#050404", 0.4)
    for s, sg in (("l", 1), ("r", -1)):
        e = P[group_verts(f"helper-{s}-eye")]
        ce = (e.min(0) + e.max(0)) / 2
        for k, cnt, ln in (("2", 190 if f else 110, 0.0095 if f else 0.0065), ("1", 80, 0.0045)):
            lv = P[group_verts(f"helper-{s}-eyelashes-{k}")]
            dd = np.linalg.norm(lv - ce, axis=1)
            xs = lv[:, 0]
            bins = np.linspace(xs.min(), xs.max(), 14)
            rt = []
            for a, b_ in zip(bins[:-1], bins[1:]):
                ii = np.where((xs >= a - 1e-6) & (xs <= b_ + 1e-6))[0]
                if len(ii):
                    rt.append(lv[ii[np.argmin(dd[ii])]])
            rt = np.array(rt)
            for i in range(cnt):
                t = r.random() * (len(rt) - 1.001)
                j = int(t)
                q = rt[j] * (1 - t + j) + rt[j + 1] * (t - j)
                d = q - ce
                d /= np.linalg.norm(d)
                d = d + np.array(
                    [
                        sg * 0.22 * np.clip((abs(q[0]) - ex_) / 0.012, -1, 1),
                        -0.35,
                        0.25 if k == "2" else -0.45,
                    ]
                )
                d /= np.linalg.norm(d)
                h = np.linspace(0, 1, 6)[:, None]
                l = ln * r.uniform(0.7, 1.1)
                cs.append(
                    q + d * h * l + np.array([0, 0, 1 if k == "2" else -0.4]) * h**2 * l * 0.55
                )
    strands("lashes", cs, 0.00006, 0.000008, lm)
    return M
