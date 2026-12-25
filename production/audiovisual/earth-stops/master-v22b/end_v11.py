#!/usr/bin/env python3
"""End sequence v11 (V22 second pass).  Maker's state: nothing here accepts a clip.

master-v21c/scripts/end_v10_v21c.py with three changes:
  H1   the closing hold is taken from the two-page card (media/composite-master-v22b/shot-65-finished.mp4, page B);
  L1   "Coming next" at 60 px, was 46 (card.js);
  P33  the glimpse dissolves into the logo video's first frame over 24 frames, was 12.  The logo video is untouched.
Step lengths, frame count (456) and sound are v10's: the audio stream of v8 is copied packet for packet.

The assembly takes this file through master-v22/inputs/build-inputs.json (end_sequence and end_sequence_record) and
run_master.py's SHOT65: both need the new hashes; neither is edited here.

    end_v11.py --stills DIR CARD65_F179.png | --out OUTDIR        (refuses to overwrite)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = EARTH.parents[2]
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software/scripts"))
import end_sequence as ES      # noqa: E402

V8 = EARTH / "media/end-sequence-v8/earth-end-sequence-v8.mp4"
CARD_JS = HERE / "card.js"
BOX_H, TOP = 690, 14
DISSOLVE = 24
CARD65 = EARTH / "media/composite-master-v22b/shot-65-finished.mp4"


def md5_audio(path) -> str:
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-f", "md5", "-"],
                          capture_output=True, text=True, check=True).stdout.strip()


def v8_record():
    old = json.loads(V8.with_suffix(".json").read_text(encoding="utf-8"))
    return old, {s["role"]: s for s in old["sources"]}


def card_overlay(work, name, cfg):
    d = work / name
    d.mkdir()
    (d / "cfg.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    ES.run("node", CARD_JS, d / "cfg.json", d)
    return d


def stills(out: Path, hold_png: Path):
    """The hold (page B of shot 65), the glimpse with its card at sequence frame 120, and the middle of the dissolve."""
    old, src = v8_record()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="end-still-", dir=out) as td:
        card = card_overlay(Path(td), "card", {"format": "16:9", "width": 1920, "mode": "glimpse", "centre": True, "text": {
            "kicker": ES.TEXT["en"]["kicker"], "title": old["next"]["title"], "line": old["next"]["subtitle"]}}) / "card.png"
        base = (f"[0:v]crop={src['glimpse']['crop']},scale=1920:{BOX_H}:force_original_aspect_ratio=decrease:flags=lanczos:"
                f"out_color_matrix=bt709:out_range=tv,pad=1920:1080:(ow-iw)/2:{TOP}+({BOX_H}-ih)/2:black,setsar=1[bg];"
                "[1:v]format=rgba[t];[bg][t]overlay=0:0,format=rgb24")
        logo = ROOT / src["logo_video"]["path"]
        for frame, mix in ((120, None), (180, 180), (191, 191)):
            seconds = (frame - 48) / 24.0
            png = out / f"end-f{frame:04d}.png"
            graph = base + "[out]"
            args = ["-ss", f"{seconds:.4f}", "-i", str(ROOT / src["glimpse"]["path"]), "-i", str(card)]
            if mix is not None:
                a = min(max((frame - (192 - DISSOLVE)) / DISSOLVE, 0.0), 1.0)
                graph = base + (f"[g];[2:v]{ES.fit(1920, 1080, 24)},format=rgba,colorchannelmixer=aa={a:.4f}[c];"
                                "[g][c]overlay=0:0,format=rgb24[out]")
                args += ["-i", str(logo)]
            ES.ffmpeg(*args, "-filter_complex", graph, "-map", "[out]", "-frames:v", "1", str(png))
    (out / "end-f0000.png").write_bytes(hold_png.read_bytes())


def build(outdir: Path) -> int:
    out = outdir.resolve() / "earth-end-sequence-v11.mp4"
    if out.exists():
        sys.exit(f"{out} exists: not overwritten")
    old, src = v8_record()
    logo = ROOT / src["logo_video"]["path"]
    skill_overlays, skill_encode = ES.overlays, ES.encode

    def overlays(work, name, cfg):
        return card_overlay(work, name, cfg) if name == "card" else skill_overlays(work, name, cfg)

    def encode(seg, frames, fps, inputs, graph):
        if Path(seg).name != "glimpse.mp4":
            return skill_encode(seg, frames, fps, inputs, graph)
        for was, now in (("scale=1920:778:", f"scale=1920:{BOX_H}:"), ("0+(778-ih)/2", f"{TOP}+({BOX_H}-ih)/2"),
                         ("overlay=0:0:shortest=1,format=yuv420p[v]", "overlay=0:0:shortest=1,format=yuv420p[g]")):
            if graph.count(was) != 1:
                raise SystemExit(f"REFUSED: the skill's glimpse graph changed ({was!r} not found once): {graph}")
            graph = graph.replace(was, now)
        graph += (f";[2:v]{ES.fit(1920, 1080, fps)},trim=end_frame=1,loop=loop=-1:size=1:start=0,setpts=N/{fps}/TB,"
                  f"format=yuva420p,fade=t=in:start_frame={frames - DISSOLVE}:nb_frames={DISSOLVE}:alpha=1[c];"
                  "[g][c]overlay=0:0:shortest=1,format=yuv420p[v]")
        return skill_encode(seg, frames, fps, [*inputs, "-i", logo], graph)

    ES.overlays, ES.encode = overlays, encode
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="end-v11-", dir=out.parent) as td:
        built = Path(td) / out.name
        a = SimpleNamespace(language="en", format="16:9", line="earth", next_title=old["next"]["title"],
                            next_subtitle=old["next"]["subtitle"], glimpse=str(ROOT / src["glimpse"]["path"]), glimpse_of="next",
                            glimpse_crop=src["glimpse"]["crop"], glimpse_in=src["glimpse"]["in_s"],
                            score=str(ROOT / src["score"]["path"]), score_in=src["score"]["in_s"], hold=str(CARD65),
                            hold_back=src["hold_frame_of"]["seconds_before_end"], fps=old["fps"], size="1920x1080",
                            out=str(built))
        rec = ES.build(a)
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(built), "-i", str(V8), "-map", "0:v:0", "-map", "1:a:0",
                        "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    if md5_audio(out) != md5_audio(V8):
        out.unlink()
        sys.exit("the decoded sound differs from v8")
    if rec["steps"] != old["steps"]:
        out.unlink()
        sys.exit("the steps differ from v8")
    rec["output"].update(sha256=ES.sha256(out), bytes=out.stat().st_size)
    rec["audio"] = {"copied_from": str(V8.relative_to(ROOT)), "sha256": ES.sha256(V8), "decoded_md5": md5_audio(out),
                    "note": "the v8 audio stream (v7's, packet for packet); the score line in sources describes how v7 made it"}
    rec["state"] = "maker's state, not accepted"
    rec["findings"] = ["H1", "L1", "P33"]
    for role, path in (("card_override", CARD_JS), ("driver", Path(__file__).resolve())):
        rec["sources"].append({"role": role, "path": str(path.relative_to(ROOT)), "sha256": ES.sha256(path)})
    out.with_suffix(".json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out, rec["output"]["sha256"], rec["output"]["frames"], rec["logo_watermark"]["off_frames"])
    return 0


if __name__ == "__main__":
    if sys.argv[1] == "--stills":
        stills(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        sys.exit(build(Path(sys.argv[2])))
