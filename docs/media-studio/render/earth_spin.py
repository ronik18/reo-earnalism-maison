"""Shot A: procedural Earth spinning down to a stop. Blender (bpy module), Cycles CPU.
Usage: python earth_spin.py [out_dir]   (frames are written as PNG; encode with ffmpeg, see README)
Planet is PROCEDURAL (noise continents) - not a real map, no external texture used."""
import sys, math, time
import bpy
from mathutils import Vector

# ---- parameters ----
RES_X, RES_Y = 1280, 720   # 1080p measured at ~4x the cost; see README
FPS = 24
DURATION_S = 6.0
STEADY_S = 2.0            # seconds at constant rate before braking
SPIN_DEG_PER_S = 60.0     # visibly steady rate (compressed for the shot; real Earth is 15 deg/h)
SAMPLES = 16
OUT_DIR = sys.argv[-1] if len(sys.argv) > 1 and not sys.argv[-1].endswith(".py") else "/tmp/earth_frames"
# --------------------

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 2
sc.render.resolution_x, sc.render.resolution_y = RES_X, RES_Y
sc.render.resolution_percentage = 100
sc.render.fps = FPS
n_frames = int(round(DURATION_S * FPS))
sc.frame_start, sc.frame_end = 1, n_frames
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = OUT_DIR.rstrip('/') + '/f_'
sc.view_settings.view_transform = 'Standard'

def mat_nodes(m):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return nt, nt.nodes, nt.links

# World: black with sparse stars
w = bpy.data.worlds.new("W"); sc.world = w
nt, N, L = mat_nodes(w)
out = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground")
tc = N.new("ShaderNodeTexCoord"); noise = N.new("ShaderNodeTexNoise")
noise.inputs['Scale'].default_value = 900; noise.inputs['Detail'].default_value = 0
ramp = N.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.86; ramp.color_ramp.elements[1].position = 0.885
bg.inputs['Strength'].default_value = 1.6
L.new(tc.outputs['Generated'], noise.inputs['Vector'])
L.new(noise.outputs['Fac'], ramp.inputs['Fac'])
L.new(ramp.outputs['Color'], bg.inputs['Color'])
L.new(bg.outputs['Background'], out.inputs['Surface'])

# Planet
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=128, ring_count=64)
earth = bpy.context.object; earth.name = "Earth"
bpy.ops.object.shade_smooth()
m = bpy.data.materials.new("EarthMat"); earth.data.materials.append(m)
nt, N, L = mat_nodes(m)
out = N.new("ShaderNodeOutputMaterial")
tc = N.new("ShaderNodeTexCoord")  # Object coords => pattern rotates with the planet
land = N.new("ShaderNodeTexNoise"); land.inputs['Scale'].default_value = 1.6
land.inputs['Detail'].default_value = 8; land.inputs['Roughness'].default_value = 0.55
lr = N.new("ShaderNodeValToRGB")
lr.color_ramp.elements[0].position = 0.50; lr.color_ramp.elements[1].position = 0.515
lr.color_ramp.elements[0].color = (0, 0, 0, 1); lr.color_ramp.elements[1].color = (1, 1, 1, 1)
# land colour: green->brown by a second noise, ice caps by |z|
col = N.new("ShaderNodeTexNoise"); col.inputs['Scale'].default_value = 4; col.inputs['Detail'].default_value = 4
cr = N.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].color = (0.08, 0.25, 0.06, 1); cr.color_ramp.elements[1].color = (0.45, 0.35, 0.18, 1)
sep = N.new("ShaderNodeSeparateXYZ")
ab = N.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'
ice = N.new("ShaderNodeMath"); ice.operation = 'SMOOTH_MIN'
ice_r = N.new("ShaderNodeMapRange"); ice_r.inputs['From Min'].default_value = 0.82; ice_r.inputs['From Max'].default_value = 0.92
ocean = N.new("ShaderNodeRGB"); ocean.outputs[0].default_value = (0.01, 0.06, 0.25, 1)
mix1 = N.new("ShaderNodeMix"); mix1.data_type = 'RGBA'          # ocean/land
mix2 = N.new("ShaderNodeMix"); mix2.data_type = 'RGBA'          # + ice
white = N.new("ShaderNodeRGB"); white.outputs[0].default_value = (0.9, 0.93, 0.97, 1)
cl = N.new("ShaderNodeTexNoise"); cl.inputs['Scale'].default_value = 3.2; cl.inputs['Detail'].default_value = 6
cl_r = N.new("ShaderNodeMapRange"); cl_r.inputs['From Min'].default_value = 0.52; cl_r.inputs['From Max'].default_value = 0.68
mix3 = N.new("ShaderNodeMix"); mix3.data_type = 'RGBA'          # + cloud
bsdf = N.new("ShaderNodeBsdfPrincipled"); bsdf.inputs['Roughness'].default_value = 0.6
L.new(tc.outputs['Object'], land.inputs['Vector']); L.new(tc.outputs['Object'], col.inputs['Vector'])
L.new(tc.outputs['Object'], cl.inputs['Vector']); L.new(tc.outputs['Object'], sep.inputs['Vector'])
L.new(land.outputs['Fac'], lr.inputs['Fac']); L.new(col.outputs['Fac'], cr.inputs['Fac'])
L.new(ocean.outputs[0], mix1.inputs['A']); L.new(cr.outputs['Color'], mix1.inputs['B']); L.new(lr.outputs['Color'], mix1.inputs['Factor'])
L.new(sep.outputs['Z'], ab.inputs[0]); L.new(ab.outputs[0], ice_r.inputs['Value'])
L.new(mix1.outputs['Result'], mix2.inputs['A']); L.new(white.outputs[0], mix2.inputs['B']); L.new(ice_r.outputs['Result'], mix2.inputs['Factor'])
L.new(cl.outputs['Fac'], cl_r.inputs['Value'])
L.new(mix2.outputs['Result'], mix3.inputs['A']); L.new(white.outputs[0], mix3.inputs['B']); L.new(cl_r.outputs['Result'], mix3.inputs['Factor'])
L.new(mix3.outputs['Result'], bsdf.inputs['Base Color']); L.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

# Atmosphere rim: slightly larger sphere, Fresnel-weighted emission, transparent elsewhere
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.025, segments=96, ring_count=48)
atm = bpy.context.object; atm.name = "Atmosphere"; bpy.ops.object.shade_smooth()
am = bpy.data.materials.new("AtmMat"); atm.data.materials.append(am)
nt, N, L = mat_nodes(am)
out = N.new("ShaderNodeOutputMaterial"); lw = N.new("ShaderNodeLayerWeight"); lw.inputs['Blend'].default_value = 0.2
em = N.new("ShaderNodeEmission"); em.inputs['Color'].default_value = (0.25, 0.5, 1.0, 1); em.inputs['Strength'].default_value = 2.5
tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
pw = N.new("ShaderNodeMath"); pw.operation = 'POWER'; pw.inputs[1].default_value = 4.0
L.new(lw.outputs['Facing'], pw.inputs[0])
# Facing is ~0 where the surface faces the camera and ->1 at the limb, so it drives the rim directly
L.new(pw.outputs[0], mx.inputs['Fac'])
L.new(tr.outputs[0], mx.inputs[1]); L.new(em.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
atm.visible_shadow = False

# Light: sun from the right-front => terminator visible, night side dark
sun = bpy.data.lights.new("Sun", 'SUN'); sun.energy = 5.0
so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so)
so.location = (8, -3, 1.5)
so.rotation_euler = Vector((-so.location[0], -so.location[1], -so.location[2])).to_track_quat('-Z', 'Y').to_euler()
# Camera
cam = bpy.data.cameras.new("Cam"); cam.lens = 85
co = bpy.data.objects.new("Cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, -11.0, 1.2)
direction = (0 - co.location[0], 0 - co.location[1], 0 - co.location[2])
co.rotation_euler = Vector(direction).to_track_quat('-Z', 'Y').to_euler()

# Spin: constant w for STEADY_S, then linear deceleration to zero at DURATION_S
D = DURATION_S - STEADY_S
w0 = math.radians(SPIN_DEG_PER_S)
def angle(t):
    if t <= STEADY_S: return w0 * t
    u = t - STEADY_S
    return w0 * STEADY_S + w0 * (u - u * u / (2 * D))
earth.rotation_mode = 'ZYX'   # spin about the planet's own Z first, then tilt: axis stays fixed
earth.rotation_euler[0] = math.radians(23.4)  # axial tilt
for f in range(1, n_frames + 1):
    t = (f - 1) / FPS
    earth.rotation_euler[2] = angle(t)
    earth.keyframe_insert('rotation_euler', index=2, frame=f)
# On the last frame the speed is ~0 already; hold the final angle for the last frames too
final = angle(DURATION_S)
if __name__ == "__main__":
    import os
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    dt = time.time() - t0
    print(f"RENDER_SECONDS {dt:.1f} frames {n_frames} sec_per_frame {dt/n_frames:.2f} final_angle_rad {final:.4f}")
