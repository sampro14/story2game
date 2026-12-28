from cast import *


def torso_edge_round(cx, cz, rx, rz):
    return lambda c: np.minimum(
        (np.sqrt((c[:, 0] / rx) ** 2 + ((c[:, 2] - cz) / rz) ** 2) - 1) * min(rx, rz),
        np.where(np.abs(c[:, 0]) < 0.115, 0.515 - c[:, 2], 1),
    )


def drape(
    S, x_front, z_front, x_sh, x_back, width, mt, off=0.007, folds=7, seed=0, z_back=0.05, amp=0.006
):
    """A pleated cloth laid over one shoulder."""
    nu, nv = 170, 120
    P = np.zeros((nu, nv, 3))
    zs = max(np.array(S.bvh.ray_cast(Vector((x_sh, 0.0, 2)), Vector((0, 0, -1)))[0])[2], 0)
    r = rng(seed)
    ph = r.random() * 6
    for j in range(nv):
        v = j / (nv - 1) - 0.5
        for i in range(nu):
            u = i / (nu - 1)
            th = math.pi * min(max((u - 0.42) / 0.24, 0), 1)
            if u < 0.42:
                k = u / 0.42
                x = x_front + (x_sh - x_front) * k**1.2 + v * width * (1.15 - 0.35 * k)
                z = z_front + (zs - 0.05 - z_front) * k
                o = (x, -1, z)
                d = (0, 1, 0)
            elif u < 0.66:
                x = x_sh + v * width * 0.80
                c = np.array([x, 0.0, zs - 0.05])
                dd = np.array([0, -math.cos(th), math.sin(th)])
                o = c + dd * 0.6
                d = -dd
            else:
                k = (u - 0.66) / 0.34
                x = x_sh + (x_back - x_sh) * k + v * width * (0.8 + 0.2 * k)
                z = zs - 0.05 - (zs - 0.05 - z_back) * k
                o = (x, 1, z)
                d = (0, -1, 0)
            h = S.bvh.ray_cast(Vector(o), Vector(d))
            fold = amp * (
                1 + math.sin(v * 2 * math.pi * folds + ph + u * 1.5)
            ) + 0.4 * amp * math.sin(v * 31 + u * 4)
            if h[0]:
                P[i, j] = np.array(h[0]) - np.array(d) * (off + fold)
            else:
                P[i, j] = P[i - 1, j] if i else (x, 0, z_front)
    for _ in range(14):
        P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    for _ in range(2):
        P[:, 1:-1] = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4
    F = [
        (i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j + 1, i * nv + j + 1)
        for i in range(nu - 1)
        for j in range(nv - 1)
    ]
    o, _ = mesh("drape", P.reshape(-1, 3), F, mat=mt)
    e = np.minimum(np.arange(nv), nv - 1 - np.arange(nv)) / (nv) * width
    attr(o.data, "edge", np.tile(e, nu) + 0.0003)
    return o


def kavya(M):
    S, L, P = M["S"], M["L"], M["P"]
    ez, cy = L["ez"], L["cy"]
    au = gold()
    red = mat("ruby", Base_Color=hexc("#8a0f1c"), Roughness=0.05, Transmission_Weight=0.6, IOR=1.7)[
        0
    ]
    pearl = mat("pearl", Base_Color=(0.85, 0.78, 0.68), Roughness=0.18, Coat_Weight=0.6)[0]
    garment(
        P,
        0.0035,
        True,
        torso_edge_round(0, 0.475, 0.105, 0.105),
        cloth_mat("silk", "#6d0c1d", pattern=120, pat_w=1.0, rough=0.42),
    )
    Sg = S
    drape(
        Sg,
        0.055,
        0.02,
        0.105,
        0.10,
        0.17,
        cloth_mat("dupatta", "#8d1426", rough=0.5, sheen=1, pattern=70, pat_w=0.6, cut=False),
        off=0.012,
        folds=5,
    )
    nz = P[group_verts("joint-neck")].mean(0)
    # choker and long necklace
    for z, t, n, rr in (
        (nz[2] - 0.012, 0.018, 64, 0.0032),
        (nz[2] - 0.022, 0.020, 64, 0.0042),
        (nz[2] - 0.034, 0.024, 58, 0.0032),
    ):
        pts = ring_path(S, z, t, 0.002, n, cy=nz[1])
        for i, q in enumerate(pts):
            ball(q, rr, (au if i % 3 else red) if rr > 0.004 else au, seg=12)
    pts = ring_path(S, nz[2] - 0.034, 0.024, 0.004, 58, cy=nz[1])
    fr = [q for q in pts if q[1] < nz[1] - 0.02]
    for q in fr:
        ball(q + np.array([0, -0.002, -0.009]), 0.0026, pearl, seg=12)
    # ears: jhumkas
    hv = P[np.array(M["o"].data.vertices[0].index + 0)] if False else None
    used = np.unique(
        np.concatenate([np.array(f) for f in [base()[2][i] for i in base()[4]["body"]]])
    )
    p = M["P0"][used]
    pw = P[used]
    for sg in (1, -1):
        ix = np.where(
            (p[:, 0] * sg > L["hw"] * 0.80)
            & (p[:, 2] > ez - 0.075)
            & (p[:, 2] < ez + 0.02)
            & (p[:, 1] > L["ey"] + 0.04)
        )[0]
        e = ix
        e = (
            pw[ix[np.argsort(p[ix][:, 2])[:6]]].mean(0)
            if len(e)
            else np.array([sg * L["hw"], cy, ez - 0.04])
        )
        q = e + np.array([sg * 0.003, -0.003, 0.003])
        ball(q, 0.0065, au)
        ball(q + np.array([sg * 0.003, -0.0045, 0]), 0.0032, red)
        tube(np.array([q, q + [0, 0, -0.017]]), 0.0008, au)
        d = ball(q + np.array([0, 0, -0.029]), 0.0135, au, (1, 1, 0.95), 32)
        tor(q + np.array([0, 0, -0.030]), 0.0135, 0.0016, au)
        for a in range(16):
            w = a / 16 * 6.283
            ball(
                q + np.array([0.0135 * math.cos(w), 0.0135 * math.sin(w), -0.0355]),
                0.0024,
                pearl,
                seg=10,
            )
    # bindi, nose pin, maang tikka
    h = M["S0"].ray((0, -1, ez + 0.024), (0, 1, 0))
    q, n = S.at(h)
    ball(q, 0.0034, mat("bindi", Base_Color=hexc("#a30d1e"), Roughness=0.35)[0], (1, 0.35, 1))
    h = M["S0"].ray((0.0125, -1, ez - 0.036), (0, 1, 0))
    q, n = S.at(h)
    ball(q + n * 0.0006, 0.0017, au)
    part = []
    for a in np.linspace(38, 88, 26):
        d = np.array([0, -math.cos(math.radians(a)), math.sin(math.radians(a))])
        h = M["S0"].ray(np.array([0, cy, ez + 0.035]) + d * 0.5, -d)
        q, n = S.at(h)
        part.append(q + n * 0.0075)
    part = np.array(part)
    for q in part[::1]:
        ball(q, 0.0019, au, seg=10)
    q = part[0] + np.array([0, -0.001, -0.010])
    ball(q, 0.0085, au, (1, 0.35, 1))
    ball(q + [0, -0.0025, 0], 0.0048, red, (1, 0.5, 1))
    for a in range(12):
        w = a / 12 * 6.283
        ball(q + np.array([0.0098 * math.cos(w), 0, 0.0098 * math.sin(w)]), 0.0016, pearl, seg=10)
    ball(q + [0, 0, -0.0145], 0.0028, pearl)
    # hair: centre parting, loose waves over the shoulders
    line = lambda phi: np.interp(
        phi,
        [0, 25, 50, 72, 88, 105, 130, 180],
        [0.060, 0.057, 0.045, 0.026, 0.010, 0.008, -0.025, -0.055],
    )
    R = scalp(M["S0"], S, L, 1500, 5, line)
    G = []
    r = rng(8)
    for q, n, phi, qn in R:
        s = 1 if qn[0] >= 0 else -1
        lay = r.uniform(0.0035, 0.013)

        def field(p, t, s_, q0=q):
            head = p[2] > ez - 0.03
            if head:
                back = 0.55 if p[1] < cy + 0.01 else 0.1
                g = np.array([s_ * 0.95, back, -0.35 - 1.2 * ss(0.05, -0.02, p[2] - ez)])
                if p[1] < L["ey"] + 0.05:
                    g = g + np.array([s_ * 0.5, 0.9, 0.1])
                return g / np.linalg.norm(g)
            g = np.array(
                [
                    s_ * (0.10 if abs(p[0]) < L["hw"] * 1.12 else -0.02),
                    -0.16 if p[1] < cy + 0.09 else -0.03,
                    -1.0,
                ]
            )
            return g / np.linalg.norm(g)

        G.append(
            smooth(march(S, q, n, lay, 60, 0.0088, field, s, hug=lambda q: q[2] > ez - 0.022), 3)
        )
    strands(
        "hair",
        children(G, int(42000), 0.0046, (0.010, 15), 4),
        0.00009,
        0.00003,
        hair_mat("hair", "#1a0e08", 0.33),
    )


def short_hair(
    M,
    line,
    length,
    field,
    count,
    color,
    wave,
    spread,
    seed=2,
    lay=(0.002, 0.010),
    guides=1500,
    rough=0.3,
):
    S, L = M["S"], M["L"]
    R = scalp(M["S0"], S, L, guides, seed, line)
    G = []
    r = rng(seed + 1)
    for q, n, phi, qn in R:
        ln = length(qn, phi)
        k = max(5, int(ln / 0.0045))
        G.append(
            smooth(
                march(
                    S,
                    q,
                    n,
                    r.uniform(*lay) * (ln / 0.05),
                    k,
                    0.0045,
                    lambda p, t, s: field(qn, n, p, t, phi),
                    1,
                ),
                2,
            )
        )
    strands(
        "hair",
        children(G, count, spread, wave, seed + 2, tip=0.5),
        0.0001,
        0.00003,
        hair_mat("hair", color, 0.36),
    )


def beard(M, density, ln, color, full=True, seed=4):
    S, L = M["S"], M["L"]
    S0 = M["S0"]
    r = rng(seed)
    cs = []
    mz = L["mz"]
    ez = L["ez"]
    cy = L["cy"]
    n_ = 0
    while len(cs) < density and n_ < density * 8:
        n_ += 1
        a = r.uniform(-100, 100)
        z = r.uniform(mz - 0.075, ez - 0.012)
        d = np.array([math.sin(math.radians(a)), -math.cos(math.radians(a)), 0])
        h = S0.ray(np.array([0, cy - 0.01, z]) + d * 0.5, -d)
        if h is None:
            continue
        q0, _ = S0.at(h)
        x = abs(q0[0])
        aa = abs(a)
        top = np.interp(
            aa,
            [0, 10, 18, 28, 45, 62, 78, 88, 100],
            [
                mz + 0.021,
                mz + 0.020,
                mz + 0.014,
                mz - 0.003,
                mz - 0.004,
                mz + 0.012,
                mz + 0.036,
                mz + 0.055,
                mz + 0.06,
            ],
        )
        lip = x < 0.026 and abs(q0[2] - (mz - 0.001)) < 0.0125 * (1 - (x / 0.030) ** 2) + 0.001
        if q0[2] > top + r.normal(0, 0.0015) or lip or (aa > 84 and q0[1] > cy + 0.012):
            continue
        if x < 0.012 and mz - 0.022 < q0[2] < mz - 0.012 and r.random() < 0.5:
            continue
        if q0[2] < mz - 0.052 and r.random() < 0.6:
            continue
        q, n = S.at(h)
        d2 = np.array([np.sign(q[0]) * -0.1, -0.1, -1.0]) + n * 0.55 + r.normal(0, 0.16, 3)
        d2 /= np.linalg.norm(d2)
        l = ln * r.uniform(0.6, 1.1)
        k = np.linspace(0, 1, 5)[:, None]
        cs.append(q - n * 0.0002 + d2 * k * l + np.array([0, 0.1, -0.35]) * k**2 * l * 0.5)
    strands("beard", cs, 0.00006, 0.000025, hair_mat("beard", color, 0.4))


def collar(M, z, h, mt, gap=5, off=0.007, flare=0.004):
    P, S = M["P"], M["S"]
    nz = P[group_verts("joint-neck")].mean(0)
    A = np.linspace(gap, 360 - gap, 150)
    rows = []
    q = ring_path(S, nz[2] + 0.030, 0.012, off, 150, cy=nz[1], a0=gap, a1=360 - gap - 0.01)
    c0 = np.array([0, nz[1], 0])
    rad = np.minimum(np.linalg.norm((q - c0)[:, :2], axis=1), 0.082)
    d = q - c0
    d[:, 2] = 0
    d /= np.linalg.norm(d, axis=1)[:, None]
    rad = smooth(np.convolve(np.pad(rad, 8, "edge"), np.ones(17) / 17, "valid"), 4)
    fr = 0.5 + 0.5 * np.cos(np.linspace(math.radians(gap), math.radians(360 - gap), len(q)))
    lo = c0 + d * (rad + 0.004)[:, None]
    lo[:, 2] = z - 0.004 * fr + 0.012 * (1 - fr)
    for k in np.linspace(0.03, 1, 12):
        rows.append(lo + np.array([0, 0, 1.0]) * h * k - d * 0.004 * max(k, 0))
    n = len(lo)
    R = np.array(rows).reshape(-1, 3)
    F = [
        (i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j)
        for i in range(11)
        for j in range(n - 1)
    ]
    o, _ = mesh("collar", R, F, mat=mt)
    e = np.minimum(np.arange(12)[::-1] / 11 * h * 1.35, 0.02)
    attr(o.data, "edge", np.repeat(e, n) + 0.0003)
    s = o.modifiers.new("t", "SOLIDIFY")
    s.thickness = 0.0028
    return o


def placket(M, Sg, z0, z1, n, m, x=0.0, r=0.0052):
    for z in np.linspace(z0, z1, n):
        h = Sg.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
        if h[0]:
            ball(np.array(h[0]) + [0, -0.002, 0], r, m, (1, 0.5, 1))


def bvh_of(o):
    dg = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(o, dg)


class _S:  # drape helper over a garment instead of skin
    def __init__(s, b):
        s.bvh = b


def vikram(M):
    S, L, P = M["S"], M["L"], M["P"]
    ez, cy = L["ez"], L["cy"]
    nz = P[group_verts("joint-neck")].mean(0)
    au = gold()
    cm = cloth_mat("sherwani", "#e2d3b4", trim="#c08a35", rough=0.55, pattern=60, pat_w=0.55)
    g = garment(
        P,
        0.008,
        True,
        lambda c: (
            np.minimum(np.where((c[:, 1] < nz[1] - 0.03), np.abs(c[:, 0]) + 0.0008, 1), 1)
            + 0 * c[:, 0]
        ),
        cm,
        thick=0.003,
    )
    collar(
        M,
        nz[2] - 0.012,
        0.036,
        cloth_mat("collar", "#e2d3b4", trim="#c08a35", rough=0.5, pattern=60, pat_w=0.55),
        off=0.010,
    )
    b = bvh_of(g)
    placket(M, b, nz[2] - 0.06, nz[2] - 0.42, 8, au)
    drape(
        _S(b),
        0.10,
        -0.03,
        0.115,
        0.11,
        0.13,
        cloth_mat("stole", "#7a1022", rough=0.5, sheen=1, pattern=55, pat_w=0.8, cut=False),
        off=0.006,
        folds=3.5,
        amp=0.004,
    )
    line = lambda phi: np.interp(
        phi,
        [0, 18, 35, 55, 72, 88, 105, 130, 180],
        [0.066, 0.068, 0.062, 0.045, 0.012, 0.006, 0.012, -0.03, -0.06],
    )

    def ln(q, phi):
        t = ss(ez + 0.045, ez + 0.085, q[2])
        return 0.012 + 0.052 * t

    def fl(q, n, p, t, phi):
        up = ss(ez + 0.05, ez + 0.09, q[2])
        g = np.array(
            [0.55 * (1 - 0 * t) + 0.25 * np.sign(q[0]), 0.85, 0.55 * (1 - t * 1.4)]
        ) * up + np.array([0.05 * np.sign(q[0]), 0.5, -0.9]) * (1 - up)
        return g / np.linalg.norm(g)

    short_hair(M, line, ln, fl, 34000, "#070403", (0.0015, 8), 0.0022, lay=(0.004, 0.016))
    beard(M, 9500, 0.0055, "#150d0a")


def arjun(M):
    S, L, P = M["S"], M["L"], M["P"]
    ez, cy = L["ez"], L["cy"]
    nz = P[group_verts("joint-neck")].mean(0)
    g0 = garment(
        P,
        0.006,
        True,
        lambda c: np.minimum(np.where((c[:, 1] < nz[1] - 0.03), np.abs(c[:, 0]) + 0.004, 1), 1),
        cloth_mat("kurta", "#1f4a4d", trim="#1f4a4d", rough=0.8, sheen=0.4, pattern=10, pat_w=0),
        thick=0.003,
    )
    collar(
        M,
        nz[2] - 0.010,
        0.030,
        cloth_mat("kcol", "#1f4a4d", trim="#2a5c5f", rough=0.8, pattern=10, pat_w=0),
        off=0.008,
        gap=9,
    )
    sh = np.abs(P[group_verts("joint-l-shoulder")].mean(0)[0])
    vest = lambda c: np.minimum(
        np.minimum(
            sh - 0.012 - np.abs(c[:, 0]) + 0.35 * np.clip(c[:, 2] - (nz[2] - 0.09), 0, 1),
            np.where(
                c[:, 1] < nz[1] - 0.02,
                np.abs(c[:, 0]) - 0.10 * np.clip((c[:, 2] - (nz[2] - 0.20)) / 0.16, 0, 1) + 0.0008,
                1,
            ),
        ),
        np.sqrt(c[:, 0] ** 2 + (c[:, 1] - nz[1]) ** 2 + (c[:, 2] - nz[2] - 0.02) ** 2) - 0.078,
    )
    g = garment(
        P,
        0.0125,
        False,
        vest,
        cloth_mat("vest", "#2b2330", trim="#8b6a3a", rough=0.75, sheen=0.5, pattern=45, pat_w=0.35),
        thick=0.003,
    )
    placket(M, bvh_of(g), nz[2] - 0.23, nz[2] - 0.45, 4, gold("btn", "#9a7440", 0.35), x=0.004)
    line = lambda phi: np.interp(
        phi,
        [0, 25, 50, 72, 88, 105, 130, 180],
        [0.060, 0.058, 0.044, 0.014, 0.006, 0.010, -0.03, -0.06],
    )

    def ln(q, phi):
        t = ss(ez + 0.03, ez + 0.08, q[2])
        return 0.018 + 0.046 * t

    def fl(q, n, p, t, phi):
        a = math.sin(q[0] * 140) * 0.8 + math.cos(q[1] * 120) * 0.6
        g = n * max(0, 1 - t * 2.2) * 0.7 + np.array(
            [
                0.60 + 0.55 * math.sin(a + t * 4),
                (-0.35 if q[1] < cy - 0.02 else 0.5),
                0.15 - 1.1 * t,
            ]
        )
        return g / np.linalg.norm(g)

    short_hair(M, line, ln, fl, 32000, "#0b0604", (0.004, 10), 0.0024, lay=(0.006, 0.022), seed=12)
    beard(M, 4200, 0.0028, "#19100b")
    # glasses
    fm = mat("frame", Base_Color=hexc("#15100c"), Roughness=0.16, Coat_Weight=1.0)[0]
    gl = bpy.data.materials.new("lens")
    gl.use_nodes = True
    t = gl.node_tree
    t.nodes.clear()
    a = t.nodes.new("ShaderNodeBsdfTransparent")
    b = t.nodes.new("ShaderNodeBsdfGlossy")
    b.inputs["Roughness"].default_value = 0
    fr = t.nodes.new("ShaderNodeFresnel")
    fr.inputs[0].default_value = 1.35
    mx = t.nodes.new("ShaderNodeMixShader")
    ou = t.nodes.new("ShaderNodeOutputMaterial")
    t.links.new(fr.outputs[0], mx.inputs[0])
    t.links.new(a.outputs[0], mx.inputs[1])
    t.links.new(b.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], ou.inputs[0])
    # sit on the nose, follow the head
    E_ = [
        (P[group_verts(f"helper-{s}-eye")].min(0) + P[group_verts(f"helper-{s}-eye")].max(0)) / 2
        for s in "lr"
    ]
    mid = (E_[0] + E_[1]) / 2
    xx = E_[0] - E_[1]
    xx /= np.linalg.norm(xx)
    up = P[group_verts("helper-hair")]
    up = np.array([0, 0, 1.0]) - xx * xx[2]
    up /= np.linalg.norm(up)
    fw = np.cross(xx, up)
    fw = -fw if fw[1] > 0 else fw
    pl = mid + fw * 0.033 + up * -0.003
    ths = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    for s in (1, -1):
        cc = pl + xx * s * (L["ex"] + 0.0025)
        sq = lambda a: np.sign(math.cos(a)) * abs(math.cos(a)) ** 0.82
        sz = lambda a: np.sign(math.sin(a)) * abs(math.sin(a)) ** 0.82
        pts = np.array([cc + xx * sq(a) * 0.0245 + up * sz(a) * 0.0205 for a in ths])
        tube(pts, 0.0017, fm, True)
        m_, _ = mesh("lens", np.r_[pts, [cc]], [(i, (i + 1) % 72, 72) for i in range(72)], mat=gl)
        hinge = cc + xx * s * 0.0245 + up * 0.007
        ear = np.array([s * (L["hw"] + 0.004), cy + 0.012, 0])
        ear = hinge - fw * 0.095 + xx * s * (0.004)
        tube(
            np.array(
                [hinge, hinge - fw * 0.03 + xx * s * 0.003, ear, ear - fw * 0.02 - up * 0.015]
            ),
            0.0015,
            fm,
        )
    tube(
        np.array(
            [
                pl + xx * 0.0065 * k + up * (0.006 + 0.003 * (1 - k * k))
                for k in np.linspace(-1, 1, 9)
            ]
        ),
        0.0015,
        fm,
    )


DRESS = {"kavya": kavya, "vikram": vikram, "arjun": arjun}
