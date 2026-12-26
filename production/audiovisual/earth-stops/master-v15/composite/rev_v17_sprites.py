#!/usr/bin/env python3
"""V17 (review finding D03): lit, modelled objects for the flat diagram shots (6, 9 and the panel of 54) in place of the flat cut-out
glyphs.  Schematic props only: a block, a car, a boulder, a plain figure and a bus.  Nothing here is a photograph, a picture of a real
thing or an AI-made picture: each is a model built from primitives in this file and rendered by Blender (bpy) Cycles on the CPU.

Each sprite keeps the canvas and the ink extents of the flat layer it replaces (docs/media-studio/render/vector/rollout.py), so every
position, cue and motion of the accepted shots is unchanged.  Rendered at 3x the canvas, transparent film, no ground and no shadow
(the shots draw their own contact shadow).  Maker's state: nothing here accepts a picture.

    python -B rev_v17_sprites.py OUTDIR [--samples 96]          (needs bpy)
"""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

SS = 3
# name -> (canvas width, canvas height) of the flat layer replaced: cube_layer(120,120,70), car_layer, boulder_layer, person_layer, bus_layer(1)
CANVAS = {"block": (160, 150), "car": (254, 132), "boulder": (170, 140), "person": (80, 200), "bus": (420, 170)}
ELEV = {"block": 16.0, "car": 7.0, "boulder": 8.0, "person": 5.0, "bus": 4.0}


def lin(hexs):
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(hexs[i:i + 2], 16) / 255.0) for i in (1, 3, 5)) + (1.0,)


def material(name, hexs, rough=0.5, metal=0.0, coat=0.0, emit=None, emit_k=0.0, bump=0.0, vary=0.0, vary_scale=4.0, spec=0.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(hexs)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = lin(emit)
        b.inputs["Emission Strength"].default_value = emit_k
    if vary > 0 or bump > 0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = vary_scale
        nz.inputs["Detail"].default_value = 8.0
        nz.inputs["Roughness"].default_value = 0.62
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        if vary > 0:
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.3, 0.7
            mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0 - vary, 1.0 + vary
            nt.links.new(nz.outputs["Fac"], mr.inputs["Value"])
            mul = nt.nodes.new("ShaderNodeVectorMath")
            mul.operation = "SCALE"
            mul.inputs[0].default_value = lin(hexs)[:3]
            nt.links.new(mr.outputs["Result"], mul.inputs["Scale"])
            nt.links.new(mul.outputs["Vector"], b.inputs["Base Color"])
        if bump > 0:
            bp = nt.nodes.new("ShaderNodeBump")
            bp.inputs["Strength"].default_value = bump
            bp.inputs["Distance"].default_value = 0.06
            nt.links.new(nz.outputs["Fac"], bp.inputs["Height"])
            nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def add(obj, mat, bevel=0.0, seg=4, smooth=True):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    if bevel > 0:
        md = obj.modifiers.new("bevel", "BEVEL")
        md.width, md.segments, md.limit_method = bevel, seg, "ANGLE"
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
        if hasattr(obj.data, "set_sharp_from_angle"):
            obj.data.set_sharp_from_angle(angle=math.radians(42))
    return obj


class Canvas:
    """Pixel coordinates of the flat layer: x right, y down; depth d (px) toward the back. 1 Blender unit = 100 px."""

    def __init__(self, w, h):
        self.w, self.h = w, h

    def p(self, x, y, d=0.0):
        return Vector(((x - self.w / 2) / 100.0, d / 100.0, (self.h / 2 - y) / 100.0))

    def box(self, x0, y0, x1, y1, d0, d1, mat, bevel=4.0, seg=4):
        c = self.p((x0 + x1) / 2, (y0 + y1) / 2, (d0 + d1) / 2)
        bpy.ops.mesh.primitive_cube_add(size=1, location=c)
        o = bpy.context.object
        o.scale = ((x1 - x0) / 100.0, (d1 - d0) / 100.0, (y1 - y0) / 100.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return add(o, mat, bevel / 100.0, seg)

    def prism(self, pts, d0, d1, mat, bevel=4.0, seg=4):
        """The side profile `pts` [(x, y)] extruded from depth d0 to d1."""
        n = len(pts)
        verts = [self.p(x, y, d0) for x, y in pts] + [self.p(x, y, d1) for x, y in pts]
        faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
        faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        me = bpy.data.meshes.new("prism")
        me.from_pydata(verts, [], faces)
        me.update()
        o = bpy.data.objects.new("prism", me)
        bpy.context.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        return add(o, mat, bevel / 100.0, seg)

    def cyl(self, x, y, r, d0, d1, mat, bevel=3.0, verts=72):
        """A disc facing the viewer (axis along depth)."""
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r / 100.0, depth=(d1 - d0) / 100.0, location=self.p(x, y, (d0 + d1) / 2),
                                            rotation=(math.pi / 2, 0, 0))
        return add(bpy.context.object, mat, bevel / 100.0, 3)

    def torus(self, x, y, R, r, d, mat):
        bpy.ops.mesh.primitive_torus_add(major_radius=R / 100.0, minor_radius=r / 100.0, major_segments=72, minor_segments=24,
                                         location=self.p(x, y, d), rotation=(math.pi / 2, 0, 0))
        return add(bpy.context.object, mat)

    def sphere(self, x, y, d, rx, ry, rd, mat):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=self.p(x, y, d))
        o = bpy.context.object
        o.scale = (rx / 100.0, rd / 100.0, ry / 100.0)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return add(o, mat)

    def capsule(self, a, b, ra, rb, mat):
        """A tapered limb from a=(x, y, d) to b."""
        pa, pb = self.p(*a), self.p(*b)
        v = pb - pa
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=ra / 100.0, radius2=rb / 100.0, depth=v.length, location=pa + v / 2)
        o = bpy.context.object
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(v.normalized())
        add(o, mat)
        for p, r in ((a, ra), (b, rb)):
            self.sphere(p[0], p[1], p[2], r, r, r, mat)
        return o


def wheel(cv, x, y, r, d, tyre, rim, hub):
    cv.torus(x, y, r * 0.73, r * 0.27, d, tyre)
    cv.cyl(x, y, r * 0.60, d - r * 0.16, d + r * 0.30, rim, bevel=2.0)
    cv.torus(x, y, r * 0.47, r * 0.055, d - r * 0.18, hub)
    cv.cyl(x, y, r * 0.16, d - r * 0.28, d, hub, bevel=2.0)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        cv.capsule((x, y, d - r * 0.19), (x + 0.43 * r * math.cos(a), y - 0.43 * r * math.sin(a), d - r * 0.19), r * 0.065, r * 0.05, hub)


def common():
    return {"tyre": material("tyre", "#14171B", 0.72, bump=0.2, vary_scale=30), "rim": material("rim", "#5C6673", 0.42, 0.85),
            "hub": material("hub", "#B9C3CF", 0.28, 0.95), "glass": material("glass", "#142840", 0.05, 0.0, coat=0.35, spec=0.6),
            "dark": material("dark", "#10151B", 0.6)}


def build_block():
    cv = Canvas(*CANVAS["block"])
    steel = material("block", "#97A3B4", 0.36, 0.55, vary=0.10, vary_scale=2.4, bump=0.06)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.object
    o.scale = (1.20, 0.74, 1.18)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    add(o, steel, 0.075, 5)
    o.rotation_euler = (0, 0, math.radians(-30))          # turned so that the right face shows, as the flat block did
    return cv


def build_car():
    cv = Canvas(*CANVAS["car"])
    m = common()
    paint = material("paint", "#8FA3BC", 0.26, 0.65, coat=1.0)
    trim = material("trim", "#2A313B", 0.45, 0.3)
    # body: one side profile, heading east (right): boot, shoulder, bonnet, nose
    cv.prism([(4, 56), (10, 46), (44, 42), (196, 42), (232, 50), (247, 60), (249, 80), (242, 94), (226, 96), (216, 76), (190, 66), (164, 76), (154, 96),
              (100, 96), (90, 76), (64, 66), (38, 76), (28, 96), (10, 94), (3, 80)], 0, 98, paint, bevel=9, seg=6)
    cv.box(20, 74, 236, 93, 22, 90, m["dark"], bevel=3)
    # cabin
    cv.prism([(46, 46), (68, 10), (82, 2), (150, 2), (168, 9), (198, 46)], 9, 89, paint, bevel=7, seg=6)
    cv.prism([(62, 42), (78, 14), (86, 9), (117, 9), (117, 42)], 6.5, 12, m["glass"], bevel=2.5, seg=3)
    cv.prism([(125, 9), (149, 9), (162, 14), (183, 42), (125, 42)], 6.5, 12, m["glass"], bevel=2.5, seg=3)
    cv.box(101, 50, 114, 55, -2.5, 2, trim, bevel=2)
    cv.box(168, 50, 181, 55, -2.5, 2, trim, bevel=2)
    cv.box(121, 46, 123.2, 90, -0.8, 1.5, trim, bevel=0.6, seg=2)
    cv.box(58, 80, 194, 85, -1.5, 3, trim, bevel=1.5, seg=2)
    cv.box(235, 58, 250, 68, 8, 90, material("lamp", "#FFF0C8", 0.2, emit="#FFE9B0", emit_k=1.1), bevel=3)
    cv.box(2, 58, 10, 68, 8, 90, material("tail", "#B0362C", 0.3, emit="#C2382C", emit_k=1.1), bevel=2)
    for x in (64, 190):
        wheel(cv, x, 98, 30, -1.0, m["tyre"], m["rim"], m["hub"])
        cv.torus(x, 98, 22, 8, 92, m["tyre"])
    return cv


def build_boulder():
    cv = Canvas(*CANVAS["boulder"])
    rock = material("rock", "#8B7D6D", 0.93, vary=0.34, vary_scale=2.6, bump=0.85, spec=0.25)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=1.0, location=(0, 0, 0))
    o = bpy.context.object
    random.seed(17)
    for v in o.data.vertices:
        p = v.co.copy()
        big = noise.fractal(p * 1.15 + Vector((3.1, 1.7, 5.2)), 0.9, 2.1, 3)
        fine = noise.fractal(p * 3.6 + Vector((9.0, 2.0, 4.0)), 0.8, 2.0, 5)
        v.co = p * (1.0 + 0.17 * big + 0.045 * fine)
        if v.co.z < -0.74:                      # it rests on a flat foot
            v.co.z = -0.74 + (v.co.z + 0.74) * 0.18
    o.data.update()
    xs = [v.co.x for v in o.data.vertices]
    zs = [v.co.z for v in o.data.vertices]
    sx, sz = 1.62 / (max(xs) - min(xs)), 1.32 / (max(zs) - min(zs))
    cx, cz = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2
    for v in o.data.vertices:
        v.co.x, v.co.z, v.co.y = (v.co.x - cx) * sx, (v.co.z - cz) * sz, v.co.y * 0.62
    add(o, rock, smooth=False)
    return cv


def build_person():
    cv = Canvas(*CANVAS["person"])
    skin = material("skin", "#C9A98C", 0.55, vary=0.04)
    jacket = material("jacket", "#4C80AE", 0.72, vary=0.08, vary_scale=9, bump=0.15, spec=0.3)
    trousers = material("trousers", "#384456", 0.8, vary=0.08, vary_scale=9, bump=0.15, spec=0.3)
    shoe = material("shoe", "#1A1D22", 0.45)
    hair = material("hair", "#2B2119", 0.6, vary=0.25, vary_scale=14, bump=0.4)
    cv.sphere(40, 23, 0, 15.5, 18.5, 16, skin)
    cv.sphere(39, 16, 2, 17, 14.5, 17.5, hair)
    cv.capsule((40, 38, 0), (40, 48, 0), 7.5, 8.0, skin)
    cv.capsule((40, 62, 0), (40, 100, 0), 19, 15.5, jacket)
    cv.sphere(40, 60, 0, 25, 18, 16, jacket)
    cv.capsule((40, 100, 0), (40, 112, 0), 15.5, 17, trousers)
    for side, x in ((-1, 31), (1, 49)):
        cv.capsule((40 + side * 19, 58, 0), (40 + side * 25.5, 88, -1), 8.5, 6.5, jacket)
        cv.capsule((40 + side * 25.5, 88, -1), (40 + side * 27, 116, -4), 6.5, 4.8, jacket)
        cv.sphere(40 + side * 27.5, 123, -5, 5.4, 7.0, 4.6, skin)
        cv.capsule((x, 114, 0), (x + side * 1.0, 150, -2), 10.0, 7.6, trousers)
        cv.capsule((x + side * 1.0, 150, -2), (x + side * 1.6, 186, 0), 7.6, 5.6, trousers)
        cv.sphere(x + side * 2.0, 191.5, -4, 8.6, 5.0, 14, shoe)
    return cv


def build_bus():
    cv = Canvas(*CANVAS["bus"])
    m = common()
    paint = material("buspaint", "#C39A3C", 0.3, 0.35, coat=1.0)
    stripe = material("stripe", "#6F571F", 0.45, 0.3)
    cv.prism([(2, 118), (0, 32), (6, 15), (24, 10), (392, 10), (408, 17), (418, 34), (420, 118), (414, 128), (370, 128), (362, 102), (332, 92),
              (302, 102), (294, 128), (120, 128), (112, 102), (82, 92), (52, 102), (44, 128), (8, 128)], 0, 96, paint, bevel=7, seg=6)
    cv.box(16, 108, 404, 126, 24, 90, m["dark"], bevel=3)
    for j in range(5):
        x0, x1 = 24 + 76 * j, 84 + 76 * j
        cv.box(x0 - 3.5, 22.5, x1 + 3.5, 77.5, -1.6, 3, m["dark"], bevel=6, seg=4)
        cv.box(x0, 26, x1, 74, -3.2, 2, m["glass"], bevel=5, seg=4)
    cv.box(3, 88, 417, 96, -1.8, 3, stripe, bevel=2, seg=2)
    cv.box(410, 100, 421, 112, 4, 90, material("lamp", "#FFF0C8", 0.2, emit="#FFE9B0", emit_k=1.0), bevel=3)
    cv.box(-1, 100, 8, 112, 4, 90, material("tail", "#B0362C", 0.3, emit="#C2382C", emit_k=1.0), bevel=2)
    for x in (82, 332):
        wheel(cv, x, 130, 32, -1.0, m["tyre"], m["rim"], m["hub"])
    return cv


BUILD = {"block": build_block, "car": build_car, "boulder": build_boulder, "person": build_person, "bus": build_bus}


def lights_and_camera(cv, name, samples):
    sc = bpy.context.scene
    elev = math.radians(ELEV[name])
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    cam.ortho_scale = max(cv.w, cv.h) / 100.0
    co = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(co)
    co.location = (0, -20 * math.cos(elev), 20 * math.sin(elev))
    co.rotation_euler = (math.pi / 2 - elev, 0, 0)
    sc.camera = co

    def sun(energy, colour, toward, angle):
        li = bpy.data.lights.new("sun", "SUN")
        li.energy, li.color, li.angle = energy, colour, math.radians(angle)
        o = bpy.data.objects.new("sun", li)
        sc.collection.objects.link(o)
        d = -Vector(toward).normalized()          # `toward` points from the object to the light
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(d)
    sun(3.6, (1.0, 0.93, 0.84), (-0.62, -0.55, 0.62), 9)          # key: warm, upper left, as on the globes
    sun(3.0, (0.36, 0.58, 1.0), (0.78, 0.45, 0.35), 6)            # rim: the blue of the planet's limb, from the right and behind
    sun(0.55, (0.55, 0.66, 0.9), (0.25, -0.9, -0.15), 40)         # soft fill
    al = bpy.data.lights.new("soft", "AREA")                        # a broad soft box above and in front: a graded highlight on glass and paint
    al.energy, al.color, al.size = 28.0 * (cv.w / 254.0) ** 2, (0.86, 0.91, 1.0), 1.4 * cv.w / 254.0
    ao = bpy.data.objects.new("soft", al)
    sc.collection.objects.link(ao)
    ao.location = (-0.45 * cv.w / 100.0, -2.0, 1.6)
    ao.rotation_mode = "QUATERNION"
    ao.rotation_quaternion = Vector((0, 0, -1)).rotation_difference(-Vector(ao.location).normalized())
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -1.0, 1.0
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.30, (0.030, 0.022, 0.016, 1)
    els[1].position, els[1].color = 0.52, (0.16, 0.30, 0.55, 1)
    e2 = ramp.color_ramp.elements.new(0.95)
    e2.color = (0.02, 0.04, 0.09, 1)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.9
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.seed = 17
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = cv.w * SS, cv.h * SS
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.render.dither_intensity = 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rec_path = a.out / "sprites.record.json"
    rec = json.loads(rec_path.read_text()) if rec_path.exists() else {"schema": "earth-stops.sprites-v17/1",
                                                                      "state": "maker's state, not accepted", "sprites": {}}
    rec.update({"bpy": bpy.app.version_string, "samples": a.samples, "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "note": "schematic props modelled from primitives in the script; not photographs and not AI-made"})
    for name in a.only or BUILD:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        cv = BUILD[name]()
        lights_and_camera(cv, name, a.samples)
        p = a.out / f"{name}.png"
        bpy.context.scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        rec["sprites"][name] = {"file": p.name, "canvas": list(CANVAS[name]), "scale": SS, "elevation_deg": ELEV[name],
                                "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    rec_path.write_text(json.dumps(rec, indent=1) + "\n")


if __name__ == "__main__":
    main()
