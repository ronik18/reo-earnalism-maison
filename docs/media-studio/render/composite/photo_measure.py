#!/usr/bin/env python3
"""Measures of the encoded shot 24 against the frames before encoding (run with python -I): integrity after encoding, frame-to-frame
change in the dark ground and the band, block-boundary ratio, and the evidence sheets.  photo_measure.py CLIP [--sheet DIR]"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import photo as X   # noqa: E402

REGIONS = {"dark_ground_below": (0, 1920, 660, 790), "dark_sky_left": (0, 700, 170, 440), "band": (0, 1920, 480, 620)}


def gray(a):
    return a.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)


def block_ratio(g, n):
    d = np.abs(np.diff(g, axis=1))
    cols = np.arange(d.shape[1])
    at = d[:, cols % n == n - 1].mean()
    off = d[:, cols % n != n - 1].mean()
    return float(at / off) if off > 0 else float("nan")


# ================================================================== shot 34 (contract v4 R-E8): photo_measure.py CLIP --shot 34 --frames DIR
# [--small CLIP390] [--out JSON] [--sheet DIR] [--cut33 MP4 --cut35 MP4]. Run with python -I. The lossless frames are the PNGs that
# photo.py 34 --out wrote; nothing here writes the repository except the evidence pictures under --sheet.

REGIONS34 = {"black_space": (100, 420, 520, 760), "ocean": (1080, 1200, 720, 790), "disc": (1300, 1800, 150, 550)}
# defect boxes of the matched-view review, in its 1920 crop E (= frame 0 of shot 34): (x0, y0, x1, y1)
DEFECTS34 = {"D1": ("limb streaks, outer limb band", (650, 440, 890, 640)), "D2": ("wide soft glow outside the limb", (1050, 30, 1290, 190)),
             "D3": ("dark flecks at the bottom edge", (850, 1000, 1090, 1080)), "D4": ("brushed thin cloud, lower centre", (710, 880, 1160, 1080)),
             "D5": ("JPEG blocking in smooth ocean", (1080, 720, 1200, 800))}


def _box_at(spec, box0, i):
    """A box given in frame 0's pixels, carried with the picture to frame i (the window moves right, the picture slides left)."""
    k = X.W / spec["photo"]["window"]["w"]
    dx = (X.window_box(spec, i)[0] - X.window_box(spec, 0)[0]) * k
    return (box0[0] - dx, box0[1], box0[2] - dx, box0[3])


def _crop(a, b):
    x0, y0, x1, y1 = [int(round(v)) for v in b]
    return a[max(0, y0):min(a.shape[0], y1), max(0, x0):min(a.shape[1], x1)]


def _lum(a):
    return X.luminance(a)


def _wcag(fg, bg):
    return (max(fg, bg) + 0.05) / (min(fg, bg) + 0.05)


def _glow_mask(fr0, alpha):
    """Picture pixels of the limb glow and the black space next to it: max code 2 to 90, no overlay, within 120 px of black."""
    m = fr0.max(axis=2)
    g = (m >= 2) & (m <= 90) & (alpha <= 0)
    return g


def _profile_steps(row):
    """Longest run of equal values and count of direction reversals in a 1-D profile (code values)."""
    d = np.diff(row.astype(np.int16))
    run, best = 1, 1
    for v in d:
        run = run + 1 if v == 0 else 1
        best = max(best, run)
    s = np.sign(d[d != 0])
    return best, int((np.diff(s) != 0).sum())


def main34():
    import hashlib
    argv = sys.argv
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d          # noqa: E731
    clip = Path(argv[1])
    fdir = Path(opt("--frames"))
    spec = X.load34()
    nf = int(spec["frames"])
    out = {"shot": 34, "clip": str(clip), "clip_sha256": X.C.sha256(clip), "frames_dir": str(fdir)}
    pre, alphas = [], []
    rebuilt_max, rebuilt_bad, free_n, cap_same, cap_ink = 0, 0, 0, 0, []
    capbox = X.caption_panel34(spec)
    ins = spec["inset"]
    worst_inset, worst_at, slack = -1, None, []
    for i in range(nf):
        fr = np.asarray(X.Image.open(fdir / f"shot-34-f{i:04d}.png").convert("RGB"))
        rendered, a, _ = X.render_frame34(spec, i, True)
        if not np.array_equal(fr, rendered):
            raise SystemExit(f"frame {i}: the PNG is not the frame photo.py renders")
        ph = X.photo_layer34(spec, i)                                       # rebuilt from the source by the recorded crop and filter
        free = a <= 0
        d = np.abs(fr.astype(np.int16) - ph.astype(np.int16)).max(axis=2)
        rebuilt_bad += int(((d > 0) & free).sum())
        rebuilt_max = max(rebuilt_max, int(d[free].max()))
        free_n += int(free.sum())
        opaque = _crop(a, capbox) >= 0.999                                  # the caption and its panel where the overlay is fully opaque
        c = _crop(fr, capbox)[opaque]
        if i == 0:
            cap0, op0 = c.copy(), opaque.copy()
        cap_same += int(np.array_equal(opaque, op0) and np.array_equal(c, cap0))
        cap_ink.append(int((_lum(c[None])[0] > 0.5).sum()))
        v = X.black_under(ph, ins["box"], ins["margin"])
        if v > worst_inset:
            worst_inset, worst_at = v, i
        m = ins["margin"]
        while m < 200 and X.black_under(ph, ins["box"], m + 1) <= ins["black_code_max"]:
            m += 1
        slack.append(m)
        pre.append(fr)
        alphas.append(a)
    pre = np.stack(pre)
    out["lossless_frames"] = {"count": nf, "frame_hashes_file_sha256": X.C.sha256(fdir.parent / "shot-34.frames.sha256")
                              if (fdir.parent / "shot-34.frames.sha256").exists() else None}
    out["picture_rebuilt_from_source"] = {"frames_checked": nf, "free_pixels": free_n, "differing_pixels": rebuilt_bad, "max_diff_code_values": rebuilt_max,
                                          "source_sha256": X.C.sha256(X.source_path34(spec)), "filter": "Lanczos (Pillow Image.LANCZOS, fractional box)",
                                          "crop_first": X.window_box(spec, 0), "crop_last": X.window_box(spec, nf - 1)}
    red = [X.reduction34(spec, i) for i in range(nf)]
    out["reduction"] = {"frames_checked": nf, "min_source_px_per_output_px": round(min(red), 6), "max": round(max(red), 6)}
    out["caption_lossless"] = {"frames_checked": nf, "frames_identical_to_frame_0_where_the_caption_panel_is_opaque": cap_same,
                               "opaque_pixels": int(op0.sum()), "panel_box": capbox,
                               "ink_pixels_min": min(cap_ink), "ink_pixels_max": max(cap_ink)}
    out["inset_clearance"] = {"frames_checked": nf, "box": ins["box"], "margin_px": ins["margin"], "threshold": f"max code value of any channel <= {ins['black_code_max']} of 255",
                              "worst_code_under_box_and_margin": worst_inset, "worst_frame": worst_at,
                              "largest_margin_still_black_min_over_frames": min(slack), "at_frame": int(np.argmin(slack))}
    # encode
    enc = X.decode(clip)
    out["encoded_frames"] = len(enc)
    def erode(mk, it=4):
        r = mk.copy()
        for _ in range(it):
            q = r.copy(); q[1:] &= r[:-1]; q[:-1] &= r[1:]; q[:, 1:] &= r[:, :-1]; q[:, :-1] &= r[:, 1:]; r = q
        return r
    dsum, dn, dmx = 0.0, 0, 0
    cap_enc = []
    for i in range(len(enc)):
        free = erode(alphas[i] <= 0)
        dd = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[free]
        dsum += float(dd.sum()); dn += dd.size; dmx = max(dmx, int(dd.max()))
        ce, cp = _crop(enc[i], capbox).astype(np.int16), _crop(pre[i], capbox).astype(np.int16)
        ink_e, ink_p = int((_lum(_crop(enc[i], capbox)) > 0.5).sum()), int((_lum(_crop(pre[i], capbox)) > 0.5).sum())
        cap_enc.append((float(np.abs(ce - cp).mean()), ink_e / max(ink_p, 1)))
    out["after_encoding"] = {"note": "no pixel-identity claim on the encode (X-EF-H4); differences are the codec's",
                             "picture_max_diff": dmx, "picture_mean_diff": round(dsum / dn, 4),
                             "caption_frames_checked": len(cap_enc), "caption_mean_abs_diff_max": round(max(c[0] for c in cap_enc), 3),
                             "caption_ink_ratio_min": round(min(c[1] for c in cap_enc), 4), "caption_ink_ratio_max": round(max(c[1] for c in cap_enc), 4)}
    # regions: frame-to-frame churn and block lattice
    out["frame_to_frame"], out["block_boundary_ratio"] = {}, {}
    for name, (x0, x1, y0, y1) in REGIONS34.items():
        p = pre[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        e = enc[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        churn = np.abs((e[1:] - e[:-1]) - (p[1:] - p[:-1]))
        out["frame_to_frame"][name] = {"mean_change_before": round(float(np.abs(np.diff(p, axis=0)).mean()), 3),
                                       "mean_change_after": round(float(np.abs(np.diff(e, axis=0)).mean()), 3),
                                       "codec_churn_mean": round(float(churn.mean()), 3), "codec_churn_p99.9": round(float(np.percentile(churn, 99.9)), 2),
                                       "codec_churn_max": round(float(churn.max()), 1)}
        out["block_boundary_ratio"][name] = {lab: {str(n): round(float(np.mean([block_ratio(gray(arr[i, y0:y1, x0:x1]), n) for i in range(0, nf, 4)])), 3)
                                                  for n in (8, 16)} for lab, arr in (("before", pre), ("after", enc))}
    # black space and glow: banding
    blk = enc[:, 520:760, 100:420]
    out["black_space"] = {"region": [100, 520, 420, 760], "before_values": sorted(set(np.unique(pre[:, 520:760, 100:420]).tolist())),
                          "after_values": sorted(set(np.unique(blk).tolist())), "after_max": int(blk.max())}
    gd = []
    steps = {"before": [], "after": []}
    for i in range(0, nf, 5):
        g = erode(_glow_mask(pre[i], alphas[i]), 2)
        dd = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[g]
        gd.append((float(dd.mean()), int(dd.max()), int(g.sum())))
        for y in (520, 600, 680, 760):                                     # profiles across the limb glow, black to disc
            xs = np.where(pre[i, y].max(axis=1) >= 2)[0]
            if not len(xs):
                continue
            x0 = max(int(xs[0]) - 20, 0)
            seg = slice(x0, x0 + 90)
            if (alphas[i][y, seg] > 0).any():
                continue
            for lab, arr in (("before", pre), ("after", enc)):
                steps[lab].append(_profile_steps(X.luminance(arr[i, y, seg][None])[0] * 255.0 // 1))
    out["glow_banding"] = {"frames_checked": len(gd), "mean_abs_diff_max": round(max(g[0] for g in gd), 3), "max_abs_diff": max(g[1] for g in gd),
                           "pixels_per_frame_min": min(g[2] for g in gd),
                           "profiles": len(steps["before"]),
                           "longest_flat_run_before_max": max(s[0] for s in steps["before"]), "longest_flat_run_after_max": max(s[0] for s in steps["after"]),
                           "reversals_before_mean": round(float(np.mean([s[1] for s in steps["before"]])), 2),
                           "reversals_after_mean": round(float(np.mean([s[1] for s in steps["after"]])), 2)}
    # text: blocking and ringing around the caption and the inset text
    def text_rects():
        cb = [X.P.text_box(p) for p in X.caption34_prims(spec)]
        ib = [X.P.text_box(p) for p in X.frame34_prims(spec, nf - 1) if p["k"] == "text" and p.get("part") == "inset"]
        return {"caption": cb, "inset": ib}
    out["text_encode"] = {}
    for name, bs in text_rects().items():
        r_b, r_a, dmax = [], [], 0
        for i in range(0, nf, 4):
            for b in bs:
                bb = (b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6)
                pc, ec = _crop(pre[i], bb), _crop(enc[i], bb)
                r_b.append(block_ratio(gray(pc), 8)); r_a.append(block_ratio(gray(ec), 8))
                dmax = max(dmax, int(np.abs(pc.astype(np.int16) - ec.astype(np.int16)).max()))
        out["text_encode"][name] = {"block_ratio_8_before": round(float(np.mean(r_b)), 3), "block_ratio_8_after": round(float(np.mean(r_a)), 3),
                                    "max_abs_diff_around_glyphs": dmax}
    # legibility at 390 px wide (the lane's phone measure: cap height at 390 px; contrast of the ink against its panel at that size)
    cap_px = X.P.cap_px(spec["caption"]["role"])
    leg = {"cap_height_px_at_1920": cap_px, "cap_height_px_at_390": round(cap_px * 390 / 1920, 2), "rule": "at least 6 px (R-E8; PHONE_CAP_MIN)"}
    for lab, fr in (("frame_0", pre[0]), ("frame_155", pre[-1])):
        sm = np.asarray(X.Image.fromarray(fr).resize((390, 219), X.Image.LANCZOS))
        k = 390 / 1920
        bx = (capbox[0] * k + 3, capbox[1] * k + 2, capbox[2] * k - 3, capbox[3] * k - 2)
        L = _lum(_crop(sm, bx))
        leg[lab] = {"ink_p99_luminance": round(float(np.percentile(L, 99)), 4), "panel_p10_luminance": round(float(np.percentile(L, 10)), 4),
                    "wcag_ink_vs_panel_at_390": round(_wcag(float(np.percentile(L, 99)), float(np.percentile(L, 10))), 2)}
    small = opt("--small")
    if small:
        r = X.subprocess.run(["ffmpeg", "-v", "error", "-i", small, "-vf", "scale=in_color_matrix=bt709:in_range=tv:out_range=pc", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
        sw = 390
        sh = len(r.stdout) // (sw * 3 * nf)
        sm = np.frombuffer(r.stdout, np.uint8).reshape(nf, sh, sw, 3)
        k = 390 / 1920
        bx = (capbox[0] * k + 3, capbox[1] * k * sh / 219 + 2, capbox[2] * k - 3, capbox[3] * k * sh / 219 - 2)
        ratios = []
        for i in range(nf):
            L = _lum(_crop(sm[i], bx))
            ratios.append(_wcag(float(np.percentile(L, 99)), float(np.percentile(L, 10))))
        leg["encoded_390_copy"] = {"size": [sw, sh], "frames": nf, "wcag_min": round(min(ratios), 2), "wcag_max": round(max(ratios), 2),
                                   "sha256": X.C.sha256(Path(small))}
    out["caption_legibility_390"] = leg
    # defects D1 to D5: in the window on which frames, how much of each box the overlays cover
    dfx = {}
    for dk, (what, b0) in DEFECTS34.items():
        inside, covered = [], []
        for i in range(nf):
            b = _box_at(spec, b0, i)
            vis = max(0.0, min(b[2], X.W) - max(b[0], 0)) * max(0.0, min(b[3], X.H) - max(b[1], 0))
            inside.append(vis / ((b0[2] - b0[0]) * (b0[3] - b0[1])))
            covered.append(float((_crop(alphas[i], b) > 0).mean()))
        dfx[dk] = {"what": what, "box_frame_0": b0, "box_frame_155": [round(v, 1) for v in _box_at(spec, b0, nf - 1)],
                   "in_window_share_min": round(min(inside), 3), "frames_in_window": int(sum(1 for v in inside if v > 0)),
                   "covered_by_overlay_share_min": round(min(covered), 3), "covered_by_overlay_share_max": round(max(covered), 3)}
    out["defects"] = dfx
    if "--sheet" in argv:
        sheets34(spec, pre, enc, Path(opt("--sheet")), opt("--cut33"), opt("--cut35"), out)
    js = json.dumps(out, indent=1)
    if opt("--out"):
        Path(opt("--out")).write_text(js + "\n", encoding="utf-8")
    print(js)
    return 0


def _label(im, txt, strip=28):
    """The picture with a label strip above it (the label never covers the picture)."""
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype(str(X.P.FONT_DIR / X.P.FACE["credit"]), 20)
    out = X.Image.new("RGB", (im.width, im.height + strip), (20, 20, 20))
    out.paste(im, (0, strip))
    ImageDraw.Draw(out).text((6, strip - 7), txt, font=f, fill=(243, 239, 230), anchor="ls")
    return out


def _save_small(im, path, limit=400_000):
    q = 88
    while True:
        if path.suffix == ".png":
            im.save(path, optimize=True)
        else:
            im.save(path, quality=q, subsampling=0)
        if path.stat().st_size < limit or q <= 50:
            return path
        if path.suffix == ".png":
            path = path.with_suffix(".jpg")
            continue
        q -= 8


def _first_last(mp4, last):
    r = X.subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", mp4],
                         capture_output=True, text=True, check=True)
    n = int(r.stdout.strip())
    k = n - 1 if last else 0
    r = X.subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"select=eq(n\\,{k}),scale=in_range=tv:out_range=pc", "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(X.H, X.W, 3), k, n


def sheets34(spec, pre, enc, D, cut33, cut35, out):
    """Small evidence pictures (each under 400 kB): cue frames, 390 px frames, the inset at 1:1, D1 to D5 crops, the encode's black space and
    glow with gain, and the two cuts."""
    Img = X.Image
    D.mkdir(parents=True, exist_ok=True)
    nf = len(pre)
    ev = {}
    cues = {c["action"]: c["t"] for c in spec["cues"]}
    picks = [("frame 0 (cut)", 0), ("highlight full", min(nf - 1, int(np.ceil((cues["highlight"] + 0.25) * 24)))),
             ("strike done", min(nf - 1, int(np.ceil((cues["strike"] + 0.25) * 24)))), ("second statement full", min(nf - 1, int(np.ceil((cues["day"] + 0.25) * 24)))),
             ("last frame", nf - 1)]
    sheet = Img.new("RGB", (1280, 3 * 388), (0, 0, 0))
    for k, (lab, i) in enumerate(picks + [("encoded, last frame", -1)]):
        fr = enc[nf - 1] if i == -1 else pre[i]
        t = _label(Img.fromarray(fr).resize((640, 360), Img.LANCZOS), f"{lab}: frame {nf - 1 if i == -1 else i}")
        sheet.paste(t, ((k % 2) * 640, (k // 2) * 388))
    ev["cues"] = str(_save_small(sheet, D / "shot-34-cues.jpg"))
    s390 = Img.new("RGB", (390 * 2 + 10, 219 + 28), (40, 40, 40))
    for k, i in enumerate((0, nf - 1)):
        s390.paste(_label(Img.fromarray(enc[i]).resize((390, 219), Img.LANCZOS), f"encoded frame {i}, 390 px wide"), (k * 400, 0))
    ev["390"] = str(_save_small(s390, D / "shot-34-390.png"))
    crop = Img.fromarray(pre[nf - 1]).crop((80, 50, 1010, 920))
    ev["inset_caption_1to1"] = str(_save_small(crop, D / "shot-34-overlays-1to1.jpg"))
    tiles = []
    for dk, (what, b0) in DEFECTS34.items():
        for i in (0, nf - 1):
            b = [int(round(v)) for v in _box_at(spec, b0, i)]
            c = Img.fromarray(pre[i]).crop(tuple(b))
            c = c.resize((c.width * 2, c.height * 2), Img.NEAREST) if c.width <= 240 else c
            tiles.append(_label(c, f"{dk} frame {i}"))
    wmax = max(t.width for t in tiles)
    rows = [(tiles[k], tiles[k + 1]) for k in range(0, len(tiles), 2)]
    hs = [max(a.height, b.height) for a, b in rows]
    dsh = Img.new("RGB", (2 * wmax + 10, sum(hs) + 10 * len(rows)), (40, 40, 40))
    y = 0
    for (a, b), h in zip(rows, hs):
        dsh.paste(a, (0, y)); dsh.paste(b, (wmax + 10, y)); y += h + 10
    ev["defects"] = str(_save_small(dsh, D / "shot-34-defects.jpg"))
    # black space and glow at gain 8, before and after the encode (frame 155, the tightest)
    box = (330, 500, 730, 780)                                            # black space, the glow and the limb, clear of every overlay
    pa = _label(Img.fromarray(np.clip(pre[nf - 1].astype(np.float32) * 4, 0, 255).astype(np.uint8)).crop(box), "frame 155 lossless, gain 4")
    ea = _label(Img.fromarray(np.clip(enc[nf - 1].astype(np.float32) * 4, 0, 255).astype(np.uint8)).crop(box), "frame 155 ProRes 422 HQ, gain 4")
    g = Img.new("RGB", (pa.width * 2 + 10, pa.height), (40, 40, 40))
    g.paste(pa, (0, 0)); g.paste(ea, (pa.width + 10, 0))
    ev["encode_gain"] = str(_save_small(g, D / "shot-34-encode-gain.jpg"))
    for name, mp4, last, ours in (("33-34", cut33, True, pre[0]), ("34-35", cut35, False, pre[nf - 1])):
        if not mp4:
            ev[f"cut_{name}"] = "neighbouring shot's frames not given"
            continue
        other, k, n = _first_last(mp4, last)
        a, b = (other, ours) if last else (ours, other)
        la = f"shot 33 frame {k} (last of {n})" if last else "shot 34 frame 155 (last)"
        lb = "shot 34 frame 0 (first)" if last else f"shot 35 frame {k} (first of {n})"
        c = Img.new("RGB", (1930, 568), (40, 40, 40))
        c.paste(_label(Img.fromarray(a).resize((960, 540), Img.LANCZOS), la), (0, 0))
        c.paste(_label(Img.fromarray(b).resize((960, 540), Img.LANCZOS), lb), (970, 0))
        ev[f"cut_{name}"] = {"picture": str(_save_small(c, D / f"shot-34-cut-{name}.jpg")), "neighbour_clip": mp4, "neighbour_sha256": X.C.sha256(Path(mp4))}
    out["evidence"] = {k: v for k, v in ev.items()}
    out["evidence_sizes"] = {Path(v if isinstance(v, str) else v["picture"]).name: Path(v if isinstance(v, str) else v["picture"]).stat().st_size
                             for v in ev.values() if (isinstance(v, str) and Path(v).exists()) or isinstance(v, dict)}


def main():
    if "--shot" in sys.argv and sys.argv[sys.argv.index("--shot") + 1] == "34":
        return main34()
    clip = Path(sys.argv[1])
    spec = X.load()
    enc = X.decode(clip)
    nf = len(enc)
    pre, frees = [], []
    for i in range(nf):
        fr, a, _ = X.render_frame(spec, i, True)
        pre.append(fr)
        frees.append(a <= 0)
    pre = np.stack(pre)
    out = {"frames": nf}
    # integrity after encoding, away from overlays (alpha zero and 4 px clear of any overlay)
    def binary_erosion(m, iterations=4):
        r = m.copy()
        for _ in range(iterations):
            q = r.copy()
            q[1:] &= r[:-1]; q[:-1] &= r[1:]; q[:, 1:] &= r[:, :-1]; q[:, :-1] &= r[:, 1:]
            r = q
        return r
    d_all, n_all, mx = 0.0, 0, 0
    for i in range(nf):
        free = binary_erosion(frees[i], iterations=4)
        d = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[free]
        d_all += float(d.sum())
        n_all += d.size
        mx = max(mx, int(d.max()))
    out["integrity_after_encoding"] = {"max_diff_code_values": mx, "mean_diff_code_values": round(d_all / n_all, 4)}
    # frame to frame change per region: before encoding and after, and the churn the codec adds
    out["frame_to_frame"] = {}
    for name, (x0, x1, y0, y1) in REGIONS.items():
        p = pre[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        e = enc[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        dp = np.abs(np.diff(p, axis=0))
        de = np.abs(np.diff(e, axis=0))
        churn = np.abs((e[1:] - e[:-1]) - (p[1:] - p[:-1]))
        out["frame_to_frame"][name] = {
            "mean_change_before_encode": round(float(dp.mean()), 3), "mean_change_after_encode": round(float(de.mean()), 3),
            "codec_churn_mean": round(float(churn.mean()), 3), "codec_churn_p99.9": round(float(np.percentile(churn, 99.9)), 2),
            "codec_churn_max": round(float(churn.max()), 1),
            "per_frame_churn_mean_max": round(float(churn.mean(axis=(1, 2)).max()), 3),
            "static_second_difference_before": round(float(np.abs(p[2:] - 2 * p[1:-1] + p[:-2]).mean()), 3),
            "static_second_difference_after": round(float(np.abs(e[2:] - 2 * e[1:-1] + e[:-2]).mean()), 3)}
    # block boundary ratio (1.0 = no block lattice) on every 4th frame
    out["block_boundary_ratio"] = {}
    for name, (x0, x1, y0, y1) in REGIONS.items():
        r = {}
        for lab, arr in (("before_encode", pre), ("after_encode", enc)):
            r[lab] = {str(n): round(float(np.mean([block_ratio(gray(arr[i, y0:y1, x0:x1]), n) for i in range(0, nf, 4)])), 3) for n in (8, 16)}
        out["block_boundary_ratio"][name] = r
    print(json.dumps(out, indent=1))
    if "--sheet" in sys.argv:
        D = Path(sys.argv[sys.argv.index("--sheet") + 1])
        D.mkdir(parents=True, exist_ok=True)
        np.save(D / "pre24.npy", pre[[0, 40, 87]]); np.save(D / "enc24.npy", enc[[0, 40, 87]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
