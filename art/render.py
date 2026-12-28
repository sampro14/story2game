import os
import subprocess
import sys
import time

from paths import OUT

NEED = {
    ("kavya", "warm"): "happy hurt nervous neutral teasing",
    ("kavya", "day"): "determined nervous neutral sad shocked suspicious teasing",
    (
        "vikram",
        "warm",
    ): "determined happy hurt nervous neutral pained sad shocked suspicious teasing warm",
    ("arjun", "night"): "angry determined neutral pained sad shocked suspicious teasing",
    ("arjun", "warm"): "neutral teasing",
}
if sys.argv[1] == "all":
    J = [
        ("bg", n)
        for n in "kavya_room lawn corridor terrace stage courtyard garage arjun_room mandap".split()
    ]
    C = [("char", c, e, l) for (c, l), es in NEED.items() for e in es.split()]
    C.sort(key=lambda j: j[2] != "neutral")
    J = C[:5] + J + C[5:]
    for j in J:
        out = (
            f"{OUT}/bg/{j[1]}.png" if j[0] == "bg" else f"{OUT}/char/{j[1]}_{j[2]}_{j[3]}_blink.png"
        )
        if os.path.exists(out) and os.path.getmtime(out) > float(os.environ.get("SINCE", 0)):
            continue
        t = time.time()
        r = subprocess.run([sys.executable, __file__, *j], capture_output=True, text=True)
        print(
            j, round(time.time() - t), "ok" if os.path.exists(out) else r.stderr[-600:], flush=True
        )
elif sys.argv[1] == "bg":
    from sets import *

    n = sys.argv[2]
    render(n, f"{OUT}/bg/{n}.png", 810, 40)
    S = bpy.context.scene
    S.camera.data.dof.use_dof = False
    for o in list(D.objects):
        if any(m and m.name.startswith("haze") for m in getattr(o.data, "materials", []) or []):
            D.objects.remove(o)
    # depth pass: every surface becomes its own distance, encoded as brightness
    m = D.materials.new("dep")
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    c = N(t, "ShaderNodeCameraData")
    q = N(t, "ShaderNodeMath", operation="DIVIDE")
    q.inputs[0].default_value = 2.2
    t.links.new(c.outputs["View Z Depth"], q.inputs[1])
    e = N(t, "ShaderNodeEmission")
    t.links.new(q.outputs[0], e.inputs[0])
    o = N(t, "ShaderNodeOutputMaterial")
    t.links.new(e.outputs[0], o.inputs[0])
    S.view_layers[0].material_override = m
    w = S.world.node_tree
    w.nodes["Background"].inputs[1].default_value = 0
    S.cycles.samples = 4
    S.cycles.use_denoising = False
    S.render.resolution_x = 405
    S.render.resolution_y = 720
    S.view_settings.view_transform = "Raw"
    S.view_settings.look = "None"
    S.view_settings.exposure = 0
    S.render.image_settings.color_mode = "BW"
    S.render.filepath = f"{OUT}/bg/{n}_depth.png"
    bpy.ops.render.render(write_still=True)
else:
    from studio import *

    _, ch, emo, kind = sys.argv[1:]
    base_ = f"{OUT}/char/{ch}_{emo}_{kind}"
    for bl in (False, True):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        M = build(ch, emo, blink=bl)
        DRESS[ch](M)
        rig(kind)
        w = 660
        h = int(w * 1.35)
        cam = camera((w, h), z=M["L"]["ez"] - 0.075, d=1.42)
        if bl:
            from bpy_extras.object_utils import world_to_camera_view as wv

            bpy.context.view_layer.update()
            P = M["P"]
            pts = [
                wv(bpy.context.scene, cam, Vector(p))
                for s in "lr"
                for p in P[group_verts(f"helper-{s}-eye")]
            ]
            r = bpy.context.scene.render
            r.use_border = True
            r.use_crop_to_border = False
            r.border_min_x = min(p.x for p in pts) - 0.045
            r.border_max_x = max(p.x for p in pts) + 0.045
            r.border_min_y = min(p.y for p in pts) - 0.025
            r.border_max_y = max(p.y for p in pts) + 0.03
        go(base_ + ("_blink" if bl else "") + ".png", int(os.environ.get("SPP", 36)))
