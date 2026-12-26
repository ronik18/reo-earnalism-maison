#!/usr/bin/env python3
"""The film's two vertical (9:16) Shorts, cut from the final master file. No network, no paid call, nothing generated.

    python3 -B production/audiovisual/earth-stops/release/cut_shorts_v20.py [MASTER.mp4] [--out DIR]
            [--only s1|s2] [--stills] [--expect-mix SHA256]

The master is taken only on the terms of sound/gemini-review/v20/build_packets.check_master: its sidecar names these
bytes, states release_master and names mix 7 (--expect-mix: for a test on an older master), and the caption track muxed
in it equals the caption file the sidecar names.  The captions, the shot boundaries (the sidecar's edit list), the
next-film picture and the end score are all read from that record.

Each Short is re-laid for a tall screen.  The 16:9 frame is cut into its picture and its lettering, and each piece is
placed on the 1080x1920 canvas; every word of the film's own lettering is its own pixels, none is rewritten.  A frame
with anything bright outside the placed pieces is refused, so lettering is not silently cropped away.  Sound is the
master's own for the same range; captions are burnt in and also written as an SRT.  Cuts fall on whole sentences.  End
sequence as in references/bookends.md: (Short 2: 1.5 s glimpse of the next film,) 3 s logo video, 3 s Like and Follow.
The small emblem is on the film and glimpse frames, over no lettering.  Each Short is at most 20 s in all.

Writes <out>/earth-short-<n>.mp4, .srt and .json (default out: release/media/v20).  --stills writes PNGs for a look and
runs the lettering check on every film frame, without encoding.  These are a maker's cuts: nothing here is reviewed or
accepted, and nothing is published.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

from PIL import Image, ImageChops, ImageDraw, ImageFont  # noqa: E402

HERE = Path(__file__).resolve().parent
TITLE = HERE.parent
REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "skills/earnalism-audiovisual/software/scripts"))
sys.path.insert(0, str(TITLE / "sound/gemini-review/v20"))
import build_packets  # noqa: E402
import watermark  # noqa: E402

sha = build_packets.sha
INTRO = REPO / "skills/earnalism-video/software/assets/standard-intro/v1/portrait.mp4"
FONTS = TITLE / "rights/fonts"
W, H, FPS = 1080, 1920, 24
SW, SH = 1920, 1080
MAX_FRAMES = 20 * FPS
CREAM, GOLD, GREY, RED, MAROON = (255, 247, 234), (230, 194, 122), (176, 184, 198), (200, 16, 46), (122, 10, 10)
CAPTION_Y = 1455              # three lines of 60 px end at 1635, above the strip the apps draw over
BRIGHT, BRIGHT_LIMIT = 90, 120   # luma, and how many brighter pixels may lie outside the placed pieces (stars)
HOLD_MAX = 12                 # frames of a neighbouring shot, at a cut's edge, shown as the held previous picture

# Shot -> the pieces of its 1920x1080 frame: (source box, centre x on the Short, top y, scale, boxes erased from this
# piece because another piece carries them or they are the edge of a neighbour).
LAYOUTS = {
    22: [((100, 55, 710, 160), 540, 372, 0.80, []),                      # the case tag
         ((820, 85, 1830, 915), 540, 465, 0.84, []),                     # orbit diagram and its labels
         ((100, 235, 800, 650), 285, 1168, 0.68, []),                    # side notes
         ((100, 665, 800, 915), 795, 1220, 0.68, [])],                   # schematic inset
    61: [((100, 55, 340, 160), 540, 372, 0.90, []),                      # "Today"
         ((478, 30, 1478, 1055), 540, 465, 0.70, [(1440, 740, 1478, 900)]),            # the globe
         ((100, 665, 478, 900), 319, 1192, 1.00, []),                    # "rendered from satellite data ..."
         ((1440, 640, 1835, 895), 757, 1190, 1.00, [(1440, 640, 1478, 740)])],         # dots and "single days vary"
    62: [((100, 55, 340, 160), 540, 372, 0.90, []),                      # "Today"
         ((100, 195, 870, 262), 540, 520, 1.00, []),                     # "TIDES: THE MAIN BRAKE"
         ((600, 180, 1830, 910), 540, 640, 0.878, [(600, 180, 868, 252)])],            # globe, arrows, Moon, labels
}

# `first` and `last` find the whole sentences in the muxed captions, so moved cue times are followed.
SHORTS = {
    "s1": {"first": "With no turning,", "last": "against the fixed stars.", "shots": [22],
           "head": ["IF EARTH HAD NO SPIN,", "WHERE WOULD THE SUN GO?"], "glimpse": 0,
           "cta": "The full film answers it"},
    "s2": {"first": "And although Earth's spin is slowing", "last": "biggest influence on those tides.",
           "shots": [61, 62], "head": ["IS EARTH'S SPIN", "SLOWING DOWN?"], "glimpse": 36,
           "cta": "More Earth questions soon"},
}


def font(name: str, size: int):
    return ImageFont.truetype(str(FONTS / name), size)


def bold(size):
    return font("InterDisplay-Bold.otf", size)


def semi(size):
    return font("Inter-SemiBold.otf", size)


def regular(size):
    return font("Inter-Regular.otf", size)


def seconds(stamp: str) -> float:
    h, m, s = stamp.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def srt_time(t: float) -> str:
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def timed_cues(text: str):
    """[(start, end, lines joined by newline)] in seconds."""
    out = []
    for stamps, body in build_packets.cues(text):
        a, b = stamps.split(" --> ")
        out.append((seconds(a), seconds(b), body))
    return out


def select(cues, spec):
    """The cue indices and master frame range [first, end) of one Short's sentences."""
    flat = [" ".join(c[2].split()) for c in cues]
    starts = [i for i, t in enumerate(flat) if t.startswith(spec["first"])]
    if len(starts) != 1:
        sys.exit(f"REFUSED: {len(starts)} cues start {spec['first']!r}")
    i = starts[0]
    j = next((k for k in range(i, len(flat)) if flat[k].endswith(spec["last"])), None)
    if j is None or (i and not flat[i - 1].endswith((".", "?", "!"))):
        sys.exit(f"REFUSED: the sentences from {spec['first']!r} to {spec['last']!r} are not whole in the captions")
    before = cues[i - 1][1] if i else 0.0
    after = cues[j + 1][0] if j + 1 < len(cues) else cues[j][1] + 1
    first = math.ceil(max(cues[i][0] - 0.10, before) * FPS - 1e-6)
    end = math.floor(min(cues[j][1] + 0.10, after) * FPS + 1e-6)
    return (i, j), first, end


def load_edl(side):
    name, want = side["edl"]["file"], side["edl"]["sha256"]
    for p in sorted(TITLE.glob(f"master-v*/edl/{Path(name).name}")):
        if sha(p) == want:
            shots = json.loads(p.read_text(encoding="utf-8"))["shots"]
            return [(int(s["shot"]), s["start_frame"], s["start_frame"] + s["frames"]) for s in shots]
    sys.exit(f"REFUSED: the edit list {name} the master was built with is not in master-v*/edl")


def end_sources(side):
    """The next-film picture, its title lines and the score passage, as the master's end sequence records them."""
    end = side["end_sequence"]
    got = {s["role"]: s for s in end["sources"]}
    for role in ("glimpse", "score"):
        p = REPO / got[role]["path"]
        if not p.is_file() or sha(p) != got[role]["sha256"]:
            sys.exit(f"REFUSED: the end sequence's {role} file is missing or changed: {got[role]['path']}")
    return got["glimpse"], got["score"], end["next"]


def decode(path, start, count, vf, size):
    """`count` RGB frames of `path` from frame `start` of the 24 fps timeline."""
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-ss", f"{max(start - 0.5, 0) / FPS:.6f}", "-i", str(path),
           "-map", "0:v:0", "-vf", vf, "-fps_mode", "passthrough", "-frames:v", str(count), "-f", "rawvideo", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = size[0] * size[1] * 3
    got = 0
    for _ in range(count):
        raw = proc.stdout.read(n)
        if len(raw) < n:
            break
        got += 1
        yield Image.frombytes("RGB", size, raw)
    proc.stdout.close()
    proc.wait()
    if got != count:
        sys.exit(f"REFUSED: {Path(path).name} gave {got} of {count} frames from frame {start}")


BT709 = "scale=in_color_matrix=bt709:in_range=tv,format=rgb24"


def emblem_box_in_source():
    lw, lh, x, y, _ = watermark.layout(SW, SH)
    return (x - 12, y - 12, x + lw + 12, y + lh + 12)


def check_lettering(frame, shot, where):
    """Refuses a frame with more than a few bright pixels outside the pieces that reach the Short."""
    lum = frame.convert("L")
    cover = Image.new("L", frame.size, 0)
    for box, _, _, _, erase in LAYOUTS[shot]:
        piece = Image.new("L", (box[2] - box[0], box[3] - box[1]), 255)
        d = ImageDraw.Draw(piece)
        for e in erase:
            d.rectangle((e[0] - box[0], e[1] - box[1], e[2] - box[0] - 1, e[3] - box[1] - 1), fill=0)
        cover.paste(255, (box[0], box[1]), piece)
    d = ImageDraw.Draw(cover)
    d.rectangle(emblem_box_in_source(), fill=255)             # the master's own emblem; the Short draws its own
    outside = lum.copy()
    outside.paste(0, (0, 0), cover)
    bright = outside.point(lambda v: 255 if v > BRIGHT else 0)
    count = bright.histogram()[255]
    if count > BRIGHT_LIMIT:
        sys.exit(f"REFUSED: {where}: {count} bright pixels of shot {shot} fall outside the Short's layout, within "
                 f"{bright.getbbox()} of the 1920x1080 frame; the layout needs a look")
    return count


def centred(d, y, text, fnt, fill):
    d.text((W / 2, y), text, font=fnt, fill=fill, anchor="ma")


def wrap(d, text, fnt, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=fnt) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


def mark():
    lw, lh, x, y, _ = watermark.layout(W, H)
    return watermark.emblem(watermark.LOCKUP, (lw, lh)), (x, y)


def compose(spec, shot, frame, caption, emblem):
    # The film's space background is a vertical gradient.  Each row's own background (the mean of a text-free strip at
    # the left edge) is taken out of every piece and one flat colour put in its place, so a piece shows no rectangle.
    rows = frame.crop((0, 0, 48, SH)).resize((1, SH), Image.BOX)
    bg = rows.getpixel((0, SH // 2))
    level = ImageChops.add(ImageChops.subtract(frame, rows.resize(frame.size, Image.NEAREST)),
                           Image.new("RGB", frame.size, bg))
    ImageDraw.Draw(level).rectangle(emblem_box_in_source(), fill=bg)
    canvas = Image.new("RGB", (W, H), bg)
    for box, cx, top, scale, erase in LAYOUTS[shot]:
        piece = level.crop(box)
        d = ImageDraw.Draw(piece)
        for e in erase:
            d.rectangle((e[0] - box[0], e[1] - box[1], e[2] - box[0] - 1, e[3] - box[1] - 1), fill=bg)
        if scale != 1:
            piece = piece.resize((round(piece.width * scale), round(piece.height * scale)), Image.LANCZOS)
        soft = Image.new("L", piece.size, 255)               # soft edges, so a piece shows no hard line
        sd = ImageDraw.Draw(soft)
        for i in range(10):
            sd.rectangle((i, i, piece.width - 1 - i, piece.height - 1 - i), outline=round(255 * (i + 1) / 11))
        canvas.paste(piece, (round(cx - piece.width / 2), top), soft)
    d = ImageDraw.Draw(canvas)
    y = 190
    size = 68
    while max(d.textlength(t, font=bold(size)) for t in spec["head"]) > 820:     # clear of the emblem at the right
        size -= 2
    for line in spec["head"]:
        centred(d, y, line, bold(size), CREAM)
        y += 82
    if caption:
        lines = wrap(d, caption, semi(48), 960)
        if len(lines) > 3:
            sys.exit(f"REFUSED: a caption needs more than three lines: {caption!r}")
        for k, line in enumerate(lines):
            d.text((W / 2, CAPTION_Y + 60 * k), line, font=semi(48), fill=CREAM, anchor="ma",
                   stroke_width=3, stroke_fill=(0, 0, 0))
    canvas.paste(emblem[0], emblem[1], emblem[0])
    return canvas


def glimpse_canvas(picture, nxt, emblem):
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    canvas.paste(picture, (0, 250))
    d = ImageDraw.Draw(canvas)
    centred(d, 1355, "Coming next", semi(46), GOLD)
    y = 1430
    for line in wrap(d, nxt["title"], bold(72), 960):
        centred(d, y, line, bold(72), CREAM)
        y += 86
    centred(d, y + 18, nxt["subtitle"], regular(36), GREY)
    canvas.paste(emblem[0], emblem[1], emblem[0])
    return canvas


def cta_canvas(spec, last_logo):
    canvas = last_logo.copy()
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((170, 1270, 520, 1390), radius=60, fill=MAROON)
    d.rounded_rectangle((560, 1270, 910, 1390), radius=60, fill=RED)
    d.text((345, 1330), "Like", font=semi(56), fill=CREAM, anchor="mm")
    d.text((735, 1330), "Follow", font=semi(56), fill=CREAM, anchor="mm")
    centred(d, 1460, spec["cta"], semi(48), MAROON)
    return canvas


def audio_graph(master, first, film, glimpse, score):
    """ffmpeg inputs and filter for the sound: the master's own for the film range, then (glimpse) the score, the logo
    video's own sound, and the score again under the Like and Follow card."""
    parts, inputs = [], []

    def add(path, ss, frames, gain=None, fade_in=0.06, fade_out=0.15):
        i, secs = len(inputs), frames / FPS
        inputs.append(["-ss", f"{ss:.6f}", "-t", f"{secs:.6f}", "-i", str(path)])
        f = (f"[{i + 1}:a:0]aresample=48000,aformat=channel_layouts=stereo,"
             f"apad=whole_dur={secs:.6f},atrim=0:{secs:.6f}")
        if gain is not None:
            f += f",volume={gain}dB"
        f += f",afade=t=in:d={fade_in},afade=t=out:st={secs - fade_out:.6f}:d={fade_out}[a{i}]"
        parts.append(f)

    path, gain = REPO / score["path"], score["gain_db"]
    add(master, first / FPS, film, fade_in=0.02, fade_out=0.04)     # short fades: the cut is in a pause
    if glimpse:
        add(path, score["in_s"], glimpse, gain)
    add(INTRO, 0.0, 72)
    add(path, score["in_s"] + 3.0, 72, gain)
    parts.append("".join(f"[a{i}]" for i in range(len(inputs))) + f"concat=n={len(inputs)}:v=0:a=1[aout]")
    return [x for group in inputs for x in group], ";".join(parts)


def build(key, ctx, stills=False):
    spec, master, out = SHORTS[key], ctx["master"], ctx["out"]
    cues, edl = ctx["cues"], ctx["edl"]
    (i, j), first, end = select(cues, spec)
    film, glimpse, logo, cta = end - first, spec["glimpse"], 72, 72
    total = film + glimpse + logo + cta
    if total > MAX_FRAMES:
        sys.exit(f"REFUSED: {key} would run {total / FPS:.2f} s, over 20 s")
    number = key[1]
    mp4 = out / f"earth-short-{number}.mp4"
    part = out / f"earth-short-{number}.part.mp4"

    def shot_of(f):
        return next(s for s, a, b in edl if a <= f < b)

    other = [f for f in range(first, end) if shot_of(f) not in spec["shots"]]
    if len(other) > HOLD_MAX or (other and shot_of(first) not in spec["shots"]):
        sys.exit(f"REFUSED: {key}: {len(other)} frames of the range are in shots with no layout "
                 f"({sorted({shot_of(f) for f in other})})")

    def caption_at(f):
        t = (f + 0.5) / FPS
        return next((" ".join(c.split()) for a, b, c in cues[i:j + 1] if a <= t < b), "")

    def film_frames():
        held, worst = None, 0
        for f, frame in zip(range(first, end), decode(master, first, film, BT709, (SW, SH))):
            shot = shot_of(f)
            if shot in spec["shots"]:
                worst = max(worst, check_lettering(frame, shot, f"{key}, master frame {f}"))
                held = (shot, frame)
            yield f, held[0], compose(spec, held[0], held[1], caption_at(f), ctx["emblem"])
        ctx["bright"][key] = worst

    g, nxt = ctx["glimpse"], ctx["next"]
    g_vf = f"fps={FPS},crop={g['crop']},scale=1080:1080:flags=lanczos:in_color_matrix=bt709,format=rgb24"

    if stills:
        wanted = {}
        for s in spec["shots"]:
            inside = [f for f in range(first, end) if shot_of(f) == s]
            if inside:
                wanted[inside[len(inside) * 9 // 10]] = s
        for f, shot, img in film_frames():
            if f in wanted:
                img.save(out / f"still-{key}-{shot}.png")
        if glimpse:
            pic = next(decode(REPO / g["path"], 12, 1, g_vf, (1080, 1080)))
            glimpse_canvas(pic, nxt, ctx["emblem"]).save(out / f"still-{key}-glimpse.png")
        last = list(decode(INTRO, 0, logo, f"fps={FPS},scale={W}:{H},format=rgb24", (W, H)))[-1]
        cta_canvas(spec, last).save(out / f"still-{key}-cta.png")
        print(key, f"master frames {first}-{end - 1}", f"{total / FPS:.3f} s", "stills written")
        return

    a_inputs, a_filter = audio_graph(master, first, film, glimpse, ctx["score"])
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", *a_inputs, "-filter_complex", a_filter, "-map", "0:v", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
         "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(part)],
        stdin=subprocess.PIPE)
    written = 0

    def put(img):
        nonlocal written
        enc.stdin.write(img.tobytes())
        written += 1

    try:
        for _, _, img in film_frames():
            put(img)
        if glimpse:
            for pic in decode(REPO / g["path"], 0, glimpse, g_vf, (1080, 1080)):
                put(glimpse_canvas(pic, nxt, ctx["emblem"]))
        last = None
        for img in decode(INTRO, 0, logo, f"fps={FPS},scale={W}:{H},format=rgb24", (W, H)):
            last = img
            put(img)
        card = cta_canvas(spec, last)
        for _ in range(cta):
            put(card)
        enc.stdin.close()
        if enc.wait() != 0 or written != total:
            sys.exit(f"REFUSED: {key}: encode failed or {written} of {total} frames written")
        part.replace(mp4)
    finally:
        if enc.poll() is None:
            enc.kill()
            enc.wait()
        part.unlink(missing_ok=True)

    t0 = first / FPS
    srt = mp4.with_suffix(".srt")
    srt.write_text("".join(
        f"{n}\n{srt_time(max(a - t0, 0))} --> {srt_time(min(b - t0, film / FPS))}\n{body}\n\n"
        for n, (a, b, body) in enumerate(cues[i:j + 1], 1)), encoding="utf-8")
    record = {
        "schema": "earth-stops.short/2", "status": "maker's cut, not reviewed, not published",
        "file": mp4.name, "sha256": sha(mp4), "bytes": mp4.stat().st_size, "srt": srt.name, "srt_sha256": sha(srt),
        "width": W, "height": H, "fps": FPS, "frames": total, "seconds": round(total / FPS, 3),
        "master": {"sha256": ctx["side"]["master"]["sha256"], "frames": [first, end - 1], "cues": [i + 1, j + 1]},
        "parts": {"film": film, "held_at_cut_edge": len(other), "glimpse": glimpse, "logo": logo,
                  "like_and_follow": cta},
        "lettering_check": {"bright_outside_layout_worst": ctx["bright"][key], "limit": BRIGHT_LIMIT},
        "head": spec["head"],
        "inputs": {str(p.relative_to(REPO)): sha(p) for p in
                   (INTRO, REPO / ctx["score"]["path"], *([REPO / g["path"]] if glimpse else []), watermark.LOCKUP)},
        "made_by": "release/cut_shorts_v20.py", "made_by_sha256": sha(Path(__file__)),
    }
    mp4.with_suffix(".json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(key, mp4.name, f"master frames {first}-{end - 1}", record["seconds"], "s", record["bytes"], "bytes",
          record["sha256"])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("master", nargs="?", default=str(TITLE / "master-v20/media/private-master-v20.mp4"))
    ap.add_argument("--out", default=str(HERE / "media/v20"))
    ap.add_argument("--only", choices=sorted(SHORTS))
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--expect-mix", default=build_packets.MIX7)
    a = ap.parse_args()
    master, out = Path(a.master).resolve(), Path(a.out).resolve()
    side, muxed = build_packets.check_master(master, a.expect_mix)
    glimpse, score, nxt = end_sources(side)
    out.mkdir(parents=True, exist_ok=True)
    ctx = {"master": master, "out": out, "side": side, "cues": timed_cues(muxed), "edl": load_edl(side),
           "glimpse": glimpse, "score": score, "next": nxt, "emblem": mark(), "bright": {}}
    for key in ([a.only] if a.only else sorted(SHORTS)):
        build(key, ctx, stills=a.stills)


if __name__ == "__main__":
    main()
