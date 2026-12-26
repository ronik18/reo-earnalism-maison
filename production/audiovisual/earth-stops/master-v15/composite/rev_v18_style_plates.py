#!/usr/bin/env python3
"""V18 (review finding D03): the ground of the two Newton's-law schematics (shots 6 and 9; its strip also in the panel of shot 54),
modelled from primitives and rendered by Blender Cycles: a road through rough ground at dusk, a low warm sun from the left, a far
ridge in haze and, for shot 6's sea cue, a water surface behind the road.  Schematic scenery: not a place, not a photograph, not
AI-made.  No texture file or downloaded model is used.

    python -B rev_v18_style_plates.py OUTDIR [--samples 64] [--scale 1.0] [--only land sea]      (needs bpy)

The plate is 1920 x 1100: horizon at row 550, the objects' floor line at row 720 (shot 6 uses rows 0-1080, shot 9 rows 20-1100)."""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

W, H = 1920, 1100
FOC = 1100.0                       # focal length in px
Z0 = 18.6                          # depth of the objects' floor line (m): the car's 254 px is about 4.3 m there
HOR_ROW, FLOOR_ROW = 550.0, 720.0
CAM_H = (FLOOR_ROW - HOR_ROW) * Z0 / FOC
SHORE_X = 640.0                    # screen x where the shot 6 sea begins at the floor line's depth
SUN_TOWARD = Vector((-0.80, 0.36, 0.30)).normalized()      # from the ground to the sun: left, a little behind the objects


def material(name, base, rough=0.8, spec=0.3, scale=1.0, vary=0.0, bump=0.0, bump_dist=0.05, base2=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    geo = nt.nodes.new("ShaderNodeNewGeometry")

    def tex(s, detail=10.0):
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = s
        nz.inputs["Detail"].default_value = detail
        nz.inputs["Roughness"].default_value = 0.66
        nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
        return nz
    if base2 is not None:
        big, fine = tex(scale * 0.11), tex(scale * 1.9)
        add_ = nt.nodes.new("ShaderNodeMath")
        add_.operation = "ADD"
        nt.links.new(big.outputs["Fac"], add_.inputs[0])
        nt.links.new(fine.outputs["Fac"], add_.inputs[1])
        ramp = nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value, ramp.inputs["From Max"].default_value = 0.82, 1.18
        ramp.clamp = True
        nt.links.new(add_.outputs["Value"], ramp.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = (*base, 1)
        mix.inputs["B"].default_value = (*base2, 1)
        nt.links.new(ramp.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    if bump > 0:
        nz = tex(scale * 2.4)
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = bump_dist
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mesh(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    return o


def smooth(a, b, x):
    k = min(1.0, max(0.0, (x - a) / (b - a)))
    return k * k * (3 - 2 * k)


def fbm(x, y, s, o=6):
    return noise.fractal(Vector((x * s, y * s, 1.7)), 0.75, 2.05, o)


def world_x(col, depth):
    return (col - W / 2) * depth / FOC


def height(x, y, sea):
    """Ground height at world (x, depth y): flat at the road, rough beside it, rising to low hills far away."""
    off = abs(y - Z0)
    rough = smooth(3.6, 9.0, off)
    z = rough * (0.34 * fbm(x, y, 0.16) + 0.09 * fbm(x + 40, y, 0.9))
    z += 0.035 * fbm(x, y, 2.3) * smooth(2.9, 3.6, off)
    z += smooth(55, 200, y) * 3.2 * max(0.0, fbm(x + 11, y - 7, 0.012) + 0.25)
    z -= 0.06 * smooth(3.0, 3.4, off) * (1 - smooth(3.6, 4.4, off))          # a shallow verge
    if sea and y > Z0 + 3.4:
        shore = world_x(SHORE_X, y) + 1.7 * fbm(x * 0.0 + 3, y, 0.09) + 0.45 * fbm(x, y, 0.55) + 2.0 * smooth(45, 0, y - Z0) - 1.0
        k = smooth(shore - 1.2, shore + 1.2, x) * smooth(Z0 + 3.4, Z0 + 5.2, y)
        z = z * (1 - k) - 1.3 * k
    return z


def terrain(sea, mat):
    """One grid in perspective rows: fine near the camera, coarse far away."""
    rows, ys, y = [], [], 4.0
    while y < 700.0:
        ys.append(y)
        y += max(0.09, y * 0.0085)
    nx = 760
    verts, faces = [], []
    for y in ys:
        half = y * (W / 2) / FOC * 1.25 + 6.0
        for i in range(nx + 1):
            x = -half + 2 * half * i / nx
            verts.append((x, y, height(x, y, sea)))
    for j in range(len(ys) - 1):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    mesh("ground", verts, faces, mat)


def road(mat, line):
    def strip(y0, y1, z, m, name, x0=-90.0, x1=90.0, n=600):
        v = [(x0 + (x1 - x0) * i / n, y, z) for i in range(n + 1) for y in (y0, y1)]
        f = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]
        mesh(name, v, f, m, smooth=False)
    strip(Z0 - 2.8, Z0 + 2.8, 0.012, mat, "road")
    strip(Z0 - 2.55, Z0 - 2.45, 0.016, line, "edge-near")
    strip(Z0 + 2.45, Z0 + 2.55, 0.016, line, "edge-far")
    for k in range(-14, 15):
        strip(Z0 + 1.05, Z0 + 1.17, 0.017, line, f"dash{k}", k * 4.2 - 1.1, k * 4.2 + 1.1, 1)


def rock_mesh(seed, mat):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        p = v.co.copy()
        v.co = p * (1.0 + 0.45 * noise.fractal(p * 1.3 + Vector((seed, seed * 2.0, 0)), 0.8, 2.1, 4))
        v.co.z *= 0.6
    me = bpy.data.meshes.new(f"rock{seed}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


def rocks(mat, sea):
    rng = random.Random(29)
    meshes = [rock_mesh(s, mat) for s in range(7)]
    placed = 0
    while placed < 2600:
        y = 4.5 + (rng.random() ** 1.7) * 90.0
        x = (rng.random() * 2 - 1) * (y * 0.95 + 3)
        if abs(y - Z0) < 3.05:
            continue
        z = height(x, y, sea)
        if z < -0.3:
            continue
        s = 0.025 + 0.16 * rng.random() ** 3.0
        if rng.random() < 0.012:
            s = 0.28 + 0.4 * rng.random()
            if abs(y - Z0) < 6.0:
                s *= 0.5
        if y < 10.0:
            s = min(s, 0.13)                       # no large stone close to the camera
        o = bpy.data.objects.new("r", rng.choice(meshes))
        o.location = (x, y, z + s * 0.25)
        o.scale = (s, s, s)
        o.rotation_euler = (0, 0, rng.random() * 6.3)
        bpy.context.collection.objects.link(o)
        placed += 1


def ridge(mat, depth, base, amp, s, seed):
    n = 900
    half = depth * (W / 2) / FOC * 1.3
    v = []
    for i in range(n + 1):
        x = -half + 2 * half * i / n
        h = base + amp * max(0.0, fbm(x + seed, seed, s, 7) * 0.9 + 0.35)
        v += [(x, depth, -2.0), (x, depth + 0.2 * h, h)]
    mesh(f"ridge{seed}", v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], mat, smooth=False)


def emission(name, colour):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*colour, 1)
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def water():
    m = material("water", (0.004, 0.022, 0.050), rough=0.14, spec=0.6)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mapv = nt.nodes.new("ShaderNodeMapping")
    mapv.inputs["Scale"].default_value = (0.55, 1.3, 1.0)
    nt.links.new(geo.outputs["Position"], mapv.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.9
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(mapv.outputs["Vector"], nz.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.55
    bp.inputs["Distance"].default_value = 0.35
    nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    v = [(-90, Z0 + 3.4, -0.22), (500, Z0 + 3.4, -0.22), (500, 700, -0.22), (-90, 700, -0.22)]
    mesh("water", v, [(0, 1, 2, 3)], m, smooth=False)


def sky():
    """Deep navy above, the globes' blue limb light at the horizon, a warmer glow toward the sun on the left."""
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.1, 0.6
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    cr = ramp.color_ramp.elements
    at = lambda z: (z + 0.1) / 0.7
    cr[0].position, cr[0].color = at(-0.05), (0.02, 0.030, 0.050, 1)
    cr[1].position, cr[1].color = at(0.004), (0.20, 0.42, 0.74, 1)
    for z, c in ((0.035, (0.085, 0.22, 0.47, 1)), (0.11, (0.018, 0.060, 0.165, 1)), (0.24, (0.0045, 0.014, 0.045, 1)),
                 (0.45, (0.0012, 0.0028, 0.0095, 1))):
        e = ramp.color_ramp.elements.new(at(z))
        e.color = c
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = Vector((-0.72, 0.69, 0.02)).normalized()
    nt.links.new(tc.outputs["Generated"], dot.inputs[0])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 14.0
    nt.links.new(dot.outputs["Value"], pw.inputs[0])
    low = nt.nodes.new("ShaderNodeMapRange")
    low.inputs["From Min"].default_value, low.inputs["From Max"].default_value = 0.16, 0.0
    low.inputs["To Min"].default_value, low.inputs["To Max"].default_value = 0.0, 1.0
    nt.links.new(sep.outputs["Z"], low.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(pw.outputs[0], mul.inputs[0])
    nt.links.new(low.outputs["Result"], mul.inputs[1])
    warm = nt.nodes.new("ShaderNodeVectorMath")
    warm.operation = "SCALE"
    warm.inputs[0].default_value = (0.36, 0.18, 0.07)
    nt.links.new(mul.outputs[0], warm.inputs["Scale"])
    tot = nt.nodes.new("ShaderNodeVectorMath")
    tot.operation = "ADD"
    nt.links.new(ramp.outputs["Color"], tot.inputs[0])
    nt.links.new(warm.outputs["Vector"], tot.inputs[1])
    nt.links.new(tot.outputs["Vector"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0


def build(sea, samples, scale):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    soil = material("soil", (0.105, 0.062, 0.035), 0.92, 0.15, bump=0.9, bump_dist=0.09, base2=(0.27, 0.175, 0.10))
    stone = material("stone", (0.11, 0.085, 0.062), 0.88, 0.2, scale=3.0, bump=0.7, base2=(0.26, 0.20, 0.145))
    asphalt = material("asphalt", (0.026, 0.028, 0.032), 0.62, 0.32, scale=1.6, bump=0.55, bump_dist=0.015, base2=(0.060, 0.060, 0.064))
    paint = material("line", (0.34, 0.31, 0.24), 0.7, 0.3, scale=4.0, base2=(0.16, 0.15, 0.13))
    terrain(sea, soil)
    road(asphalt, paint)
    rocks(stone, sea)
    ridge(emission("far", (0.040, 0.105, 0.235)), 640.0, 6.0, 30.0, 0.0065, 5)
    ridge(emission("mid", (0.014, 0.040, 0.098)), 330.0, 0.5, 11.0, 0.014, 17)
    if sea:
        water()
    sky()
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("cam")
    cam.sensor_width, cam.sensor_fit = 36.0, "HORIZONTAL"
    cam.lens = FOC * 36.0 / W
    cam.shift_y = (HOR_ROW - H / 2) / W
    cam.clip_end = 3000.0
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    co.location = (0, 0, CAM_H)
    co.rotation_euler = (math.pi / 2, 0, 0)
    sc.camera = co

    def sun(energy, colour, toward, angle):
        li = bpy.data.lights.new("sun", "SUN")
        li.energy, li.color, li.angle = energy, colour, math.radians(angle)
        o = bpy.data.objects.new("sun", li)
        sc.collection.objects.link(o)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(-Vector(toward).normalized())
    sun(4.6, (1.0, 0.74, 0.50), SUN_TOWARD, 1.2)                   # low warm sun from the left
    sun(0.75, (0.40, 0.60, 1.0), (0.45, -0.5, 0.75), 30)            # cool fill from the sky
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.seed = 18
    sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = int(round(scale * 100))
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.view_settings.view_transform = "Standard"
    sc.render.dither_intensity = 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--only", nargs="*", default=["land", "sea"])
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rec_path = a.out / "plates.record.json"
    rec = json.loads(rec_path.read_text()) if rec_path.exists() else {"schema": "earth-stops.plates-v18/1", "plates": {}}
    rec.update({"state": "maker's state, not accepted", "bpy": bpy.app.version_string, "samples": a.samples,
                "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "note": "schematic scenery modelled from primitives in the script; not a photograph, not a place, not AI-made"})
    for name in a.only:
        build(name == "sea", a.samples, a.scale)
        p = (a.out / f"stage-{name}.png").resolve()
        bpy.context.scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        rec["plates"][name] = {"file": p.name, "size": [W, H], "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    rec_path.write_text(json.dumps(rec, indent=1) + "\n")


if __name__ == "__main__":
    sys.exit(main())
