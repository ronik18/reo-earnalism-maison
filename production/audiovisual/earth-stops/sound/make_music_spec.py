#!/usr/bin/env python3
"""Write the prepared music spec (Option B, a stems bank of 7 moods x 3 roles) and the arrangement plan from the cue sheet.

  python3 -I make_music_spec.py [--timing ../timing/timing-v4.json]      writes music-spec-v1.json and arrangement-plan-v1.json here
  python3 -I make_music_spec.py --check                                    exit 0 only when both files are what this run would write

music-spec-v1.json is the file `eav job music --spec` reads (colab_jobs.py: items of {key, prompt, seed, duration_s, lyrics, role}); nothing
else is in it (job.json carries no mood-bank flag, so the keys `<mood>-<role>-<seed>` are the only link, bankcue.mood_banks). It is NOT
a job: no init, no plan, no ledger. arrangement-plan-v1.json is the design data the arranger (arrange_mix.py) needs and the spec cannot
carry: which cue uses which mood, which roles at which relative level, and the level of each energy step in dB. Every time in the cue
sheet comes from `retime_cues.py` at run time; nothing here types a time.

Durations: a mood's stems must cover its cues. duration_s = the cues' lengths added up (cues of one mood take successive windows of the
same stem, M12 takes a window of dry, round and cold), plus 2 s a cue for the crossfades, never under the longest cue + 2 s, never over
120 s (one `job music` item may run 240 s; the shorter the stem the better an ACE-Step stem holds together); a longer cue loops with a
1 s crossfade in the arranger.
"""
import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
EARTH = HERE.parent
TIMING = EARTH / "timing" / "timing-v4.json"
SPEC = HERE / "music-spec-v1.json"
PLAN = HERE / "arrangement-plan-v1.json"

MOODS = ["still", "dry", "round", "cold", "deep", "tide", "warm"]
ROLES = ["drone", "solo", "phrase"]
SEED0 = 2026121700           # + 10 x mood index + role index: below 2**32, one seed per stem
MAX_STEM_S = 120.0
XF_S = 1.0

# every mood shares the tonic D so that a crossfade between two moods never clashes; the mode follows the section's colour
MODE = {"still": "dorian", "dry": "dorian", "round": "mixolydian", "cold": "aeolian", "deep": "aeolian", "tide": "dorian", "warm": "ionian"}
PALETTE = {
    "still": "wide, still and a little awed, a very slow soft pad with a distant bowed glass tone",
    "dry": "dry and matter-of-fact, forward without a pulse, a muted soft pad of bare fifths",
    "round": "soft and round, slowly easing, a warm low pad with gently falling long tones",
    "cold": "cold, empty and steady, a hollow low tone under a wide glassy shimmer, slow orbit-like movement",
    "deep": "deep and careful, a low dark pad in a low register, not ominous",
    "tide": "a slow rise and fall like breathing, a long swelling pad, nothing that sounds like water",
    "warm": "gentler and warmer, a soft warm pad opening toward a major colour",
}
ROLE_TEXT = {
    "drone": "a single sustained low drone on the tonic, almost no movement",
    "solo": "one quiet solo instrument, a slow line of a few long notes, never a tune to hum",
    "phrase": "a slowly evolving harmonic phrase of soft pads, long chords, no pulse",
}
TAIL = "instrumental, sparse and quiet underscore for spoken narration, no drums, no percussion, no vocals, no choir"
# which mood and which roles (role: dB against the stem's own reference level) each cue uses
CUE_USE = {
    "M01": ("still", {"drone": 0.0, "solo": -9.0}), "M02": ("still", {"drone": 0.0}),
    "M03": ("dry", {"drone": 0.0, "phrase": -4.0}), "M04": ("dry", {"drone": 0.0, "solo": -6.0}),
    "M05": ("round", {"drone": 0.0, "solo": -6.0}), "M06": ("cold", {"drone": 0.0, "phrase": -4.0}),
    "M07": ("cold", {"drone": 0.0}), "M08": ("deep", {"drone": 0.0, "solo": -6.0}),
    "M09": ("tide", {"drone": 0.0, "phrase": -4.0}), "M10": ("cold", {"drone": 0.0, "phrase": -4.0}),
    "M11": ("cold", {"drone": 0.0}), "M12": (None, {"drone": 0.0, "solo": -6.0, "phrase": -4.0}),
    "M13": ("warm", {"drone": 0.0, "solo": -6.0, "phrase": -4.0}), "M14": ("warm", {"drone": 0.0}),
}
# M12 recalls the three cases' tones in turn: [mood, first shot, last shot]
M12_SEGMENTS = [("dry", 53, 54), ("round", 55, 55), ("cold", 56, 57)]
LEVEL_DB = {"1": -10.0, "2": -5.0, "3": 0.0}     # energy level -> dB against the bed's reference level (levels 4 and 5 are not used)
ZERO_DB = -60.0                                  # level 0 (a ramp target; the cue edges make the true silence)
LEVEL_RAMP_S = 1.5                               # a level change takes this long, from the anchor
EDGE_IN_S, EDGE_OUT_S = 0.30, 0.30               # a cue's own fade in and out (raised cosine)
CUE_EDGES = {"M01": {"in": 0.05, "out": 0.05}}   # M01 starts on the first word and stops dead on "stops"
FLOOR_RAMP_S = 0.40


def load_retime():
    spec = importlib.util.spec_from_file_location("retime_cues", HERE / "retime_cues.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def cue_rows(timing_path):
    rt = load_retime()
    T = rt.Timing(timing_path)
    R = rt.compute(T)
    shots = {s["shot"]: s for s in T.shots}
    return R, shots


def durations(R):
    """duration_s per mood: successive cue windows plus crossfade room, between longest + 2 s and 120 s."""
    need, longest = {m: 0.0 for m in MOODS}, {m: 0.0 for m in MOODS}
    for c in R["music"]:
        mood = CUE_USE[c["id"]][0]
        if mood is None:
            continue
        need[mood] += c["length"] + 2 * XF_S
        longest[mood] = max(longest[mood], c["length"])
    out = {}
    for m in MOODS:
        out[m] = float(min(MAX_STEM_S, max(math.ceil(need[m]), math.ceil(longest[m] + 2 * XF_S))))
    return out


def make_spec(R):
    dur = durations(R)
    items = []
    for mi, mood in enumerate(MOODS):
        for ri, role in enumerate(ROLES):
            seed = SEED0 + 10 * mi + ri
            items.append({"key": f"{mood}-{role}-{seed}", "prompt": f"{PALETTE[mood]}, {ROLE_TEXT[role]}, key of D {MODE[mood]}, {TAIL}",
                          "seed": seed, "duration_s": dur[mood], "lyrics": "[instrumental]", "role": role})
    return {"items": items}


def make_plan(R, shots):
    cues = {c["id"]: c for c in R["music"]}
    out = {"schema": "earth-stops.arrangement-plan/1", "tonic": "D", "modes": MODE, "moods": MOODS, "roles": ROLES,
           "level_db": LEVEL_DB, "zero_db": ZERO_DB, "level_ramp_s": LEVEL_RAMP_S, "floor_ramp_s": FLOOR_RAMP_S,
           "crossfade_s": XF_S, "edge_in_s": EDGE_IN_S, "edge_out_s": EDGE_OUT_S, "stem_duration_s": durations(R),
           "reference_level_note": "each stem is brought to the bed reference level before its cue's roles and energy dB apply",
           "cues": {}}
    for cid, (mood, roles) in CUE_USE.items():
        e = {"mood": mood, "roles_db": roles, **CUE_EDGES.get(cid, {})}
        if cid == "M12":
            e["segments"] = [{"mood": m, "first_shot": a, "last_shot": b} for m, a, b in M12_SEGMENTS]
        out["cues"][cid] = e
    out["effects"] = {"E1": {"file": "interface-tick.wav", "gain_db": 0.0}, "E2": {"file": "soft-whoosh.wav", "gain_db": 0.0},
                      "E3": {"file": "low-drone.wav", "gain_db": 0.0, "used": False,
                             "why": "the stems bank has a drone role in every mood; E3 is only for a score with no drone (cue-sheet section 4)"}}
    out["end_card_tone"] = {"cue": "M14", "default": False, "why": "the sheet calls it optional: silence or one soft tone, the owner hears both"}
    return out


def dumps(o):
    return json.dumps(o, indent=1, ensure_ascii=False) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--timing", default=str(TIMING))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    R, shots = cue_rows(a.timing)
    spec, plan = dumps(make_spec(R)), dumps(make_plan(R, shots))
    if a.check:
        bad = [p.name for p, t in ((SPEC, spec), (PLAN, plan)) if not p.is_file() or p.read_text(encoding="utf-8") != t]
        print("OK" if not bad else "STALE: " + ", ".join(bad))
        return 1 if bad else 0
    SPEC.write_text(spec, encoding="utf-8")
    PLAN.write_text(plan, encoding="utf-8")
    d = json.loads(spec)["items"]
    print(f"wrote {SPEC.name} ({len(d)} items, {sum(i['duration_s'] for i in d):.0f} s of stems in all) and {PLAN.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
