"""Shot A: Earth spinning down to a stop. Blender (bpy module), CPU, no generative model.

Usage:
  python earth_spin.py OUT_DIR [--map LAND.jpg] [--clouds CLOUDS.png] [--start-lon DEG]
                       [--frames FIRST LAST] [--samples N] [--engine CYCLES|<eevee id>]
                       [--res W H]
Frames are written as PNG; encode with ffmpeg (see README.md).

--map     equirectangular colour map (-180..+180 longitude left to right, north at the top).
          Without it the continents are procedural noise (fallback, not real geography).
--clouds  optional equirectangular cloud map (colour converted to greyscale = cloud cover; an alpha
          channel is NOT read). Without it
          the cloud shell uses procedural noise.
--start-lon  longitude (deg east) at the point of the globe facing the camera on frame 1.

Geometry (all real transforms, nothing is faked in the image):
  planet local +Z = north pole, local +X = longitude 0, local +Y = 90 deg east.
  Texture lookup is done from the object-space direction: u = atan2(y, x)/2pi + 0.5,
  v = asin(z)/pi + 0.5 (image row 0 is the south edge in Blender), so north is up and
  longitudes run left to right without mirroring.
  Spin = positive rotation about local +Z = counter-clockwise seen from above the north pole
  = west to east. The tilted axis is the planet's own Z, tilted 23.44 deg about the camera's
  view axis (world Y), so north stays at the top of the picture and leans toward the Sun.
Clouds: separate sphere slightly above the surface, own rotation curve. ILLUSTRATION that
  the air keeps moving when the ground stops. Not a simulation: no winds, no physics numbers.
"""
import sys, math, time, os, argparse
import bpy
from mathutils import Vector

# ---- parameters ----
RES_X, RES_Y = 1280, 720   # 1080p measured at ~3x the cost; see README
FPS = 24
DURATION_S = 6.0
STEADY_S = 2.0             # seconds at constant rate before braking
BRAKE_S = 2.0              # surface slows linearly (constant deceleration) to zero over this time
SPIN_DEG_PER_S = 60.0      # visibly steady rate (compressed for the shot; real Earth is 15 deg/h)
CLOUD_TAU_S = 2.0          # cloud shell: rate falls as exp(-t/tau) from the start of braking
AXIAL_TILT_DEG = 23.44
START_LON_DEG = -30.0      # longitude facing the camera on frame 1 (-30 = mid-Atlantic)
SAMPLES = 16
SUN_POS = (6.0, -8.0, 0.0)   # direction of the Sun from the planet (world), a lighting choice, not a date
CAM_POS = (0.0, -11.0, 0.0)  # camera on the equatorial plane of the scene, looking along +Y
CLOUD_RADIUS = 1.012
ATM_RADIUS = 1.025
ENGINE = 'CYCLES'
# --------------------

ap = argparse.ArgumentParser()
ap.add_argument('out_dir', nargs='?', default='/tmp/earth_frames')
ap.add_argument('--map'); ap.add_argument('--clouds')
ap.add_argument('--start-lon', type=float, default=START_LON_DEG)
ap.add_argument('--frames', type=int, nargs=2, metavar=('FIRST', 'LAST'))
ap.add_argument('--samples', type=int, default=SAMPLES)
ap.add_argument('--engine', default=ENGINE)
ap.add_argument('--res', type=int, nargs=2, metavar=('W', 'H'), default=(RES_X, RES_Y))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
args = ap.parse_args(argv)
OUT_DIR = args.out_dir

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = args.engine
if args.engine == 'CYCLES':
    sc.cycles.device = 'CPU'
    sc.cycles.samples = args.samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 2
    sc.cycles.transparent_max_bounces = 8
else:
    try:
        sc.eevee.taa_render_samples = args.samples
    except Exception:
        pass
sc.render.resolution_x, sc.render.resolution_y = args.res
sc.render.resolution_percentage = 100
sc.render.fps = FPS
n_frames = int(round(DURATION_S * FPS))
sc.frame_start, sc.frame_end = 1, n_frames
if args.frames:
    sc.frame_start, sc.frame_end = args.frames
sc.render.image_settings.file_format = 'PNG'
sc.render.filepath = OUT_DIR.rstrip('/') + '/f_'
sc.view_settings.view_transform = 'Standard'


def mat_nodes(m):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return nt, nt.nodes, nt.links


def uv_from_object(N, L):
    """Object-space direction -> equirectangular (u, v) vector. Returns the vector output."""
    tc = N.new("ShaderNodeTexCoord")
    nrm = N.new("ShaderNodeVectorMath"); nrm.operation = 'NORMALIZE'
    sep = N.new("ShaderNodeSeparateXYZ")
    at = N.new("ShaderNodeMath"); at.operation = 'ARCTAN2'
    u = N.new("ShaderNodeMath"); u.operation = 'MULTIPLY_ADD'     # atan2/2pi + 0.5
    u.inputs[1].default_value = 1.0 / (2 * math.pi); u.inputs[2].default_value = 0.5
    asn = N.new("ShaderNodeMath"); asn.operation = 'ARCSINE'
    v = N.new("ShaderNodeMath"); v.operation = 'MULTIPLY_ADD'      # asin/pi + 0.5
    v.inputs[1].default_value = 1.0 / math.pi; v.inputs[2].default_value = 0.5
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(tc.outputs['Object'], nrm.inputs[0]); L.new(nrm.outputs['Vector'], sep.inputs['Vector'])
    L.new(sep.outputs['Y'], at.inputs[0]); L.new(sep.outputs['X'], at.inputs[1])
    L.new(at.outputs[0], u.inputs[0]); L.new(sep.outputs['Z'], asn.inputs[0]); L.new(asn.outputs[0], v.inputs[0])
    L.new(u.outputs[0], comb.inputs['X']); L.new(v.outputs[0], comb.inputs['Y'])
    return comb.outputs['Vector'], sep


def image_node(N, path, srgb=True):
    img = bpy.data.images.load(os.path.abspath(path))
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    t = N.new("ShaderNodeTexImage"); t.image = img
    t.interpolation = 'Linear'; t.extension = 'REPEAT'
    return t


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

# ---- Planet surface ----
bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=128, ring_count=64)
earth = bpy.context.object; earth.name = "Earth"
bpy.ops.object.shade_smooth()
m = bpy.data.materials.new("EarthMat"); earth.data.materials.append(m)
nt, N, L = mat_nodes(m)
out = N.new("ShaderNodeOutputMaterial")
bsdf = N.new("ShaderNodeBsdfPrincipled"); bsdf.inputs['Roughness'].default_value = 0.6
L.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
if args.map:
    uv, _ = uv_from_object(N, L)
    tex = image_node(N, args.map)
    L.new(uv, tex.inputs['Vector'])
    L.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
else:
    # procedural fallback (Object coordinates => pattern rotates with the planet). Not real geography.
    tc = N.new("ShaderNodeTexCoord")
    land = N.new("ShaderNodeTexNoise"); land.inputs['Scale'].default_value = 1.6
    land.inputs['Detail'].default_value = 8; land.inputs['Roughness'].default_value = 0.55
    lr = N.new("ShaderNodeValToRGB")
    lr.color_ramp.elements[0].position = 0.50; lr.color_ramp.elements[1].position = 0.515
    lr.color_ramp.elements[0].color = (0, 0, 0, 1); lr.color_ramp.elements[1].color = (1, 1, 1, 1)
    col = N.new("ShaderNodeTexNoise"); col.inputs['Scale'].default_value = 4; col.inputs['Detail'].default_value = 4
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (0.08, 0.25, 0.06, 1); cr.color_ramp.elements[1].color = (0.45, 0.35, 0.18, 1)
    sep = N.new("ShaderNodeSeparateXYZ")
    ab = N.new("ShaderNodeMath"); ab.operation = 'ABSOLUTE'
    ice_r = N.new("ShaderNodeMapRange"); ice_r.inputs['From Min'].default_value = 0.82; ice_r.inputs['From Max'].default_value = 0.92
    ocean = N.new("ShaderNodeRGB"); ocean.outputs[0].default_value = (0.01, 0.06, 0.25, 1)
    mix1 = N.new("ShaderNodeMix"); mix1.data_type = 'RGBA'
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = 'RGBA'
    white = N.new("ShaderNodeRGB"); white.outputs[0].default_value = (0.9, 0.93, 0.97, 1)
    L.new(tc.outputs['Object'], land.inputs['Vector']); L.new(tc.outputs['Object'], col.inputs['Vector'])
    L.new(tc.outputs['Object'], sep.inputs['Vector'])
    L.new(land.outputs['Fac'], lr.inputs['Fac']); L.new(col.outputs['Fac'], cr.inputs['Fac'])
    L.new(ocean.outputs[0], mix1.inputs['A']); L.new(cr.outputs['Color'], mix1.inputs['B']); L.new(lr.outputs['Color'], mix1.inputs['Factor'])
    L.new(sep.outputs['Z'], ab.inputs[0]); L.new(ab.outputs[0], ice_r.inputs['Value'])
    L.new(mix1.outputs['Result'], mix2.inputs['A']); L.new(white.outputs[0], mix2.inputs['B']); L.new(ice_r.outputs['Result'], mix2.inputs['Factor'])
    L.new(mix2.outputs['Result'], bsdf.inputs['Base Color'])

# ---- Cloud shell: separate thin sphere, own rotation curve ----
bpy.ops.mesh.primitive_uv_sphere_add(radius=CLOUD_RADIUS, segments=128, ring_count=64)
cloud = bpy.context.object; cloud.name = "Clouds"
bpy.ops.object.shade_smooth()
cm = bpy.data.materials.new("CloudMat"); cloud.data.materials.append(cm)
nt, N, L = mat_nodes(cm)
out = N.new("ShaderNodeOutputMaterial")
cb = N.new("ShaderNodeBsdfDiffuse"); cb.inputs['Color'].default_value = (0.95, 0.96, 0.98, 1)
tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
if args.clouds:
    uv, _ = uv_from_object(N, L)
    ct = image_node(N, args.clouds, srgb=False)
    L.new(uv, ct.inputs['Vector'])
    amt = N.new("ShaderNodeRGBToBW"); L.new(ct.outputs['Color'], amt.inputs['Color'])
    cover = amt.outputs[0]
else:
    tc = N.new("ShaderNodeTexCoord")
    cn = N.new("ShaderNodeTexNoise"); cn.inputs['Scale'].default_value = 4.5; cn.inputs['Detail'].default_value = 6
    cmap = N.new("ShaderNodeMapRange"); cmap.inputs['From Min'].default_value = 0.53; cmap.inputs['From Max'].default_value = 0.72
    L.new(tc.outputs['Object'], cn.inputs['Vector']); L.new(cn.outputs['Fac'], cmap.inputs['Value'])
    cover = cmap.outputs['Result']
L.new(cover, mx.inputs['Fac'])
L.new(tr.outputs[0], mx.inputs[1]); L.new(cb.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
try:
    cm.surface_render_method = 'BLENDED' if args.engine != 'CYCLES' else cm.surface_render_method
except Exception:
    pass

# ---- Atmosphere rim: larger sphere, Fresnel-weighted emission, transparent elsewhere ----
bpy.ops.mesh.primitive_uv_sphere_add(radius=ATM_RADIUS, segments=96, ring_count=48)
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
try:
    am.surface_render_method = 'BLENDED' if args.engine != 'CYCLES' else am.surface_render_method
except Exception:
    pass

# ---- Sun and camera ----
sun = bpy.data.lights.new("Sun", 'SUN'); sun.energy = 5.0
so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so)
so.location = SUN_POS
so.rotation_euler = Vector((-SUN_POS[0], -SUN_POS[1], -SUN_POS[2])).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.cameras.new("Cam"); cam.lens = 85
co = bpy.data.objects.new("Cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = CAM_POS
co.rotation_euler = Vector((-CAM_POS[0], -CAM_POS[1], -CAM_POS[2])).to_track_quat('-Z', 'Y').to_euler()

# ---- Motion ----
w0 = math.radians(SPIN_DEG_PER_S)
D = BRAKE_S
tau = CLOUD_TAU_S


def surface_angle(t):
    """Rotation about the planet's +Z (radians). Constant rate, then constant deceleration to 0, then stopped."""
    if t <= STEADY_S:
        return w0 * t
    u = min(t - STEADY_S, D)
    return w0 * STEADY_S + w0 * (u - u * u / (2 * D))


def cloud_angle(t):
    """Same rate while steady; after braking starts the cloud rate decays as exp(-u/tau), never reaching zero."""
    if t <= STEADY_S:
        return w0 * t
    u = t - STEADY_S
    return w0 * STEADY_S + w0 * tau * (1 - math.exp(-u / tau))


tilt = math.radians(AXIAL_TILT_DEG)
cam_dir = Vector((CAM_POS[0], CAM_POS[1], CAM_POS[2])).normalized()
# local direction toward the camera when the spin angle is 0 (tilt about world Y, then spin about local Z)
from mathutils import Euler
m0 = Euler((0, tilt, 0), 'XYZ').to_matrix()
loc = m0.inverted() @ cam_dir
lon0 = math.atan2(loc.y, loc.x)
psi0 = lon0 - math.radians(args.start_lon)   # lon facing camera = lon0 - psi
for obj, fn in ((earth, surface_angle), (cloud, cloud_angle)):
    obj.rotation_mode = 'ZYX'          # spin about the planet's own Z first, then tilt: axis stays fixed
    obj.rotation_euler[1] = tilt       # tilt about the world Y (the view axis): north leans to the right, toward the Sun
    for f in range(1, n_frames + 1):
        t = (f - 1) / FPS
        obj.rotation_euler[2] = psi0 + fn(t)
        obj.keyframe_insert('rotation_euler', index=2, frame=f)
        obj.keyframe_insert('rotation_euler', index=1, frame=f)
# report sub-solar point on frame 1 (for the README check)
sun_dir = Vector(SUN_POS).normalized()
sub_lat = math.degrees(math.asin((Euler((0, tilt, 0), 'XYZ').to_matrix() @ Vector((0, 0, 1))).dot(sun_dir)))
mm = Euler((0, tilt, psi0), 'ZYX').to_matrix()   # spin first, then tilt (ZYX = X*Y*Z)
loc_sun = mm.inverted() @ sun_dir
sub_lon = math.degrees(math.atan2(loc_sun.y, loc_sun.x))
print(f"GEOMETRY frame1: lon facing camera {args.start_lon:.1f} E, sub-solar point lat {sub_lat:.1f} N lon {sub_lon:.1f} E, "
      f"tilt {AXIAL_TILT_DEG} deg, final surface angle {math.degrees(surface_angle(DURATION_S)):.1f} deg")

if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    dt = time.time() - t0
    nf = sc.frame_end - sc.frame_start + 1
    print(f"RENDER_SECONDS {dt:.1f} frames {nf} sec_per_frame {dt/nf:.2f} engine {sc.render.engine}")
