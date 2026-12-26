#!/usr/bin/env python3
"""End sequence v8 (review D11).  Maker's state: nothing here accepts a clip.

The skill's end_sequence.py builds it with the same next film, glimpse, score passage and steps as v7; it holds the V17 card of
shot 65, and the card's sub-line is larger (rev_v17_card.js).  The sound is not rebuilt: the audio stream of v7 is copied packet
for packet, and the record says so.

    rev_v17_end.py OUTDIR        (refuses to overwrite)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
EARTH = HERE.parents[1]
sys.path.insert(0, str(ROOT / "skills/earnalism-audiovisual/software/scripts"))
import end_sequence as ES      # noqa: E402

V7 = EARTH / "media/end-sequence-v7/earth-end-sequence-v7.mp4"
CARD = EARTH / "media/composite-master-v17/shot-65-finished.mp4"


def md5_audio(path) -> str:
    return subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(path), "-map", "0:a:0", "-f", "md5", "-"],
                          capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    out = Path(sys.argv[1]).resolve() / "earth-end-sequence-v8.mp4"
    if out.exists():
        sys.exit(f"{out} exists: not overwritten")
    old = json.loads(V7.with_suffix(".json").read_text(encoding="utf-8"))
    src = {s["role"]: s for s in old["sources"]}
    skill_overlays = ES.overlays

    def overlays(work, name, cfg):
        if name != "card":
            return skill_overlays(work, name, cfg)
        d = work / name
        d.mkdir()
        (d / "cfg.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
        ES.run("node", HERE / "rev_v17_card.js", d / "cfg.json", d)
        return d

    ES.overlays = overlays
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="end-v8-") as td:
        built = Path(td) / out.name
        a = SimpleNamespace(language="en", format="16:9", line="earth", next_title=old["next"]["title"],
                            next_subtitle=old["next"]["subtitle"], glimpse=str(ROOT / src["glimpse"]["path"]), glimpse_of="next",
                            glimpse_crop=src["glimpse"]["crop"], glimpse_in=src["glimpse"]["in_s"],
                            score=str(ROOT / src["score"]["path"]), score_in=src["score"]["in_s"], hold=str(CARD),
                            hold_back=src["hold_frame_of"]["seconds_before_end"], fps=old["fps"], size="1920x1080", out=str(built))
        rec = ES.build(a)
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", str(built), "-i", str(V7), "-map", "0:v:0", "-map", "1:a:0",
                        "-c", "copy", "-movflags", "+faststart", str(out)], check=True)
    if md5_audio(out) != md5_audio(V7):
        out.unlink()
        sys.exit("the decoded sound differs from v7")
    if rec["steps"] != old["steps"]:
        out.unlink()
        sys.exit("the steps differ from v7")
    rec["output"].update(sha256=ES.sha256(out), bytes=out.stat().st_size)
    rec["audio"] = {"copied_from": str(V7.relative_to(ROOT)), "sha256": ES.sha256(V7), "decoded_md5": md5_audio(out),
                    "note": "the v7 audio stream, packet for packet; the score line in sources describes how v7 made it"}
    rec["state"] = "maker's state, not accepted"
    rec["findings"] = ["D11"]
    for role, path in (("card_override", HERE / "rev_v17_card.js"), ("driver", Path(__file__).resolve())):
        rec["sources"].append({"role": role, "path": str(path.relative_to(ROOT)), "sha256": ES.sha256(path)})
    out.with_suffix(".json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(out, rec["output"]["sha256"], rec["output"]["frames"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
