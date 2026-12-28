import sys
import time
from dress import *
from paths import HDRI


def rig(kind="warm"):
    W = bpy.data.worlds.new("w")
    bpy.context.scene.world = W
    W.use_nodes = True
    t = W.node_tree
    e = t.nodes.new("ShaderNodeTexEnvironment")
    env, st, ang = {
        "warm": ("lobby", 0.28, 1.2),
        "night": ("night", 0.5, 0.6),
        "day": ("park", 0.16, 2.2),
    }[kind]
    e.image = bpy.data.images.load(f"{HDRI}/{env}.exr")
    mp = t.nodes.new("ShaderNodeMapping")
    tc = t.nodes.new("ShaderNodeTexCoord")
    mp.inputs["Rotation"].default_value[2] = ang
    t.links.new(tc.outputs["Generated"], mp.inputs[0])
    t.links.new(mp.outputs[0], e.inputs[0])
    t.links.new(e.outputs[0], t.nodes["Background"].inputs[0])
    t.nodes["Background"].inputs[1].default_value = st

    def area(loc, size, power, col, tgt=(0, -0.05, 0.62)):
        l = bpy.data.lights.new("a", "AREA")
        l.size = size
        l.energy = power
        l.color = col
        o = bpy.data.objects.new("a", l)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o

    C = {
        "warm": ((1, 0.88, 0.74), (1, 0.62, 0.32), (1, 0.42, 0.40)),
        "night": ((1, 0.87, 0.74), (0.38, 0.56, 1), (1, 0.62, 0.34)),
        "day": ((1, 0.96, 0.90), (1, 0.86, 0.58), (1, 0.90, 0.70)),
    }[kind]
    k = {"warm": 1, "night": 0.95, "day": 1.5}[kind]
    area((0.80, -0.95, 1.25), 0.42, 17 * k, C[0])
    area((-0.75, 0.60, 1.15), 0.32, 20 * k, C[1])
    area((0.80, 0.55, 1.05), 0.28, 13 * k, C[2])
    area((-1.1, -0.9, 0.55), 1.3, 1.7 * k, C[0])


def camera(res, lens=85, z=0.60, d=1.75):
    c = bpy.data.cameras.new("c")
    c.lens = lens
    c.sensor_fit = "VERTICAL"
    c.sensor_height = 36
    o = bpy.data.objects.new("c", c)
    bpy.context.collection.objects.link(o)
    o.location = (0, -d, z + 0.03)
    o.rotation_euler = (Vector((0, 0, z)) - o.location).to_track_quat("-Z", "Y").to_euler()
    s = bpy.context.scene
    s.camera = o
    s.render.resolution_x, s.render.resolution_y = res
    return o


def go(out, spp, transparent=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = spp
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.03
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.cycles.max_bounces = 8
    s.cycles.transparent_max_bounces = 16
    s.cycles.sample_clamp_indirect = 4
    s.render.film_transparent = transparent
    s.view_settings.view_transform = "AgX"
    s.view_settings.exposure = 0.55
    s.view_settings.look = "AgX - Medium High Contrast"
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.filepath = out
    s.render.threads_mode = "AUTO"
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    ch, emo, kind, out, w, spp = sys.argv[1:7]
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = build(ch, emo)
    DRESS[ch](M)
    print("built", round(time.time() - t, 1))
    rig(kind)
    w = int(w)
    camera((w, int(w * 1.35)), z=M["L"]["ez"] - 0.075, d=1.42)
    go(out, int(spp))
    print("rendered", round(time.time() - t, 1))
