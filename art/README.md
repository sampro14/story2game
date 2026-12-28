# 3D art

The cast and the nine locations of *Pay by Friday*, built and path-traced by code. There are no `.blend` files:
every mesh, material and light is made by the Python in this folder.

| File | Job |
| --- | --- |
| `human.py` | Loads the base human, applies face shapes, expressions and poses |
| `cast.py` | The three characters: faces, skin, eyes, hair, twelve expressions |
| `dress.py` | Clothes, jewellery, hairstyles, beard, glasses |
| `kit.py` | Set-building kit: arches, garlands, string lights, brass, fabric, fire |
| `sets.py` | The nine locations |
| `studio.py` | Character lighting: warm interior, moonlight, daylight |
| `render.py` | Renders everything, plus depth maps and closed-eye frames |
| `pack.py` | Adds bloom, converts to WebP and writes `stage.json` |

## Rebuild

Needs Python 3.13, git, npm and about 2 GB of disk. No GPU needed: about an hour on two CPU cores.

```bash
pip install bpy pillow numpy
python art/fetch.py
python art/render.py all
python art/pack.py examples/pay-by-friday
```

`render.py` skips files that already exist, so delete a render to redo it.

## How the browser uses it

`runtime/render3d.js` loads `stage.json` if a game has one. The WebGL shader moves the camera through each
location using its depth map, and characters are layered on top with their own parallax, blinks and breathing.
Browsers without WebGL 2 get the same art without the depth effect. Games without a `stage.json` use the 2D renderer.

This art is made for this one game. The pipeline does not generate it.

## Credits

All inputs are CC0: the base human and face shapes from [MakeHuman](https://github.com/makehumancommunity/makehuman)
and [MPFB](https://github.com/makehumancommunity/mpfb2), HDR environments from Poly Haven through
[@pmndrs/assets](https://github.com/pmndrs/assets), and the Toy Car and Antique Camera models from
[Khronos glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets).
Rendered with [Blender](https://www.blender.org).
