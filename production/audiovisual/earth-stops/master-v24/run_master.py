#!/usr/bin/env python3
"""Earth-stops private master v24 (review version 9): master v23 (not written to any more) with the clips redrawn by lanes
v24a, v24b, v24c and v24d, and end sequence v13 (v11's design, its hold retaken from the new card of shot 65).  Narration,
sound (Mix 7), captions v7.6, timing and frame count are version 7's.  Contract, release description and end sequence as
pinned in inputs/build-inputs.json.  Copied from master-v22.  Its inputs, edit list, records and output are all under master-v24/.
    PY -B take_rows.py                       first: bring the four lanes' rows into inputs/picture-fixes.json
    PY -B joins.py --write                   then: check and record every join that touches a redrawn shot
    PY -B run_master.py --work DIR            preflight, EDL, join check, watermark-over-text check and film-check (assembly)
    PY -B run_master.py --work DIR --build    and the master (long; run detached)
PY needs numpy, Pillow and cv2.  The logic of master-v10 (and through it v9, v8, v7) is imported, not copied; nothing of an
earlier master or media folder is written.  The replaced picture clips go in inputs/picture-fixes.json only.
The technical checks of check_master.py run unmodified on the sidecar the build writes: a master that is not a release master
candidate is refused by them (master v15's run switched that refusal off).
--build refuses while that file says NOT_FILLED or while any frame has text under the watermark (owner rule, mandatory)."""
import argparse, importlib.util, json, re, shutil, subprocess, sys
from pathlib import Path

sys.dont_write_bytecode = True
V = Path(__file__).resolve().parent
REPO = V.parents[3]
SKILL = REPO / "skills/earnalism-audiovisual"
sys.path[:0] = [str(V), str(SKILL / "software"), str(SKILL / "software/scripts")]
spec = importlib.util.spec_from_file_location("run_master_v10", V.parent / "master-v10/run_master.py")
E10 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E10)
E9, E8, B = E10.E9, E10.E8, E10.B
E8.V = B.M = V              # read() and apply_fixes() now use master-v24/inputs and patches
B.MIX = B.EARTH / "media/sound-mix7/mix7-master-24bit.wav"      # owner: "Use Mix 7" (section CO)
B.MIX_SHA = "c4c668f2892c76661e479a391dbe24d8ab41fb9a19489f89ca6e39ec4dd91e2d"
import joins                                           # noqa: E402
import merge_inputs                                    # noqa: E402
import watermark as W                                  # noqa: E402
from eav import filmcheck as FC, rightsintake          # noqa: E402

SRT = B.EARTH / "captions/earth-stops-v7.6.en.srt"     # v7.5 with five cue times moved (make_captions_v76.py)
FREE_MIN = 1.5e9            # no row is copied into --work; the output is about 0.4 GB (4 GB was not free on the shared disk)
TRIM = 12                   # shot 65's closing fade to black (its manifest, finding E16)
SHOT65 = "225c2c1e301ef1f3855b7ee6d32678227156fe6f08f5fce44bb2ff5b5db92fab"   # the card the end sequence's hold was taken from (v24d)


def read_inputs(stem, endf, record):
    """Every file the build reads that is not one of the film's own rendered clips: each needs a cleared rights row (LR-047)."""
    return ([B.MIX, stem, endf, W.LOCKUP, B.EARTH / "media/narration-master-v7/narration-master-v7.wav"]
            + [REPO / s["path"] for s in record["sources"] if s["role"] in ("logo_video", "glimpse", "font")])


def listed_problems(rows):
    bad = []
    for r in rows:
        man = B.EARTH / "media" / r["folder"] / ".media.json"
        e = json.loads(man.read_text())["files"].get(r["file"]) if man.is_file() else None
        if not e or e["sha256"] != r["sha256"]:
            bad.append(f"shot {r['shot']:02d}: {r['folder']}/.media.json does not list this sha256")
    return bad


def text_under_mark(shots, end, film_frames, skip, cache_file):
    """[(label, first, last)] master-frame runs with text under the mark and the mark on (filmcheck's detector, LR-037)."""
    cache = json.loads(cache_file.read_text()) if cache_file.is_file() else {}
    parts = [(f"shot {r['shot']:02d}", r["start_frame"], r["source"]["sha256"], r["source"]["path"],
              min(r["frames"], film_frames - r["start_frame"])) for r in shots]
    parts.append(("end sequence", film_frames, end["sha256"], end["file"], end["frames"]))
    out = []
    mark = ",".join(map(str, W.layout(1920, 1080)[:4]))       # a cached answer is for one mark only (LR-039)
    for label, start, sha, path, n in parts:
        key = f"{sha}@{mark}"
        if key not in cache:
            cache[key] = FC._text_frames(path, [])[1]
            cache_file.write_text(json.dumps(cache))
        hits = [start + f for f in cache[key] if f < n and not any(a <= start + f <= b for a, b in skip)]
        out += [(label, a, b) for a, b in FC._runs(hits)]
    return out


def sound_check(plan_file, out, film_frames):
    """(problems, report line) of the master's sound rendered alone: contract R-C2 loudness, and the silences round the join."""
    if subprocess.run([sys.executable, "-B", str(V / "join_end.py"), str(plan_file), "audio", str(out)]).returncode:
        return ["the sound could not be rendered"], ""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-i", str(out), "-af",
                          "silencedetect=n=-60dB:d=1,ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])
    spans = zip(re.findall(r"silence_start: ([\d.]+)", log), re.findall(r"silence_end: ([\d.]+)", log))
    tail = [(float(a), float(b)) for a, b in spans if float(b) > film_frames / 24 - 15]
    seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                                   capture_output=True, text=True, check=True).stdout)
    bad = ([] if -15 <= lufs <= -13 else [f"R-C2 integrated {lufs} LUFS"]) + ([] if peak <= -1 else [f"R-C2 true peak {peak} dBTP"])
    bad += [f"silent {a:.2f}-{b:.2f} s at the ending" for a, b in tail if b - a > 3]
    return bad, (f"sound: {seconds:.3f} s, {lufs} LUFS, {peak} dBTP; silences over 1 s at the ending: "
                 + (", ".join(f"{a:.2f}-{b:.2f}" for a, b in tail) or "none"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--work", required=True)
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    fixes, picture = merge_inputs.merge()
    pending = E8.read("retest-pending-clips.json")["rows"]
    bad = E8.fix_problems(fixes) + E9.pending_problems(pending) + listed_problems(pending)
    for k, f in E8.read("build-inputs.json")["files"].items():
        p = B.EARTH / f["path"]
        if not p.is_file() or B.sha(p) != f["sha256"]:
            bad.append(f"{k}: {f['path']} is missing or not the recorded file")
    if a.build and picture["status"] != "FILLED":
        bad.append("inputs/picture-fixes.json is not filled")
    if a.build and shutil.disk_usage("/").free < FREE_MIN:
        bad.append(f"less than {FREE_MIN / 1e9:.1f} GB free before the build")
    if not B.MIX.is_file() or B.sha(B.MIX) != B.MIX_SHA:
        bad.append("mix 7 is missing or not the recorded file")
    if not SRT.is_file() or B.sha(SRT) != (V / "inputs/captions.sha256").read_text().split()[0]:
        bad.append("captions v7.6 are missing or not the recorded file")
    if a.build and not E8.read("build-inputs.json")["files"]["end_sequence"].get("accepted"):
        bad.append("the end sequence has no recorded independent acceptance (build-inputs.json, end_sequence.accepted)")
    if bad:
        print(f"REFUSED: {len(bad)} problem(s); nothing was built")
        for b in bad:
            print("  -", b)
        return 1

    work = Path(a.work).resolve()
    edl = V / "edl/edl-v24-master.json"
    edl.parent.mkdir(exist_ok=True)
    E8.apply_fixes(work, fixes)
    E9.apply_pending(work, pending)
    prepared = B.prepare(work, [], B.EARTH, edl)        # no row copies: every clip is read where it is stored
    if prepared is None:
        return 1
    asm, env = prepared
    shots = json.loads(edl.read_text())["shots"]
    last = shots[-1]
    if last["shot"] != 65 or last["source"]["sha256"] != SHOT65:
        print("REFUSED: shot 65 is not the card the end sequence holds; rebuild the end sequence with --hold on the new clip"
              " and check the fade's length")
        return 1

    endf = B.EARTH / E8.read("build-inputs.json")["files"]["end_sequence"]["path"]
    record = json.loads(endf.with_suffix(".json").read_text())
    if record["output"]["sha256"] != B.sha(endf):
        print("REFUSED: the end sequence is not the file its record names")
        return 1
    register = json.loads(joins.REGISTER.read_text()) if joins.REGISTER.is_file() else {}
    stale = joins.problems(joins.base_clips(edl), joins.base_clips(), register, B.sha(endf), record)
    if stale:
        print(f"REFUSED: {len(stale)} join(s) not checked with the clips in the edit list; nothing was built")
        for line in stale:
            print("  -", line)
        return 1
    film = last["start_frame"] + last["frames"] - TRIM
    end = {"file": str(endf), "sha256": record["output"]["sha256"], "frames": record["output"]["frames"], "record": record}
    logo = next(s for s in record["steps"] if s["step"] == "logo")
    logo_off = f"{film + logo['start_frame']}-{film + logo['start_frame'] + logo['frames'] - 1}"
    own = [f"{film + a}-{film + b}" for a, b in W.parse_ranges(",".join(record["logo_watermark"]["off_frames"]))]
    mark_off = [logo_off] + own + [x["frames"] for x in picture["mark_off_frames"]]   # own: LR-038
    skip = W.parse_ranges(",".join(mark_off + [x["frames"] for x in picture["checked_no_text"]]))
    text = text_under_mark(shots, end, film, skip, work / "text-under-mark.json")
    total = film + end["frames"]
    score = next(s for s in record["sources"] if s["role"] == "score")
    stem = REPO / score["path"]
    if not stem.is_file() or B.sha(stem) != score["sha256"]:
        print("REFUSED: the score stem of the end sequence is missing or differs from its record")
        return 1
    glimpse = next(s for s in record["steps"] if s["step"] == "glimpse")
    bridge = {"file": str(stem), "path": score["path"], "sha256": score["sha256"], "gain_db": score["gain_db"], "glimpse_in_s": score["in_s"],
              "start_frame": last["start_frame"], "end_frame": film + glimpse["start_frame"], "fade_in_s": 1.5}
    print(f"film {film} frames (fade cut) + end {end['frames']} = {total} frames, {total / 24:.3f} s; mark off: {', '.join(mark_off)}")

    # film-check, assembly stage (the assembler's own patched plan.py gives the file-name pattern)
    reviews = sorted({str(REPO / r[k]) for r in fixes for k in ("evidence", "sha_listed_in")})
    # LR-052: a clip's own third-party sources count as inputs too (read_inputs names only what the assembly reads)
    inputs = read_inputs(stem, endf, record) + sorted(
        p for f in {Path(s["source"]["path"]).parent for s in shots} for p in (B.EARTH / "media" / f.name).glob("input-*")
        if p.is_file())
    absent = [str(p.relative_to(REPO)) for p in inputs if not p.is_file()]
    if absent:
        print("REFUSED: input file(s) the build reads are not on this machine:", ", ".join(absent))
        return 1
    rights = B.EARTH / "rights/assets.json"
    rc_fc, lines = FC.run("assembly", manifest=[str(V / "inputs/fix-clips.json")],
                          edl=str(edl), media_root=[str(B.EARTH / "media")], review=reviews, plan=str(asm / "plan.py"),
                          rights=[str(rights)], input=[str(p) for p in inputs])
    print("\n".join(lines))
    uncleared = rightsintake.problems(rightsintake.rows_in(rights), inputs)   # rights first: refuses --build below

    # the technical check's timing: v7 with shot 65 cut and the end sequence as a 66th entry
    check_timing = V / "records/timing-check-v24.json"
    check_timing.parent.mkdir(exist_ok=True)
    t = json.loads((B.EARTH / "timing/timing-v7.json").read_text())
    s65 = t["shots"][-1]
    s65.update(frames=s65["frames"] - TRIM, end_frame=film)
    t["shots"].append({"shot": 66, "start_frame": film, "end_frame": total, "frames": end["frames"]})
    t["totals"] = dict(t["totals"], master_frames=total, master_s=round(total / 24, 3))
    check_timing.write_text(json.dumps({"fps": 24, "note": "for check_master.py on master v24 only; not a timing version",
                                        "shots": t["shots"], "totals": t["totals"]}, indent=1) + "\n")

    wm_dir = work / "watermark"
    plan_file = work / "join-plan.json"
    plan_file.write_text(json.dumps({
        "asm": str(asm), "scripts": str(SKILL / "software/scripts"), "film_frames": film, "trim_frames": TRIM, "last_shot": 65,
        "end": end, "end_acceptance": E8.read("build-inputs.json")["files"]["end_sequence"].get("accepted"), "mark_off": mark_off, "wm_dir": str(wm_dir), "mix": str(B.MIX), "bridge": bridge,
        "watermark": {"lockup_sha256": B.sha(W.LOCKUP), "script_sha256": B.sha(W.__file__), "off_frames": mark_off,
                      "checked_no_text": picture["checked_no_text"], "text_under_mark": text}}, indent=1) + "\n")
    sound_bad, sound_line = sound_check(plan_file, work / "sound-v24.m4a", film)
    print(sound_line)
    for b in sound_bad:
        print("  - SOUND:", b)
    out = V / "media/private-master-v24.mp4"
    cmd = [sys.executable, "-B", str(V / "join_end.py"), str(plan_file), "master", "--edl", str(edl), "--edl-sha256", B.sha(edl),
           "--mix", str(B.MIX), "--mix-sha256", B.MIX_SHA, "--captions", str(SRT), "--size", "1920x1080", "--crf", "16",
           "--preset", "medium", "--threads", "4", "--out", str(out)]
    if pending:
        cmd.insert(cmd.index("--size"), "--allow-unreviewed-clips")

    if text:
        print(f"WATERMARK OVER TEXT: {len(text)} run(s) (master frames); move the text, or list the frames in picture-fixes.json")
        for label, first, lst in text:
            print(f"  - {label}: {first}-{lst} ({first / 24:.1f}-{(lst + 1) / 24:.1f} s)")
    if not a.build:
        state = picture["status"]
        print(f"preflight: EDL ready; picture-fixes {state}; film-check exit {rc_fc}; text runs {len(text)}; command:\n ", " ".join(cmd))
        return 1 if text or rc_fc or sound_bad or state != "FILLED" else 0
    if text:
        print("REFUSED: the watermark would cover on-screen text; nothing was built")
        return 1
    if sound_bad:
        print("REFUSED: the sound check above did not pass; nothing was built")
        return 1
    if uncleared:
        print("REFUSED: rights first, an input the build reads is not cleared (film-check above); nothing was built")
        return 1
    if rc_fc:
        print("NOTICE: film-check assembly did not pass (above); this private master carries that finding")
    out.parent.mkdir(exist_ok=True)
    if subprocess.run(cmd, env=env).returncode:
        return 2
    report = V / "records/check-master-v24.json"
    # check_master.py as it stands, on the real sidecar: no refusal is switched off
    rc = subprocess.run([sys.executable, "-B", str(asm / "check_master.py"), str(out), "--timing", str(check_timing),
                         "--exclude-shots", "4,24,34", "--report", str(report)], env=env).returncode
    if report.is_file():
        d = json.loads(report.read_text())
        d = {"note": "technical checks only; the sidecar beside the file states whether it is a release master candidate; the "
                     "independent whole-film review is still owed", **d}
        report.write_text(json.dumps(d, indent=1) + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
