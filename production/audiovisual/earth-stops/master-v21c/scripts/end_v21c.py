#!/usr/bin/env python3
"""End sequence v9, lane C (review W08 and V09).  Maker's state: nothing here accepts a clip.

The same build as v8 (master-v15/composite/rev_v17_end.py: the skill's end_sequence.py, the V17 card, the same hold, glimpse,
score passage, logo video and steps); no shared file is edited.  Two changes, both inside the glimpse step only:
  V09  the next film's globe sits in a 690 px box, 14 px down (was 778 px at the top), so "Coming next" stands clear of it;
  W08  the glimpse's last 12 frames dissolve into the logo video's first frame (no black-to-cream flash).  The logo video
       step itself is untouched.
The sound is not rebuilt: the audio stream of v8 is copied packet for packet.

    end_v21c.py OUTDIR        (refuses to overwrite)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parents[1]
ROOT = EARTH.parents[2]
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software/scripts"))
import end_sequence as ES      # noqa: E402

V8 = EARTH / "media/end-sequence-v8/earth-end-sequence-v8.mp4"
CARD_JS = EARTH / "master-v15/composite/rev_v17_card.js"
BOX_H, TOP = 690, 14
DISSOLVE = 12


def md5_audio(path) -> str:
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-f", "md5", "-"],
                          capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    out = Path(sys.argv[1]).resolve() / "earth-end-sequence-v9.mp4"
    if out.exists():
        sys.exit(f"{out} exists: not overwritten")
    old = json.loads(V8.with_suffix(".json").read_text(encoding="utf-8"))
    src = {s["role"]: s for s in old["sources"]}
    logo = ROOT / src["logo_video"]["path"]
    skill_overlays, skill_encode = ES.overlays, ES.encode

    def overlays(work, name, cfg):
        if name != "card":
            return skill_overlays(work, name, cfg)
        d = work / name
        d.mkdir()
        (d / "cfg.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        ES.run("node", CARD_JS, d / "cfg.json", d)
        return d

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
    with tempfile.TemporaryDirectory(prefix="end-v9-", dir=out.parent) as td:
        built = Path(td) / out.name
        a = SimpleNamespace(language="en", format="16:9", line="earth", next_title=old["next"]["title"],
                            next_subtitle=old["next"]["subtitle"], glimpse=str(ROOT / src["glimpse"]["path"]), glimpse_of="next",
                            glimpse_crop=src["glimpse"]["crop"], glimpse_in=src["glimpse"]["in_s"],
                            score=str(ROOT / src["score"]["path"]), score_in=src["score"]["in_s"],
                            hold=str(ROOT / src["hold_frame_of"]["path"]),
                            hold_back=src["hold_frame_of"]["seconds_before_end"], fps=old["fps"], size="1920x1080", out=str(built))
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
    rec["findings"] = ["D11", "W08", "V09"]
    for role, path in (("card_override", CARD_JS), ("driver", Path(__file__).resolve())):
        rec["sources"].append({"role": role, "path": str(path.relative_to(ROOT)), "sha256": ES.sha256(path)})
    out.with_suffix(".json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out, rec["output"]["sha256"], rec["output"]["frames"], rec["logo_watermark"]["off_frames"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
