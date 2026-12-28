import sys
import time
from kit import *
from kit import _mat


def frame(m, x, y, z, w, h, pic, rz=0):
    c, s = math.cos(rz), math.sin(rz)
    P = lambda u, v, d: (x + u * c + d * s, y + u * s - d * c, z + v)
    box(P(0, 0, -0.012), (w, 0.02, h), pic, 0, rz)
    for u, v, a, b in (
        (0, h / 2, w + 0.10, 0.055),
        (0, -h / 2, w + 0.10, 0.055),
        (w / 2, 0, 0.055, h),
        (-w / 2, 0, 0.055, h),
    ):
        box(P(u, v, 0.012), (a, 0.045, b), m, 0.014, rz)


def window(x, y, z, w, h, m, glass=True, rz=0):
    for u in (-w / 2, 0, w / 2):
        box((x + u, y, z), (0.05, 0.07, h + 0.05), m, 0.008)
    for v in (-h / 2, -h / 6, h / 6, h / 2):
        box((x, y, z + v), (w + 0.05, 0.06, 0.04), m, 0.008)


def kavya_room():
    world("#0a1430", "#1b2850", 0.35)
    wall = pm("wall", "#7a3527", 0.85, noise=0.22, scale=2.4, bump=0.25, bscale=22)
    g = gold()
    box((0, 0, -0.05), (6, 8, 0.1), _mat("fl", lambda: woodm("fl", "#5a3018")), 0)
    box((-2.1, 0, 1.6), (0.1, 8, 3.4), wall, 0)
    box((2.1, 0, 1.6), (0.1, 8, 3.4), wall, 0)
    box((0, 0, 3.2), (6, 8, 0.1), pm("ceil", "#3a1c18", 0.9), 0)
    A = cusped(1.5, 2.35, 1.35)
    arch_wall((-0.85, 2.2, 0.55), 2.5, 2.7, A, 0.16, wall, trim=g)
    box((1.4, 2.2, 1.6), (2.0, 0.16, 3.3), wall, 0)
    box((-0.85, 2.2, 0.26), (2.5, 0.3, 0.56), wall, 0.02)
    for i in range(70):
        inst(
            "bk",
            lambda: sph(glow("bk", "#ffb35c", 28), 10),
            (R.uniform(-3.4, 1.6), R.uniform(5, 9), R.uniform(0.6, 3.6)),
            s=R.uniform(0.012, 0.03),
        )
    window(-0.85, 2.24, 1.5, 1.45, 2.2, wood())
    v = fabric("vel", "#8a1430", 1, 0.6)
    curtain(-1.95, -1.35, 2.02, 0.05, 2.85, v, 5, 0.055, 0.55, 0)
    curtain(-0.35, 0.22, 2.02, 0.05, 2.85, v, 5, 0.055, 0.55, 1)
    tube([(-2.05, 2.0, 2.88), (0.32, 2.0, 2.88)], 0.018, g)
    garland((-1.6, 1.98, 2.78), (-0.05, 1.98, 2.78), 0.28, s=0.034)
    # vanity and mirror
    w = wood("#5a2c16")
    box((1.22, 1.75, 0.82), (1.35, 0.5, 0.05), w)
    for x in (0.62, 1.82):
        box((x, 1.75, 0.4), (0.09, 0.44, 0.8), w)
    box((1.22, 1.74, 0.68), (1.2, 0.46, 0.2), w)
    [
        lathe(
            (x, 1.49, 0.68),
            [(0, 0.02), (0.018, 0.012), (0.02, 0), (0.018, -0.012), (0, -0.02)],
            g,
            16,
        )
        for x in (0.95, 1.5)
    ]
    M = cusped(0.86, 1.36, 0.78, 7, 0.07)
    mir = mat("mirror", Base_Color=(0.93, 0.93, 0.95), Metallic=1, Roughness=0.015)[0]
    cu = D.curves.new("mm", "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = 0.008
    sp = cu.splines.new("POLY")
    sp.points.add(len(M) - 1)
    sp.points.foreach_set("co", np.c_[np.array(M), np.zeros(len(M)), np.ones(len(M))].ravel())
    sp.use_cyclic_u = True
    o = link(D.objects.new("mm", cu))
    o.rotation_euler = (math.pi / 2 - 0.05, 0, -0.12)
    o.location = (1.22, 1.98, 0.88)
    cu.materials.append(mir)
    c, s = math.cos(-0.12), math.sin(-0.12)
    tube(
        [(1.22 + x * 1.06 * c, 1.965 + x * 1.06 * s + z * 0.05, 0.88 + z * 1.03) for x, z in M],
        0.034,
        g,
        True,
    )
    for i in range(24):
        a = i / 23
        p = M[2 + int(a * (len(M) - 5))]
        inst(
            "mb",
            lambda: sph(glow("mb", "#ffcf8a", 22), 10),
            (1.22 + p[0] * 1.06 * c, 1.92 + p[0] * s, 0.88 + p[1] * 1.03),
            s=0.013,
        )
    for x, sc in ((0.72, 1), (0.84, 0.7), (1.62, 0.85), (1.74, 0.6)):
        lathe(
            (x, 1.62, 0.845),
            [
                (0, 0),
                (0.035, 0),
                (0.04, 0.03),
                (0.03, 0.09),
                (0.012, 0.11),
                (0.012, 0.14),
                (0.02, 0.145),
                (0.02, 0.17),
                (0, 0.18),
            ],
            mat(
                "gl",
                Base_Color=hexc(R.choice(["#d08a4a", "#c04a5a", "#e0b0a0"])),
                Transmission_Weight=1,
                Roughness=0.03,
                IOR=1.45,
            )[0],
            28,
            sc,
        )
    for i in range(16):
        k = ["#c4122f", "#e0a030", "#0f7a5a"][i % 3]
        t = bpy.ops.mesh.primitive_torus_add(
            major_radius=0.036,
            minor_radius=0.0035,
            location=(1.05 + 0.012 * i, 1.6, 0.885),
            rotation=(0, math.pi / 2, 0),
        )
        bpy.context.object.data.materials.append(
            _mat(
                "bg" + k, lambda k=k: mat("bg", Base_Color=hexc(k), Metallic=0.7, Roughness=0.2)[0]
            )
        )
        bpy.ops.object.shade_smooth()
    for x in (0.52, 1.93):
        lathe(
            (x, 1.72, 0.845),
            [
                (0, 0),
                (0.07, 0),
                (0.075, 0.015),
                (0.02, 0.04),
                (0.03, 0.12),
                (0.015, 0.2),
                (0.012, 0.3),
            ],
            brass(),
            32,
        )
        lathe((x, 1.72, 1.12), [(0.13, 0), (0.075, 0.2)], _mat("sh", lambda: shade()), 40)
        point((x, 1.72, 1.2), 9, "#ffb066", 0.04)
    frame(
        g,
        -1.98,
        0.8,
        1.7,
        0.6,
        0.8,
        pm("pic", "#6b4a2a", 0.7, noise=0.6, scale=5, color2="#c9a064"),
        -math.pi / 2,
    )
    st_ = _mat("sten", lambda: pm("sten", "#b98a42", 0.4, 0.8, noise=0.3))
    for i in range(9):
        for j in range(7):
            x, z = -2.0 + i * 0.5 + (0.25 if j % 2 else 0), 0.95 + j * 0.36
            if -2.05 < x < 0.45:
                continue
            for a in range(4):
                inst(
                    "leafm",
                    lambda: sph(st_, 10),
                    (x + 0.035 * math.cos(a * 1.571), 2.116, z + 0.035 * math.sin(a * 1.571)),
                    (0, -a * 1.571, 0),
                    (0.032, 0.003, 0.013),
                )
    lathe(
        (0.35, 1.2, 2.55),
        [
            (0, 0),
            (0.12, 0.02),
            (0.17, 0.12),
            (0.15, 0.22),
            (0.05, 0.30),
            (0.012, 0.33),
            (0.012, 0.62),
        ],
        _mat("fret", lambda: fret()),
        36,
    )
    inst("hl", lambda: sph(glow("hl", "#ffc27c", 26), 12), (0.35, 1.2, 2.67), s=0.05)
    point((0.35, 1.2, 2.45), 46, "#ffc890", 0.08)
    haze((0, 1, 1.6), (4, 6, 3.2), 0.008)
    area((-1.6, -1.8, 2.8), (0, 1.6, 1.2), 1.1, 120, "#ffd8b4")
    area((1.8, 0.2, 2.8), (0.6, 2, 1), 0.5, 55, "#ff9a5a")
    area((-0.85, 4.5, 3.3), (-0.6, 1.2, 0.8), 1.4, 150, "#7f9cff")


def pillow(p, s, m, rz=0):
    n = 36
    V = []
    F = []
    for sd in (1, -1):
        b = len(V)
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = i / n * 2 - 1, j / n * 2 - 1
                k = (max(0, (1 - u**4) * (1 - v**4))) ** 0.42
                pin = 1 - 0.07 * (u * u * v * v) - 0.05 * (1 - abs(u * v))
                V.append(
                    (
                        u * pin * s[0] / 2,
                        sd * k * s[1] / 2 * (1 + 0.05 * math.sin(u * 9 + v * 4)),
                        v * pin * s[2] / 2,
                    )
                )
        F += [
            (
                b + j * (n + 1) + i,
                b + j * (n + 1) + i + 1,
                b + (j + 1) * (n + 1) + i + 1,
                b + (j + 1) * (n + 1) + i,
            )
            for j in range(n)
            for i in range(n)
        ]
    me = D.meshes.new("pw")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.materials.append(m)
    o = link(D.objects.new("pw", me))
    o.location = p
    o.rotation_euler[2] = rz
    return o


def shade():
    m = D.materials.new("sh")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    a = N(t, "ShaderNodeBsdfTranslucent")
    a.inputs[0].default_value = (0.95, 0.68, 0.42, 1)
    e = N(t, "ShaderNodeEmission")
    e.inputs[0].default_value = (1, 0.55, 0.22, 1)
    e.inputs[1].default_value = 2.2
    q = N(t, "ShaderNodeAddShader")
    o = N(t, "ShaderNodeOutputMaterial")
    t.links.new(a.outputs[0], q.inputs[0])
    t.links.new(e.outputs[0], q.inputs[1])
    t.links.new(q.outputs[0], o.inputs[0])
    return m


def grass(x0, x1, y0, y1, n, col="#24401a"):
    P = np.array([[R.uniform(x0, x1), y0 + (y1 - y0) * R.random() ** 1.4, 0] for _ in range(n)])
    cs = []
    for p in P:
        h = R.uniform(0.03, 0.075)
        a = R.uniform(0, 6.3)
        b = R.uniform(0.01, 0.035)
        cs.append(
            np.array(
                [
                    p,
                    p + [b * 0.3 * math.cos(a), b * 0.3 * math.sin(a), h * 0.6],
                    p + [b * math.cos(a), b * math.sin(a), h],
                ]
            )
        )
    strands("grass", cs, 0.0022, 0.0004, pm("gr", col, 0.5, noise=0.4, scale=2))
    box((0, (y0 + y1) / 2, -0.03), (x1 - x0, y1 - y0, 0.05), pm("soil", "#16220f", 0.95), 0)


def tree(x, y, h, s=1, lit=True):
    bark = _mat("bark", lambda: pm("bark", "#3a2618", 0.9, noise=0.5, bump=0.8, bscale=26))
    lf = ("leaf", lambda: flower("#1f3d1a", 4, 7, 0.3)())
    P = [(x, y, 0), (x + 0.05, y, h * 0.3), (x - 0.04, y, h * 0.6), (x, y, h * 0.8)]
    lathe(
        (x, y, 0),
        [(0.15 * s, 0), (0.10 * s, h * 0.25), (0.085 * s, h * 0.55), (0.05 * s, h * 0.85)],
        bark,
        18,
    )
    for i in range(int(520 * s)):
        a, b = R.uniform(0, 6.3), R.gauss(0, 0.5)
        r = R.random() ** 0.4 * 1.25 * s
        inst(
            "leaf",
            lf[1],
            (
                x + r * math.cos(a) * math.cos(b),
                y + r * math.sin(a) * math.cos(b),
                h + r * 0.75 * math.sin(b),
            ),
            (R.uniform(-2, 2), R.uniform(-2, 2), R.uniform(0, 6)),
            R.uniform(0.10, 0.19),
        )
    if lit:
        for i in range(90):
            t = i / 90
            a = t * 62
            r = (0.16 - 0.09 * t) * s
            inst(
                "tb",
                lambda: sph(glow("tb", "#ffc070", 45), 8),
                (x + r * math.cos(a), y + r * math.sin(a), 0.1 + t * h * 0.95),
                s=0.011,
            )
        for i in range(60):
            a, b = R.uniform(0, 6.3), R.uniform(-0.6, 1.1)
            r = 1.3 * s
            inst(
                "tb",
                None,
                (
                    x + r * math.cos(a) * math.cos(b),
                    y + r * math.sin(a) * math.cos(b),
                    h + r * 0.75 * math.sin(b),
                ),
                s=0.012,
            )


def lawn():
    world("#070b1e", "#1c1c3c", 0.5, True)
    grass(-4, 4, -3.2, 9, 90000)
    for a in (-3.2, -1.6, 0, 1.6, 3.2):
        bulbs((a, -1.5, 3.5), (a * 0.35, 8, 3.7), 0.75, 46, st=70, r=0.017)
    for y in (1.2, 3, 5, 7):
        bulbs((-3.6, y, 3.4), (3.6, y, 3.4), 0.55, 46, st=70, r=0.017)
    tree(-2.7, 4.6, 2.6, 1.1)
    tree(2.9, 6.2, 2.9, 1.25)
    tree(-3.6, 8.6, 3, 1.4)
    tree(0.9, 9.6, 3, 1.4)
    ivory = fabric("iv", "#e6d3b0", 0.6)
    red = fabric("rd", "#8e1730", 1)
    # buffet table with chafing dishes
    curtain(-0.55, 2.4, 2.55, 0.0, 0.9, ivory, 15, 0.03)
    curtain(-0.55, 2.4, 2.5, 0.55, 0.92, red, 12, 0.025)
    box((0.93, 2.95, 0.915), (3.05, 0.85, 0.03), ivory, 0.01)
    for x in (-0.05, 0.72, 1.5, 2.2):
        lathe(
            (x, 2.86, 1.02),
            [
                (0, 0),
                (0.2, 0),
                (0.215, 0.03),
                (0.205, 0.06),
                (0.205, 0.07),
                (0.17, 0.16),
                (0.09, 0.21),
                (0.02, 0.22),
                (0.02, 0.25),
                (0.03, 0.265),
                (0, 0.28),
            ],
            _mat("cop", lambda: pm("cop", "#c06a3a", 0.18, 1, noise=0.2)),
            48,
        )
        [
            lathe((x + dx, 2.86, 0.93), [(0.012, 0), (0.012, 0.1)], brass(), 10)
            for dx in (-0.15, 0.15)
        ]
        diya((x, 2.8, 0.945), 0.7)
    garland((-0.5, 2.5, 0.93), (1, 2.5, 0.93), 0.2, s=0.034)
    garland((1, 2.5, 0.93), (2.4, 2.5, 0.93), 0.2, s=0.034)
    # bar tent
    for x in (-2.6, -1.05):
        lathe((x, 3.6, 0), [(0.035, 0), (0.035, 2.5)], gold(), 16)
    swag((-2.7, 3.6, 2.5), (-0.95, 3.6, 2.5), 0.28, red, 0.6)
    curtain(-2.65, -2.3, 3.65, 0, 2.45, ivory, 3, 0.05, 0.5, 0)
    curtain(-1.35, -1.0, 3.65, 0, 2.45, ivory, 3, 0.05, 0.5, 1)
    box((-1.82, 3.8, 0.55), (1.4, 0.4, 1.1), wood())
    for i in range(9):
        lathe(
            (-2.35 + i * 0.13, 3.75, 1.1),
            [(0, 0), (0.033, 0), (0.035, 0.17), (0.012, 0.23), (0.012, 0.3), (0, 0.3)],
            mat(
                "bt",
                Base_Color=hexc(["#3a7a4a", "#a8602a", "#d8c8a0"][i % 3]),
                Transmission_Weight=1,
                Roughness=0.04,
            )[0],
            20,
        )
    point((-1.82, 3.55, 2.1), 40, "#ffb066", 0.1)
    lantern((-0.75, 1.5, 0), 1.15)
    lantern((1.95, 1.2, 0), 1.35)
    lantern((-1.75, 2.3, 0), 1)
    haze((0, 4, 2), (9, 11, 5), 0.005, "#ffca90")
    area((-2.6, -2, 3.6), (0, 3, 0.6), 1.5, 210, "#ffe0c0")
    area((3, 3, 4.2), (1, 3, 0.8), 1, 130, "#ff9d5a")
    area((0, 12, 6), (0, 3, 0), 3, 160, "#6a86ff")


def corridor():
    world("#0a0a14", "#0a0a14", 0.2)
    w = pm("cw", "#d9bd92", 0.75, noise=0.16, scale=1.8, bump=0.18, bscale=30)
    g = gold()
    box((0, 5, -0.05), (3.4, 18, 0.1), tiles("ck", "#efe4d2", "#2b1a18", 0.45), 0)
    box((0, 5, 3.3), (3.4, 18, 0.1), w, 0)
    for s in (-1, 1):
        box((s * 1.55, 5, 1.65), (0.12, 18, 3.3), w, 0)
        box((s * 1.47, 5, 0.5), (0.05, 18, 1.0), wood("#4a2415"), 0.01)
        box((s * 1.45, 5, 1.02), (0.07, 18, 0.05), g, 0.01)
    A = cusped(1.95, 2.72, 1.55)
    for i in range(5):
        y = 1.7 + i * 2.5
        arch_wall((0, y, 0), 3.1, 3.3, A, 0.28, w, trim=g)
        [
            lathe(
                (s * 1.16, y - 0.17, 0),
                [(0.12, 0), (0.12, 0.1), (0.085, 0.14), (0.075, 1.35), (0.11, 1.45), (0.12, 1.52)],
                w,
                28,
            )
            for s in (-1, 1)
        ]
        garland(
            (-0.95, y - 0.2, 1.75), (0.95, y - 0.2, 1.75), -0.9, s=0.03, kinds=(OR, YE), alt=8
        ) if i in (0, 2) else None
    box(
        (0, 5, 0.006),
        (1.05, 18, 0.012),
        pm("rug", "#6e1424", 0.95, noise=0.35, scale=9, bump=0.3, bscale=160, Sheen_Weight=0.8),
        0.003,
    )
    [box((s * 0.47, 5, 0.013), (0.035, 18, 0.004), pm("rb", "#c79340", 0.6), 0) for s in (-1, 1)]
    for i in range(6):
        y = 0.55 + i * 2.5
        for s in (-1, 1):
            sc = (s * 1.40, y, 1.95)
            lathe(
                (sc[0], sc[1], sc[2] - 0.16),
                [(0, 0), (0.02, 0.01), (0.045, 0.06), (0.02, 0.1), (0.015, 0.14)],
                brass(),
                20,
            )
            lathe(
                (sc[0], sc[1], sc[2]),
                [(0.05, 0), (0.085, 0.10), (0.075, 0.2)],
                _mat("sh", lambda: shade()),
                28,
            )
            point((s * 1.33, y, 2.05), 11, "#ffae62", 0.04)
            if i:
                frame(
                    g,
                    s * 1.47,
                    y + 1.25,
                    1.75,
                    0.62,
                    0.82,
                    pm("por", "#3a2418", 0.5, noise=0.7, scale=3.5, color2="#b98a58"),
                    s * -math.pi / 2 if s < 0 else math.pi / 2,
                )
    pots(-1.12, 1.1, 0, 1.5)
    [
        fl(
            OR if k % 2 else YE,
            (-1.12 + R.gauss(0, 0.07), 1.1 + R.gauss(0, 0.07), 0.52 + R.uniform(0, 0.09)),
            0.05,
        )
        for k in range(26)
    ]
    for y in (0.45, 2.95, 5.45):
        lathe(
            (0, y, 2.35),
            [
                (0, 0),
                (0.10, 0.02),
                (0.15, 0.12),
                (0.13, 0.22),
                (0.04, 0.30),
                (0.01, 0.33),
                (0.01, 0.95),
            ],
            _mat("fret", lambda: fret()),
            32,
        )
        inst("hl", lambda: sph(glow("hl", "#ffcb8c", 26), 12), (0, y, 2.47), s=0.045)
        point((0, y, 2.28), 42, "#ffd2a0", 0.08)
    for s in (-1, 1):
        lathe(
            (s * 1.27, 1.46, 1.80),
            [(0, 0), (0.02, 0.01), (0.045, 0.06), (0.02, 0.1), (0.015, 0.14)],
            brass(),
            20,
        )
        lathe(
            (s * 1.27, 1.46, 1.96),
            [(0.05, 0), (0.085, 0.10), (0.075, 0.2)],
            _mat("sh", lambda: shade()),
            28,
        )
        point((s * 1.2, 1.38, 2.05), 14, "#ffc286", 0.04)
    haze((0, 5, 1.6), (3, 17, 3.2), 0.012, "#ffe6c8")
    area((0, 13, 2.4), (0, 4, 1), 1.2, 120, "#ffd2a0")
    area((-0.9, -2.2, 2.9), (0, 2, 1.2), 0.8, 70, "#ffe9d2")
    area((0, 15.5, 1.5), (0, 0, 1.5), 1.6, 60, "#7e98ff")


def city(y0, y1, n, zmax, col="#0b0e1c"):
    b = pm("bld", col, 0.8, noise=0.3)
    W = [glow("w1", "#ffb765", 9), glow("w2", "#ffe0b0", 7), glow("w3", "#8fb4ff", 5)]
    for i in range(n):
        x = R.uniform(-15, 15)
        y = R.uniform(y0, y1)
        h = R.uniform(0.25, 1) * zmax * (0.6 + 0.4 * (y - y0) / (y1 - y0))
        w = R.uniform(0.9, 2.1)
        base_ = -6
        box((x, y, base_ + (h - base_) / 2), (w, w, h - base_), b, 0)
        for r_ in range(int((h + 2) / 0.42)):
            for c in range(int(w / 0.3)):
                if R.random() < 0.36:
                    k = R.choice([0, 0, 1, 2])
                    inst(
                        "wn%d" % k,
                        lambda k=k: box((0, 0, 0), (1, 1, 1), W[k], 0),
                        (x - w / 2 + 0.18 + c * 0.3, y - w / 2 - 0.01, h - 0.3 - r_ * 0.42),
                        s=(0.14, 0.01, 0.2),
                    )


def baluster(x, y, m):
    inst(
        "bal",
        lambda: lathe(
            (0, 0, 0),
            [
                (0.05, 0),
                (0.05, 0.05),
                (0.03, 0.08),
                (0.055, 0.22),
                (0.06, 0.3),
                (0.028, 0.42),
                (0.028, 0.5),
                (0.05, 0.56),
                (0.05, 0.62),
            ],
            m,
            20,
        ),
        (x, y, 0.12),
    )


def terrace():
    world("#050a20", "#3a2a4e", 0.7, True, 0.45)
    st = pm("st", "#a78a72", 0.8, noise=0.25, bump=0.25, bscale=30)
    box((0, 1, -0.05), (9, 7, 0.1), tiles("tt", "#8f4a34", "#7c3d2c", 0.36, 0.3), 0)
    city(9, 34, 85, 5.5)
    box((0, 3.3, 0.06), (9, 0.3, 0.12), st)
    box((0, 3.3, 0.80), (9, 0.34, 0.10), st, 0.02)
    [baluster(-4.2 + i * 0.2, 3.3, st) for i in range(43)]
    for x in (-1.75, 1.75):
        box((x, 3.3, 0.6), (0.36, 0.4, 1.2), st, 0.02)
        lathe(
            (x, 3.3, 1.2),
            [
                (0.2, 0),
                (0.2, 0.04),
                (0.12, 0.07),
                (0.17, 0.16),
                (0.17, 0.2),
                (0.06, 0.32),
                (0, 0.38),
            ],
            st,
            28,
        )
        lathe((x * 1.02, 3.3, 1.2), [(0.02, 0.3), (0.02, 2.4)], brass(), 12)
    for a, b_, s in (
        ((-3.6, 2.2, 3.3), (-1.78, 3.3, 3.55), 0.35),
        ((-1.78, 3.3, 3.55), (1.78, 3.3, 3.55), 0.55),
        ((1.78, 3.3, 3.55), (3.6, 2.2, 3.3), 0.35),
        ((-3.4, -0.6, 3.6), (1.78, 3.3, 3.55), 0.7),
        ((3.4, -0.6, 3.6), (-1.78, 3.3, 3.55), 0.7),
    ):
        bulbs(a, b_, s, 40, st=75, r=0.017)
    garland((-1.7, 3.05, 0.9), (0, 3.05, 0.9), 0.26, s=0.045)
    garland((0, 3.05, 0.9), (1.7, 3.05, 0.9), 0.26, s=0.045)
    garland((-3.4, 3.05, 0.9), (-1.7, 3.05, 0.9), 0.26, s=0.045)
    garland((1.7, 3.05, 0.9), (3.4, 3.05, 0.9), 0.26, s=0.045)
    for x in (-1.72, 1.72):
        strand((x, 3.05, 3.45), 1.9, s=0.04)
    ms = sph(moon(), 48)
    ms.location = (-4.6, 40, 17)
    ms.scale = (1.5, 1.5, 1.5)
    cu = [fabric("c1", "#8e1c3c", 1), fabric("c2", "#d0862a", 1), fabric("c3", "#1f5a5a", 1)]
    box((1.25, 1.9, 0.16), (1.4, 0.75, 0.28), fabric("mt", "#e0cba6", 0.6), 0.08)
    for i, (x, y, z, r) in enumerate(
        ((0.85, 2.12, 0.5, 0.3), (1.25, 2.15, 0.5, -0.2), (1.68, 2.1, 0.5, 0.15))
    ):
        o = pillow((x, y, z), (0.46, 0.2, 0.44), cu[i], r)
        o.rotation_euler[0] = -0.3
    lantern((-1.45, 2.0, 0), 1.5)
    lantern((-1.05, 2.35, 0), 1.0)
    lantern((0.15, 2.5, 0), 0.9)
    lantern((2.2, 1.4, 0), 1.2)
    [diya((-2.8 + i * 0.42, 3.22, 0.85), 1.2) for i in range(14)]
    pots(-2.3, 2.5, 0, 1.6)
    tree(-2.35, 2.6, 1.35, 0.42, False)
    area((-2.4, -1.8, 3.4), (0, 2.6, 0.6), 1.2, 55, "#ffd8b4")
    area((3.2, 5, 4), (0, 1.6, 0.4), 1.5, 75, "#7d94ff")
    area((-3.6, 4.6, 3.6), (0, 2, 0.5), 1, 50, "#8aa0ff")


def moon():
    m = D.materials.new("moon")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    n = N(t, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 1.6
    n.inputs["Detail"].default_value = 6
    r = N(t, "ShaderNodeValToRGB")
    r.color_ramp.elements[0].position = 0.38
    r.color_ramp.elements[0].color = (0.45, 0.47, 0.55, 1)
    r.color_ramp.elements[1].position = 0.62
    r.color_ramp.elements[1].color = (1, 0.97, 0.88, 1)
    e = N(t, "ShaderNodeEmission")
    e.inputs[1].default_value = 4
    o = N(t, "ShaderNodeOutputMaterial")
    tc = N(t, "ShaderNodeTexCoord")
    t.links.new(tc.outputs["Object"], n.inputs["Vector"])
    t.links.new(n.outputs["Fac"], r.inputs[0])
    t.links.new(r.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], o.inputs[0])
    return m


def chandelier(x, y, z, s=1):
    g = gold()
    lathe(
        (x, y, z),
        [
            (0, -0.3 * s),
            (0.03 * s, -0.27 * s),
            (0.05 * s, -0.2 * s),
            (0.02 * s, -0.12 * s),
            (0.06 * s, 0),
            (0.02 * s, 0.12 * s),
            (0.012 * s, 0.9 * s),
        ],
        g,
        24,
    )
    cr = _mat(
        "cry",
        lambda: mat("cry", Base_Color=(1, 0.98, 0.94), Transmission_Weight=1, Roughness=0, IOR=1.6)[
            0
        ],
    )
    for ring, rr, zz in ((10, 0.42, 0.0), (6, 0.24, 0.18)):
        for i in range(ring):
            a = i / ring * 6.283
            q = np.array([math.cos(a), math.sin(a), 0])
            P = [
                np.array([x, y, z + zz * s - 0.04 * s])
                + q * rr * s * t
                + np.array([0, 0, -0.10 * s * math.sin(t * 3.1) + 0.08 * s * t])
                for t in np.linspace(0, 1, 12)
            ]
            tube(P, 0.007 * s, g)
            e = P[-1]
            lathe(
                tuple(e),
                [(0.0, 0), (0.03 * s, 0.01 * s), (0.012 * s, 0.02 * s), (0.012 * s, 0.08 * s)],
                g,
                12,
            )
            inst(
                "cf",
                lambda: sph(glow("cf", "#ffc67d", 60), 10),
                (e[0], e[1], e[2] + 0.10 * s),
                s=(0.011 * s, 0.011 * s, 0.022 * s),
            )
            for k in range(4):
                inst(
                    "crys",
                    lambda: lathe((0, 0, 0), [(0, -1), (0.45, -0.2), (0.3, 0.6), (0, 0.8)], cr, 8),
                    (e[0], e[1], e[2] - 0.035 * s - k * 0.034 * s),
                    s=0.016 * s,
                )
    point((x, y, z + 0.05), 34 * s, "#ffbe7a", 0.25)


def flower_wall(x0, x1, z0, z1, y, n, pal, s=0.075):
    for i in range(n):
        x = R.uniform(x0, x1)
        z = R.uniform(z0, z1)
        k = math.sin(x * 2.1) + math.cos(z * 2.4 + x)
        fl(
            pal[min(len(pal) - 1, max(0, int((k + 2) / 4 * len(pal) + R.gauss(0, 0.55))))],
            (x, y + R.uniform(-0.05, 0.05), z),
            s * R.uniform(0.7, 1.3),
        )


def stage():
    world("#12060f", "#12060f", 0.25)
    box(
        (0, 2, -0.05),
        (9, 12, 0.1),
        mat(
            "gloss", Base_Color=hexc("#1d0c12"), Roughness=0.08, Coat_Weight=1, Coat_Roughness=0.02
        )[0],
        0,
    )
    g = gold()
    box(
        (0, 3.2, 0.12),
        (4.2, 2.2, 0.24),
        pm("plat", "#e6d2b4", 0.25, noise=0.1, Coat_Weight=0.4),
        0.03,
    )
    tube([(-2.1, 2.09, 0.2), (2.1, 2.09, 0.2)], 0.02, g)
    box((0, 4.4, 1.8), (5.6, 0.05, 3.6), pm("bk", "#2a0d18", 0.9), 0)
    flower_wall(-1.7, 1.7, 0.3, 3.35, 4.25, 2300, (RD, PK, WH, WH, PK), 0.085)
    A = cusped(2.5, 2.95, 1.6)
    q = [(x * 1.05, 3.95, 0.24 + z) for x, z in A]
    tube(q, 0.05, g)
    for i, (x, z) in enumerate(A[::2]):
        [
            fl(
                R.choice([RD, PK, WH]),
                (
                    x * 1.13 + R.gauss(0, 0.05),
                    3.9 + R.gauss(0, 0.05),
                    0.26 + z * 1.03 + R.gauss(0, 0.05),
                ),
                0.075,
            )
            for _ in range(4)
        ]
    v = fabric("sv", "#7d1230", 1, 0.55)
    curtain(-2.75, -1.75, 3.9, 0.0, 3.5, v, 8, 0.07, 0.45, 0)
    curtain(1.75, 2.75, 3.9, 0.0, 3.5, v, 8, 0.07, 0.45, 1)
    swag((-2.7, 3.75, 3.5), (0, 3.75, 3.5), 0.35, v, 0.7)
    swag((0, 3.75, 3.5), (2.7, 3.75, 3.5), 0.35, v, 0.7)
    # velvet settee
    s = fabric("set", "#b9244a", 1, 0.5)
    box((0, 3.25, 0.55), (1.7, 0.62, 0.22), s, 0.09)
    o = box((0, 3.52, 0.95), (1.7, 0.16, 0.72), s, 0.075)
    for i in range(7):
        for j in range(3):
            inst(
                "tuft",
                lambda: sph(gold(), 12),
                (-0.66 + i * 0.22 + (0.11 if j % 2 else 0), 3.43, 0.8 + j * 0.17),
                s=0.013,
            )
    tube(
        [(x * 0.68, 3.5, 0.92 + z * 0.42) for x, z in cusped(1.36 * 2 / 1.36, 1.1, 0.75, 5, 0.05)],
        0.03,
        g,
    )
    for x in (-0.88, 0.88):
        box((x, 3.25, 0.72), (0.13, 0.6, 0.16), s, 0.06)
        lathe((x, 2.98, 0.24), [(0.035, 0), (0.02, 0.04), (0.035, 0.12), (0.03, 0.22)], g, 18)
        lathe(
            (x, 2.95, 0.74),
            [(0, -0.08), (0.075, -0.05), (0.085, 0), (0.075, 0.05), (0, 0.08)],
            g,
            24,
        )
    for x in (-1.5, 1.5):
        lathe(
            (x, 2.45, 0.24),
            [
                (0.14, 0),
                (0.14, 0.03),
                (0.04, 0.06),
                (0.03, 0.5),
                (0.05, 0.56),
                (0.03, 0.62),
                (0.03, 0.9),
                (0.13, 0.98),
            ],
            g,
            32,
        )
        [
            fl(
                R.choice([RD, PK, WH, WH]),
                (x + R.gauss(0, 0.12), 2.45 + R.gauss(0, 0.12), 1.38 + R.gauss(0, 0.11)),
                0.08,
            )
            for _ in range(75)
        ]
    for i in range(420):
        inst(
            "pet",
            lambda: sph(_mat("pt", lambda: pm("pt", "#a8142e", 0.6, noise=0.3)), 8),
            (R.gauss(0, 1.2), R.uniform(-1.2, 3), 0.26 if False else 0.008),
            (R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), R.uniform(0, 6)),
            (0.022, 0.015, 0.002),
        )
    chandelier(0, 2.6, 3.05, 1.15)
    chandelier(-1.9, 1.6, 3.2, 0.8)
    chandelier(1.9, 1.6, 3.2, 0.8)
    for i in range(18):
        bulbs(
            (-2.7 + i * 0.317, 4.18, 3.5),
            (-2.7 + i * 0.317, 4.17, 1.7 + 0.7 * math.sin(i)),
            0,
            26,
            st=40,
            r=0.009,
            wire=False,
        )
    haze((0, 2.4, 1.8), (6.5, 6, 3.8), 0.022, "#ffd9c0", 0.55)
    for x, c in ((-2.3, "#ffb070"), (-0.9, "#ff8a9a"), (0.9, "#ff8a9a"), (2.3, "#ffb070")):
        spot((x, 0.7, 4.2), (x * 0.35, 3.6, 0.9), 520, c, 26)
    area((0, -2.5, 3.4), (0, 3, 1), 1.6, 60, "#ffd0a8")
    [area((x, 3.7, 0.3), (x, 4.3, 2.5), 0.3, 22, "#ff9a70") for x in (-1.3, 1.3)]


def courtyard():
    world("#5d95d6", "#e2edf5", 0.8)
    w = pm("hw", "#e3b872", 0.8, noise=0.14, scale=1.6, bump=0.25, bscale=26, color2="#f3d08c")
    y_ = fabric("yl", "#f6b21a", 0.5, 0.7)
    g = brass()
    box((0, 2, -0.05), (10, 12, 0.1), tiles("cy", "#c79c66", "#b98c58", 0.6, 0.45), 0)
    A = cusped(1.5, 2.45, 1.35)
    for i in (-1, 0, 1):
        arch_wall((i * 2.05, 5, 0), 2.05, 3.5, A, 0.35, w, trim=pm("tr", "#c9793a", 0.6))
        box((i * 2.05, 7.2, 1.7), (2.05, 0.1, 3.6), pm("in", "#a8663a", 0.9), 0)
    for i in (-1, 0, 1):
        arch_wall((i * 2.05, 5, 3.5), 2.05, 2.4, cusped(1.1, 1.7, 1.0, 7), 0.3, w)
        [baluster(i * 2.05 - 0.45 + k * 0.15, 4.95, w) for k in range(0)]
    box((0, 4.9, 3.5), (6.6, 0.7, 0.14), w, 0.03)
    [box((-3 + i * 0.5, 4.66, 3.38), (0.1, 0.3, 0.14), w, 0.03) for i in range(13)]
    for s in (-1, 1):
        arch_wall((s * 3.05, 2.6, 0), 4.8, 3.5, cusped(1.7, 2.45, 1.35), 0.3, w, rz=math.pi / 2)
    for i in range(7):
        a = -2.9 + i * 0.97
        swag(
            (a, 3.2, 3.95),
            (a + 0.97, 3.2, 3.95),
            0.3,
            y_ if i % 2 else _mat("wv", lambda: pm("wv", "#fdf3dc", 0.8, Sheen_Weight=0.4)),
            0.45,
        )
    for i in range(25):
        x = -1.8 + i * 0.15
        h = 0.55 + 0.95 * abs(x / 1.8) ** 1.5
        strand((x, 3.9, 3.2), h, kinds=(OR, YE) if i % 2 else (YE, WH), s=0.036, alt=4)
    garland((-1.85, 3.88, 3.22), (1.85, 3.88, 3.22), 0.02, s=0.06)
    # swing seat
    for x in (-0.72, 0.72):
        tube([(x, 3.4, 3.9), (x, 3.4, 0.62)], 0.012, g)
        [
            fl(
                OR if k % 3 else YE,
                (x + R.gauss(0, 0.012), 3.4 + R.gauss(0, 0.012), 0.75 + k * 0.065),
                0.045,
            )
            for k in range(46)
        ]
    box((0, 3.4, 0.56), (1.65, 0.6, 0.08), wood("#6a3a1c"), 0.02)
    box((0, 3.4, 0.66), (1.5, 0.55, 0.13), y_, 0.05)
    [
        pillow((x, 3.55, 0.90), (0.46, 0.2, 0.42), fabric("cq" + str(i), c, 1), 0.1)
        for i, (x, c) in enumerate(((-0.42, "#c8203e"), (0.02, "#e8791a"), (0.45, "#1f7a62")))
    ]
    # urli with petals, bowls of haldi
    lathe(
        (-1.35, 1.75, 0),
        [
            (0, 0.05),
            (0.2, 0.03),
            (0.36, 0.1),
            (0.46, 0.24),
            (0.5, 0.3),
            (0.47, 0.3),
            (0.43, 0.24),
            (0, 0.22),
        ],
        g,
        56,
    )
    [
        fl(
            R.choice([OR, YE, YE, RD]),
            (-1.35 + r_ * math.cos(a), 1.75 + r_ * math.sin(a), 0.27),
            0.055,
        )
        for r_, a in ((0.42 * math.sqrt(R.random()), R.uniform(0, 6.3)) for _ in range(75))
    ]
    for x, y, s in ((1.35, 1.7, 1), (1.72, 2.0, 0.75), (1.0, 2.05, 0.7)):
        lathe(
            (x, y, 0),
            [
                (0, 0.02),
                (0.1, 0.02),
                (0.2, 0.12),
                (0.22, 0.17),
                (0.205, 0.17),
                (0.18, 0.12),
                (0, 0.125),
            ],
            g,
            40,
            s,
        )
        lathe(
            (x, y, 0.12 * s),
            [(0.185 * s, 0), (0.15 * s, 0.04 * s), (0.07 * s, 0.10 * s), (0, 0.12 * s)],
            _mat("hal", lambda: pm("hal", "#f0a400", 0.95, noise=0.15, bump=0.5, bscale=80)),
            32,
        )
    for i in range(700):
        inst(
            "ph%d" % (i % 2),
            lambda i=i: sph(
                _mat("ph%d" % (i % 2), lambda: pm("p", "#f5a70a" if i % 2 else "#ef6f0a", 0.6)), 6
            ),
            (R.gauss(0, 1.5), R.uniform(-1, 4.4), 0.006),
            (0, 0, R.uniform(0, 6)),
            (0.02, 0.013, 0.002),
        )
    pots(-2.3, 3.6, 0, 2)
    pots(2.3, 3.5, 0, 1.7)
    sun((-0.52, 0.62, -0.78), 4.2, "#fff0d2", 1.2)
    area((-1.8, -2.6, 3), (0, 3, 1), 2.4, 90, "#ffe2b0")
    haze((0, 3, 2), (7, 8, 5), 0.006, "#fff0d0", 0.4)


def garage():
    world("#8fa9c8", "#c9d5e0", 0.5)
    c = pm("con", "#6a6158", 0.9, noise=0.4, scale=2.2, bump=0.35, bscale=18)
    br = pm("brk", "#4a3a32", 0.92, noise=0.4, scale=3, bump=0.7, bscale=14)
    box(
        (0, 2, -0.05),
        (7, 10, 0.1),
        pm("oil", "#3f3b38", 0.42, noise=0.6, scale=1.6, bump=0.12, bscale=20),
        0,
    )
    box((0, 5, 1.6), (7, 0.15, 3.4), br, 0)
    box((-2.9, 2, 1.6), (0.15, 10, 3.4), c, 0)
    box((0, 2, 3.25), (7, 10, 0.1), pm("rf", "#241d19", 0.95), 0)
    # right wall with a high window that throws a light shaft
    for y0, y1, z0, z1 in (
        (-3, 1.3, 0, 3.4),
        (3.0, 7, 0, 3.4),
        (1.3, 3.0, 0, 1.65),
        (1.3, 3.0, 2.75, 3.4),
    ):
        box((2.9, (y0 + y1) / 2, (z0 + z1) / 2), (0.15, y1 - y0, z1 - z0), c, 0)
    for y in (1.3, 1.72, 2.15, 2.58, 3.0):
        box((2.9, y, 2.2), (0.05, 0.035, 1.1), pm("fr", "#221c18", 0.6), 0)
    for i in range(7):
        box((-2.4 + i * 0.95, 2, 3.1), (0.12, 10, 0.16), wood("#3a2214", "w2"), 0.01)
    glb("ToyCar", (-0.55, 3.15, 0.0), 3.7, 0.62, drop=("Fabric",))
    b = wood("#5a3a20", "w3")
    box((1.62, 4.55, 0.88), (2.0, 0.7, 0.07), b)
    [box((x, 4.55, 0.43), (0.09, 0.6, 0.85), b) for x in (0.75, 2.5)]
    box((1.62, 4.9, 1.75), (2.0, 0.04, 1.2), pm("peg", "#7a5a38", 0.9, noise=0.25), 0.005)
    st_ = pm("stl", "#9a9a98", 0.32, 1, noise=0.35, scale=20)
    rd = pm("hr", "#a02218", 0.45, noise=0.2)
    for i, x in enumerate((0.82, 1.0, 1.18, 1.36, 1.54)):
        L_ = 0.34 - 0.035 * i
        box((x, 4.86, 1.92 - L_ / 2 + 0.1), (0.022, 0.012, L_), st_, 0.005)
        lathe(
            (x, 4.86, 2.0), [(0, 0), (0.03, 0.005), (0.034, 0.02), (0.03, 0.035), (0, 0.04)], st_, 8
        )
    for i, x in enumerate((1.75, 1.92, 2.09)):
        box((x, 4.86, 1.6), (0.035, 0.03, 0.13), rd, 0.012)
        lathe((x, 4.86, 1.67), [(0.007, 0), (0.007, 0.2)], st_, 10)
    box((2.35, 4.86, 1.85), (0.05, 0.035, 0.3), b, 0.01)
    box((2.35, 4.86, 2.02), (0.17, 0.05, 0.055), st_, 0.01)
    box((1.15, 4.45, 1.02), (0.42, 0.24, 0.2), rd, 0.02)
    tube([(1.0, 4.45, 1.12), (1.0, 4.45, 1.2), (1.3, 4.45, 1.2), (1.3, 4.45, 1.12)], 0.009, st_)
    for x, k in ((1.6, "#2a5a78"), (1.76, "#c8902a"), (1.92, "#74302a")):
        lathe(
            (x, 4.5, 0.915),
            [(0, 0), (0.06, 0), (0.06, 0.16), (0.055, 0.165), (0, 0.165)],
            pm("can", k, 0.35, 0.6, noise=0.4, scale=12),
            28,
        )
    ty = pm("ty", "#0e0d0d", 0.8, bump=0.4, bscale=40)
    for i in range(3):
        lathe(
            (-2.35, 4.1, 0.02 + i * 0.21),
            [
                (0.2, 0.0),
                (0.34, 0.0),
                (0.37, 0.05),
                (0.37, 0.15),
                (0.34, 0.2),
                (0.2, 0.2),
                (0.2, 0),
            ],
            ty,
            48,
        )
    tube([(0.62, 1.9, 3.2), (0.62, 1.9, 2.36)], 0.006, pm("wr", "#0c0b0a", 0.6))
    lathe(
        (0.62, 1.9, 2.26),
        [(0.018, 0.1), (0.02, 0.06), (0.12, 0.02), (0.2, -0.03), (0.19, -0.03), (0.02, 0.045)],
        pm("en", "#23382f", 0.35, 0.4),
        36,
    )
    inst("bul", lambda: sph(glow("bul", "#ffc27a", 130), 16), (0.62, 1.9, 2.2), s=0.034)
    point((0.62, 1.9, 2.16), 170, "#ffb469", 0.035)
    area((6.2, 3.0, 4.6), (-0.6, 2.4, 0.2), 0.7, 2100, "#ffdfae", 50)
    haze((0, 2.2, 1.6), (5.6, 7.5, 3.1), 0.016, "#ffe6c4", 0.45)
    area((-1.8, -2.4, 2.6), (0, 3, 0.8), 1.2, 90, "#b9cdec")


def arjun_room():
    world("#0a1230", "#20305c", 0.5)
    w = pm("aw", "#33505a", 0.88, noise=0.2, scale=2, bump=0.2, bscale=26)
    box((0, 1, -0.05), (6, 9, 0.1), _mat("fl2", lambda: woodm("fl2", "#4a2c18")), 0)
    box((-2.2, 1, 1.6), (0.1, 9, 3.4), w, 0)
    box((2.2, 1, 1.6), (0.1, 9, 3.4), w, 0)
    box((0, 1, 3.2), (6, 9, 0.1), pm("ce", "#20282c", 0.9), 0)
    for x0, x1, z0, z1 in (
        (-2.2, -1.45, 0, 3.3),
        (0.25, 2.2, 0, 3.3),
        (-1.45, 0.25, 0, 1.05),
        (-1.45, 0.25, 2.7, 3.3),
    ):
        box(((x0 + x1) / 2, 3.2, (z0 + z1) / 2), (x1 - x0, 0.14, z1 - z0), w, 0)
    window(-0.6, 3.2, 1.87, 1.7, 1.65, wood("#d8cdb8", "ww"))
    city(8, 30, 45, 4)
    cu = fabric("ac", "#a8854a", 0.5)
    curtain(-1.95, -1.42, 3.02, 0.1, 2.95, cu, 5, 0.05)
    curtain(0.22, 0.7, 3.02, 0.1, 2.95, cu, 5, 0.05)
    tube([(-2.05, 3.0, 2.98), (0.85, 3.0, 2.98)], 0.016, brass())
    bulbs((-1.5, 2.98, 2.72), (0.3, 2.98, 2.72), 0.14, 20, st=45, r=0.011)
    # bed with old letters
    bw = wood("#4a2614")
    box((-0.55, 2.0, 0.28), (1.95, 2.1, 0.22), bw, 0.03)
    box((-0.55, 2.0, 0.47), (1.86, 2.0, 0.2), fabric("ms", "#d8cfc0", 0.4), 0.07)
    duv(-0.55, 1.75, 0.60, 1.9, 1.55, fabric("dv", "#274b63", 0.9))
    for x in (-1.0, -0.12):
        o = pillow(
            (x, 2.78, 0.74), (0.74, 0.24, 0.46), fabric("pl", "#e6ddcd", 0.5), R.uniform(-0.1, 0.1)
        )
        o.rotation_euler[0] = -0.75
    pap = [
        pm("pa%d" % i, c, 0.85, noise=0.18, scale=8, color2="#e8d8b0")
        for i, c in enumerate(("#d9c391", "#e7d8b2", "#c9ae78"))
    ]
    ink = pm("ink", "#2a2440", 0.8)
    for i in range(34):
        x, y = -0.55 + R.gauss(0, 0.45), 1.55 + R.gauss(0, 0.36)
        z = 0.665 + 0.045 * math.sin(x * 5) * math.cos(y * 4) + i * 0.0012
        a = R.uniform(0, 6.3)
        o = paper(x, y, z, 0.15, 0.21, pap[i % 3], a, ink)
    for i in range(8):
        paper(
            R.uniform(-0.6, 1.1),
            R.uniform(-0.1, 0.7),
            0.006 + i * 0.001,
            0.15,
            0.21,
            pap[i % 3],
            R.uniform(0, 6),
            ink,
        )
    # shelves
    for z in (1.35, 1.8, 2.25):
        box((1.42, 3.02, z), (1.25, 0.28, 0.035), bw, 0.006)
    for z in (1.37, 1.82, 2.27):
        x = 0.86
        while x < 1.95:
            t = R.uniform(0.022, 0.055)
            h = R.uniform(0.2, 0.31)
            o = box(
                (x + t / 2, 3.02, z + h / 2),
                (t * 0.94, 0.19, h),
                _mat(
                    "bk%d" % R.randrange(7),
                    lambda: pm(
                        "bk",
                        R.choice(
                            [
                                "#7a2a24",
                                "#26425e",
                                "#b08a42",
                                "#38553a",
                                "#5a3450",
                                "#ccbfa4",
                                "#1e2024",
                            ]
                        ),
                        0.7,
                        noise=0.2,
                    ),
                ),
                0.004,
            )
            x += t + (0.16 if R.random() < 0.10 else 0.001)
    box((1.5, 2.7, 0.74), (1.15, 0.62, 0.045), bw)
    [box((x, 2.7, 0.36), (0.05, 0.55, 0.73), bw) for x in (1.0, 2.0)]
    glb("AntiqueCamera", (1.18, 2.62, 0.765), 0.34, -0.5)
    lathe((1.86, 2.72, 0.762), [(0, 0), (0.085, 0), (0.09, 0.018), (0.02, 0.03)], brass(), 32)
    tube([(1.86, 2.72, 0.78), (1.9, 2.72, 1.08), (1.72, 2.68, 1.24)], 0.009, brass())
    o = lathe(
        (1.70, 2.67, 1.17),
        [(0.105, 0), (0.05, 0.09), (0.02, 0.10)],
        pm("ls", "#1d4a40", 0.3, 0.5),
        32,
    )
    inst("lb", lambda: sph(glow("lb", "#ffc680", 90), 12), (1.70, 2.67, 1.185), s=0.03)
    point((1.70, 2.67, 1.14), 60, "#ffb469", 0.03)
    frame(
        brass(),
        -2.13,
        1.6,
        1.75,
        0.5,
        0.68,
        pm("ph", "#3a3028", 0.4, noise=0.6, scale=4, color2="#b8a284"),
        -math.pi / 2,
    )
    area((-1.4, 6.5, 4.8), (-0.5, 1.4, 0.5), 1.0, 1500, "#9db6ff", 60)
    haze((0, 1.6, 1.6), (4.2, 5, 3.1), 0.016, "#cfe0ff", 0.4)
    area((1.7, -1.9, 2.7), (0, 2, 0.8), 1.0, 120, "#ffdab8")
    lantern((-1.86, 2.75, 0.62), 0.75, 40)
    box((-1.86, 2.75, 0.31), (0.42, 0.42, 0.6), bw, 0.02)
    point((-1.7, 2.5, 1.15), 26, "#ffbe84", 0.08)
    area((0.4, -1.2, 3.0), (-0.6, 2.2, 0.6), 0.8, 60, "#ffd6b0")


def duv(cx, cy, z, w, l, m):
    n = 90
    V = []
    F = []
    for j in range(n):
        for i in range(n):
            x = (i / (n - 1) - 0.5) * w * 1.06
            y = (j / (n - 1) - 0.5) * l
            e = max(0, abs(x) / (w / 2) - 0.90) * 2.6
            V.append(
                (
                    cx + x,
                    cy + y,
                    z
                    + 0.045 * math.sin((cx + x) * 5) * math.cos((cy + y) * 4)
                    + 0.018 * math.sin(x * 17 + y * 9)
                    + 0.012 * math.sin(y * 23 - x * 6)
                    - e * 0.55,
                )
            )
    F = [
        (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
        for j in range(n - 1)
        for i in range(n - 1)
    ]
    me = D.meshes.new("dv")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.materials.append(m)
    link(D.objects.new("dv", me))


def paper(x, y, z, w, h, m, a, ink):
    c, s = math.cos(a), math.sin(a)
    n = 7
    curl = R.uniform(0.0, 0.03)
    V = []
    for j in range(n):
        for i in range(n):
            u = (i / (n - 1) - 0.5) * w
            v = (j / (n - 1) - 0.5) * h
            V.append(
                (
                    x + u * c - v * s,
                    y + u * s + v * c,
                    z + curl * (abs(v) / h * 2) ** 3 + curl * 0.5 * (abs(u) / w * 2) ** 2,
                )
            )
    F = [
        (j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
        for j in range(n - 1)
        for i in range(n - 1)
    ]
    me = D.meshes.new("pp")
    me.from_pydata(V, [], F)
    me.polygons.foreach_set("use_smooth", [True] * len(F))
    me.materials.append(m)
    link(D.objects.new("pp", me))
    for k in range(9):
        v = (k / 9 - 0.42) * h * 0.85
        L_ = w * 0.36 * R.uniform(0.6, 1)
        tube(
            [
                (x - L_ * c - v * s, y - L_ * s + v * c, z + 0.0022 + curl * 0.12),
                (x + L_ * 0.9 * c - v * s, y + L_ * 0.9 * s + v * c, z + 0.0022 + curl * 0.12),
            ],
            0.0011,
            ink,
            res=0,
        )


def fire(x, y, z, s=1):
    r = random.Random(4)
    C = [("#ff4a08", 9), ("#ff8a1c", 20), ("#ffd070", 42)]
    for lay, (c, st) in enumerate(C):
        m = glow("fi%d" % lay, c, st)
        for i in range((16, 12, 8)[lay]):
            a = r.uniform(0, 6.3)
            q = r.random() ** 0.6 * (0.17, 0.12, 0.07)[lay] * s
            h = (0.62, 0.48, 0.32)[lay] * s * r.uniform(0.6, 1.1) * (1 - q * 2.2)
            P = []
            ph = r.uniform(0, 6)
            for k in np.linspace(0, 1, 16):
                P.append(
                    (
                        x + q * math.cos(a) * (1 - 0.75 * k) + 0.045 * s * math.sin(k * 6 + ph) * k,
                        y + q * math.sin(a) * (1 - 0.75 * k) + 0.03 * s * math.cos(k * 5 + ph) * k,
                        z + h * k,
                    )
                )
            o = tube(P, 0.03 * s * (1 - 0.2 * lay), m, res=5)
            sp = o.data.splines[0]
            for k, pt in enumerate(sp.points):
                t = k / 15
                pt.radius = max(
                    0.02, math.sin(min(1, t * 1.25 + 0.18) * math.pi) ** 0.8 * (1 - t * 0.55)
                )
    for i in range(60):
        inst(
            "em",
            lambda: sph(glow("em", "#ff8a30", 60), 6),
            (x + r.gauss(0, 0.22), y + r.gauss(0, 0.2), z + 0.3 + r.random() ** 0.7 * 1.7),
            s=r.uniform(0.002, 0.006),
        )
    point((x, y - 0.05, z + 0.35 * s), 120 * s, "#ff8a3a", 0.14)


def mandap():
    world("#1f2a5c", "#f08a4a", 0.62, False, 0.5)
    box((0, 3, -0.05), (16, 18, 0.1), pm("gd", "#3a2a22", 0.9, noise=0.3), 0)
    g = gold()
    iv = pm("piv", "#ead7b4", 0.5, noise=0.12, Coat_Weight=0.3)
    box((0, 3.3, 0.09), (3.9, 3.5, 0.18), tiles("mp", "#e8d8ba", "#d8bf98", 0.4, 0.22), 0.02)
    box(
        (0, 3.3, 0.185),
        (2.9, 2.6, 0.012),
        pm("ru", "#8a1428", 0.95, noise=0.3, scale=8, bump=0.3, bscale=160, Sheen_Weight=0.8),
        0.004,
    )
    for x in (-1.55, 1.55):
        for y in (2.0, 4.7):
            pillar(x, y, 2.95, iv, 0.115, g)
            for k in range(130):
                t = k / 130
                a = t * 44
                fl(
                    OR if (k // 7) % 2 else YE,
                    (x + 0.15 * math.cos(a), y + 0.15 * math.sin(a), 0.35 + t * 2.2),
                    0.044,
                )
            [
                fl(
                    R.choice([OR, YE, WH, RD]),
                    (x + R.gauss(0, 0.11), y + R.gauss(0, 0.11), 2.85 + R.gauss(0, 0.08)),
                    0.065,
                )
                for _ in range(46)
            ]
    for y in (2.0, 4.7):
        box((0, y, 3.0), (3.6, 0.13, 0.13), g, 0.02)
    for x in (-1.55, 1.55):
        box((x, 3.35, 3.0), (0.13, 2.8, 0.13), g, 0.02)
    red = fabric("mr", "#a3142c", 1, 0.55)
    yl = fabric("myl", "#eaa01e", 0.8, 0.6)
    [
        swag(
            (-1.55 + i * 1.033, 1.95, 3.02),
            (-1.55 + (i + 1) * 1.033, 1.95, 3.02),
            0.24,
            red if i % 2 else yl,
            0.5,
        )
        for i in range(3)
    ]
    curtain(-1.72, -1.40, 4.75, 0.18, 2.95, red, 4, 0.05, 0.5, 0)
    curtain(1.40, 1.72, 4.75, 0.18, 2.95, red, 4, 0.05, 0.5, 1)
    lathe(
        (0, 3.35, 3.05),
        [
            (1.9, 0),
            (1.75, 0.12),
            (1.25, 0.42),
            (0.7, 0.78),
            (0.25, 1.0),
            (0.12, 1.12),
            (0.16, 1.2),
            (0.05, 1.32),
            (0, 1.5),
        ],
        red,
        4,
    ).rotation_euler = (0, 0, math.pi / 4)
    for i in range(23):
        x = -1.45 + i * 0.132
        strand((x, 1.88, 2.84), 0.28 + 0.5 * abs(x / 1.45) ** 2, s=0.034, alt=4)
    for i in range(27):
        x = -1.45 + i * 0.112
        strand(
            (x, 4.78, 2.9),
            1.5 + 0.35 * math.sin(i * 0.8),
            kinds=(OR, YE) if i % 2 else (WH, YE),
            s=0.036,
            alt=6,
        )
    # havan kund
    bk = pm("hk", "#8a3a22", 0.9, noise=0.35, bump=0.6, bscale=30)
    for k, (s, z) in enumerate(((0.92, 0.22), (0.76, 0.30), (0.60, 0.38))):
        for a, b_, c_, d_ in (
            (0, -s / 2, s, 0.1),
            (0, s / 2, s, 0.1),
            (-s / 2, 0, 0.1, s),
            (s / 2, 0, 0.1, s),
        ):
            box((a, 2.95 + b_, z), (c_, d_, 0.085), bk, 0.012)
    for i in range(12):
        a = R.uniform(0, 3.14)
        o = lathe(
            (R.gauss(0, 0.05), 2.95 + R.gauss(0, 0.05), 0.40 + i * 0.012),
            [(0.022, -0.2), (0.024, 0), (0.02, 0.2)],
            _mat("log", lambda: pm("log", "#1c100a", 0.9, noise=0.5, bump=0.6)),
            10,
        )
        o.rotation_euler = (math.pi / 2, 0, a)
    fire(0, 2.95, 0.42, 1.45)
    [diya((-1.25 + i * 0.5, 1.75, 0.18), 1.4) for i in range(6)]
    for x in (-0.95, 0.95):
        box((x, 3.45, 0.30), (0.5, 0.45, 0.12), wood("#6a3218"), 0.02)
        box((x, 3.45, 0.39), (0.46, 0.42, 0.07), yl, 0.03)
    pots(-1.05, 2.25, 0.18, 0.95)
    pots(1.05, 2.25, 0.18, 0.95)
    [
        fl(
            OR,
            (s * 1.05 + R.gauss(0, 0.05), 2.25 + R.gauss(0, 0.05), 0.51 + R.uniform(0, 0.06)),
            0.045,
        )
        for s in (-1, 1)
        for _ in range(20)
    ]
    for x in (-1.9, 1.9):
        lathe(
            (x, 1.5, 0),
            [
                (0.17, 0),
                (0.17, 0.03),
                (0.05, 0.08),
                (0.035, 0.5),
                (0.06, 0.55),
                (0.035, 0.6),
                (0.03, 1.1),
                (0.15, 1.16),
                (0.16, 1.2),
                (0, 1.19),
            ],
            brass(),
            36,
        )
        [
            diya((x + 0.12 * math.cos(a), 1.5 + 0.12 * math.sin(a), 1.2), 0.8)
            for a in (3.6, 4.7, 5.8)
        ]
    for a in (-4.4, -2.6, 2.6, 4.4):
        bulbs((a, 0.4, 3.6), (a * 0.5, 9, 3.9), 0.6, 40, st=60, r=0.017)
    tree(-3.4, 8, 2.6, 1.3)
    tree(3.3, 8.6, 2.8, 1.4)
    tree(0.2, 12, 3, 1.6)
    haze((0, 3.5, 1.8), (8, 9, 4), 0.012, "#ffc090", 0.45)
    area((0, 12, 3.4), (0, 3, 1.2), 4, 380, "#ff9a58")
    area((-2.4, -2, 3.2), (0, 3, 1), 1.3, 120, "#ffdcbc")
    area((3.4, 1, 3.6), (0, 3, 1), 1.2, 60, "#b98aff")


SETS = dict(
    kavya_room=(kavya_room, 1.35, 30, 0.0),
    lawn=(lawn, 1.35, 29, 0),
    corridor=(corridor, 1.45, 29, 0),
    terrace=(terrace, 1.45, 29, 0),
    stage=(stage, 1.5, 30, 0.0),
    courtyard=(courtyard, 1.5, 29, 0),
    garage=(garage, 1.4, 29, 0),
    arjun_room=(arjun_room, 1.4, 29, 0),
    mandap=(mandap, 1.45, 29, 0),
)


def render(name, out, w, spp, depth=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    reset()
    t = time.time()
    f, z, lens, _ = SETS[name]
    f()
    S = bpy.context.scene
    print(name, "objects", len(D.objects), "built", round(time.time() - t, 1))
    c = D.cameras.new("c")
    c.lens = lens
    c.sensor_fit = "VERTICAL"
    c.sensor_height = 36
    c.dof.use_dof = True
    c.dof.focus_distance = 5.6
    c.dof.aperture_fstop = 1.7
    c.dof.aperture_blades = 0
    o = link(D.objects.new("c", c))
    o.location = (0, -2.9, z)
    o.rotation_euler = (math.radians(90.5), 0, 0)
    S.camera = o
    S.render.engine = "CYCLES"
    S.cycles.samples = spp
    S.cycles.use_adaptive_sampling = True
    S.cycles.adaptive_threshold = 0.04
    S.cycles.use_denoising = True
    S.cycles.denoiser = "OPENIMAGEDENOISE"
    S.cycles.max_bounces = 7
    S.cycles.diffuse_bounces = 3
    S.cycles.volume_bounces = 0
    S.cycles.transparent_max_bounces = 10
    S.cycles.sample_clamp_indirect = 6
    S.cycles.sample_clamp_direct = 0
    S.cycles.caustics_reflective = False
    S.cycles.caustics_refractive = False
    for k in ("volume_step_rate", "volume_max_steps"):
        try:
            setattr(S.cycles, k, {"volume_step_rate": 4, "volume_max_steps": 64}[k])
        except Exception:
            pass
    S.render.resolution_x = w
    S.render.resolution_y = int(w * 16 / 9)
    S.view_settings.view_transform = "AgX"
    S.view_settings.look = "AgX - Medium High Contrast"
    S.view_settings.exposure = dict(
        kavya_room=0.7,
        courtyard=0.05,
        arjun_room=0.8,
        lawn=0.7,
        garage=0.6,
        corridor=0.45,
        terrace=0.6,
        mandap=0.4,
        stage=0.5,
    )[name]
    S.render.image_settings.file_format = "PNG"
    S.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print(name, "rendered", round(time.time() - t, 1))


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
