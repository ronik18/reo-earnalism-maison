#!/usr/bin/env python3
"""Write arrange-mix-proof-v1.json and music-rights-draft-v1.json from a finished mix1 run (arrange_mix record, measure_mix output, stems intake).

  python3 -B -I make_mix_records.py --run DIR --tag mix1- --stems DIR --sfx DIR --intake stems-intake-v1.json --listen DIR

Nothing is entered in the rights ledger here: the draft is for root. Field names follow references/release-compliance.md and rights/assets.json.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
import arrange_mix as am  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--tag", default="mix1-")
    ap.add_argument("--stems", required=True)
    ap.add_argument("--sfx", required=True)
    ap.add_argument("--intake", required=True)
    ap.add_argument("--listen", required=True)
    ap.add_argument("--run-utc", required=True)
    a = ap.parse_args(argv)
    run = Path(a.run)
    rec = json.loads((run / f"{a.tag}record.json").read_text())
    ms = json.loads((run / f"{a.tag}measure.json").read_text())
    intake = json.loads(Path(a.intake).read_text())["stems"]
    plan = json.loads(am.PLAN.read_text())
    listen = {p.name: {"sha256": sha(p), "bytes": p.stat().st_size} for p in sorted(Path(a.listen).glob("*.m4a"))}
    ac = rec["audio_check"]
    th = ac["report"]["thresholds"]
    mg, nst = ms["margin"], ms["narration_short_term"]
    rows = {
        "R-C2 integrated": {"threshold": f"{th['integrated_target']} LUFS +/- {th['integrated_tolerance']}", "measured": ms["loudness"]["master"]["lufs"], "verdict": "PASS" if abs(ms["loudness"]["master"]["lufs"] - th["integrated_target"]) <= th["integrated_tolerance"] else "FAIL"},
        "R-C2 true peak": {"threshold": f"no higher than {th['max_true_peak']} dBTP", "measured": ms["loudness"]["master"]["true_peak"], "verdict": "PASS" if ms["loudness"]["master"]["true_peak"] <= th["max_true_peak"] else "FAIL"},
        "R-C2 narration short-term floor": {"threshold": f"no lower than {th['min_short_term']} LUFS over windows at least half speech", "measured_min": nst["min_lufs"], "windows": nst["windows"], "verdict": "PASS" if nst["min_lufs"] >= th["min_short_term"] else "FAIL",
                                            "note": "the minimum sits exactly on the floor: four local lifts of the narration levelling put it there; a different take moves it"},
        "R-C3 music and effects under narration": {"threshold": f"at least {th['min_margin']} LU below while speech is present", "measured_min_lu": mg["min_lu"], "windows": mg["windows"], "windows_below": mg["windows_below"], "verdict": "PASS" if mg["windows_below"] == 0 else "FAIL"},
        "R-C1 word error rate": {"verdict": "NOT RUN", "reason": "no transcript made or supplied in this run; the narration is unchanged from v5, whose own verification is elsewhere"},
        "R-C4 pronunciation": {"verdict": "NEEDS A LISTENER", "reason": "subjective row; nothing here can hear"},
    }
    out = {"schema": "earth-stops.arrange-mix-proof/1", "kind": "REAL stems (job music-4285f52d, ACE-Step v1 3.5B); measured by scripts, not heard", "run_utc": a.run_utc,
           "command": "arrange_mix.py --stems music/music-4285f52d --timing timing-v5.json --contract contract-v3.json --bed-lufs -32 --tag mix1- (other options default); then measure_mix.py",
           "inputs": {"timing_sha256": rec["timing_sha256"], "plan_sha256": rec["plan_sha256"], "narration_sha256": rec["narration_sha256"], "contract": "prove/contract-v3.json", "cue_sheet": "cue-sheet-v4.md",
                      "stems": {k: {"file": v["file"], "sha256": v["sha256"]} for k, v in rec["build"]["stems"].items()}, "stems_not_used": sorted(set(f"{m}-{r}" for m in plan["moods"] for r in plan["roles"]) - set(rec["build"]["stems"]))},
           "settings": {"fx_mode": rec["fx_mode"], "fx_db": rec["fx_db"], "duck_db": rec["duck_db"], "target_lufs": rec["target_lufs"], "bed_reference_rms_dbfs": rec["bed_reference_rms_dbfs"],
                        "substitutions": "none: no stem was NOT USABLE (stems-intake-v1.md)", "length_fix": "arrange_mix.py snaps master_s (4 decimals in the timing file) to whole 24 fps frames: 12,854 frames = 25,708,000 samples"},
           "contract_rows": rows, "overall": "all measured rows PASS; R-C1 not run; R-C4 and every listening judgement NEEDS A LISTENER; a mix that passes its meters is not an accepted mix",
           "narration_levelling": {k: v for k, v in rec["narration_levelling"].items() if k != "passes"}, "master_gain": rec["master_gain"], "duck_and_master": rec["duck_and_master"], "linear_gain_gated": rec["linear_gain_gated"],
           "audio_check": {"exit_code": ac["exit_code"], "overall": ac["report"]["overall"], "checks": ac["report"]["checks"], "thresholds": th},
           "measure": {k: ms[k] for k in ("loudness", "narration_short_term", "margin", "ducking", "masking_2_5khz", "silence", "clipping", "tail", "moments", "master_24bit_vs_16bit_difference_rms_dbfs")},
           "bed_build": {"floor_pauses": rec["build"]["floor_pauses"], "floor_pauses_skipped_too_short": rec["build"]["floor_pauses_skipped_too_short"], "effects": rec["build"]["effects"], "cues": rec["build"]["cues"]},
           "scratch_audio_sha256": {k: v["sha256"] for k, v in ms["files"].items()},
           "listening_copies_sha256": listen, "wall_s": rec["wall_s"]}
    (HERE / "arrange-mix-proof-v1.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    # ------------------------------------------------------------------ rights draft
    media = json.loads((Path(a.stems) / ".media.json").read_text())["files"]
    R, T = am.retime_rows(str(EARTH / "timing/timing-v5.json"))
    licence_ev = {"path": "production/audiovisual/earth-stops/sound/README.md", "sha256": sha(HERE / "README.md"), "ref": "section 4 (ACE-Step licence reading, retrieved 2026-12-17T20:56Z)"}
    uses = {}
    for cid, c in rec["build"]["cues"].items():
        for sg in c["segments"]:
            for role, db in c["roles_db"].items():
                uses.setdefault(f"{sg['mood']}-{role}", []).append({"cue": cid, "from_s": sg["from_s"], "to_s": sg["to_s"], "role_gain_db": db, "window_start_in_stem_s": sg["window_start_s"]})
    assets = []
    for key, info in rec["build"]["stems"].items():
        mood, role = key.split("-")
        fn = info["file"]
        ip = Path(a.stems) / (Path(fn).stem + "_input_params.json")
        ipj = json.loads(ip.read_text())
        assets.append({
            "id": f"music-ace-step-{key}", "kind": "music", "stem": key, "file": fn, "sha256": info["sha256"], "sha256_equals_media_json": media[fn]["sha256"] == info["sha256"],
            "used_in": [f"{u['cue']} {u['from_s']} to {u['to_s']} s of the master at {u['role_gain_db']:+.0f} dB, from {u['window_start_in_stem_s']} s into the stem" for u in uses[key]],
            "used_in_master_s": uses[key],
            "source_url": "https://huggingface.co/ACE-Step/ACE-Step-v1-3.5B",
            "how_made": "generated by ACE-Step v1 3.5B from the prompt in its _input_params.json; text2music, lyrics \"[instrumental]\"",
            "generation": {"job_id": "music-4285f52d", "date": "2026-12-18", "model": "ACE-Step/ACE-Step-v1-3.5B", "seed": ipj["actual_seeds"][0], "steps": ipj["infer_step"], "audio_duration_s": ipj["audio_duration"], "prompt": ipj["prompt"], "lyrics": ipj["lyrics"], "guidance_scale": ipj["guidance_scale"], "scheduler": ipj["scheduler_type"]},
            "generation_record": {"path": f"production/audiovisual/earth-stops/music/music-4285f52d/{ip.name}", "sha256": sha(ip), "lacks": "revision, weight_sha256 and output_sha256 are not in this file; output_sha256 is in the folder's .media.json, revision and weight hash were not recorded at generation: root must add them or the row stays HOLD"},
            "licence": "Apache-2.0 (model card field 'apache-2.0'; card states 'License: Apache 2.0'; the card has no wording on commercial use of outputs)",
            "licence_evidence": licence_ev,
            "commercial_use": "unverified",
            "commercial_use_clause": None,
            "regions": [],
            "attribution": None, "attribution_reason": "none required by the licence as read; AI involvement is disclosed through disclosure.json (synthetic_music_or_sound must be set true there: the file has no such field yet)",
            "restrictions": "none stated in the licence as read; model card guidance: verify originality of generated works, disclose AI involvement, respect cultural elements and copyrights; out of scope: copyrighted content without permission, misrepresenting AI-generated music as human-created",
            "content_id": {"checked": False, "method": None, "result": None, "at": None},
            "monetisation": {"youtube": None, "instagram": None},
            "ai_generated": True, "origin": "ai_generated", "ownership_claim": "none_asserted",
            "open_points": ["no check yet against existing recordings (originality of the generated audio)", "Content ID risk not assessed (content_id.checked false)", "commercial_use not established: the model card has no wording on outputs", "revision and weight hash not recorded in the generation record", "monetisation notes for YouTube and Instagram not written", "no listening verdict on the stem (vocal-like timbre, derivative melody) : NEEDS A LISTENER", "the intake measure: " + ("; ".join(__import__('make_intake_report').verdict(intake[key])[1]) or "none")],
        })
    sfx = json.loads((Path(a.sfx) / "licences.json").read_text()) if (Path(a.sfx) / "licences.json").is_file() else json.loads((HERE / "sfx/licences.json").read_text())
    fx_use = {"interface-tick.wav": [{"at_s": round(t["time"], 3)} for t in R["ticks"]], "soft-whoosh.wav": [{"at_s": round(w["time"], 3)} for w in R["whoosh"]]}
    for fn, uselist in fx_use.items():
        lic = sfx[fn]
        assets.append({
            "id": f"sound-synth-{Path(fn).stem}", "kind": "sound", "file": fn, "sha256": lic["basis"]["sha256"], "sha256_scratch_file_equals": sha(Path(a.sfx) / fn) == lic["basis"]["sha256"],
            "used_in": [f"{len(uselist)} placements in the master, level -14 dB against the file, added after the ducker (times in used_in_master_s)"], "used_in_master_s": uselist,
            "source_url": None, "how_made": "synthesised by the lane's script sfx/make_sfx.py (numpy, fixed seed, no input recording, no model)",
            "generating_script": {"path": "production/audiovisual/earth-stops/sound/sfx/make_sfx.py", "sha256": lic["basis"]["generator_sha256"]},
            "licence": "CC0-1.0 proposed by the lane (sfx/licences.json, rule cc0-synthesis); Earnalism dedicating its own work to the public domain is the owner's decision",
            "licence_evidence": {"path": "production/audiovisual/earth-stops/sound/sfx/licences.json", "sha256": sha(HERE / "sfx/licences.json")},
            "commercial_use": "yes", "commercial_use_clause": "synthesised from nothing but a seed by Earnalism's own script; no third-party material in it",
            "regions": "all-active", "attribution": None, "attribution_reason": "none: Earnalism's own synthesis", "restrictions": "none stated",
            "content_id": {"checked": False, "method": None, "result": None, "at": None},
            "ai_generated": False, "origin": "script_synthesised", "ownership_claim": "none_asserted", "proposed_ownership_claim": "dedicated_cc0",
            "open_points": ["the gate passes a script_synthesised row only with ownership_claim dedicated_cc0 or owner_authorised_use AND owner_words (quote, at, record): the owner's own words are not on file", "Content ID not checked"],
        })
    draft = {"schema": "earth-stops.music-rights-draft/1", "drafted_at": a.run_utc, "status": "DRAFT for root to enter in rights/assets.json; not a clearance, not legal advice, nothing here is entered or signed",
             "mix": {"master_24bit_sha256": ms["files"][f"{a.tag}master-24bit.wav"]["sha256"], "narration_sha256": rec["narration_sha256"], "timing_sha256": rec["timing_sha256"]},
             "truthful_statements": {"origin": "ai_generated (music stems); script_synthesised (interface sounds)", "human_authored": False, "exclusively_owned": False, "ownership_claim": "none_asserted: no claim of copyright ownership is made over the generated music"},
             "model_licence_reading": "sound/README.md section 4: ACE-Step v1 3.5B, licence field apache-2.0, revision 82cd0d7b6322bd28cd4e830fe675ddb6180ce36c at the reading, card by ACE Studio and StepFun, no wording on commercial use of outputs",
             "disclosure_json_needs": "synthetic_music_or_sound true (field absent in rights/disclosure.json at this date)",
             "stems_used": 18, "stems_not_used": rec["build"] and sorted(set(f"{m}-{r}" for m in plan["moods"] for r in plan["roles"]) - set(rec["build"]["stems"])),
             "assets": assets}
    (HERE / "music-rights-draft-v1.json").write_text(json.dumps(draft, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote arrange-mix-proof-v1.json and music-rights-draft-v1.json;", {k: v["verdict"] for k, v in rows.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
