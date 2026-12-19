#!/usr/bin/env python3
"""Measures of an encoded limb shot (23 or 56) against the frames before encoding (run with python -I):
  limb_measure.py SHOT CLIP     integrity after encoding away from overlays, frame-to-frame change and codec churn per region,
                                block-boundary ratio at 8 and 16 px, longest flat luma run in a sky column (banding), overshoot at the limb."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "vector")]
import limbshots as L   # noqa: E402
import photo as X       # noqa: E402

REGIONS = {"limb_band": (0, 1920, 440, 660), "dark_ground_right": (1100, 1900, 700, 1000), "dark_sky_left": (700, 1000, 60, 180)}


def gray(a):
    return a.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)


def block_ratio(g, n):
    d = np.abs(np.diff(g, axis=1))
    cols = np.arange(d.shape[1])
    off = d[:, cols % n != n - 1].mean()
    return float(d[:, cols % n == n - 1].mean() / off) if off > 0 else float("nan")


def flat_run(col):
    best = run = 1
    for a, b in zip(col[:-1], col[1:]):
        run = run + 1 if a == b else 1
        best = max(best, run)
    return best


def erode(m, k=4):
    r = m.copy()
    for _ in range(k):
        q = r.copy()
        q[1:] &= r[:-1]; q[:-1] &= r[1:]; q[:, 1:] &= r[:, :-1]; q[:, :-1] &= r[:, 1:]
        r = q
    return r


def legal_black(clip, frees, nf):
    """Decodes the clip's luma at 10 bits and counts pixels below legal black (Y 64): in areas free of overlays and under overlays;
    also the refusal text of limbshots.legal_black_problems for the whole clip."""
    import subprocess
    raw = subprocess.run(["nice", "-n", "10", "ffmpeg", "-v", "error", "-threads", "2", "-i", str(clip), "-f", "rawvideo", "-pix_fmt", "yuv422p10le", "-"],
                         capture_output=True, check=True).stdout
    # the clip's own pixel format, so no range conversion: each frame is Y (1080 x 1920) then Cb and Cr (1080 x 960 each), 16 bit samples
    y = np.frombuffer(raw, "<u2").reshape(nf, 1080 * 1920 * 2)[:, :1080 * 1920].reshape(nf, 1080, 1920)
    sub = y < 64
    free = np.stack(frees)
    return {"below_64_free_of_overlays": int((sub & free).sum()), "below_64_under_or_near_overlays": int((sub & ~free).sum()),
            **L.legal_black_report(y), "refusal": L.legal_black_problems(y)}


def main():
    shot, clip = int(sys.argv[1]), Path(sys.argv[2])
    spec = L.load(shot)
    enc = X.decode(clip)
    nf = len(enc)
    out = {"shot": shot, "frames": nf, "frames_expected": int(spec["frames"])}
    pre = np.zeros_like(enc)
    frees = []
    for i in range(nf):
        fr, a, _ = L.render_frame(spec, i, True)
        pre[i] = fr
        frees.append(a <= 0)
    d_sum, n_px, mx, p = 0.0, 0, 0, []
    for i in range(nf):
        free = erode(frees[i])
        d = np.abs(enc[i].astype(np.int16) - pre[i].astype(np.int16)).max(axis=2)[free]
        d_sum += float(d.sum()); n_px += d.size; mx = max(mx, int(d.max()))
        p.append(float(np.percentile(d, 99.9)))
    out["integrity_after_encoding"] = {"max_diff_code_values": mx, "mean_diff_code_values": round(d_sum / n_px, 4), "p99.9_worst_frame": round(max(p), 1)}
    out["frame_to_frame"] = {}
    for name, (x0, x1, y0, y1) in REGIONS.items():
        pa = pre[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        ea = enc[:, y0:y1, x0:x1].astype(np.float32).mean(axis=3)
        churn = np.abs((ea[1:] - ea[:-1]) - (pa[1:] - pa[:-1]))
        out["frame_to_frame"][name] = {"mean_change_before_encode": round(float(np.abs(np.diff(pa, axis=0)).mean()), 3),
                                       "mean_change_after_encode": round(float(np.abs(np.diff(ea, axis=0)).mean()), 3),
                                       "codec_churn_mean": round(float(churn.mean()), 3), "codec_churn_max": round(float(churn.max()), 1),
                                       "second_difference_before": round(float(np.abs(pa[2:] - 2 * pa[1:-1] + pa[:-2]).mean()), 3),
                                       "second_difference_after": round(float(np.abs(ea[2:] - 2 * ea[1:-1] + ea[:-2]).mean()), 3)}
    out["block_boundary_ratio"] = {}
    for name, (x0, x1, y0, y1) in REGIONS.items():
        out["block_boundary_ratio"][name] = {lab: {str(n): round(float(np.mean([block_ratio(gray(arr[i, y0:y1, x0:x1]), n) for i in range(0, nf, 4)])), 3)
                                                   for n in (8, 16)} for lab, arr in (("before_encode", pre), ("after_encode", enc))}
    # banding: longest run of equal luma code values down a sky column (y 440 to 620, x 300 and 1700 on frames 0, mid, last), before and after
    fl = {}
    for lab, arr in (("before_encode", pre), ("after_encode", enc)):
        fl[lab] = max(flat_run(np.rint(gray(arr[i, 440:620, x])).astype(int)) for i in (0, nf // 2, nf - 1) for x in (300, 1700))
    out["longest_flat_luma_run_px_sky_column"] = fl
    # ringing at the limb: largest overshoot of the encode beyond the pre-encode column profile in the band, free of overlays
    ov = []
    for i in (0, nf // 2, nf - 1):
        free = erode(frees[i])
        diff = (gray(enc[i]) - gray(pre[i]))[440:660]
        f = free[440:660]
        ov.append((float(diff[f].max()), float(diff[f].min())))
    out["limb_band_encode_minus_pre_luma_max_min_(frames_0_mid_last)"] = ov
    out["legal_black_Y64_10bit"] = legal_black(clip, frees, nf)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
