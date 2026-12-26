"""Per-shot layout and shading changes of lane v20a.  No new word, figure or claim; no motion that says something."""
import math

import numpy as np

NOTE_KEYS = {"source", "schematic", "notscale", "sped", "inset_tag"}
EXTRA = {17: {"estimate", "cont17", "continents"}}        # status notes set in the note role: brought to the one note size


def moon_img(R, sun_deg, gain=1.0, elev=28.0):
    """A plain Moon disc (contract: no surface detail): one soft key light, a wide gentle terminator, slight limb
    darkening and a night side that stays dimly readable, as the globe plates are lit."""
    import rollout as RO
    ss = 2
    n = int(2 * R + 8)
    N = n * ss
    c = (N - 1) / 2.0
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    x, y = (xx - c) / (R * ss), -(yy - c) / (R * ss)
    r2 = x * x + y * y
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    s = RO._sphere_light(sun_deg, elev)
    ndl = x * s[0] + y * s[1] + z * s[2]
    k = np.clip((ndl + 0.22) / 1.05, 0, 1)
    lit = (k * k * (3 - 2 * k)) ** 1.15
    limb = 0.72 + 0.28 * z ** 0.55
    alb = np.array([0.70, 0.69, 0.67], np.float32)
    col = alb * ((0.010 + lit * 0.98 * gain) * limb)[..., None]
    col = col + np.array([0.0020, 0.0030, 0.0055], np.float32) * (1.0 - lit)[..., None]
    rgb = np.clip(col, 0, 1) ** (1 / 2.2)
    edge = np.clip((1.0 - np.sqrt(r2)) * R * ss * 0.8 + 0.5, 0, 1)
    rgba = np.concatenate([rgb, edge[..., None]], -1)
    pm = rgba.copy()
    pm[..., :3] *= pm[..., 3:4]
    pm = pm.reshape(n, ss, n, ss, 4).mean(axis=(1, 3))
    al = pm[..., 3:4]
    pm[..., :3] = np.where(al > 1e-6, pm[..., :3] / np.maximum(al, 1e-6), 0)
    return pm.astype(np.float32)


def change(n, spec, RO, P):
    if n in (30, 32):
        RO.moon_img = moon_img                  # shot 30's large disc and shot 32's small one, one light
    if n == 28:                                  # the Earth the Moon goes round was a speck: enlarged, with its markers
        import rollout2 as R2
        R2.R28 = 100.0                          # ring and centre as accepted: the tag keeps its 40 px
        base = RO.SCENES[28]

        def scene(s, t):
            pr, st = base(s, t)
            big = {"sun": 1.45}                  # the Moon keeps its size: enlarged, it covered the tops of "the Moon" (review)
            pr = [dict(p, r=p["r"] * big[p["name"]]) if p.get("name") in big else p for p in pr]
            # "about 27 days" stays clear of the ring: nearer the globe than the builder's offset would put it
            x, y = next(p for p in pr if p.get("name") == "sun")["c"]        # the Earth's lit half faces the Sun marker
            st = dict(st, sun_rad=math.atan2(540.0 - y, x - 960.0))
            return [dict(p, xy=(p["xy"][0], 712.0)) if p.get("key") == "days" else p for p in pr], st
        RO.SCENES[28] = scene

        def picture(s, st, i, n_frames, params, prev=None):
            pic = R2.G.view("G-space", params, i, n_frames)
            R2.paste(pic, R2.I.earth_pole(R2.R28, 0.0, st["sun_rad"], R2.earth_params(params)), R2.E28[0], R2.E28[1])
            return pic
        RO.PICTURES[28] = picture
    if n == 30:                                  # the Sun stands still on the left, so nothing circles the Moon (contract: a plain disc)
        base30 = RO.SCENES[30]

        def scene30(s, t):
            pr, st = base30(s, t)
            return [p for p in pr if p.get("name") not in ("ground-dot", "orbit-ring")], st
        RO.SCENES[30] = scene30


def note_wrapper(n, under, grey):
    """Every source / schematic / status note: one size, one grey."""
    keys = NOTE_KEYS | EXTRA.get(n, set())

    def note(p):
        if n == 17 and p.get("role") != "credit":          # these were already larger than the note size: never made smaller
            return dict(p, colour=grey)
        return dict(p, role="small", colour=grey)

    def scene(s, t):
        pr, st = under(s, t)
        return [note(p) if p.get("k") == "text" and (p.get("key") in keys or p.get("role") == "credit") else p for p in pr], st
    return scene
