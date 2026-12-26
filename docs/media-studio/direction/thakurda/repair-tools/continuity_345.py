#!/usr/bin/env python3
"""Thakurda Version 2, scene f01s008: the timed shot 3 -> 4 -> 5 sequence for one candidate of shot 4.

Drops a candidate (a still, or a clip) into the shot 4 slot between the scene's existing shot 3 and shot 5 pictures,
under the real narration of 10.248 s to 23.629 s of the scene, and writes the measurements a reviewer takes first.
It judges nothing: it prepares the evidence for an independent reviewer. No generation, no paid call.

    python3 continuity_345.py --root <title root> --candidate <png|mp4> --label A_NEIGHBOUR --out <folder>
        [--crop-source <png> --crop-bbox x0,y0,x1,y1]     # criterion 4: SSIM against the enlarged crop

Writes <out>/continuity-345-<label>.mp4 (1920x1080, 24 fps, H.264 crf 15, AAC narration), a contact strip, the two
cut pairs and continuity-345-<label>.json. Reads the title root; writes only under --out.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np

from render_repairs import frame_at, sha256, smoother

W, H, FPS = 1920, 1080, 24
SCENE = "f01s008"
# shot spans of the scene plan (seconds in the scene); identical in the approved plan and in both section S plans
SPANS = {3: (10.248, 15.489), 4: (15.489, 19.163), 5: (19.163, 23.629)}
CAMERA = {3: {"zoom": 0.04}, 4: {"zoom": 0.03}, 5: {"zoom": -0.05, "zoom0": 1.17}}
NEIGHBOURS = {
    3: ("edit/edit-thakurda-v2-f01s008-round3d-20261217/f01s008-3--c1.png",
        "0e202be74821b58f09c0c22553ca9fa0c8a48e08644d2313b45e0ab0695433b6"),
    5: ("edit/edit-thakurda-v2-f01s008-round4b-20261217/f01s008-5--c1.png",
        "669dbc9d28dea10456f3b871ef0eac5d0f339a7859369a0dd358ca5fe5b23dc4"),
}
PIECES = "jobs/narration-elevenlabs-4c5a4e84-u5/pieces"
VOICE = {   # unit piece, its start in the scene, sha256 (film/film-01/voice/f01s008.scene-voice.json)
    "f01s008-001": ("f01s008-001#0.wav", 0.85, "f175a6da92ec0b21c8d724056fdce50d38f60521c316b0321395f1a4ed3929f5"),
    "f01s008-002": ("f01s008-002#0.wav", 15.489417, "b266a424f18f26ee87f34e0765a1cb3db9c175c3a751af4d0559c7f78caf4653"),
}
EXPECT = {   # what the plans and the fixed section 4 criteria say the reviewer should find; filled by eye
    "shot3": "the young and the elder neighbour seated, both facing screen right; the chouki at the right edge sets the axis",
    "shot4_A_NEIGHBOUR": "head and shoulders, face height 35 to 60 per cent of the frame; looking screen right and slightly up; "
                         "mouth open as if speaking; grey hair at least 20 L* lighter than the curled black moustache; beige "
                         "chadar with maroon border on his left shoulder; collared white shirt; exactly one face; no hand",
    "shot4_B_KAILAS": "bald crown, a white tuft above each ear, white curled moustache, standing-collar kurta, chadar with "
                      "two grey stripes on the left shoulder; seated on the carved chouki; looking screen left and slightly "
                      "down; distinct from shot 1 and shot 8; exactly one face; no hand artefact",
    "shot5": "from the doorway: backs of the neighbours, Kailas babu small, centre left, on the carved chouki",
}


def frames_of(span):
    return int(round(span[1] * FPS)) - int(round(span[0] * FPS))


def cover_box(sw, sh, scale):
    w = min(sw, sh * W / H) / scale
    h = w * H / W
    return [sw / 2 - w / 2, sh / 2 - h / 2, sw / 2 + w / 2, sh / 2 + h / 2]


def glide_frames(img, n, zoom=0.0, zoom0=1.0):
    """The film's flat glide: cover crop, 1.03 base, scale zoom0 * (1 + zoom * e), smootherstep."""
    sh, sw = img.shape[:2]
    for i in range(n):
        e = smoother(i / max(1, n - 1))
        yield frame_at(img, cover_box(sw, sh, 1.03 * zoom0 * (1 + zoom * e)))


def clip_frames(path, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                          f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-pix_fmt", "bgr24",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    got = len(raw) // (W * H * 3)
    if got < n:
        raise SystemExit(f"candidate clip plays {got} frames, the slot needs {n}: a clip is never frozen, looped or slowed")
    arr = np.frombuffer(raw, np.uint8)[: n * W * H * 3].reshape(n, H, W, 3)
    yield from arr


def lab_mean(bgr):
    lab = cv2.cvtColor(bgr.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    return [round(float(lab[..., k].mean()), 2) for k in range(3)]


def delta_e(a, b):
    return round(float(np.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))), 2)


def sharpness(bgr):
    return round(float(cv2.Laplacian(cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()), 1)


def flat_noise(bgr):
    """Grain: standard deviation of the fine detail (luma minus a 1.5 px blur) over the flattest half of the frame."""
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hp = g - cv2.GaussianBlur(g, (0, 0), 1.5)
    grad = cv2.GaussianBlur(np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1)), (0, 0), 3)
    return round(float(hp[grad <= np.median(grad)].std()), 3)


def ssim(a, b):
    a, b = a.astype(np.float64), b.astype(np.float64)
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    mu_a, mu_b = cv2.GaussianBlur(a, (11, 11), 1.5), cv2.GaussianBlur(b, (11, 11), 1.5)
    va = cv2.GaussianBlur(a * a, (11, 11), 1.5) - mu_a ** 2
    vb = cv2.GaussianBlur(b * b, (11, 11), 1.5) - mu_b ** 2
    cov = cv2.GaussianBlur(a * b, (11, 11), 1.5) - mu_a * mu_b
    return float((((2 * mu_a * mu_b + c1) * (2 * cov + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2))).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--crop-source")
    ap.add_argument("--crop-bbox")
    a = ap.parse_args()
    root, out = Path(a.root), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    stills = {}
    for n, (rel, want) in NEIGHBOURS.items():
        if sha256(root / rel) != want:
            raise SystemExit(f"shot {n} still {rel} does not match its pinned sha256")
        stills[n] = cv2.imread(str(root / rel))
    for key, (name, _, want) in VOICE.items():
        if sha256(root / PIECES / name) != want:
            raise SystemExit(f"narration piece {name} is missing or does not match its pinned sha256 (media-pull {PIECES})")
    cand = Path(a.candidate)
    is_clip = cand.suffix.lower() in (".mp4", ".mov", ".webm", ".mkv")
    n3, n4, n5 = (frames_of(SPANS[k]) for k in (3, 4, 5))
    cand_img = None if is_clip else cv2.imread(str(cand))
    seq = {3: list(glide_frames(stills[3], n3, **CAMERA[3])),
           4: list(clip_frames(cand, n4)) if is_clip else list(glide_frames(cand_img, n4, **CAMERA[4])),
           5: list(glide_frames(stills[5], n5, **CAMERA[5]))}
    # narration: 10.248 s to 23.629 s of the scene voice, from the two unit pieces at their scene positions
    p1, s1, _ = VOICE["f01s008-001"]
    p2, s2, _ = VOICE["f01s008-002"]
    a_in, cut = SPANS[3][0] - s1, s2 - s1
    wav = out / f"narration-345-{a.label}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(root / PIECES / p1), "-i", str(root / PIECES / p2),
                    "-filter_complex", f"[0:a]atrim={a_in:.6f}:{cut:.6f},asetpts=PTS-STARTPTS[a];[a][1:a]concat=n=2:v=0:a=1,"
                    f"apad,atrim=0:{(n3 + n4 + n5) / FPS:.6f}[o]", "-map", "[o]", "-ar", "48000", str(wav)], check=True)
    mp4 = out / f"continuity-345-{a.label}.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r",
                          str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "medium", "-crf", "15",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4)],
                         stdin=subprocess.PIPE)
    for k in (3, 4, 5):
        for f in seq[k]:
            p.stdin.write(np.ascontiguousarray(f).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    wav.unlink()
    def third(f):
        return cv2.resize(f, (640, 360), interpolation=cv2.INTER_AREA)
    strip = np.vstack([np.hstack([third(seq[k][0]), third(seq[k][len(seq[k]) // 2]), third(seq[k][-1])]) for k in (3, 4, 5)])
    cv2.imwrite(str(out / f"continuity-345-{a.label}.strip.jpg"), strip, [cv2.IMWRITE_JPEG_QUALITY, 90])
    for name, (x, y) in {"cut-3-4": (seq[3][-1], seq[4][0]), "cut-4-5": (seq[4][-1], seq[5][0])}.items():
        cv2.imwrite(str(out / f"continuity-345-{a.label}.{name}.jpg"),
                    cv2.resize(np.hstack([x, y]), (1920, 540), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 90])
    timing = json.loads((root / "film/film-01/shots" / f"{SCENE}.timing.json").read_text(encoding="utf-8"))
    def words(span):
        return [r["text"] for r in timing["timing"] if min(r["end"], span[1]) - max(r["start"], span[0]) > 0.12]
    def side(f):
        return {"lab_mean": lab_mean(f), "sharpness": sharpness(f), "flat_noise": flat_noise(f)}
    m = {k: {"first": side(seq[k][0]), "last": side(seq[k][-1])} for k in (3, 4, 5)}
    means4 = np.array([cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).mean() for f in seq[4]])
    doc = {
        "schema": "earnalism.direction.continuity-345.v1", "label": a.label, "verdict": None,
        "note": "evidence for an independent reviewer; nothing here is an acceptance",
        "candidate": {"file": cand.name, "sha256": sha256(cand), "kind": "clip" if is_clip else "still",
                      "size": None if is_clip else [int(cand_img.shape[1]), int(cand_img.shape[0])]},
        "sequence": {"file": mp4.name, "sha256": sha256(mp4), "frames": n3 + n4 + n5, "fps": FPS,
                     "shots": {str(k): {"frames": frames_of(SPANS[k]), "seconds": round(SPANS[k][1] - SPANS[k][0], 3),
                                        "scene_in": SPANS[k][0], "scene_out": SPANS[k][1], "words": words(SPANS[k])}
                               for k in (3, 4, 5)}},
        "cut_rhythm": {"breaths_in_span": [b for b in timing["breaths"] if SPANS[3][0] <= b["start"] <= SPANS[5][1]],
                       "cut_3_4_at": SPANS[4][0], "cut_4_5_at": SPANS[5][0],
                       "note": "cut 3-4 is the join of two narration units; cut 4-5 should fall inside a breath"},
        "measured": {
            "cut_3_4": {"delta_e": delta_e(m[3]["last"]["lab_mean"], m[4]["first"]["lab_mean"]),
                        "delta_L": round(m[4]["first"]["lab_mean"][0] - m[3]["last"]["lab_mean"][0], 2),
                        "sharpness_ratio": round(m[4]["first"]["sharpness"] / max(1e-6, m[3]["last"]["sharpness"]), 3),
                        "flat_noise_3": m[3]["last"]["flat_noise"], "flat_noise_4": m[4]["first"]["flat_noise"]},
            "cut_4_5": {"delta_e": delta_e(m[4]["last"]["lab_mean"], m[5]["first"]["lab_mean"]),
                        "delta_L": round(m[5]["first"]["lab_mean"][0] - m[4]["last"]["lab_mean"][0], 2),
                        "sharpness_ratio": round(m[4]["last"]["sharpness"] / max(1e-6, m[5]["first"]["sharpness"]), 3),
                        "flat_noise_4": m[4]["last"]["flat_noise"], "flat_noise_5": m[5]["first"]["flat_noise"]},
            "reference_cut_3_5": {"delta_e": delta_e(m[3]["last"]["lab_mean"], m[5]["first"]["lab_mean"]),
                                  "note": "the grade step the two neighbours have between themselves"},
            "shot4_mean_L": round(float(np.mean([lab_mean(f)[0] for f in seq[4][:: max(1, n4 // 8)]])), 2),
            "shot4_daylight_criterion": "section 4, criterion 2: frame mean L* at least 65 (the scene's daylight stills measure 67 to 78)",
            "shot4_flicker_max_luma_step": round(float(np.abs(np.diff(means4)).max()), 3),
            "frames": m,
        },
        "by_eye": {   # the reviewer fills these on the strip and the sequence; null means not yet judged
            "expected": {"shot3": EXPECT["shot3"], "shot4": EXPECT.get("shot4_" + a.label), "shot5": EXPECT["shot5"]},
            "eyeline_direction": {"shot3": None, "shot4": None, "shot5": None},
            "principal_screen_x": {"shot3": None, "shot4": None, "shot5": None,
                                   "how": "face centre of the person the viewer follows, 0 = left edge, 1 = right edge"},
            "screen_direction_holds_across_cuts": None,
            "posture": {"seated_or_standing_consistent": None, "chouki_is_the_carved_one": None},
            "costume": {"chadar_colour_and_side": None, "shirt_or_kurta": None, "hair_and_moustache": None},
            "exactly_one_face_in_shot4": None, "no_hand_limb_or_mouth_artefact": None,
            "address_is_readable_in_3_4_5": None, "native_resolution_inspected": None,
            "emotional_effect": None, "phone_size_read": None,
        },
    }
    if a.crop_source and a.crop_bbox and not is_clip:
        x0, y0, x1, y1 = (int(v) for v in a.crop_bbox.split(","))
        crop = cv2.imread(str(a.crop_source))[y0:y1, x0:x1]
        g = cv2.cvtColor(cand_img, cv2.COLOR_BGR2GRAY)
        best = 0.0
        ch, cw = crop.shape[:2]
        for frac in (0.35, 0.45, 0.6):   # the crop enlarged to the face heights the criteria allow, slid over the frame
            hh = int(g.shape[0] * frac * ch / (0.75 * ch))
            ww = int(hh * cw / ch)
            t = cv2.cvtColor(cv2.resize(crop, (ww, hh), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2GRAY)
            if hh > g.shape[0] or ww > g.shape[1]:
                continue
            r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)
            _, _, _, (bx, by) = cv2.minMaxLoc(r)
            best = max(best, ssim(g[by:by + hh, bx:bx + ww], t))
        doc["measured"]["ssim_against_enlarged_crop"] = {"value": round(best, 3), "criterion": "section 4, criterion 4: at most 0.85",
                                                         "method": "best match of the enlarged crop over the frame at three sizes"}
    (out / f"continuity-345-{a.label}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"sequence": mp4.name, "sha256": doc["sequence"]["sha256"], "frames": n3 + n4 + n5,
                      "cut_3_4": doc["measured"]["cut_3_4"], "cut_4_5": doc["measured"]["cut_4_5"],
                      "shot4_mean_L": doc["measured"]["shot4_mean_L"]}))


if __name__ == "__main__":
    main()
