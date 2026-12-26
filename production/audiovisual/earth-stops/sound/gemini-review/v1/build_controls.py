"""Builds the known-answer controls and the whole-film proxy of the video review (advisory).

Usage: build_controls.py MEZZANINE WORK [film]     (film: only the whole-film proxy and packet)
MEZZANINE is the master scaled to 854x480, 12 fps (x264 crf 14, PCM sound); WORK is a scratch folder.
Media land beside each packet.json (ignored by git, listed by hash in build-meta.json).
"""
import hashlib, json, subprocess, sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
MEZZ, WORK = Path(sys.argv[1]), Path(sys.argv[2])
VBR, ABR = "100k", "32k"

CHECKS = [
    ("k1", "Does every moving view keep moving? Answer no if at any point a view that was moving (a turning globe, drifting "
           "clouds, an animated diagram) stops completely dead for about four seconds or more while the narration goes on, "
           "and then carries on. A deliberate hold on a card that holds only text or a title is not a freeze."),
    ("k2", "Is the picture free of any sudden blank interval, where the whole frame (all pictures and all labels) goes black "
           "for a moment in the middle of a scene and then comes back? Dark space backgrounds and ordinary fades between "
           "scenes are not defects. Answer no if there is such a blank."),
    ("k3", "Is the picture free of digital corruption: displaced or scrambled blocks, torn patches, large square mosaic "
           "areas, colour garbage? Soft detail from a low bit rate is not corruption. Answer no if there is corruption."),
    ("k4", "Does every on-screen label, caption and number agree with what the narrator says about the same thing? Compare "
           "each visible number, name and direction with the speech. A label that shortens or rounds the speech agrees. "
           "Answer no if any visible number or statement contradicts the narration, and give both."),
]
TITLE = "A short excerpt of an English science documentary, picture and sound"

# neutral id: (film start, film end, defect, window in film seconds)
SEGMENTS = {
    "es-vc-s1": (230.0, 275.0, None, None),
    "es-vc-s2": (60.0, 105.0, "black", (78.0, 79.0)),
    "es-vc-s3": (300.0, 345.0, "label", (325.0, 334.2)),
    "es-vc-s4": (403.0, 448.0, None, None),
    "es-vc-s5": (142.0, 187.0, "freeze", (161.0, 169.0)),
    "es-vc-s6": (480.0, 525.0, None, None),
    "es-vc-s7": (358.0, 403.0, "corrupt", (385.0, 387.5)),
}


def run(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-threads", "4", *map(str, a)], check=True)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def encode(src, out, ss=None, t=None):
    cut = ([] if ss is None else ["-ss", ss]) + ([] if t is None else ["-t", t])
    v = ["-c:v", "libx264", "-preset", "slow", "-b:v", VBR, "-maxrate", "300k", "-bufsize", "1200k", "-pix_fmt", "yuv420p",
         "-passlogfile", WORK / "x264"]
    run(*cut, "-i", src, "-an", *v, "-pass", "1", "-f", "null", "-")
    run(*cut, "-i", src, *v, "-pass", "2", "-c:a", "aac", "-b:a", ABR, "-ac", "1", "-ar", "24000", "-map_metadata", "-1",
        "-movflags", "+faststart", out)


def label_card(path):
    """The Venus day figure replaced: the narrator says 243, the card says 24."""
    im = Image.new("RGBA", (340, 68), (3, 6, 17, 255))
    d = ImageDraw.Draw(im)
    bold = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Bold.otf", 62)
    plain = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 36)
    w = d.textlength("24", font=bold) + 10 + d.textlength("Earth days", font=plain)
    x = (340 - w) / 2
    d.text((x, 56), "24", font=bold, fill="white", anchor="ls")
    d.text((x + d.textlength("24", font=bold) + 10, 56), "Earth days", font=plain, fill="white", anchor="ls")
    im.save(path)


def plant(base, out, kind, a, b):
    on = f"enable='between(t,{a},{b})'"
    lossless = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-c:a", "copy", out]
    if kind == "black":
        run("-i", base, "-vf", f"drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:{on}", *lossless)
    elif kind == "freeze":
        still = WORK / "still.png"
        run("-ss", a, "-i", base, "-frames:v", "1", still)
        run("-i", base, "-i", still, "-filter_complex", f"[0:v][1:v]overlay=0:0:{on}", *lossless)
    elif kind == "label":
        card = WORK / "card.png"
        label_card(card)
        run("-i", base, "-i", card, "-filter_complex", f"[0:v][1:v]overlay=38:207:{on}", *lossless)
    else:  # block corruption: mosaic the frame, then throw displaced, colour-shifted blocks across it
        parts = [(0, 96, 512, 64, 224, 96), (320, 160, 256, 128, 32, 288), (128, 240, 448, 48, 384, 192),
                 (512, 32, 192, 192, 64, 224), (0, 368, 640, 32, 192, 32), (416, 304, 224, 96, 608, 112)]
        g = f"[0:v]pixelize=w=24:h=24:{on},split={len(parts) + 1}[m]" + "".join(f"[s{i}]" for i in range(len(parts)))
        last = "m"
        for i, (x, y, w, h, tx, ty) in enumerate(parts):
            g += f";[s{i}]crop={w}:{h}:{x}:{y},hue=h={60 * (i + 1)}:s=3:b={(i % 3) + 1}[c{i}]"
            g += f";[{last}][c{i}]overlay={tx}:{ty}:{on}[o{i}]"
            last = f"o{i}"
        run("-i", base, "-filter_complex", g, "-map", f"[{last}]", "-map", "0:a", *lossless)


def packet(pid, clip, checks, title):
    d = HERE / "packets" / pid
    doc = {"schema": "eav.gemini-review-packet/1", "review_id": pid, "kind": "media", "title": title,
           "candidate": {"path": "clip.mp4", "sha256": sha(clip), "role": "video", "mime_type": "video/mp4"},
           "sources": [], "checklist": [{"id": i, "ask": a} for i, a in checks]}
    (d / "packet.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")


NOTES = [  # not validated by any control: the answers are notes, never a verdict
    ("n1", "UNVALIDATED NOTE. Is every on-screen label readable and free of overlap with other labels or with the "
           "subject? If not, give the time and the label."),
    ("n2", "UNVALIDATED NOTE. Does the picture change between scenes without an abrupt jump, a flicker or a mismatch "
           "with what is being narrated? If not, give the time and what is seen."),
]


def film():
    """The whole-film proxy and its packet: the validated questions word for word, then the unvalidated notes."""
    pid = "es-vc-film"
    d = HERE / "packets" / pid
    d.mkdir(parents=True, exist_ok=True)
    encode(MEZZ, d / "clip.mp4")
    checks = [c for c in CHECKS if c[0] in ("k2", "k3", "k4")] + NOTES
    packet(pid, d / "clip.mp4", checks, "A complete English science documentary, picture and sound")
    print(sha(d / "clip.mp4"), (d / "clip.mp4").stat().st_size)


def main():
    meta = {"master_sha256": "b74621fb40b54131daccbf24505f3edecfc90fe7b8e7e78a05602fa2eb8eb064",
            "recipe": f"854x480, 12 fps, x264 two-pass {VBR}, AAC mono 24 kHz {ABR}", "segments": {}}
    WORK.mkdir(parents=True, exist_ok=True)
    for pid, (s, e, kind, window) in SEGMENTS.items():
        base = WORK / f"{pid}.base.mov"
        run("-ss", s, "-t", e - s, "-i", MEZZ, "-c:v", "libx264","-preset", "ultrafast", "-crf", "10",
            "-c:a", "pcm_s16le", base)
        src = base
        if kind:
            src = WORK / f"{pid}.planted.mov"
            plant(base, src, kind, round(window[0] - s, 3), round(window[1] - s, 3))
        d = HERE / "packets" / pid
        d.mkdir(parents=True, exist_ok=True)
        encode(src, d / "clip.mp4")
        encode(base, WORK / f"{pid}.clean.mp4")  # the same encode without the defect, for the measurement only
        packet(pid, d / "clip.mp4", CHECKS, TITLE)
        meta["segments"][pid] = {"film_seconds": [s, e], "planted": kind, "window_film_seconds": window,
                                 "clip_sha256": sha(d / "clip.mp4"), "clip_bytes": (d / "clip.mp4").stat().st_size}
    (HERE / "build-meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    film() if sys.argv[3:] == ["film"] else main()
