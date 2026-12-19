#!/usr/bin/env python3
"""Measures of the encoded shots 24 and 34 against their frames before encoding (run with python -I): integrity after encoding,
frame-to-frame change, block-boundary ratio, text and the black beside it, legal range, cuts and the evidence sheets.

  photo_measure.py CLIP [--frames DIR] [--compare CLIP_B] [--out JSON] [--sheet DIR --name NAME] [--cut23 MOV --cut25 MP4]   (shot 24)
  photo_measure.py CLIP --shot 34 --frames DIR [--same-as SHA256_FILE] [--compare CLIP_B] [--small CLIP390] [--out JSON]
                   [--sheet DIR --name NAME] [--cut33 MP4 --cut35 MP4]

--compare measures a second encode of the same frames with the same code, so two encoder settings sit side by side."""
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


def _erode(mk, it=4):
    r = mk.copy()
    for _ in range(it):
        q = r.copy(); q[1:] &= r[:-1]; q[:-1] &= r[1:]; q[:, 1:] &= r[:, :-1]; q[:, :-1] &= r[:, 1:]; r = q
    return r


def _dilate(mk, it=8):
    return ~_erode(~mk, it)


def _y10(clip, nf):
    raw = X.subprocess.run(["ffmpeg", "-v", "error", "-threads", "1", "-i", str(clip), "-f", "rawvideo", "-pix_fmt", "yuv422p10le", "-"],
                           capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<u2").reshape(nf, X.H * X.W * 2)[:, :X.H * X.W].reshape(nf, X.H, X.W)


def encode_side(clip, pre, alphas, regions, texts, zone, black_max=2):
    """The encode measures of one clip against the same pre-encode frames: the picture away from overlays, regions (churn, block
    ratio), text (block ratio, largest difference), the black ground beside the text inside `zone` (x0, y0, x1, y1): 8 x 8 block
    means lifted above the frame before encoding and single-pixel lifts, and the lane's legal-range report with where the pixels
    below Y 64 lie."""
    import limbshots as L
    nf = len(pre)
    enc = X.decode(clip)
    out = {"clip": str(clip), "clip_sha256": X.C.sha256(Path(clip)), "frames": len(enc)}
    dsum, dn, dmx = 0.0, 0, 0
    for i in range(nf):
        free = _erode(alphas[i] <= 0)
        dd = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[free]
        dsum += float(dd.sum()); dn += dd.size; dmx = max(dmx, int(dd.max()))
    out["picture_away_from_overlays"] = {"max_diff": dmx, "mean_diff": round(dsum / dn, 4)}
    out["regions"] = {}
    for name, (x0, x1, y0, y1) in regions.items():
        pp = pre[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        ee = enc[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        churn = np.abs((ee[1:] - ee[:-1]) - (pp[1:] - pp[:-1]))
        r = {"codec_churn_mean": round(float(churn.mean()), 3), "codec_churn_p99.9": round(float(np.percentile(churn, 99.9)), 2),
             "codec_churn_max": round(float(churn.max()), 1)}
        for lab, arr in (("before", pre), ("after", enc)):
            r[f"block_ratio_{lab}"] = {str(n): round(float(np.mean([block_ratio(gray(arr[i, y0:y1, x0:x1]), n) for i in range(0, nf, 4)])), 3) for n in (8, 16)}
        out["regions"][name] = r
    out["text"] = {}
    for name, bs in texts.items():
        r_b, r_a, dmax = [], [], 0
        for i in range(0, nf, 4):
            for b in bs:
                bb = (b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6)
                pc, ec = _crop(pre[i], bb), _crop(enc[i], bb)
                r_b.append(block_ratio(gray(pc), 8)); r_a.append(block_ratio(gray(ec), 8))
                dmax = max(dmax, int(np.abs(pc.astype(np.int16) - ec.astype(np.int16)).max()))
        out["text"][name] = {"block_ratio_8_before": round(float(np.mean(r_b)), 3), "block_ratio_8_after": round(float(np.mean(r_a)), 3),
                             "max_abs_diff_around_glyphs": dmax}
    # the black ground beside the text: picture pixels with no overlay whose value before encoding is black (max code <= black_max)
    x0, y0, x1, y1 = [int(v) for v in zone]
    x0, y0 = x0 - x0 % 8, y0 - y0 % 8
    worst_block, worst_px, blocks_over, at = 0.0, 0.0, 0, None
    for i in range(nf):
        p_ = pre[i, y0:y1, x0:x1].astype(np.float32)
        e_ = enc[i, y0:y1, x0:x1].astype(np.float32)
        ground = (alphas[i][y0:y1, x0:x1] <= 0) & (p_.max(axis=2) <= black_max)
        lift = np.where(ground, (e_ - p_).max(axis=2), 0.0)
        h, w = (lift.shape[0] // 8) * 8, (lift.shape[1] // 8) * 8
        lb = lift[:h, :w].reshape(h // 8, 8, w // 8, 8).sum(axis=(1, 3))
        gb = ground[:h, :w].reshape(h // 8, 8, w // 8, 8).sum(axis=(1, 3))
        mean = np.where(gb >= 32, lb / np.maximum(gb, 1), 0.0)
        n_over = int((mean > 2.5).sum())
        if float(mean.max()) > worst_block:
            worst_block, at = float(mean.max()), i
        blocks_over = max(blocks_over, n_over)
        worst_px = max(worst_px, float(lift.max()))
    out["black_beside_text"] = {"zone": [x0, y0, x1, y1], "ground": f"no overlay and max code <= {black_max} before encoding",
                                "block_mean_lift_max": round(worst_block, 2), "at_frame": at, "blocks_over_2.5_max_per_frame": blocks_over,
                                "pixel_lift_max": round(worst_px, 1)}
    del enc
    y = _y10(clip, nf)
    frees = np.stack([a <= 0 for a in alphas])
    near = np.stack([_dilate(a > 0, 8) for a in alphas])
    inzone = np.zeros(frees.shape[1:], bool); inzone[y0:y1, x0:x1] = True
    low = y < 64
    out["legal_range_10bit"] = {"below_64_free_of_overlays_and_8px_clear": int((low & ~near).sum()),
                                "below_64_under_or_within_8px_of_overlays": int((low & near).sum()),
                                "below_64_in_zone_beside_text": int((low & inzone[None]).sum()),
                                "pre_encode_overlay_pixels_below_legal_black": sum(len(L.pre_encode_black_problems(pre[i], ~frees[i])) for i in range(nf)),
                                **L.legal_black_report(y), "refusal": L.legal_black_problems(y)}
    return out


def phase_shift(a, b):
    """Horizontal and vertical shift (px) of grey picture b against a, by phase correlation (positive x: b moved right)."""
    fa, fb = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    r = fb * np.conj(fa)
    c = np.fft.ifft2(r / np.maximum(np.abs(r), 1e-9)).real
    yy, xx = np.unravel_index(np.argmax(c), c.shape)
    h, w = c.shape
    return (xx if xx <= w // 2 else xx - w), (yy if yy <= h // 2 else yy - h)


# ================================================================== shot 34 (contract v4 R-E8): photo_measure.py CLIP --shot 34 --frames DIR
# [--small CLIP390] [--out JSON] [--sheet DIR] [--cut33 MP4 --cut35 MP4]. Run with python -I. The lossless frames are the PNGs that
# photo.py 34 --out wrote; nothing here writes the repository except the evidence pictures under --sheet.

# regions (x0, x1, y0, y1) in output px: the black space below the inset (revision 2's layout), the disc; the ocean is D5's box at frame 0
REGIONS34 = {"black_space": (100, 300, 580, 720), "disc": (1300, 1800, 150, 550)}
# defect boxes of the matched-view review, in its 1920 crop E (= frame 0 of revision 1: window x 0, y 936, 3328 wide): (x0, y0, x1, y1).
# They are carried to the source and back into each frame of the current window (_box_at), so they stay on the same ground.
REVIEW_CROP34 = (0.0, 936.0, 3328.0)
DEFECTS34 = {"D1": ("limb streaks, outer limb band", (650, 440, 890, 640)), "D2": ("wide soft glow outside the limb", (1050, 30, 1290, 190)),
             "D3": ("dark flecks at the bottom edge", (850, 1000, 1090, 1080)), "D4": ("brushed thin cloud, lower centre", (710, 880, 1160, 1080)),
             "D5": ("JPEG blocking in smooth ocean", (1080, 720, 1200, 800))}


def _box_at(spec, box0, i):
    """A box of the review's crop E carried through the source to frame i of the current window (the window moves right, the picture
    slides left)."""
    rx, ry, rw = REVIEW_CROP34
    kr = rw / X.W
    wb = X.window_box(spec, i)
    k = X.W / (wb[2] - wb[0])
    sx = [rx + box0[0] * kr, ry + box0[1] * kr, rx + box0[2] * kr, ry + box0[3] * kr]
    return ((sx[0] - wb[0]) * k, (sx[1] - wb[1]) * k, (sx[2] - wb[0]) * k, (sx[3] - wb[1]) * k)


def _clear_margin(ph, box, m0, top):
    m = m0
    while m < 200 and X.black_under(ph, box, m + 1) <= top:
        m += 1
    return m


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
    if opt("--same-as"):                                                   # the frame-hash list of an earlier build of the same frames
        mine = sorted(X.C.sha256(fdir / f"shot-34-f{i:04d}.png") + "  " + f"shot-34-f{i:04d}.png" for i in range(nf))
        theirs = sorted(l for l in Path(opt("--same-as")).read_text(encoding="utf-8").splitlines() if l.strip())
        out["frames_equal_to"] = {"file": opt("--same-as"), "file_sha256": X.C.sha256(Path(opt("--same-as"))), "frames": nf,
                                  "all_equal": mine == theirs, "differing": sum(1 for a, b in zip(mine, theirs) if a != b)}
    pre, alphas = [], []
    rebuilt_max, rebuilt_bad, free_n, cap_same, cap_ink = 0, 0, 0, 0, []
    capbox = X.caption_unit34(spec)
    ins = spec["inset"]
    cap = spec["caption"]
    worst_inset, worst_at, slack = -1, None, []
    worst_cap, worst_cap_at, cap_slack = -1, None, []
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
        opaque = _crop(a, capbox) >= 0.999                                  # the caption where the overlay is fully opaque (glyph cores)
        c = _crop(fr, capbox)[opaque]
        if i == 0:
            cap0, op0 = c.copy(), opaque.copy()
        cap_same += int(np.array_equal(opaque, op0) and np.array_equal(c, cap0))
        cap_ink.append(int((_lum(c[None])[0] > 0.5).sum()))
        v = X.black_under(ph, ins["box"], ins["margin"])
        if v > worst_inset:
            worst_inset, worst_at = v, i
        slack.append(_clear_margin(ph, ins["box"], ins["margin"], ins["black_code_max"]))
        v = X.black_under(ph, capbox, cap["margin"])
        if v > worst_cap:
            worst_cap, worst_cap_at = v, i
        cap_slack.append(_clear_margin(ph, capbox, cap["margin"], cap["black_code_max"]))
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
    out["caption_lossless"] = {"frames_checked": nf, "frames_identical_to_frame_0_where_the_caption_is_opaque": cap_same,
                               "opaque_pixels": int(op0.sum()), "caption_unit_box": capbox, "panel": bool(cap.get("panel")),
                               "ink_pixels_min": min(cap_ink), "ink_pixels_max": max(cap_ink)}
    out["inset_clearance"] = {"frames_checked": nf, "box": ins["box"], "margin_px": ins["margin"], "threshold": f"max code value of any channel <= {ins['black_code_max']} of 255",
                              "worst_code_under_box_and_margin": worst_inset, "worst_frame": worst_at,
                              "largest_margin_still_black_min_over_frames": min(slack), "at_frame": int(np.argmin(slack))}
    out["caption_clearance"] = {"frames_checked": nf, "box": [round(v, 2) for v in capbox], "margin_px": cap["margin"],
                                "threshold": f"max code value of any channel <= {cap['black_code_max']} of 255",
                                "worst_code_under_box_and_margin": worst_cap, "worst_frame": worst_cap_at,
                                "largest_margin_still_black_min_over_frames": min(cap_slack), "at_frame": int(np.argmin(cap_slack))}
    tb = X.P.tag_box({"strings": {}, "case_tag": spec["case_tag"]})
    out["layout"] = {"tag": [round(v, 1) for v in tb], "caption_unit": [round(v, 1) for v in capbox], "caption_lines": cap["lines"],
                     "inset": ins["box"], "subtitle_zone_top": X.C.CAPTION_TOP, "title_safe": list(X.P.SAFE)}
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
    # the lane's legal-range rule (root, 18 December 2026): the clip's own 10-bit luma, EBU R 103 tolerance; counts below Y 64 reported
    import limbshots as L
    raw = X.subprocess.run(["ffmpeg", "-v", "error", "-threads", "2", "-i", str(clip), "-f", "rawvideo", "-pix_fmt", "yuv422p10le", "-"],
                           capture_output=True, check=True).stdout
    y10 = np.frombuffer(raw, "<u2").reshape(nf, X.H * X.W * 2)[:, :X.H * X.W].reshape(nf, X.H, X.W)
    frees = np.stack([al <= 0 for al in alphas])
    out["legal_range_10bit"] = {"below_64_free_of_overlays": int(((y10 < 64) & frees).sum()), "below_64_under_or_near_overlays": int(((y10 < 64) & ~frees).sum()),
                                "pre_encode_overlay_pixels_below_legal_black": sum(len(L.pre_encode_black_problems(pre[i], ~frees[i])) for i in range(nf)),
                                **L.legal_black_report(y10), "refusal": L.legal_black_problems(y10)}
    del raw, y10, frees
    out["after_encoding"] = {"note": "no pixel-identity claim on the encode (X-EF-H4); differences are the codec's",
                             "picture_max_diff": dmx, "picture_mean_diff": round(dsum / dn, 4),
                             "caption_frames_checked": len(cap_enc), "caption_mean_abs_diff_max": round(max(c[0] for c in cap_enc), 3),
                             "caption_ink_ratio_min": round(min(c[1] for c in cap_enc), 4), "caption_ink_ratio_max": round(max(c[1] for c in cap_enc), 4)}
    # regions: frame-to-frame churn and block lattice
    out["frame_to_frame"], out["block_boundary_ratio"] = {}, {}
    d5 = [int(round(v)) for v in _box_at(spec, DEFECTS34["D5"][1], 0)]
    regions = dict(REGIONS34, ocean=(d5[0], d5[2], d5[1], d5[3]))
    out["regions"] = regions
    for name, (x0, x1, y0, y1) in regions.items():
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
    bx0, bx1, by0, by1 = REGIONS34["black_space"]
    blk = enc[:, by0:by1, bx0:bx1]
    out["black_space"] = {"region": [bx0, by0, bx1, by1], "before_values": sorted(set(np.unique(pre[:, by0:by1, bx0:bx1]).tolist())),
                          "after_values": sorted(set(np.unique(blk).tolist())), "after_max": int(blk.max())}
    gd = []
    steps = {"before": [], "after": []}
    for i in range(0, nf, 5):
        g = erode(_glow_mask(pre[i], alphas[i]), 2)
        dd = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[g]
        gd.append((float(dd.mean()), int(dd.max()), int(g.sum())))
        for y in (600, 680, 760, 840):                                     # profiles across the limb glow, black to disc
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
    ip = X.P.cap_px(ins["role"])
    leg = {"cap_height_px_at_1920": cap_px, "cap_height_px_at_390": round(cap_px * 390 / 1920, 2), "rule": "at least 6 px (R-E8; PHONE_CAP_MIN)",
           "inset_cap_height_px_at_1920": ip, "inset_cap_height_px_at_390": round(ip * 390 / 1920, 2),
           "tag_cap_height_px_at_390": round(X.P.cap_px("tag") * 390 / 1920, 2) if "tag" in getattr(X.P, "FACE", {}) else None}
    for lab, fr in (("frame_0", pre[0]), ("frame_155", pre[-1])):
        sm = np.asarray(X.Image.fromarray(fr).resize((390, 219), X.Image.LANCZOS))
        k = 390 / 1920
        bx = (capbox[0] * k + 3, capbox[1] * k + 2, capbox[2] * k - 3, capbox[3] * k - 2)
        L = _lum(_crop(sm, bx))
        leg[lab] = {"ink_p99_luminance": round(float(np.percentile(L, 99)), 4), "background_p10_luminance": round(float(np.percentile(L, 10)), 4),
                    "wcag_ink_vs_background_at_390": round(_wcag(float(np.percentile(L, 99)), float(np.percentile(L, 10))), 2)}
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
        dfx[dk] = {"what": what, "box_review_crop_E": b0, "box_frame_0": [round(v, 1) for v in _box_at(spec, b0, 0)],
                   "box_frame_155": [round(v, 1) for v in _box_at(spec, b0, nf - 1)],
                   "in_window_share_min": round(min(inside), 3), "frames_in_window": int(sum(1 for v in inside if v > 0)),
                   "covered_by_overlay_share_min": round(min(covered), 3), "covered_by_overlay_share_max": round(max(covered), 3)}
    out["defects"] = dfx
    if opt("--compare"):
        texts = text_rects()
        cb = X.caption_unit34(spec)
        zone = (max(0, cb[0] - 30), max(0, cb[1] - 30), cb[2] + 30, cb[3] + 30)
        sides = {}
        for lab, c in (("this_clip", clip), ("compare_clip", Path(opt("--compare")))):
            sides[lab] = encode_side(c, pre, alphas, regions, texts, zone)
            sides[lab]["encoder"] = opt("--label" if lab == "this_clip" else "--compare-label", "")
        out["encode_side_by_side"] = sides
    if "--sheet" in argv:
        sheets34(spec, pre, enc, Path(opt("--sheet")), opt("--cut33"), opt("--cut35"), out, opt("--name", "shot-34"))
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


def sheets34(spec, pre, enc, D, cut33, cut35, out, name="shot-34"):
    nm = name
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
    ev["cues"] = str(_save_small(sheet, D / f"{name}-cues.jpg"))
    s390 = Img.new("RGB", (390 * 2 + 10, 219 + 28), (40, 40, 40))
    for k, i in enumerate((0, nf - 1)):
        s390.paste(_label(Img.fromarray(enc[i]).resize((390, 219), Img.LANCZOS), f"encoded frame {i}, 390 px wide"), (k * 400, 0))
    ev["390"] = str(_save_small(s390, D / f"{name}-390.png"))
    crop = Img.fromarray(pre[nf - 1]).crop((80, 40, 900, 580))
    ev["inset_caption_1to1"] = str(_save_small(crop, D / f"{name}-overlays-1to1.jpg"))
    tiles = []
    for dk, (what, b0) in DEFECTS34.items():
        for i in (0, nf - 1):
            b = [int(round(v)) for v in _box_at(spec, b0, i)]
            c = Img.fromarray(pre[i]).crop(tuple(b))
            c = c.resize((c.width * 2, c.height * 2), Img.NEAREST) if c.width <= 240 else c
            tiles.append(_label(c, f"{dk} frame {i}"))
        if dk == "D4":                                                    # D4 as a phone shows it: the encoded frame at 390 px wide, enlarged 4x
            for i in (0, nf - 1):
                k = 390 / X.W
                b = [int(round(v * k)) for v in _box_at(spec, b0, i)]
                sm = Img.fromarray(enc[i]).resize((390, 219), Img.LANCZOS).crop(tuple(b))
                tiles.append(_label(sm.resize((sm.width * 4, sm.height * 4), Img.NEAREST), f"D4 frame {i}, encoded, 390 px wide, 4x"))
    wmax = max(t.width for t in tiles)
    rows = [(tiles[k], tiles[k + 1]) for k in range(0, len(tiles), 2)]
    hs = [max(a.height, b.height) for a, b in rows]
    dsh = Img.new("RGB", (2 * wmax + 10, sum(hs) + 10 * len(rows)), (40, 40, 40))
    y = 0
    for (a, b), h in zip(rows, hs):
        dsh.paste(a, (0, y)); dsh.paste(b, (wmax + 10, y)); y += h + 10
    ev["defects"] = str(_save_small(dsh, D / f"{name}-defects.jpg"))
    # black space and glow at gain 8, before and after the encode (frame 155, the tightest)
    box = (250, 580, 650, 860)                                            # black space, the glow and the limb, clear of every overlay
    pa = _label(Img.fromarray(np.clip(pre[nf - 1].astype(np.float32) * 4, 0, 255).astype(np.uint8)).crop(box), "frame 155 lossless, gain 4")
    ea = _label(Img.fromarray(np.clip(enc[nf - 1].astype(np.float32) * 4, 0, 255).astype(np.uint8)).crop(box), "frame 155 ProRes 422 HQ, gain 4")
    g = Img.new("RGB", (pa.width * 2 + 10, pa.height), (40, 40, 40))
    g.paste(pa, (0, 0)); g.paste(ea, (pa.width + 10, 0))
    ev["encode_gain"] = str(_save_small(g, D / f"{name}-encode-gain.jpg"))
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
        ev[f"cut_{name}"] = {"picture": str(_save_small(c, D / f"{nm}-cut-{name}.jpg")), "neighbour_clip": mp4, "neighbour_sha256": X.C.sha256(Path(mp4))}
    out["evidence"] = {k: v for k, v in ev.items()}
    out["evidence_sizes"] = {Path(v if isinstance(v, str) else v["picture"]).name: Path(v if isinstance(v, str) else v["picture"]).stat().st_size
                             for v in ev.values() if (isinstance(v, str) and Path(v).exists()) or isinstance(v, dict)}


def main():
    if "--shot" in sys.argv and sys.argv[sys.argv.index("--shot") + 1] == "34":
        return main34()
    argv = sys.argv
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d          # noqa: E731
    clip = Path(argv[1])
    spec = X.load()
    enc = X.decode(clip)
    nf = len(enc)
    pre, frees, alphas = [], [], []
    fdir = Path(opt("--frames")) if opt("--frames") else None
    png_equal = 0
    for i in range(nf):
        fr, a, _ = X.render_frame(spec, i, True)
        if fdir is not None:
            png_equal += int(np.array_equal(np.asarray(Image.open(fdir / f"shot-24-f{i:04d}.png").convert("RGB")), fr))
        pre.append(fr)
        frees.append(a <= 0)
        alphas.append(a)
    pre = np.stack(pre)
    out = {"shot": 24, "clip": str(clip), "clip_sha256": X.C.sha256(clip), "frames": nf}
    if fdir is not None:
        rebuilt_bad = 0
        for i in range(nf):
            d = np.abs(pre[i].astype(np.int16) - X.photo_layer(spec, i).astype(np.int16)).max(axis=2)
            rebuilt_bad += int(((d > 0) & frees[i]).sum())
        out["lossless_frames"] = {"dir": str(fdir), "frames_equal_to_this_code_render": png_equal, "of": nf,
                                  "frame_hashes_file_sha256": X.C.sha256(fdir.parent / "shot-24.frames.sha256") if (fdir.parent / "shot-24.frames.sha256").exists() else None,
                                  "picture_rebuilt_from_source_differing_pixels": rebuilt_bad,
                                  "crop_first": X.window_box(spec, 0), "crop_last": X.window_box(spec, nf - 1)}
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
    # clearances on every frame: the inset's lower edge above the band's top, the caption's top under the band's bottom
    ins = tuple(spec["inset"]["box"])
    cap = [X.P.text_box(p) for p in X.static_prims(spec) if p.get("part") == "caption"]
    gi, gc = [], []
    for i in range(nf):
        ph = X.photo_layer(spec, i)
        top, _ = X.band_extent(ph, int(ins[0]), int(ins[2]))
        _, cbot = X.band_extent(ph, int(min(b[0] for b in cap)), int(max(b[2] for b in cap)))
        gi.append(top - ins[3]); gc.append(min(b[1] for b in cap) - cbot)
    out["clearance"] = {"required_px": X.CLEAR, "inset_gap_min": int(min(gi)), "inset_gap_min_frame": int(np.argmin(gi)),
                        "caption_gap_min": int(min(gc)), "caption_gap_min_frame": int(np.argmin(gc))}
    # drift: the window's motion and the picture's measured motion on screen (phase correlation of the band, 8 frames apart)
    wb0, wb1 = X.window_box(spec, 0), X.window_box(spec, nf - 1)
    k = X.W / (wb0[2] - wb0[0])
    band = REGIONS["band"]
    sh = [phase_shift(gray(pre[i, band[2]:band[3], band[0]:band[1]]), gray(pre[i + 8, band[2]:band[3], band[0]:band[1]]))[0] / 8 for i in range(0, nf - 8, 8)]
    out["drift"] = {"window_x_first": wb0[0], "window_x_last": wb1[0], "screen_px_per_frame": round(-(wb1[0] - wb0[0]) * k / (nf - 1), 3),
                    "measured_screen_px_per_frame_mean": round(float(np.mean(sh)), 3), "sign": "positive = the picture moves right on screen"}
    cut23 = opt("--cut23")
    if cut23:
        m23 = Path(cut23).with_name("shot-23.manifest.json")
        if m23.exists():
            w23 = json.loads(m23.read_text())
            f23, l23 = w23["windows"]["first"], w23["windows"]["last"]
            out["drift"]["shot_23_screen_px_per_frame"] = round(-(l23[0] - f23[0]) * X.W / (f23[2] - f23[0]) / (w23["frames"] - 1), 3)
    texts = {"caption": cap, "inset": [X.P.text_box(p) for p in X.frame_prims(spec, nf - 1) if p["k"] == "text" and p.get("part") == "inset"]}
    zone = (96, 790, 1100, 912)                                                # the black ground beside the caption (review R24-01: x 100 to 1090, y 800 to 905)
    regions = {k_: v for k_, v in REGIONS.items()}
    del enc
    sides = {"this_clip": encode_side(clip, pre, alphas, regions, texts, zone)}
    sides["this_clip"]["encoder"] = opt("--label", "")
    if opt("--compare"):
        sides["compare_clip"] = encode_side(Path(opt("--compare")), pre, alphas, regions, texts, zone)
        sides["compare_clip"]["encoder"] = opt("--compare-label", "")
    out["encode_side_by_side"] = sides
    if "--sheet" in argv:
        out["evidence"] = sheets24(spec, pre, Path(clip), Path(opt("--sheet")), opt("--name", "shot-24"), cut23, opt("--cut25"), opt("--compare"))
    js = json.dumps(out, indent=1)
    if opt("--out"):
        Path(opt("--out")).write_text(js + "\n", encoding="utf-8")
    print(js)
    return 0


def sheets24(spec, pre, clip, D, name, cut23, cut25, compare):
    """390 px frames, the black beside the caption at gain 8 (before encoding, this clip, the compared clip), and the two cuts."""
    Img = X.Image
    D.mkdir(parents=True, exist_ok=True)
    nf = len(pre)
    enc = X.decode(clip)
    ev = {}
    s390 = Img.new("RGB", (390 * 2 + 10, 219 + 28), (40, 40, 40))
    for k, i in enumerate((0, nf - 1)):
        s390.paste(_label(Img.fromarray(enc[i]).resize((390, 219), Img.LANCZOS), f"encoded frame {i}, 390 px wide"), (k * 400, 0))
    ev["390"] = str(_save_small(s390, D / f"{name}-390.png"))
    box = (96, 780, 700, 912)
    i = 44
    rows = [("frame 44 before encoding, gain 8", pre[i]), ("frame 44 this encode, gain 8", enc[i])]
    if compare:
        rows.append(("frame 44 compared encode, gain 8", X.decode(Path(compare))[i]))
    tiles = [_label(Img.fromarray(np.clip(fr.astype(np.float32) * 8, 0, 255).astype(np.uint8)).crop(box), lab) for lab, fr in rows]
    g = Img.new("RGB", (tiles[0].width, sum(t.height + 6 for t in tiles)), (40, 40, 40))
    y = 0
    for t in tiles:
        g.paste(t, (0, y)); y += t.height + 6
    ev["caption_black_gain8"] = str(_save_small(g, D / f"{name}-caption-black-gain8.png"))
    for cname, mp4, last, ours in (("23-24", cut23, True, enc[0]), ("24-25", cut25, False, enc[nf - 1])):
        if not mp4:
            continue
        other, k, n = _first_last(mp4, last)
        a, b = (other, ours) if last else (ours, other)
        la = f"shot 23 frame {k} (last of {n})" if last else f"shot 24 frame {nf - 1} (last)"
        lb = "shot 24 frame 0 (first)" if last else f"shot 25 frame {k} (first of {n})"
        c = Img.new("RGB", (1930, 568), (40, 40, 40))
        c.paste(_label(Img.fromarray(a).resize((960, 540), Img.LANCZOS), la), (0, 0))
        c.paste(_label(Img.fromarray(b).resize((960, 540), Img.LANCZOS), lb), (970, 0))
        ev[f"cut_{cname}"] = {"picture": str(_save_small(c, D / f"{name}-cut-{cname}.jpg")), "neighbour_clip": mp4, "neighbour_sha256": X.C.sha256(Path(mp4))}
    ev["sizes"] = {Path(v if isinstance(v, str) else v["picture"]).name: Path(v if isinstance(v, str) else v["picture"]).stat().st_size
                   for v in list(ev.values())}
    return ev


if __name__ == "__main__":
    sys.exit(main())
