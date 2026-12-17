"""Reusable Earth scene for the film's globe shots. Blender (bpy module), Cycles on the CPU, no generative model.

Canonical for new shots. earth_spin.py is the older single-shot script (720p test shot A) and is left as it was.

Usage (run with the render venv's python, which has bpy):
  python earth_scene.py SPEC.json OUT_DIR --data DATA_DIR [--still FRAME | --frames FIRST LAST]
                        [--samples N] [--res W H] [--validate-only]

SPEC.json is validated by earth_spec.py before Blender is touched (unknown key, wrong type, out-of-range
value, or a missing data file for a switched-on layer all stop the run). Shots are in shots/*.json.
Each frame is written as OUT_DIR/<name>_<frame:04d>.png and a line is appended to OUT_DIR/<name>.timing.jsonl.

What the scene contains (layers switch on and off in the spec):
  surface   NASA Blue Marble Next Generation colour map (5400, 8192 working copy or 21600 px) from the object-space direction;
            WGS 84 flattening on the object scale; layers.surface off = flat neutral sphere
  lighting  layers.lighting off = no direct Sun (only emission remains)
  specular  water mask (derived from the day map, see derive_water_mask.py) drives roughness: glint on the sea
  clouds    separate shell; NASA's cloud_combined map (2048 x 1024, bilinear, no added detail) through a documented transfer
            curve (earth_spec.cloud_alpha_from_grey) is its coverage; casts soft shadows on the surface
  night     city-lights emission, only where the Sun is below the horizon, blended across the terminator
  atmos     single-scattering volume shell, Rayleigh-like per-channel extinction, exponential density with height
            (rounds 1 to 3). Round 4 shots switch it off and set `atmosphere_pass`: the frame is then written as a linear
            multilayer EXR (Combined, Emission, Diffuse Colour) and atmosphere_pass.py adds the analytic atmosphere and grades it
  stars     procedural points (invented, no catalogue), off by default
Invented, not data: the star field; the cloud-shell height (exaggerated 4x or more for visible shadow offset);
the atmosphere scale height (exaggerated); the procedural cloud fallback (only with maps.allow_procedural_clouds).
"""
import argparse
import json
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth_spec as ES  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('spec'); ap.add_argument('out_dir')
    ap.add_argument('--data', required=True, help='directory with the data files (see assets.md)')
    g = ap.add_mutually_exclusive_group()
    g.add_argument('--still', type=int, metavar='FRAME')
    g.add_argument('--frames', type=int, nargs=2, metavar=('FIRST', 'LAST'))
    ap.add_argument('--samples', type=int); ap.add_argument('--res', type=int, nargs=2, metavar=('W', 'H'))
    ap.add_argument('--validate-only', action='store_true')
    args = ap.parse_args(argv if argv is not None else (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]))

    with open(args.spec, 'r', encoding='utf-8') as fh:
        raw = json.load(fh)
    if args.samples:
        raw.setdefault('render', {})['samples'] = args.samples
    if args.res:
        raw.setdefault('render', {})['width'], raw['render']['height'] = args.res
    try:
        v = ES.validate(raw, data_dir=args.data)
    except ES.SpecError as e:
        print(f"SPEC INVALID: {e}", file=sys.stderr)
        return 2
    if args.still:
        frames = [args.still]
    elif args.frames:
        frames = list(range(args.frames[0], args.frames[1] + 1))
    else:
        frames = list(range(v['frames']['start'], v['frames']['end'] + 1))
    if args.validate_only:
        print(f"SPEC OK {v['name']} frames {frames[0]}..{frames[-1]}")
        return 0
    build_and_render(v, args.data, args.out_dir, frames)
    return 0


def build_and_render(v, data_dir, out_dir, frames):
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    r = v['render']
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = r['samples']
    sc.cycles.use_denoising = r['denoise']
    sc.cycles.max_bounces = r['max_bounces']
    sc.cycles.transparent_max_bounces = 12
    sc.cycles.volume_bounces = r['volume_bounces']
    sc.cycles.volume_step_rate = r['volume_step_rate']
    sc.cycles.sample_clamp_direct = r['clamp_direct']   # 0 = off; a cap on single direct samples tames volume fireflies
    sc.cycles.volume_preview_step_rate = r['volume_step_rate']
    sc.cycles.seed = v['seed']
    sc.cycles.use_animated_seed = False
    sc.render.resolution_x, sc.render.resolution_y = r['width'], r['height']
    sc.render.resolution_percentage = 100
    sc.render.fps = v['frames']['fps']
    sc.render.film_transparent = r['film_transparent']
    analytic = v['atmosphere_pass'] is not None
    if analytic:
        # round 4: surface pass only, scene-linear float (no view transform baked in); Combined and Emit passes
        sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'   # Blender 5: multilayer EXR is a media type
        sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
        sc.render.image_settings.color_depth = '32'
        sc.render.image_settings.exr_codec = 'ZIP'
        sc.view_layers[0].use_pass_emit = True
        sc.view_layers[0].use_pass_diffuse_color = True   # albedo, for the first-order sky light in the analytic pass
        sc.view_settings.view_transform = 'Standard'
        sc.view_settings.exposure = 0.0
    else:
        sc.render.image_settings.file_format = 'PNG'
        sc.render.image_settings.color_depth = '16' if r['film_transparent'] else '8'
        sc.view_settings.view_transform = v['view_transform']
        sc.view_settings.exposure = v['exposure']
    sc.view_settings.look = 'None'
    sc.cycles.adaptive_threshold = r['adaptive_threshold']
    sc.cycles.use_adaptive_sampling = r['adaptive_threshold'] > 0
    os.makedirs(out_dir, exist_ok=True)

    def nodes_for(mat_or_world):
        mat_or_world.use_nodes = True
        nt = mat_or_world.node_tree
        nt.nodes.clear()
        return nt.nodes, nt.links

    def image_node(N, fname, srgb):
        img = bpy.data.images.load(os.path.abspath(os.path.join(data_dir, ES.DATA_FILES[fname])))
        img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
        t = N.new("ShaderNodeTexImage"); t.image = img
        t.interpolation = 'Linear'; t.extension = 'REPEAT'
        return t

    def uv_from_object(N, L):
        """Object-space direction -> equirectangular (u, v): u = atan2(y,x)/2pi + 0.5, v = asin(z)/pi + 0.5."""
        tc = N.new("ShaderNodeTexCoord")
        nrm = N.new("ShaderNodeVectorMath"); nrm.operation = 'NORMALIZE'
        sep = N.new("ShaderNodeSeparateXYZ")
        at = N.new("ShaderNodeMath"); at.operation = 'ARCTAN2'
        u = N.new("ShaderNodeMath"); u.operation = 'MULTIPLY_ADD'
        u.inputs[1].default_value = 1.0 / (2 * math.pi); u.inputs[2].default_value = 0.5
        asn = N.new("ShaderNodeMath"); asn.operation = 'ARCSINE'
        vv = N.new("ShaderNodeMath"); vv.operation = 'MULTIPLY_ADD'
        vv.inputs[1].default_value = 1.0 / math.pi; vv.inputs[2].default_value = 0.5
        comb = N.new("ShaderNodeCombineXYZ")
        L.new(tc.outputs['Object'], nrm.inputs[0]); L.new(nrm.outputs['Vector'], sep.inputs['Vector'])
        L.new(sep.outputs['Y'], at.inputs[0]); L.new(sep.outputs['X'], at.inputs[1])
        L.new(at.outputs[0], u.inputs[0]); L.new(sep.outputs['Z'], asn.inputs[0]); L.new(asn.outputs[0], vv.inputs[0])
        L.new(u.outputs[0], comb.inputs['X']); L.new(vv.outputs[0], comb.inputs['Y'])
        return comb.outputs['Vector']

    def math_node(N, L, op, a, b=None, clamp=False, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b, c)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = float(x)
            else:
                L.new(x, n.inputs[i])
        return n.outputs[0]

    def band(N, L, h, e):
        """Smoothstep rise over e[0]..e[1] times smoothstep fall over e[2]..e[3] (earth_spec.hue_band_weights)."""
        up_ = N.new("ShaderNodeMapRange"); up_.interpolation_type = 'SMOOTHSTEP'; up_.clamp = True
        up_.inputs['From Min'].default_value, up_.inputs['From Max'].default_value = e[0], e[1]
        dn_ = N.new("ShaderNodeMapRange"); dn_.interpolation_type = 'SMOOTHSTEP'; dn_.clamp = True
        dn_.inputs['From Min'].default_value, dn_.inputs['From Max'].default_value = e[2], e[3]
        dn_.inputs['To Min'].default_value, dn_.inputs['To Max'].default_value = 1.0, 0.0
        L.new(h, up_.inputs['Value']); L.new(h, dn_.inputs['Value'])
        return math_node(N, L, 'MULTIPLY', up_.outputs['Result'], dn_.outputs['Result'])

    def hue_limited_grade(N, L, colour, uv, sf):
        """Shader form of earth_spec.hue_grade_hsv: per-hue-band saturation and value, a hue nudge inside the vegetation
        band, and a value factor on water (water mask)."""
        sep = N.new("ShaderNodeSeparateColor"); sep.mode = 'HSV'; L.new(colour, sep.inputs['Color'])
        h, s, val = sep.outputs[0], sep.outputs[1], sep.outputs[2]
        a = band(N, L, h, ES.ARID_HUE_EDGES); g = band(N, L, h, ES.VEGETATION_HUE_EDGES)
        other = math_node(N, L, 'SUBTRACT', math_node(N, L, 'SUBTRACT', 1.0, a), g, clamp=True)

        def mix3(k_other, k_a, k_g):
            t = math_node(N, L, 'MULTIPLY', other, k_other)
            t = math_node(N, L, 'MULTIPLY_ADD', a, k_a, c=t)
            return math_node(N, L, 'MULTIPLY_ADD', g, k_g, c=t)
        smul = mix3(sf['saturation'], sf['desert_saturation'], sf['vegetation_saturation'])
        vmul = mix3(sf['value'], sf['desert_value'], sf['vegetation_value'])
        if sf['water_value'] != 1.0 or sf['water_saturation'] != 1.0:
            wm_ = image_node(N, v['maps']['water_mask'], False); L.new(uv, wm_.inputs['Vector'])
            wbw = N.new("ShaderNodeRGBToBW"); L.new(wm_.outputs['Color'], wbw.inputs['Color'])
            wf = math_node(N, L, 'MULTIPLY_ADD', wbw.outputs[0], sf['water_value'] - 1.0, c=1.0)
            vmul = math_node(N, L, 'MULTIPLY', vmul, wf)
            ws = math_node(N, L, 'MULTIPLY_ADD', wbw.outputs[0], sf['water_saturation'] - 1.0, c=1.0)
            smul = math_node(N, L, 'MULTIPLY', smul, ws)
        h2 = math_node(N, L, 'FRACT', math_node(N, L, 'MULTIPLY_ADD', g, sf['vegetation_hue_shift'], c=h))
        s2 = math_node(N, L, 'MULTIPLY', s, smul, clamp=True)
        v2 = math_node(N, L, 'MULTIPLY', val, vmul)
        comb = N.new("ShaderNodeCombineColor"); comb.mode = 'HSV'
        L.new(h2, comb.inputs[0]); L.new(s2, comb.inputs[1]); L.new(v2, comb.inputs[2])
        return comb.outputs['Color']

    sun_dir = Vector(v['sun']['direction'])
    layers = v['layers']
    flat_z = ES.wgs84_scale_z(v['flattening'])

    # ---- World: black; optional invented star points (Voronoi cells, seeded) ----
    w = bpy.data.worlds.new("W"); sc.world = w
    N, L = nodes_for(w)
    out = N.new("ShaderNodeOutputWorld"); bg = N.new("ShaderNodeBackground")
    if layers['stars']:
        tc = N.new("ShaderNodeTexCoord")
        nrm = N.new("ShaderNodeVectorMath"); nrm.operation = 'NORMALIZE'
        scl = N.new("ShaderNodeVectorMath"); scl.operation = 'SCALE'; scl.inputs['Scale'].default_value = 260.0
        add = N.new("ShaderNodeVectorMath"); add.operation = 'ADD'
        off = (v['seed'] * 17.31 % 997.0, v['seed'] * 5.77 % 991.0, v['seed'] * 11.13 % 983.0)
        add.inputs[1].default_value = off
        vor = N.new("ShaderNodeTexVoronoi"); vor.feature = 'F1'; vor.voronoi_dimensions = '3D'
        vor.inputs['Randomness'].default_value = 1.0
        dist = N.new("ShaderNodeMapRange"); dist.inputs['From Min'].default_value = 0.10; dist.inputs['From Max'].default_value = 0.0
        sep = N.new("ShaderNodeSeparateColor")
        keep = N.new("ShaderNodeMapRange")       # only a fraction of cells hold a star
        keep.inputs['From Min'].default_value = v['stars']['density']; keep.inputs['From Max'].default_value = min(0.999, v['stars']['density'] + 0.08)
        mul = N.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
        # world coordinates: the 'Generated' output of a world texture coordinate is the view direction
        L.new(tc.outputs['Generated'], nrm.inputs[0]); L.new(nrm.outputs['Vector'], scl.inputs[0])
        L.new(scl.outputs['Vector'], add.inputs[0]); L.new(add.outputs['Vector'], vor.inputs['Vector'])
        L.new(vor.outputs['Distance'], dist.inputs['Value'])
        L.new(vor.outputs['Color'], sep.inputs['Color'])
        L.new(sep.outputs['Red'], keep.inputs['Value'])
        L.new(dist.outputs['Result'], mul.inputs[0]); L.new(keep.outputs['Result'], mul.inputs[1])
        L.new(mul.outputs[0], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = v['stars']['strength'] * 6.0
    else:
        bg.inputs['Color'].default_value = (0, 0, 0, 1)
        bg.inputs['Strength'].default_value = 0.0
    L.new(bg.outputs['Background'], out.inputs['Surface'])

    def make_sphere(name, radius, seg=None, rings=None):
        seg = seg or v['render']['sphere_segments']; rings = rings or seg // 2
        bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, segments=seg, ring_count=rings)
        o = bpy.context.object; o.name = name
        bpy.ops.object.shade_smooth()
        o.scale = (1.0, 1.0, flat_z)
        o.rotation_mode = 'QUATERNION'
        return o

    # ---- Planet surface ----
    earth = make_sphere("Earth", 1.0)
    earth.shadow_terminator_shading_offset = v['render']['shadow_terminator_offset']
    earth.shadow_terminator_geometry_offset = v['render']['shadow_terminator_offset']
    m = bpy.data.materials.new("EarthMat"); earth.data.materials.append(m)
    N, L = nodes_for(m)
    out = N.new("ShaderNodeOutputMaterial")
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs['Roughness'].default_value = 0.7
    uv = uv_from_object(N, L)
    if layers['surface']:
        day = image_node(N, v['maps']['day'], True)
        L.new(uv, day.inputs['Vector'])
        if v['surface']['hue_limited']:       # round 8 part 2: hue-limited grade (earth_spec.hue_grade_hsv is its numpy form)
            L.new(hue_limited_grade(N, L, day.outputs['Color'], uv, v['surface']), bsdf.inputs['Base Color'])
        else:
            hs = N.new("ShaderNodeHueSaturation")      # art-directed: desert/vegetation saturation and value trim
            hs.inputs['Saturation'].default_value = v['surface']['saturation']; hs.inputs['Value'].default_value = v['surface']['value']
            L.new(day.outputs['Color'], hs.inputs['Color']); L.new(hs.outputs['Color'], bsdf.inputs['Base Color'])
        day_color = day.outputs['Color']
    else:   # surface layer off: a flat neutral sphere (a stand-in, not data), so clouds, atmosphere and light can be seen alone
        flat = N.new("ShaderNodeRGB"); g_ = ES.FLAT_SURFACE_GREY
        flat.outputs[0].default_value = (g_, g_, g_, 1.0)
        L.new(flat.outputs[0], bsdf.inputs['Base Color'])
        day_color = flat.outputs[0]
    if layers['specular']:
        wm = image_node(N, v['maps']['water_mask'], False)
        L.new(uv, wm.inputs['Vector'])
        rr = N.new("ShaderNodeMapRange"); rr.inputs['To Min'].default_value = v['water']['roughness_land']; rr.inputs['To Max'].default_value = v['water']['roughness_water']
        L.new(wm.outputs['Color'], rr.inputs['Value'])   # mask is grey: red channel feeds Value
        L.new(rr.outputs['Result'], bsdf.inputs['Roughness'])
        ior = N.new("ShaderNodeMapRange"); ior.inputs['To Min'].default_value = v['water']['level_land']; ior.inputs['To Max'].default_value = v['water']['level_water']
        L.new(wm.outputs['Color'], ior.inputs['Value'])
        L.new(ior.outputs['Result'], bsdf.inputs['Specular IOR Level'])
    else:
        bsdf.inputs['Specular IOR Level'].default_value = 0.1
    if layers['night_lights']:
        soft = v['night_lights']['soft']
        nt_ = image_node(N, 'night_soft' if soft else 'night', not soft)
        L.new(uv, nt_.inputs['Vector'])
        # The NASA night map carries a dark-blue background and blue-tinted land; only the lights are wanted.
        # Luminance above a floor (night_lights.floor) is mapped 0..1, then a gamma keeps dim towns dim.
        bw = N.new("ShaderNodeRGBToBW"); L.new(nt_.outputs['Color'], bw.inputs['Color'])
        fl = N.new("ShaderNodeMapRange"); fl.clamp = True
        fl.inputs['From Min'].default_value = v['night_lights']['floor']; fl.inputs['From Max'].default_value = v['night_lights']['ceiling']
        L.new(bw.outputs[0], fl.inputs['Value'])
        gm = N.new("ShaderNodeMath"); gm.operation = 'POWER'; gm.inputs[1].default_value = v['night_lights']['gamma']
        # soft: the derived map already has floor, ceiling and a glow falloff (derive_night_soft.py)
        L.new(bw.outputs[0] if soft else fl.outputs['Result'], gm.inputs[0])
        geo = N.new("ShaderNodeNewGeometry")
        dot = N.new("ShaderNodeVectorMath"); dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = tuple(sun_dir)
        L.new(geo.outputs['Normal'], dot.inputs[0])
        msk = N.new("ShaderNodeMapRange"); msk.interpolation_type = 'SMOOTHSTEP'
        msk.inputs['From Min'].default_value = v['night_lights']['terminator_cos_zero']   # lit: no lights
        msk.inputs['From Max'].default_value = v['night_lights']['terminator_cos_full']   # dark: full lights
        msk.inputs['To Min'].default_value = 0.0; msk.inputs['To Max'].default_value = 1.0
        msk.clamp = True
        L.new(dot.outputs['Value'], msk.inputs['Value'])
        sc2 = N.new("ShaderNodeVectorMath"); sc2.operation = 'SCALE'
        sc2.inputs[0].default_value = (1.0, 0.80, 0.52)      # warm sodium-lamp tint, a restrained choice
        sm = N.new("ShaderNodeMath"); sm.operation = 'MULTIPLY'
        L.new(gm.outputs[0], sm.inputs[0]); L.new(msk.outputs['Result'], sm.inputs[1])
        if v['night_lights']['suppress_water']:      # no emission over open water (offshore flares and ships are dropped)
            wm2 = image_node(N, v['maps']['water_mask'], False); L.new(uv, wm2.inputs['Vector'])
            wsep = N.new("ShaderNodeRGBToBW"); L.new(wm2.outputs['Color'], wsep.inputs['Color'])
            land = N.new("ShaderNodeMapRange"); land.inputs['From Min'].default_value = 0.25; land.inputs['From Max'].default_value = 0.0
            L.new(wsep.outputs[0], land.inputs['Value'])
            sm2 = N.new("ShaderNodeMath"); sm2.operation = 'MULTIPLY'
            L.new(sm.outputs[0], sm2.inputs[0]); L.new(land.outputs['Result'], sm2.inputs[1])
            L.new(sm2.outputs[0], sc2.inputs['Scale'])
        else:
            L.new(sm.outputs[0], sc2.inputs['Scale'])
        # very faint dark-side tone from the day colours (stand-in for airglow/earthshine; invented level)
        amb = N.new("ShaderNodeVectorMath"); amb.operation = 'SCALE'
        amb.inputs['Scale'].default_value = v['night_lights']['ambient']
        L.new(day_color, amb.inputs[0])
        amb2 = N.new("ShaderNodeVectorMath"); amb2.operation = 'MULTIPLY'
        mskv = N.new("ShaderNodeCombineXYZ")
        for nm in ('X', 'Y', 'Z'):
            L.new(msk.outputs['Result'], mskv.inputs[nm])
        L.new(amb.outputs['Vector'], amb2.inputs[0]); L.new(mskv.outputs['Vector'], amb2.inputs[1])
        addv = N.new("ShaderNodeVectorMath"); addv.operation = 'ADD'
        L.new(sc2.outputs['Vector'], addv.inputs[0]); L.new(amb2.outputs['Vector'], addv.inputs[1])
        L.new(addv.outputs['Vector'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = v['night_lights']['strength']
    L.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # ---- Cloud shell ----
    cloud = None
    if layers['clouds']:
        cloud = make_sphere("Clouds", v['clouds']['shell_radius'])
        cm = bpy.data.materials.new("CloudMat"); cloud.data.materials.append(cm)
        N, L = nodes_for(cm)
        out = N.new("ShaderNodeOutputMaterial")
        cb = N.new("ShaderNodeBsdfDiffuse"); a_ = v['clouds']['albedo']; cb.inputs['Color'].default_value = (a_, a_, a_ * 1.01 if a_ < 0.99 else a_, 1)
        tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader")
        rmp = N.new("ShaderNodeMapRange")
        rmp.inputs['From Min'].default_value = v['clouds']['contrast_lo']; rmp.inputs['From Max'].default_value = v['clouds']['contrast_hi']
        rmp.inputs['To Min'].default_value = 0.0; rmp.inputs['To Max'].default_value = v['clouds']['opacity']; rmp.clamp = True
        if not v['maps']['allow_procedural_clouds']:
            uvc = uv_from_object(N, L)
            ct = image_node(N, v['maps']['clouds'], False)
            L.new(uvc, ct.inputs['Vector'])
            amt = N.new("ShaderNodeRGBToBW"); L.new(ct.outputs['Color'], amt.inputs['Color'])
            gam = N.new("ShaderNodeMath"); gam.operation = 'POWER'; gam.inputs[1].default_value = v['clouds']['gamma']
            L.new(amt.outputs[0], gam.inputs[0])
            # fine detail: a high-frequency noise modulates the alpha so edges break up (art-directed, not data);
            # strength 0 (round 4) leaves the data alone
            tcd = N.new("ShaderNodeTexCoord")
            dn_ = N.new("ShaderNodeTexNoise"); dn_.inputs['Scale'].default_value = v['clouds']['detail_scale']
            dn_.inputs['Detail'].default_value = 5; dn_.inputs['Roughness'].default_value = 0.6
            L.new(tcd.outputs['Object'], dn_.inputs['Vector'])
            md = N.new("ShaderNodeMapRange"); md.inputs['To Min'].default_value = 1.0 - v['clouds']['detail_strength']
            md.inputs['To Max'].default_value = 1.0 + v['clouds']['detail_strength']
            L.new(dn_.outputs['Fac'], md.inputs['Value'])
            mm = N.new("ShaderNodeMath"); mm.operation = 'MULTIPLY'
            L.new(gam.outputs[0], mm.inputs[0]); L.new(md.outputs['Result'], mm.inputs[1])
            L.new(mm.outputs[0], rmp.inputs['Value'])
        else:   # INVENTED procedural cloud pattern, not data
            tc = N.new("ShaderNodeTexCoord")
            cn = N.new("ShaderNodeTexNoise"); cn.inputs['Scale'].default_value = 4.5; cn.inputs['Detail'].default_value = 6
            L.new(tc.outputs['Object'], cn.inputs['Vector']); L.new(cn.outputs['Fac'], rmp.inputs['Value'])
            rmp.inputs['From Min'].default_value = 0.53; rmp.inputs['From Max'].default_value = 0.72
        cover_ = rmp.outputs['Result']
        if v['clouds']['fade_north_deg']:     # round 8 part 2 (PL-13): cover x linear ramp 1 -> 0 between the two latitudes (ES.cloud_fade_north)
            lo_, hi_ = (math.radians(x) for x in v['clouds']['fade_north_deg'])
            tcf = N.new("ShaderNodeTexCoord"); nrf = N.new("ShaderNodeVectorMath"); nrf.operation = 'NORMALIZE'
            spf = N.new("ShaderNodeSeparateXYZ"); asf = N.new("ShaderNodeMath"); asf.operation = 'ARCSINE'
            fdr = N.new("ShaderNodeMapRange"); fdr.clamp = True
            fdr.inputs['From Min'].default_value, fdr.inputs['From Max'].default_value = lo_, hi_
            fdr.inputs['To Min'].default_value, fdr.inputs['To Max'].default_value = 1.0, 0.0
            L.new(tcf.outputs['Object'], nrf.inputs[0]); L.new(nrf.outputs['Vector'], spf.inputs['Vector'])
            L.new(spf.outputs['Z'], asf.inputs[0]); L.new(asf.outputs[0], fdr.inputs['Value'])
            mfd = N.new("ShaderNodeMath"); mfd.operation = 'MULTIPLY'
            L.new(rmp.outputs['Result'], mfd.inputs[0]); L.new(fdr.outputs['Result'], mfd.inputs[1])
            cover_ = mfd.outputs[0]
        if v['clouds']['density'] > 0:
            # round 4: coverage drives optical depth, alpha = 1 - exp(-density * c): thick cloud saturates to opaque
            # white, thin cloud stays thin (not a grey veil); the ramp now spans 0..1
            rmp.inputs['To Max'].default_value = 1.0
            kd = N.new("ShaderNodeMath"); kd.operation = 'MULTIPLY'; kd.inputs[1].default_value = -v['clouds']['density']
            ke = N.new("ShaderNodeMath"); ke.operation = 'EXPONENT'
            k1 = N.new("ShaderNodeMath"); k1.operation = 'SUBTRACT'; k1.inputs[0].default_value = 1.0
            L.new(cover_, kd.inputs[0]); L.new(kd.outputs[0], ke.inputs[0]); L.new(ke.outputs[0], k1.inputs[1])
            L.new(k1.outputs[0], mx.inputs['Fac'])
        else:
            L.new(cover_, mx.inputs['Fac'])
        L.new(tr.outputs[0], mx.inputs[1]); L.new(cb.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs['Surface'])
        cloud.visible_shadow = bool(layers['cloud_shadows'])

    # ---- Atmosphere: single-scattering volume, exponential density with altitude ----
    if layers['atmosphere']:
        a = v['atmosphere']
        atm = make_sphere("Atmosphere", a['shell_radius'], seg=256, rings=128)
        am = bpy.data.materials.new("AtmMat"); atm.data.materials.append(am)
        N, L = nodes_for(am)
        out = N.new("ShaderNodeOutputMaterial")
        tc = N.new("ShaderNodeTexCoord")
        def density(scale_h, dens):
            """density(r) = dens * exp(-max(r - 1, 0) / scale_h), r from the object-space radius (equatorial radius = 1)."""
            ln = N.new("ShaderNodeVectorMath"); ln.operation = 'LENGTH'
            alt = N.new("ShaderNodeMath"); alt.operation = 'SUBTRACT'; alt.inputs[1].default_value = 1.0
            mxh = N.new("ShaderNodeMath"); mxh.operation = 'MAXIMUM'; mxh.inputs[1].default_value = 0.0
            dv = N.new("ShaderNodeMath"); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = scale_h
            ng = N.new("ShaderNodeMath"); ng.operation = 'MULTIPLY'; ng.inputs[1].default_value = -1.0
            ex = N.new("ShaderNodeMath"); ex.operation = 'EXPONENT'
            dn = N.new("ShaderNodeMath"); dn.operation = 'MULTIPLY'; dn.inputs[1].default_value = dens
            L.new(tc.outputs['Object'], ln.inputs[0]); L.new(ln.outputs['Value'], alt.inputs[0])
            L.new(alt.outputs[0], mxh.inputs[0]); L.new(mxh.outputs[0], dv.inputs[0])
            L.new(dv.outputs[0], ng.inputs[0]); L.new(ng.outputs[0], ex.inputs[0]); L.new(ex.outputs[0], dn.inputs[0])
            return dn.outputs[0]
        # blue Rayleigh-like layer (modelled: per-channel extinction ratio, exponential fall-off with height)
        vs = N.new("ShaderNodeVolumeScatter")
        vs.inputs['Color'].default_value = (*a['rayleigh_rgb'], 1.0)
        vs.inputs['Anisotropy'].default_value = a['anisotropy']
        L.new(density(a['scale_height'], a['density']), vs.inputs['Density'])
        shaders = [vs]
        wl = a['warm_layer']
        if wl['density'] > 0:
            # warm low band (ART-DIRECTED stand-in for the aerosol/troposphere layer that reddens a low Sun): a thinner,
            # denser layer with a warm albedo and forward scattering; not derived from a radiative-transfer model
            vw = N.new("ShaderNodeVolumeScatter")
            vw.inputs['Color'].default_value = (*wl['rgb'], 1.0); vw.inputs['Anisotropy'].default_value = wl['anisotropy']
            L.new(density(wl['scale_height'], wl['density']), vw.inputs['Density'])
            shaders.append(vw)
        ab = a['absorption']
        if ab['density'] > 0:
            # wavelength-dependent extinction (MODELLED ratio: Rayleigh-like, blue removed from the Sun path most); Cycles'
            # scatter colour is only an albedo, so the per-channel loss is done with an absorption volume whose per-channel
            # coefficient is density * (1 - colour); colour = 1 - ratio / max(ratio). The magnitude (density) is art-directed.
            va = N.new("ShaderNodeVolumeAbsorption")
            mx_ = max(ab['rgb_ratio'])
            va.inputs['Color'].default_value = (*[1.0 - r / mx_ for r in ab['rgb_ratio']], 1.0)
            L.new(density(ab['scale_height'], ab['density']), va.inputs['Density'])
            shaders.append(va)
        cur = shaders[0].outputs[0]
        for s_ in shaders[1:]:
            ad = N.new("ShaderNodeAddShader"); L.new(cur, ad.inputs[0]); L.new(s_.outputs[0], ad.inputs[1]); cur = ad.outputs[0]
        L.new(cur, out.inputs['Volume'])
        atm.visible_shadow = False
        atm.visible_glossy = False

    # ---- Sun and camera ----
    sun = bpy.data.lights.new("Sun", 'SUN'); sun.energy = ES.effective_sun_strength(v); sun.angle = math.radians(0.53)
    so = bpy.data.objects.new("Sun", sun); sc.collection.objects.link(so)
    so.rotation_euler = Vector([-x for x in sun_dir]).to_track_quat('-Z', 'Y').to_euler()
    if v['sun_disc']['enabled']:
        # visible Sun: a small emissive sphere in the Sun direction with the physical radiance of the Sun
        # (E / solid angle), world-fixed, invisible to shadow rays so it does not change the lighting
        bpy.ops.mesh.primitive_uv_sphere_add(radius=ES.sun_disc_radius(v), segments=48, ring_count=24, location=tuple(ES.sun_disc_world(v)))
        disc = bpy.context.object; disc.name = "SunDisc"
        dm = bpy.data.materials.new("SunDiscMat"); disc.data.materials.append(dm)
        N, L = nodes_for(dm)
        o_ = N.new("ShaderNodeOutputMaterial"); em_ = N.new("ShaderNodeEmission")
        em_.inputs['Color'].default_value = (1.0, 0.96, 0.9, 1.0)
        em_.inputs['Strength'].default_value = ES.sun_disc_radiance(ES.effective_sun_strength(v)) * v['sun_disc']['radiance_scale']
        L.new(em_.outputs[0], o_.inputs['Surface'])
        if v['sun_disc']['flatten'] < 1.0:      # round 7: vertical flattening along the camera's up (refraction), art-directed
            cb_ = ES.camera_basis(v['camera'])      # columns: right, up, backward
            rot_ = Matrix([[cb_[i][0], -cb_[i][2], cb_[i][1]] for i in range(3)])   # X right, Y forward, Z up (det +1)
            disc.rotation_mode = 'QUATERNION'; disc.rotation_quaternion = rot_.to_quaternion()
            disc.scale = (1.0, 1.0, v['sun_disc']['flatten'])
        disc.visible_shadow = False; disc.visible_glossy = False; disc.visible_diffuse = False; disc.visible_transmission = False
    if v['bloom']['enabled'] and not analytic:   # analytic pipeline: bloom after the atmosphere, atmosphere_pass.bloom
        ng_ = bpy.data.node_groups.new("EarthComp", 'CompositorNodeTree')
        sc.compositing_node_group = ng_
        ng_.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng_.nodes.new('CompositorNodeRLayers')
        gl = ng_.nodes.new('CompositorNodeGlare')
        go = ng_.nodes.new('NodeGroupOutput')
        gl.inputs['Type'].default_value = v['bloom']['type']
        gl.inputs['Threshold'].default_value = v['bloom']['threshold']
        gl.inputs['Strength'].default_value = v['bloom']['strength']
        gl.inputs['Size'].default_value = v['bloom']['size']
        ng_.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng_.links.new(gl.outputs['Image'], go.inputs[0])
    c = v['camera']
    cam = bpy.data.cameras.new("Cam"); cam.sensor_width = c['sensor_mm']; cam.lens = c['lens_mm']
    cam.clip_start = 0.05; cam.clip_end = 1000
    if 'ortho_scale' in c:
        cam.type = 'ORTHO'; cam.ortho_scale = c['ortho_scale']
    co = bpy.data.objects.new("Cam", cam); sc.collection.objects.link(co); sc.camera = co
    co.location = tuple(c['position'])
    co.rotation_mode = 'QUATERNION'
    co.rotation_quaternion = Matrix(ES.camera_basis(c)).to_quaternion()

    # ---- report geometry ----
    sub_lon, sub_lat = ES.subsolar_point(v, 0.0)
    print(f"GEOMETRY {v['name']}: start lon facing camera {v['start_lon_deg']:.1f} E, sub-solar point at t=0 "
          f"lat {sub_lat:.1f} N lon {sub_lon:.1f} E, tilt {v['axis']['tilt_deg']} deg, flattening 1/{1/v['flattening'] if v['flattening'] else float('inf'):.3f}")

    def to_quat(m3):
        return Matrix(m3).to_quaternion()

    timing = os.path.join(out_dir, f"{v['name']}.timing.jsonl")
    for f in frames:
        t = ES.frame_time_s(v, f)
        earth.rotation_quaternion = to_quat(ES.planet_matrix(v, t))
        if cloud is not None:
            cloud.rotation_quaternion = to_quat(ES.cloud_matrix(v, t))
        sc.frame_set(f)
        path = os.path.join(out_dir, f"{v['name']}_{f:04d}" + ("_surface.exr" if analytic else ".png"))
        sc.render.filepath = path
        if analytic:        # round 7: the first frame wrote the EXR, the next wrote a PNG (Blender 5 reset the format); set it every frame
            sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
            sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
            sc.render.image_settings.color_depth = '32'
            sc.render.image_settings.exr_codec = 'ZIP'
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t0
        rec = {"frame": f, "t_s": round(t, 4), "seconds": round(dt, 2), "w": r['width'], "h": r['height'],
               "samples": r['samples'], "engine": "CYCLES-CPU", "layers": [k for k, on in layers.items() if on]}
        if analytic:
            import atmosphere_pass as AP
            print(f"RENDERED surface pass {path} {dt:.1f} s")
            png, dta = AP.finish(v, path, out_dir, f, data_dir=data_dir)
            rec.update({"surface_seconds": round(dt, 2), "atmosphere_seconds": round(dta, 2), "pipeline": "surface EXR + analytic atmosphere + AgX"})
            path = png
        with open(timing, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(rec) + "\n")
        print(f"RENDERED {path} {dt:.1f} s")


if __name__ == "__main__":
    sys.exit(main())
