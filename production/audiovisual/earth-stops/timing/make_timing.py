#!/usr/bin/env python3
"""Re-time the 65-shot plan of "What Would Happen If Earth Stopped Rotating?" to the measured narration.

Writes timing-v1.json and timing-v1-report.md beside this file.  No argument: write both.  --check: recompute and compare
with the written files, exit 1 on any difference.  Deterministic: same inputs, same bytes.  Nothing is sent anywhere.

Inputs (read only): docs/media-studio/flagship/earth-stops/direction-manifest-v4.md (parsed through check-manifest.py, loaded with
importlib, not copied), script-v7.md (read by that checker), script-v7-reading.md, voice/passages-v1.json, voice/takes-20261217/
takes.json, the twelve pNN-t01.scribe.json and pNN-t01.mp3.  ffprobe and ffmpeg (decode only) are used on the mp3 files;
numpy does the level arithmetic.

Rules (all arithmetic in whole milliseconds and whole frames, 24 fps):
  - Words: the generator's own alignment (scribe.json), per take.  The last word's end is cut back to the end of the decoded audio.
  - Passage edges: levels are measured on the decoded audio in 10 ms windows; below -50 dBFS counts as silence.  At most 0.15 s of
    silence is kept before the first sound and after the last sound of a take; the excess is trimmed.  Nothing is cut inside a take.
  - Joins: the gap between the last word of one passage and the first word of the next (alignment times, as for every gap here) is
    the planned pause of the manifest where the plan puts one at that join, otherwise the natural sentence gap (the median gap
    between sentences inside the takes, planned-pause places left out).  A planned pause that falls inside a passage (P11) is not
    made: the voice's own gap there is used and reported against the plan.  The closing hold (P12) follows the last word.
  - Shots: the manifest gives no rule for where a shot starts; a shot starts 0.2 s before its first word (rounded to a whole frame),
    shot 01 at 0, the end card where the closing hold ends; a shot's last frame is therefore before the next shot's first word.
    Durations are whole frames and sum to the master's frame count (end card 4.5 s = 108 frames).
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import statistics
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EARTH = ROOT / "docs/media-studio/flagship/earth-stops"
VOICE = ROOT / "production/audiovisual/earth-stops/voice"
TAKES = VOICE / "takes-20261217"
OUT_JSON = HERE / "timing-v1.json"
OUT_REPORT = HERE / "timing-v1-report.md"
# Version 1: script v7, every passage's first take.  Version 2 (--version 2): script v7.1 (the owner's lunar-day
# sentence of 17 Dec 2026) and the takes selected in takes-v2.json.  The shot plan still numbers the 75 sentences of
# script v7; the three v7.1 sentences that replace sentence 34 are timed together as the plan's sentence 34.
VERSION = "1"
NAME = "timing-v1"
PASSAGES = "passages-v1.json"
READING = "script-v7-reading.md"
SCRIPT_NEW = None
N_WORDS = 1393
TAKE = {}


def configure(version):
    global VERSION, NAME, PASSAGES, READING, SCRIPT_NEW, N_WORDS, TAKE, OUT_JSON, OUT_REPORT, OVERRIDES, CARD_MS, CARD_FRAMES
    CARD_MS, CARD_FRAMES = 4500, 108      # versions 1 to 4; version 5 holds the end card 8.0 s (plan amendment 5, revision 2)
    if version == "1":
        VERSION, NAME, PASSAGES, READING, SCRIPT_NEW, N_WORDS, TAKE = "1", "timing-v1", "passages-v1.json", "script-v7-reading.md", None, 1393, {}
        OUT_JSON, OUT_REPORT, OVERRIDES = HERE / "timing-v1.json", HERE / "timing-v1-report.md", HERE / "timing-overrides.json"
        return
    if version == "3":
        VERSION, NAME, PASSAGES, READING = "3", "timing-v3", "passages-v4.json", "script-v7.3-reading.md"
        SCRIPT_NEW, N_WORDS = "script-v7.3.md", 1362
        TAKE = json.loads((TAKES / "takes-v3.json").read_text(encoding="utf-8"))["selected"]
        if any(not t or str(t).upper() == "PENDING" for t in TAKE.values()):
            raise SystemExit("STOP: takes-v3.json still has a passage without a take")
        OUT_JSON, OUT_REPORT = HERE / "timing-v3.json", HERE / "timing-v3-report.md"
        OVERRIDES = HERE / "timing-overrides-v3.json"
        return
    if version == "4":      # script v7.4 (the owner's passage 8 sentence of 17 Dec 2026) and the takes of takes-v4.json
        VERSION, NAME, PASSAGES, READING = "4", "timing-v4", "passages-v5.json", "script-v7.4-reading.md"
        SCRIPT_NEW, N_WORDS = "script-v7.4.md", 1358
        TAKE = json.loads((TAKES / "takes-v4.json").read_text(encoding="utf-8"))["selected"]
        OUT_JSON, OUT_REPORT = HERE / "timing-v4.json", HERE / "timing-v4-report.md"
        OVERRIDES = HERE / "timing-overrides-v4.json"
        return
    if version == "5":      # script v7.5 (the owner's word "partly" in S43, 18 Dec 2026), takes-v5.json, end card 8.0 s
        VERSION, NAME, PASSAGES, READING = "5", "timing-v5", "passages-v6.json", "script-v7.5-reading.md"
        SCRIPT_NEW, N_WORDS = "script-v7.5.md", 1359
        TAKE = json.loads((TAKES / "takes-v5.json").read_text(encoding="utf-8"))["selected"]
        OUT_JSON, OUT_REPORT = HERE / "timing-v5.json", HERE / "timing-v5-report.md"
        OVERRIDES = HERE / "timing-overrides-v5.json"
        CARD_MS, CARD_FRAMES = 8000, 192
        return
    if version == "6":      # script v7.6 (two sentences, 22 Dec 2026), takes-v6.json; v5's overrides plus root's shot starts
        VERSION, NAME, PASSAGES, READING = "6", "timing-v6", "passages-v7.json", "script-v7.6-reading.md"
        SCRIPT_NEW, N_WORDS = "script-v7.6.md", 1349
        TAKE = json.loads((TAKES / "takes-v6.json").read_text(encoding="utf-8"))["selected"]
        OUT_JSON, OUT_REPORT = HERE / "timing-v6.json", HERE / "timing-v6-report.md"
        OVERRIDES = HERE / "timing-overrides-v6.json"
        CARD_MS, CARD_FRAMES = 8000, 192
        return
    if version == "7":      # script v7.7 (the longer day-length line, 22 Dec 2026), takes-v7.json, narration master v7
        VERSION, NAME, PASSAGES, READING = "7", "timing-v7", "passages-v8.json", "script-v7.7-reading.md"
        SCRIPT_NEW, N_WORDS = "script-v7.7.md", 1362
        TAKE = json.loads((TAKES / "takes-v7.json").read_text(encoding="utf-8"))["selected"]
        OUT_JSON, OUT_REPORT = HERE / "timing-v7.json", HERE / "timing-v7-report.md"
        OVERRIDES = HERE / "timing-overrides-v7.json"
        CARD_MS, CARD_FRAMES = 8000, 192
        return
    if version != "2":
        raise SystemExit(f"STOP: no timing version {version!r} (1, 2, 3, 4, 5, 6 or 7)")
    VERSION, NAME, PASSAGES, READING = "2", "timing-v2", "passages-v2.json", "script-v7.1-reading.md"
    SCRIPT_NEW, N_WORDS = "script-v7.1.md", 1395
    TAKE = json.loads((TAKES / "takes-v2.json").read_text(encoding="utf-8"))["selected"]
    OUT_JSON, OUT_REPORT = HERE / "timing-v2.json", HERE / "timing-v2-report.md"
    OVERRIDES = HERE / "timing-overrides-v2.json"


def take(pid):
    return TAKE.get(pid, "t01")
OVERRIDES = HERE / "timing-overrides.json"

FPS = 24
LEAD_MS = 200            # a shot starts this long before its first word (no rule in the manifest)
KEEP_MS = 150            # silence kept at the head and tail of a take
SILENCE_DB = -50.0
WINDOW = 441             # 10 ms at 44.1 kHz
CARD_MS = 4500
CARD_FRAMES = 108
NO_PLAN_RULE = ("The manifest states no rule for where a shot starts relative to its first word (its paper timing puts the first "
                "word at offset 0.0 at 150 wpm). Each shot starts 0.2 s before its first word.")


# ------------------------------------------------------------------ helpers
def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def rel(path):
    return str(Path(path).relative_to(ROOT))


def ms(x):
    return int(round(float(x) * 1000))


def frames_at(t_ms):
    return (t_ms * FPS + 500) // 1000          # round half up, t_ms >= 0


def norm(s):
    return re.sub(r"[^0-9a-z]", "", s.lower())


def mmss(sec):
    t = round(sec + 1e-9, 1)
    m = int(t // 60)
    return f"{m}:{t - 60 * m:04.1f}"


def fail(msg):
    print("ERROR: " + msg, file=sys.stderr)
    raise SystemExit(2)


def check_overrides(ov, pause_ids):
    """Refuse anything the schema does not name; returns {pause id: override}."""
    if ov is None:
        return {}
    if not isinstance(ov, dict) or ov.get("schema") != "earth-stops.timing-overrides/1":
        fail("timing-overrides.json: schema must be earth-stops.timing-overrides/1")
    extra = set(ov) - {"schema", "pauses", "mv1_stop", "moving_cap", "anchors", "natural_gap", "shot_starts"}
    if extra:
        fail(f"timing-overrides.json: unknown keys {sorted(extra)}")
    if ov.get("mv1_stop", "word") != "word":
        fail("timing-overrides.json: mv1_stop can only be 'word'")
    mc = ov.get("moving_cap")
    if mc is not None and (not isinstance(mc, dict) or set(mc) != {"s", "by", "at", "reason"} or not isinstance(mc["s"], (int, float))
                           or not 45.0 <= mc["s"] <= 50.0 or not mc["reason"]):
        fail("timing-overrides: moving_cap needs s (45 to 50), by, at and reason, and nothing else")
    ng = ov.get("natural_gap")
    if ng is not None and (not isinstance(ng, dict) or set(ng) != {"ms", "by", "at", "reason"} or not isinstance(ng["ms"], int)
                           or isinstance(ng["ms"], bool) or not 0 <= ng["ms"] <= 2000
                           or not all(isinstance(ng[k], str) and ng[k] for k in ("by", "at", "reason"))):
        fail("timing-overrides.json: natural_gap needs ms (whole number, 0 to 2000), by, at and reason, and nothing else")
    # anchors: a plan cue's anchor word that a later script no longer speaks, mapped to the word that took its place
    for shot, m in (ov.get("anchors") or {}).items():
        if not str(shot).isdigit() or not isinstance(m, dict) or not m:
            fail(f"timing-overrides.json: anchors needs shot numbers and a map for each, not {shot!r}")
        for old, o in m.items():
            if not isinstance(o, dict) or set(o) != {"word", "by", "at", "reason"} or not all(
                    isinstance(o[k], str) and o[k] for k in o):
                fail(f"timing-overrides.json: anchor {old!r} of shot {shot} needs word, by, at and reason, and nothing else")
    for shot, o in (ov.get("shot_starts") or {}).items():
        if not str(shot).isdigit() or not isinstance(o, dict) or set(o) != {"frame", "by", "at", "reason"} \
                or not isinstance(o["frame"], int) or isinstance(o["frame"], bool) or o["frame"] < 0 \
                or not all(isinstance(o[k], str) and o[k] for k in ("by", "at", "reason")):
            fail(f"timing-overrides.json: shot_starts needs shot numbers, each with frame, by, at and reason, not {shot!r}")
    out = {}
    for pid, o in (ov.get("pauses") or {}).items():
        if pid not in pause_ids:
            fail(f"timing-overrides.json: unknown pause id {pid}")
        if not isinstance(o, dict) or set(o) - {"ms", "by", "at", "reason"} or not isinstance(o.get("ms"), int) or o["ms"] < 0 \
                or not o.get("reason") or not o.get("by") or not o.get("at"):
            fail(f"timing-overrides.json: {pid} needs ms (whole number), by, at and reason, and nothing else")
        out[pid] = o
    return out


def align_sentences(old, new):
    """Align the plan's sentences with the new script's by sequence matching.  Returns [(plan index, first new index,
    number of new sentences)] for every plan sentence that changed: one-for-one replacements and one-for-many splits.
    Any other difference (a sentence dropped, added, or several merged) stops the run."""
    import difflib
    groups = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=old, b=new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        if tag != "replace" or i2 - i1 > j2 - j1:
            raise SystemExit(f"STOP: the new script differs from the plan's sentences S{i1 + 1:02d} to S{i2:02d} by more than "
                             "one-for-one replacements and splits")
        if i2 - i1 == j2 - j1:
            groups += [(i1 + k, j1 + k, 1) for k in range(i2 - i1)]
        elif i2 - i1 == 1:
            groups.append((i1, j1, j2 - j1))
        else:
            raise SystemExit(f"STOP: sentences S{i1 + 1:02d} to S{i2:02d} changed into a different number of sentences; align by hand")
    return groups


def load_checker():
    spec = importlib.util.spec_from_file_location("check_manifest", EARTH / "check-manifest.py")
    mod = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            spec.loader.exec_module(mod)
        except SystemExit:                      # the checker exits 1 on its own 140 wpm finding
            pass
    if SCRIPT_NEW:
        body = (EARTH / SCRIPT_NEW).read_text(encoding="utf-8")
        body = body[body.index("\n## HOOK"):].split("\n## Count block")[0]
        new = [m.group(1).strip() for line in body.split("\n") if line.strip() and not line.startswith("#")
               for m in mod.sent_re.finditer(line)]
        old = list(mod.SENTS)
        groups = align_sentences(old, new)
        mod.REPLACED = [{"plan_sentence": i + 1, "v7": old[i], "new_sentences": new[j:j + n]} for i, j, n in groups]
        for i, j, n in groups:
            mod.SENTS[i] = " ".join(new[j:j + n])
            mod.SWORDS[i] = mod.SENTS[i].split()
        # The checker counted each shot's words from script v7 when it loaded.  A shot that holds a replaced
        # sentence must be counted again from the new text, or every later shot starts that many words early
        # (found 17 Dec 2026: 41 words kept for a 43-word sentence, shots 31 to 64 two words early).
        changed = {i + 1 for i, _j, _n in groups}
        for sh in mod.shots:
            if changed & set(sh["sents"]):
                if not re.fullmatch(r"S\d+(?:-S\d+)?", sh["span"]):
                    hit = sorted(changed & set(sh["sents"]))[0]
                    raise SystemExit(f"STOP: shot {sh['n']:02d} splits the replaced sentence S{hit:02d}; re-plan its span by hand")
                sh["w"] = sum(len(mod.SWORDS[k - 1]) for k in sh["sents"])
        if sum(sh["w"] for sh in mod.shots) != sum(len(w) for w in mod.SWORDS):
            raise SystemExit("STOP: the shots' words do not add up to the script's words")
    return mod


def take_audio(pid):
    """The take's audio file: the mp3, or the PCM wav where the take was joined in PCM (from version 7)."""
    p = TAKES / f"{pid}-{take(pid)}.mp3"
    return p if p.is_file() else p.with_suffix(".wav")


def analyse_take(pid):
    mp3 = take_audio(pid)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp3)],
                           capture_output=True, text=True, check=True).stdout.strip()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-f", "s16le", "-ac", "1", "-ar", "44100", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    k = len(x) // WINDOW
    rms = np.sqrt((x[:k * WINDOW].reshape(k, WINDOW) ** 2).mean(axis=1))
    db = 20.0 * np.log10(np.maximum(rms, 1e-9))
    loud = np.nonzero(db > SILENCE_DB)[0]
    decoded_ms = int(round(len(x) * 1000 / 44100))
    lead = int(loud[0]) * 10
    tail = max(0, decoded_ms - (int(loud[-1]) + 1) * 10)
    return {"probe_ms": ms(probe), "decoded_ms": decoded_ms, "lead_ms": lead, "tail_ms": tail}


def load_inputs():
    passages = json.loads((VOICE / PASSAGES).read_text(encoding="utf-8"))
    takes = json.loads((TAKES / "takes.json").read_text(encoding="utf-8"))
    pids = [p["id"] for p in passages["passages"]]
    scribes = {p: json.loads((TAKES / f"{p}-{take(p)}.scribe.json").read_text(encoding="utf-8"))["words"] for p in pids}
    audio = {p: analyse_take(p) for p in pids}
    files = [EARTH / "direction-manifest-v4.md", EARTH / READING, EARTH / "script-v7.md",
             EARTH / "check-manifest.py", VOICE / PASSAGES, TAKES / "takes.json"]
    if SCRIPT_NEW:
        files += [EARTH / SCRIPT_NEW, TAKES / {"3": "takes-v3.json", "4": "takes-v4.json", "5": "takes-v5.json", "6": "takes-v6.json", "7": "takes-v7.json"}.get(VERSION, "takes-v2.json")]
    files += [TAKES / f"{p}-{take(p)}.scribe.json" for p in pids] + [take_audio(p) for p in pids]
    if VERSION == "5":
        files.append(HERE / "timing-v4.json")           # the report compares against it
    if VERSION == "6":
        files.append(HERE / "timing-v5.json")
    if VERSION == "7":
        files += [HERE / "timing-v6.json", VOICE / "narration-master-v7.json"]
    overrides = None
    if OVERRIDES.is_file():
        files.append(OVERRIDES)
        try:
            overrides = json.loads(OVERRIDES.read_text(encoding="utf-8"))
        except ValueError as e:
            fail(f"timing-overrides.json is not valid JSON: {e}")
    hashes = {rel(f): sha256(f) for f in files}
    return {"overrides": overrides, "passages": passages["passages"], "takes": takes, "scribes": scribes, "audio": audio, "hashes": hashes,
            "checker": load_checker()}


# ------------------------------------------------------------------ the computation
def compute(inp):
    cm = inp["checker"]
    passages, scribes, audio = inp["passages"], inp["scribes"], inp["audio"]
    pids = [p["id"] for p in passages]

    # --- the word streams must agree: checker (script-v7.md), passages (reading copy), scribe (takes)
    stream = [w for s in cm.SENTS for w in s.split()]
    pw = [w for p in passages for w in p["text"].split()]
    sw = [w["text"] for pid in pids for w in scribes[pid]]
    # The take's alignment may carry punctuation the reading copy does not (p08-t04: "core," from a comma in the
    # prompt, words unchanged); the words themselves are compared without punctuation and case.
    if len(stream) != N_WORDS or stream != pw or [norm(w) for w in pw] != [norm(w) for w in sw]:
        raise SystemExit("STOP: the word streams of the checker, the passages and the takes disagree "
                         f"({len(stream)}, {len(pw)}, {len(sw)} words)")
    for p in passages:
        if p["words"] != len(scribes[p["id"]]):
            raise SystemExit(f"STOP: {p['id']} has {p['words']} words in the passages file and {len(scribes[p['id']])} in its take")
    N = len(stream)

    # --- sentence boundaries (global word index of each sentence's first and last word)
    sent_first, sent_last, c = [], [], 0
    for s in cm.SWORDS:
        sent_first.append(c)
        c += len(s)
        sent_last.append(c - 1)
    p_first, p_last, c = [], [], 0
    for p in passages:
        p_first.append(c)
        c += p["words"]
        p_last.append(c - 1)
    for i, last in enumerate(p_last):
        if last not in sent_last:
            raise SystemExit(f"STOP: passage {pids[i]} does not end at a sentence end")

    # --- planned pauses and where they fall
    pauses = []
    for r in cm.PAUSE_ROWS:
        if not re.fullmatch(r"P\d+", r["Pause"]):
            continue
        sid = int(r["After sentence"].lstrip("S"))
        g = sent_last[sid - 1]
        if g == N - 1:
            kind, where = "closing", None
        elif g in p_last:
            kind, where = "join", p_last.index(g)
        else:
            kind, where = "inside", [i for i in range(len(passages)) if p_first[i] <= g <= p_last[i]][0]
        pauses.append({"id": r["Pause"], "after_sentence": sid, "shot": int(r["Shot"]), "planned_ms": ms(r["Seconds"]),
                       "kind": kind, "passage_index": where, "last_word": g})
    ovr = check_overrides(inp.get("overrides"), {p["id"] for p in pauses})
    for pz in pauses:
        pz["applied_ms"] = pz["planned_ms"]
        if pz["id"] in ovr:
            if pz["kind"] == "inside":
                fail(f"override on {pz['id']} refused: it falls inside a passage and the audio is never cut")
            pz["applied_ms"] = ovr[pz["id"]]["ms"]
            pz["override"] = {k: ovr[pz["id"]][k] for k in ("ms", "by", "at", "reason")}
    planned_at = {p["last_word"]: p for p in pauses}

    # --- natural sentence gap: alignment gaps between sentences inside takes, planned-pause places left out
    word_ms = []                                  # per word: [start, end] in take time, whole ms
    for pid in pids:
        word_ms += [[ms(w["start"]), ms(w["end"])] for w in scribes[pid]]
    pass_of = [i for i, p in enumerate(passages) for _ in range(p["words"])]
    natural = []
    for sid in range(len(sent_last) - 1):
        g = sent_last[sid]
        if pass_of[g] == pass_of[g + 1] and g not in planned_at:
            natural.append(word_ms[g + 1][0] - word_ms[g][1])
    natural_ms = int(round(statistics.median(natural)))
    natural_measured_ms = natural_ms
    ng = (inp.get("overrides") or {}).get("natural_gap")
    if ng is not None:
        natural_ms = ng["ms"]               # pinned by a recorded override (timing v5: keeps every earlier shot where v4 put it)

    # --- the narration timeline
    plist, m_start, m_end = [], [0] * N, [0] * N
    cursor = 0                                    # master time at which the next passage's audio starts
    prev_last_end = None
    for i, p in enumerate(passages):
        a = audio[p["id"]]
        head_trim = max(0, a["lead_ms"] - KEEP_MS)
        tail_trim = max(0, a["tail_ms"] - KEEP_MS)
        kept = a["decoded_ms"] - head_trim - tail_trim
        w0 = word_ms[p_first[i]][0]
        if i == 0:
            start = 0
            gap_before = None
        else:
            pa = planned_at.get(p_last[i - 1])
            gap_before = pa["applied_ms"] if (pa and pa["kind"] == "join") else natural_ms
            start = prev_last_end + gap_before - (w0 - head_trim)
            if start < cursor:
                raise SystemExit(f"STOP: passage {p['id']} would start {cursor - start} ms before the previous audio ends")
        for k in range(p_first[i], p_last[i] + 1):
            m_start[k] = start + word_ms[k][0] - head_trim
            m_end[k] = min(start + word_ms[k][1] - head_trim, start + kept)
        silence_added = start - cursor
        cursor = start + kept
        prev_last_end = m_end[p_last[i]]
        plist.append({"id": p["id"], "heading": p["heading"], "words": p["words"], "first_word": p_first[i] + 1,
                      "last_word": p_last[i] + 1, "file_duration_ms": a["probe_ms"], "decoded_ms": a["decoded_ms"],
                      "lead_silence_ms": a["lead_ms"], "tail_silence_ms": a["tail_ms"], "head_trim_ms": head_trim,
                      "tail_trim_ms": tail_trim, "kept_ms": kept, "start_ms": start, "end_ms": start + kept,
                      "first_word_start_ms": m_start[p_first[i]], "last_word_end_ms": m_end[p_last[i]],
                      "last_word_end_cut_ms": max(0, start + word_ms[p_last[i]][1] - head_trim - (start + kept)),
                      "gap_before_ms": gap_before, "silence_added_before_ms": silence_added if i else 0})
    for q in plist:
        q["speech_span_ms"] = q["last_word_end_ms"] - q["first_word_start_ms"]
        q["wpm"] = round(q["words"] * 60000 / q["speech_span_ms"], 1)
    speech_ms = sum(q["speech_span_ms"] for q in plist)
    overall_wpm = round(N * 60000 / speech_ms, 1)
    for q in plist:
        q["pace_vs_overall_pct"] = round((q["wpm"] / overall_wpm - 1) * 100, 1)

    # --- pauses planned against measured
    last_end = m_end[N - 1]
    for pz in pauses:
        g = pz["last_word"]
        if pz["kind"] == "closing":
            pz["measured_ms"] = pz["applied_ms"]
            pz["note"] = "silent closing hold after the last word, set to the " + ("override" if "override" in pz else "plan")
        elif pz["kind"] == "join":
            pz["measured_ms"] = m_start[g + 1] - m_end[g]
            pz["note"] = f"join {pids[pz['passage_index']]} to {pids[pz['passage_index'] + 1]}, set to the " + ("override" if "override" in pz else "plan")
        else:
            pz["measured_ms"] = m_start[g + 1] - m_end[g]
            pz["note"] = f"inside {pids[pz['passage_index']]}, the voice's own gap, audio not cut"
        pz.pop("passage_index")
    pause_total_planned = sum(p["planned_ms"] for p in pauses)
    pause_total_applied = sum(p["applied_ms"] for p in pauses)
    pause_total_measured = sum(p["measured_ms"] for p in pauses)

    # --- shots
    shots_in = cm.shots
    first_word, c = [], 0
    for s in shots_in:
        first_word.append(c if s["w"] else None)
        c += s["w"]
    bounds = []
    for k, s in enumerate(shots_in):
        if k == 0:
            bounds.append(0)
        elif s["card"]:
            bounds.append(frames_at(last_end + planned_at[N - 1]["applied_ms"]))
        else:
            bounds.append(frames_at(m_start[first_word[k]] - LEAD_MS))
    master_frames = bounds[-1] + CARD_FRAMES
    bounds.append(master_frames)
    # recorded shot starts (timing v6): a boundary moved by whole frames; never the first shot or the card, never past a first word
    moved_starts = []
    for shot, o in sorted(((inp.get("overrides") or {}).get("shot_starts") or {}).items(), key=lambda kv: int(kv[0])):
        k = int(shot) - 1
        if not 0 < k < len(shots_in) - 1 or first_word[k] is None:
            fail(f"timing-overrides.json: shot {shot} cannot take a shot start")
        if o["frame"] * 1000 > m_start[first_word[k]] * FPS:
            fail(f"timing-overrides.json: shot {shot} would start after its first word")
        moved_starts.append({"shot": int(shot), "computed_frame": bounds[k], **{x: o[x] for x in ("frame", "by", "at", "reason")}})
        bounds[k] = o["frame"]
    shots = []
    for k, s in enumerate(shots_in):
        f0, f1 = bounds[k], bounds[k + 1]
        if f1 <= f0:
            raise SystemExit(f"STOP: shot {k + 1:02d} has no frames")
        w0 = first_word[k]
        row = {"shot": s["n"], "span": s["span"], "sentences": s["sents"], "words": s["w"],
               "first_word": None if w0 is None else w0 + 1, "last_word": None if w0 is None else w0 + s["w"],
               "start_frame": f0, "end_frame": f1, "frames": f1 - f0, "start_s": round(f0 / FPS, 4), "end_s": round(f1 / FPS, 4),
               "duration_s": round((f1 - f0) / FPS, 4), "plan_150_s": round(s["d150"], 3),
               "difference_s": round((f1 - f0) / FPS - s["d150"], 3), "mode": s["r"]["Mode"], "kind": s["r"]["Plate kind"]}
        if w0 is not None:
            row["first_word_start_s"] = m_start[w0] / 1000
            row["last_word_end_s"] = m_end[w0 + s["w"] - 1] / 1000
            row["lead_before_first_word_s"] = round(m_start[w0] / 1000 - f0 / FPS, 4)
        shots.append(row)

    words = {"count": N, "text": stream, "start_s": [t / 1000 for t in m_start], "end_s": [t / 1000 for t in m_end]}
    master_s = master_frames / FPS
    total_join_gaps = sum(q["gap_before_ms"] for q in plist if q["gap_before_ms"] is not None)
    totals = {
        "speech_span_s": speech_ms / 1000, "overall_wpm": overall_wpm, "natural_sentence_gap_s": natural_ms / 1000,
        "natural_gaps_counted": len(natural), "join_gaps_s": total_join_gaps / 1000,
        "pauses_planned_s": pause_total_planned / 1000, "pauses_applied_s": pause_total_applied / 1000, "pauses_measured_s": pause_total_measured / 1000,
        "closing_hold_s": planned_at[N - 1]["applied_ms"] / 1000, "end_card_s": CARD_MS / 1000,
        "last_word_end_s": last_end / 1000, "master_frames": master_frames, "master_s": round(master_s, 4),
        "master_mmss": mmss(master_s), "plan_master_150_s": round(cm.M150, 1),
    }
    if (inp.get("overrides") or {}).get("natural_gap") is not None:
        totals["natural_sentence_gap_measured_s"] = natural_measured_ms / 1000
        totals["natural_sentence_gap_pinned_by"] = inp["overrides"]["natural_gap"]["reason"]
    doc = {"schema": "earth-stops.timing/1", "fps": FPS,
           "rules": {"words": "generator alignment (scribe.json) per take, whole ms; the last word end is cut back to the end of the decoded take",
                     "passage_edges": f"levels in 10 ms windows, below {SILENCE_DB:.0f} dBFS is silence; at most {KEEP_MS / 1000:.2f} s of silence kept "
                                      "before the first and after the last sound of a take, the excess trimmed; nothing cut inside a take",
                     "joins": "gap from last word to next first word = the planned pause where the plan puts one at that join, otherwise the "
                              "natural sentence gap (median of sentence-to-sentence gaps inside takes, planned-pause places left out)",
                     "inside_pause": "a planned pause inside a passage is not made; the voice's own gap is used and reported against the plan",
                     "shot_start": NO_PLAN_RULE, "frames": "shot boundaries on whole frames (round half up), durations sum to the master frame count",
                     "end_card": f"{CARD_MS / 1000:.1f} s = {CARD_FRAMES} frames, starts when the closing hold after the last word ends"},
           "inputs_sha256": inp["hashes"], "passages": plist, "pauses": pauses, "words": words, "shots": shots, "totals": totals}
    if moved_starts:
        doc["shot_start_overrides"] = moved_starts
    return doc, {"m_start": m_start, "m_end": m_end, "first_word": first_word, "bounds": bounds, "sent_last": sent_last,
                 "planned_at": planned_at, "pids": pids}


# ------------------------------------------------------------------ rules at the measured timing
def rules(inp, doc, aux):
    cm = inp["checker"]
    shots = doc["shots"]
    M = doc["totals"]["master_s"]
    out = {}
    out["master"] = M
    counted = [s for s, o in zip(shots, cm.shots) if o["r"]["Mode"] == "P" and o["r"]["Counts"] == "yes"]
    cs = sum(s["duration_s"] for s in counted)
    out["plate"] = (cs, cs / M * 100)
    # modes and rendered planet
    def longest(pred):
        best, run, a0, a1, start = 0.0, 0.0, 0, 0, None
        for s in shots:
            if pred(s):
                if start is None:
                    start, run = s["shot"], 0.0
                run += s["duration_s"]
                if run > best:
                    best, a0, a1 = run, start, s["shot"]
            else:
                start, run = None, 0.0
        return best, a0, a1
    best_mode = (0.0, 0, 0)
    for i in range(len(shots)):
        md = shots[i]["mode"]
        if i and shots[i - 1]["mode"] == md:
            continue
        j, tot = i, 0.0
        while j < len(shots) and shots[j]["mode"] == md:
            tot += shots[j]["duration_s"]
            j += 1
        if tot > best_mode[0]:
            best_mode = (tot, shots[i]["shot"], shots[j - 1]["shot"])
    out["mode"] = best_mode
    out["noplanet"] = longest(lambda s: s["mode"] != "P")
    cnt = {s["shot"] for s in counted}
    out["nocounted"] = longest(lambda s: s["shot"] not in cnt)
    # cues: resolve each spoken anchor to the word nearest the plan's own offset
    m_start = aux["m_start"]
    words = doc["words"]["text"]
    resolved = unres = tcues = beyond = 0
    worst = (0.0, 0)
    gaps = {}
    standstill = None
    cue_log = {}
    moved = (inp.get("overrides") or {}).get("anchors") or {}
    anchors_moved = []
    for s, o in zip(shots, cm.shots):
        n = s["shot"]
        r2 = cm.rows2[n]
        cs_ = cm.cues(r2, 0, 0, False)
        w0 = aux["first_word"][n - 1]
        times = []
        for off, anchor, txt, hl in cs_:
            t = None
            if anchor == "t":
                tcues += 1
                t = s["start_s"] + off
                if t > s["end_s"] + 1e-9:
                    beyond += 1
                    t = None
            else:
                spoken = (moved.get(str(n)) or {}).get(anchor, {}).get("word", anchor)
                if spoken != anchor:
                    anchors_moved.append((n, anchor, spoken))
                hits = [j for j in range(o["w"]) if norm(words[w0 + j]) == norm(spoken)] if w0 is not None else []
                if hits:
                    j = min(hits, key=lambda j: (abs(0.4 * j - off), j))
                    t = m_start[w0 + j] / 1000
                    resolved += 1
                else:
                    unres += 1
            cue_log.setdefault(n, []).append((off, anchor, txt, hl, t))
            if "not at a standstill" in txt and n == len(shots) - 1:
                standstill = t
            if not hl and t is not None:
                times.append(t)
        if s["kind"] == "MOVING":
            continue
        pts = sorted([s["start_s"]] + times + [s["end_s"]])
        g = max(b - a for a, b in zip(pts, pts[1:]))
        gaps[n] = g
        if g > worst[0]:
            worst = (g, n)
    out["rd1"] = (worst, resolved, unres, tcues, beyond)
    out["anchors_moved"] = anchors_moved
    out["gaps"] = gaps
    card_start = shots[-1]["start_s"]
    out["standstill"] = None if standstill is None else card_start - standstill
    # moving clips
    clips = {}
    for cname in cm.CLIPS:
        use = [u for u in cm.USES if u["Clip"] == cname]
        own = [u for u in use if u["Own or reuse"] == "rendered"]
        own_frames, pos = {}, 0
        for u in sorted(own, key=lambda u: float(u["Seconds in the clip"].split("-")[0])):
            n = int(u["Shot"])
            own_frames[n] = (pos, shots[n - 1]["frames"])
            pos += shots[n - 1]["frames"]
        need = pos
        reuse = {}
        for u in use:
            if u["Own or reuse"] != "reuse":
                continue
            n = int(u["Shot"])
            a = float(u["Seconds in the clip"].split("-")[0])
            host = None
            for h in own:
                ha, hb = (float(x) for x in h["Seconds in the clip"].split("-"))
                if ha - 1e-9 <= a < hb - 1e-9:
                    host = (int(h["Shot"]), ha)
            hs, _ = own_frames[host[0]]
            off = hs + int(round((a - host[1]) * FPS))
            reuse[n] = (off, off + shots[n - 1]["frames"])
            need = max(need, off + shots[n - 1]["frames"])
        plan_frames = int(cm.CLIPS[cname]["Frames at 24 fps"])
        clips[cname] = {"frames": need, "plan_frames": plan_frames, "own": own_frames, "reuse": reuse}
    out["clips"] = clips
    mc = {}
    for cname, c in clips.items():
        entries = []
        starts = {n: v[0] for n, v in c["own"].items()}
        starts.update({n: v[0] for n, v in c["reuse"].items()})
        for n, base in sorted(starts.items(), key=lambda kv: (kv[1], kv[0])):
            cues = []
            for off, anchor, txt, hl, t in cue_log.get(n, []):
                cues.append({"offset_plan_s": off, "anchor": anchor, "highlight": hl, "text": txt[:60],
                             "master_s": None if t is None else round(t, 4),
                             "into_clip_s": None if t is None else round(base / FPS + (t - shots[n - 1]["start_s"]), 4)})
            entries.append({"shot": n, "own_or_reuse": "rendered" if n in c["own"] else "reuse", "clip_start_frame": base,
                            "frames": shots[n - 1]["frames"], "cues": cues})
        mc[cname] = {"frames": c["frames"], "plan_frames": c["plan_frames"], "seconds": round(c["frames"] / FPS, 4), "shots": entries}
    out["moving_clips"] = mc
    out["moving_s"] = sum(c["frames"] for c in clips.values()) / FPS
    out["moving_frames"] = sum(c["frames"] for c in clips.values())
    # MV-1 stop: the time into the clip of the word the plan anchors the stop to
    stop = re.search(r"ground stops dead at ([\d.]+) s", cm.CLIPS["MV-1"]["View"])
    stop_t = None
    for e in mc["MV-1"]["shots"]:
        for q in e["cues"]:
            if q["anchor"] == "stops" and stop_t is None:
                stop_t = q["into_clip_s"]
    out["mv1_stop"] = (float(stop.group(1)) if stop else None, stop_t)
    return out


# ------------------------------------------------------------------ output
def dumps(o, level=0):
    pad = " " * (level + 1)
    if isinstance(o, dict):
        if not o:
            return "{}"
        body = ",\n".join(f"{pad}{json.dumps(k, ensure_ascii=False)}: {dumps(v, level + 1)}" for k, v in o.items())
        return "{\n" + body + "\n" + " " * level + "}"
    if isinstance(o, (list, tuple)):
        if all(not isinstance(x, (dict, list, tuple)) for x in o):
            return "[" + ", ".join(json.dumps(x, ensure_ascii=False) for x in o) + "]"
        body = ",\n".join(pad + dumps(x, level + 1) for x in o)
        return "[\n" + body + "\n" + " " * level + "]"
    return json.dumps(o, ensure_ascii=False)


def report(inp, doc, aux, R):
    cm = inp["checker"]
    T = doc["totals"]
    M = T["master_s"]
    shots = doc["shots"]
    L = []
    pf = lambda ok: "PASS" if ok else "FAIL"
    L.append("# Earth stops: the shot plan re-timed to the measured narration (" + NAME + ")")
    L.append("")
    L.append(("Written by `make_timing.py` from the 12 takes of takes-v6.json (17 December 2026; passages 8 and 12 joined with the pickups of 22 December) " if VERSION == "6" else "Written by `make_timing.py` from the 12 takes of takes-v7.json (passages 8 and 12 joined in PCM, as narration master v7 lays them) " if VERSION == "7" else "Written by `make_timing.py` from the 12 takes of 17 December 2026 ") + "and `direction-manifest-v4.md`; every figure below is computed, "
             "none typed. Word times are the generator's own alignment (not an independent hearing). " + NO_PLAN_RULE)
    L.append("")
    L.append("## Master length")
    L.append("")
    L.append(f"- Master {M:.2f} s = {T['master_mmss']} ({T['master_frames']} frames at 24 fps); the contract asks 8:00 to 10:00: "
             f"{pf(480 <= M <= 600)}. The plan at 150 wpm was {T['plan_master_150_s']} s ({mmss(T['plan_master_150_s'])}).")
    njoin = sum(1 for p in doc["pauses"] if p["note"].startswith("join"))
    L.append(f"- Made of: speech {T['speech_span_s']:.2f} s ({T['overall_wpm']} wpm over first word to last word of each take), "
             f"gaps between passages {T['join_gaps_s']:.2f} s ({len(doc['passages']) - 1} joins: {njoin} planned pauses and {len(doc['passages']) - 1 - njoin} natural gap of {T['natural_sentence_gap_s']:.2f} s), closing hold "
             f"{T['closing_hold_s']:.1f} s, end card {T['end_card_s']:.1f} s, frame rounding {M - T['speech_span_s'] - T['join_gaps_s'] - T['closing_hold_s'] - T['end_card_s']:+.2f} s.")
    L.append("")
    L.append("## Plan rules at the measured timing")
    L.append("")
    L.append("| Rule | Figure | Limit | Result |")
    L.append("|---|---|---|---|")
    cs, share = R["plate"]
    L.append(f"| Master length | {M:.1f} s | 480 to 600 s | {pf(480 <= M <= 600)} |")
    L.append(f"| Counted plate share | {cs:.1f} s of {M:.1f} s = {share:.1f}% | at least 35.0% | {pf(share >= 35.0)} |")
    (wg, wn), resolved, unres, tcues, beyond = R["rd1"]
    L.append(f"| Longest stretch without a real change | {wg:.2f} s (shot {wn:02d}) | at most 6.0 s | {pf(wg <= 6.0)} |")
    L.append(f"| Longest run in one visual mode | {R['mode'][0]:.1f} s (shots {R['mode'][1]:02d} to {R['mode'][2]:02d}) | at most 40.0 s | {pf(R['mode'][0] <= 40.0)} |")
    L.append(f"| Longest run with no rendered planet | {R['noplanet'][0]:.1f} s (shots {R['noplanet'][1]:02d} to {R['noplanet'][2]:02d}) | at most 40.0 s | {pf(R['noplanet'][0] <= 40.0)} |")
    mc = (inp["overrides"] or {}).get("moving_cap")
    cap = float(mc["s"]) if mc else 45.0
    note = f" (plan 45.0 s; override by {mc['by']}, {mc['at']}, reason in {OVERRIDES.name})" if mc else ""
    L.append(f"| Newly rendered moving seconds | {R['moving_s']:.2f} s = {R['moving_frames']} frames | at most {cap:.1f} s{note} | {pf(R['moving_s'] <= cap)} |")
    if R["standstill"] is None:
        L.append("| 'not at a standstill' before the end card | not derived | at least 3.0 s | not determined |")
    else:
        L.append(f"| 'not at a standstill' before the end card | {R['standstill']:.2f} s | at least 3.0 s | {pf(R['standstill'] >= 3.0)} |")
    L.append(f"| Pauses in all (12 of them) | {T['pauses_measured_s']:.2f} s (plan {T['pauses_planned_s']:.1f} s) | at least 12.0 s | {pf(T['pauses_measured_s'] >= 12.0)} |")
    L.append("")
    clip_txt = "; ".join(f"{c} {v['frames']} frames (plan {v['plan_frames']})" for c, v in R["clips"].items())
    L.append(f"- Clips: {clip_txt}. A clip is as long as its own shots at their measured length; a reuse shot keeps its planned offset into its host shot.")
    L.append(f"- Real-change stretch: {resolved} spoken cue anchors placed on the word nearest the plan's own offset, {tcues} unspoken cues kept at their offset"
             f" ({beyond} of them past the shot's end and left out), {unres} unplaced. Highlights, pulses and holds and MOVING shots are not counted, as in the checker.")
    L.append(f"- Longest run with no counted plate shot (no limit): {R['nocounted'][0]:.1f} s (shots {R['nocounted'][1]:02d} to {R['nocounted'][2]:02d}).")
    L.append("")
    L.append("## Pauses, planned against measured")
    L.append("")
    parts = []
    for p in doc["pauses"]:
        parts.append(f"{p['id']} after S{p['after_sentence']:02d} (shot {p['shot']:02d}) {p['planned_ms'] / 1000:.1f} / {p['measured_ms'] / 1000:.2f}")
    L.append("Planned / measured seconds, gap from last word to next first word: " + "; ".join(parts) + ".")
    for p in doc["pauses"]:
        if "override" in p:
            L.append(f"- {p['id']} override by {p['override']['by']} ({p['override']['at']}): plan {p['planned_ms'] / 1000:.1f} s, applied {p['applied_ms'] / 1000:.1f} s. {p['override']['reason']}")
    for n, old_word, new_word in R.get("anchors_moved") or []:
        o = inp["overrides"]["anchors"][str(n)][old_word]
        L.append(f"- Shot {n:02d}: the cue anchored on '{old_word}' is placed on '{new_word}' ({o['by']}, {o['at']}): {o['reason']}")
    ins = [p for p in doc["pauses"] if p["note"].startswith("inside")]
    for p in ins:
        L.append(f"- {p['id']} falls inside a passage: the voice left {p['measured_ms'] / 1000:.2f} s against {p['planned_ms'] / 1000:.1f} s planned. Audio not cut; "
                 f"the shortfall is {(p['planned_ms'] - p['measured_ms']) / 1000:.2f} s. The others are set to the plan by placing the takes.")
    L.append("")
    L.append("## Pace per passage (words a minute, first word to last word)")
    L.append("")
    L.append("; ".join(f"{q['id']} {q['wpm']}" for q in doc["passages"]) + f"; overall {T['overall_wpm']}.")
    far = [q for q in doc["passages"] if abs(q["pace_vs_overall_pct"]) > 12.0]
    L.append("More than 12 per cent from the overall pace: " +
             ("; ".join(f"{q['id']} {q['wpm']} ({q['pace_vs_overall_pct']:+.1f}%)" for q in far) if far else "none") + ".")
    L.append("")
    flagged = [s for s in shots if s["duration_s"] < 2.0 or abs(s["difference_s"]) > 0.3 * s["plan_150_s"]]
    L.append("## Shots (plan = 0.4 s a word plus pause at 150 wpm; measured = whole frames)")
    L.append("")
    L.append("Shorter than 2.0 s: " + (", ".join(f"{s['shot']:02d}" for s in shots if s["duration_s"] < 2.0) or "none") +
             ". More than 30 per cent from plan: " + (", ".join(f"{s['shot']:02d} ({s['difference_s'] / s['plan_150_s'] * 100:+.0f}%)" for s in shots
                                                           if abs(s["difference_s"]) > 0.3 * s["plan_150_s"]) or "none") + f". Flagged: {len(flagged)} of {len(shots)}.")
    L.append("")
    L.append("| Shot | Start | Plan s | Measured s | Diff s | Diff % | Flag |")
    L.append("|---|---|---|---|---|---|---|")
    for s in shots:
        fl = ("<2.0 " if s["duration_s"] < 2.0 else "") + (">30%" if abs(s["difference_s"]) > 0.3 * s["plan_150_s"] else "")
        L.append(f"| {s['shot']:02d} | {mmss(s['start_s'])} | {s['plan_150_s']:.1f} | {s['duration_s']:.2f} | {s['difference_s']:+.2f} | "
                 f"{round(s['difference_s'] / s['plan_150_s'] * 100) + 0:+d} | {fl.strip()} |")
    L.append("")
    if VERSION == "5":
        old = json.loads((HERE / "timing-v4.json").read_text(encoding="utf-8"))
        rows = [(o, n) for o, n in zip(old["shots"], shots)]
        same = [o["shot"] for o, n in rows if (o["start_frame"], o["end_frame"]) == (n["start_frame"], n["end_frame"])]
        moved = [(o, n) for o, n in rows if n["shot"] < len(shots) and (o["start_frame"], o["end_frame"]) != (n["start_frame"], n["end_frame"])]
        first_start = next(((o, n) for o, n in rows if o["start_frame"] != n["start_frame"]), None)
        first_end = next(((o, n) for o, n in rows if o["end_frame"] != n["end_frame"]), None)
        L.append("## Against timing v4 (script v7.4): what the one word of the changed sentence moves")
        L.append("")
        L.append(f"- Shots {same[0]:02d} to {max(k for k in range(1, len(same) + 1) if same[:k] == list(range(same[0], same[0] + k))):02d} keep their timing-v4 start and end frames exactly. "
                 f"First shot whose end moves: {first_end[1]['shot']:02d} (+{first_end[1]['end_frame'] - first_end[0]['end_frame']} frames; shots 33 to 35 hold passage 7, whose take was made again, and shot 35 holds the changed sentence). "
                 f"First shot whose start moves: {first_start[1]['shot']:02d} (+{first_start[1]['start_frame'] - first_start[0]['start_frame']} frames). "
                 f"Shots that differ in start or end: {len(moved) + 1} of {len(shots)} (every shot from {moved[0][1]['shot']:02d} on, the end card included).")
        L.append(f"- Total {old['totals']['master_frames']} frames ({old['totals']['master_s']} s) in v4, {T['master_frames']} frames ({M:.4f} s) in v5: "
                 f"{T['master_frames'] - old['totals']['master_frames']:+d} frames = {doc['passages'][7]['start_ms'] - old['passages'][7]['start_ms']:+d} ms from the new take of passage 7 (every passage from 8 on starts that much later) "
                 f"and {CARD_FRAMES - old['shots'][-1]['frames']:+d} frames for the end card ({old['shots'][-1]['frames']} to {CARD_FRAMES}, plan amendment 5 revision 2).")
        L.append("")
        L.append("| Shot | v4 start | v5 start | start moves | v4 end | v5 end | end moves | v4 frames | v5 frames |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for o, n in rows:
            if n["shot"] in (first_end[1]["shot"] - 1, first_end[1]["shot"], first_start[1]["shot"], first_start[1]["shot"] + 1, len(shots) - 1, len(shots)):
                L.append(f"| {n['shot']:02d} | {o['start_frame']} | {n['start_frame']} | {n['start_frame'] - o['start_frame']:+d} | {o['end_frame']} | "
                         f"{n['end_frame']} | {n['end_frame'] - o['end_frame']:+d} | {o['frames']} | {n['frames']} |")
        L.append("")
    if VERSION == "6":
        L += against_v5(doc)
        mv3 = {e["shot"]: (e["clip_start_frame"] + 1, e["clip_start_frame"] + e["frames"]) for e in R["moving_clips"]["MV-3"]["shots"]}
        L += for_the_maker(doc, mv3)
    if VERSION == "7":
        L += against_v6(inp, doc)
    L.append("## Not determined or to note")
    L.append("")
    stop_plan, stop_meas = R["mv1_stop"]
    if stop_plan is not None and stop_meas is not None:
        L.append(f"- MV-1 is planned to stop the ground at {stop_plan:.1f} s; the word 'stops' now falls {stop_meas:.2f} s into the clip. The clip must be rendered to the measured time.")
    L.append("- The alignment's word ends run late (they include the voice's decay), so every gap here is end-of-word to start-of-word and is shorter than the audible silence.")
    cuts = [q["last_word_end_cut_ms"] for q in doc["passages"]]
    L.append(f"- In {sum(1 for c in cuts if c > 0)} of {len(cuts)} takes the alignment puts the last word's end past the end of the decoded audio "
             f"({min(cuts) / 1000:.2f} to {max(cuts) / 1000:.2f} s); it is cut back to the audio. The first word starts at 0.00 s in the alignment while sound starts 0.01 to 0.06 s later.")
    L.append("- The takes were not heard here; the master's acoustic quality, pronunciation and pacing against the pictures are not judged.")
    L.append("- The 140 wpm column of the manifest is not re-computed: the measured voice replaces it.")
    L.append("- Reuse-shot offsets into a clip follow the plan's start inside its host shot; if the owner moves them, the clip frames change.")
    return L


def against_v5(doc):
    """Version 6's comparison section: every shot whose length changes, and the runs that only move."""
    old = json.loads((HERE / "timing-v5.json").read_text(encoding="utf-8"))
    rows = list(zip(old["shots"], doc["shots"]))
    L = ["## Against timing v5 (script v7.5): what the two changed sentences move", "",
         f"- Total {old['totals']['master_frames']} frames ({old['totals']['master_s']} s) in v5, {doc['totals']['master_frames']} frames "
         f"({doc['totals']['master_s']} s) in v6: {doc['totals']['master_frames'] - old['totals']['master_frames']:+d} frames."]
    same = [n["shot"] for o, n in rows if (o["start_frame"], o["end_frame"]) == (n["start_frame"], n["end_frame"])]
    L.append(f"- {len(same)} shots keep both frames: " + (f"{same[0]:02d} to {same[-1]:02d}." if same else "none."))
    moves = {}
    for o, n in rows:
        if o["frames"] == n["frames"] and o["start_frame"] != n["start_frame"]:
            moves.setdefault(n["start_frame"] - o["start_frame"], []).append(n["shot"])
    for d, shots in sorted(moves.items()):
        L.append(f"- Same length, start {d:+d} frames: shots " + ", ".join(f"{s:02d}" for s in shots) + ".")
    L += ["", "| Shot | v5 start | v6 start | v5 end | v6 end | v5 frames | v6 frames |", "|---|---|---|---|---|---|---|"]
    L += [f"| {n['shot']:02d} | {o['start_frame']} | {n['start_frame']} | {o['end_frame']} | {n['end_frame']} | {o['frames']} | {n['frames']} |"
          for o, n in rows if o["frames"] != n["frames"]]
    L.append("")
    return L


def against_v6(inp, doc):
    """Version 7's comparison: every shot whose start, end or length changes, and the master's own passage layout."""
    old = json.loads((HERE / "timing-v6.json").read_text(encoding="utf-8"))
    master = json.loads((VOICE / "narration-master-v7.json").read_text(encoding="utf-8"))
    rows = list(zip(old["shots"], doc["shots"]))
    off = [q["id"] for q, m in zip(doc["passages"], master["layout"]) if (q["start_ms"], q["kept_ms"]) != (m["start_ms"], m["kept_ms"])]
    if off or doc["totals"]["master_frames"] != master["master_frames"]:
        raise SystemExit(f"STOP: timing v7 does not lay the narration as master v7 does (passages {off}, "
                         f"{doc['totals']['master_frames']} against {master['master_frames']} frames)")
    same = [n["shot"] for o, n in rows if (o["start_frame"], o["end_frame"]) == (n["start_frame"], n["end_frame"])]
    moves = {}
    for o, n in rows:
        if o["frames"] == n["frames"] and o["start_frame"] != n["start_frame"]:
            moves.setdefault(n["start_frame"] - o["start_frame"], []).append(n["shot"])
    L = ["## Against timing v6 (script v7.6): what the longer day-length line moves", "",
         f"- Total {old['totals']['master_frames']} frames in v6, {doc['totals']['master_frames']} in v7: "
         f"{doc['totals']['master_frames'] - old['totals']['master_frames']:+d}. Passage starts and kept lengths equal narration master v7's layout.",
         f"- Shots that keep both frames ({len(same)}): {same[0]:02d} to {same[-1]:02d}."]
    L += [f"- Same length, start {d:+d} frames: shots " + ", ".join(f"{s:02d}" for s in shots) + "." for d, shots in sorted(moves.items())]
    L += ["", "| Shot | v6 start | v7 start | v6 end | v7 end | v6 frames | v7 frames |", "|---|---|---|---|---|---|---|"]
    L += [f"| {n['shot']:02d} | {o['start_frame']} | {n['start_frame']} | {o['end_frame']} | {n['end_frame']} | {o['frames']} | {n['frames']} |"
          for o, n in rows if o["frames"] != n["frames"]]
    L += [""] + [f"- Recorded start: shot {o['shot']:02d} at frame {o['frame']} (computed {o['computed_frame']}): {o['reason']}"
                 for o in doc.get("shot_start_overrides", [])] + [""]
    return L


# MV-3 file ranges of the accepted builds (the source.file_first of each composite shot spec, with its timing-v5 length).
ACCEPTED_MV3 = {59: (1, 69), 37: (70, 209), 61: (70, 223), 64: (224, 419)}
CUE_WORDS = {37: [("Liquid iron", "Liquid"), ("flowing", "flowing"), ("electric currents", "electric"), ("magnetic field", "magnetic")],
             38: [], 60: [("2015", "2015"), ("1.3 milliseconds", "1.3"), ("86,400 seconds", "86,400")]}


def for_the_maker(doc, shot_range):
    """Version 6: the recorded shot starts, shot 37's footage and the cue frames of the shots to be rebuilt."""
    shots, w = doc["shots"], doc["words"]
    old = json.loads((HERE / "timing-v5.json").read_text(encoding="utf-8"))["shots"]
    L = ["## Recorded shot starts (timing-overrides-v6.json, root)", ""]
    L += [f"- Shot {o['shot']:02d} starts at frame {o['frame']} (computed {o['computed_frame']}): {o['reason']}"
          for o in doc.get("shot_start_overrides", [])]
    changed = [f"{n['shot']:02d} ({o['frames']} to {n['frames']})" for o, n in zip(old, shots) if o["frames"] != n["frames"]]
    late = [f"{s['shot']:02d}" for s in shots if s["first_word"] and s["start_frame"] / FPS > w["start_s"][s["first_word"] - 1] + 1e-9]
    L.append(f"- Shots whose length differs from v5: {', '.join(changed)}. Shots that start after their first word: {', '.join(late) or 'none'}. "
             f"Film total {doc['totals']['master_frames']} frames.")
    first, last = shot_range[37]
    a64, b64 = ACCEPTED_MV3[64]
    gap_s = (shots[63]["start_frame"] - shots[36]["start_frame"]) / FPS
    L += ["", "## Shot 37 footage (root: the constant spin runs on, no held frame)", "",
          f"- MV-3 files {first} to {last} ({last - first + 1} frames), from the same first file as the accepted build "
          f"(files {ACCEPTED_MV3[37][0]} to {ACCEPTED_MV3[37][1]}).",
          f"- Files {a64} to {last} are also used in shot 64 (files {a64} to {b64}), {gap_s:.0f} s later in the film.",
          "- Without the recorded shot starts the generator laid MV-3 out 2 to 3 files away from the accepted builds (59 = files 1 to 67, "
          "61 = 68 to 220, 37 = 68 to 259, 64 = 221 to 416). A rebuild follows the ACCEPTED builds' file ranges: "
          + "; ".join(f"shot {n} files {shot_range[n][0]} to {shot_range[n][1]}" for n in (59, 37, 61, 64)) + "."]
    frame = lambda t: (int(round(t * 1000)) * FPS + 500) // 1000
    L += ["", "## Shots 37, 38 and 60 for the maker (frames are shot-relative, the first frame is 0)", "",
          "| Shot | v6 start | v6 end | Frames | Cue words at | Sentence ends |", "|---|---|---|---|---|---|"]
    for n, cues in CUE_WORDS.items():
        s = shots[n - 1]
        idx = range(s["first_word"] - 1, s["last_word"])
        at = "; ".join(f"'{label}' {frame(w['start_s'][next(i for i in idx if w['text'][i] == word)]) - s['start_frame']}"
                       for label, word in cues)
        L.append(f"| {n} | {s['start_frame']} | {s['end_frame']} | {s['frames']} | {at or 'no new cue word'} | "
                 f"{frame(w['end_s'][s['last_word'] - 1]) - s['start_frame']} |")
    L += ["", "'End' frames are exclusive. A sentence end is the alignment's end of its last word, which runs late (see below).", ""]
    return L


def build(inp=None):
    inp = inp or load_inputs()
    doc, aux = compute(inp)
    R = rules(inp, doc, aux)
    doc["moving_clips"] = R["moving_clips"]
    lines = report(inp, doc, aux, R)
    limit = 200 if VERSION in ("6", "7") else 140 if VERSION == "5" else 120
    if len(lines) >= limit:
        raise SystemExit(f"STOP: the report has {len(lines)} lines, limit is under {limit}")
    return dumps(doc) + "\n", "\n".join(lines) + "\n", doc, R


def main(argv):
    if "--version" in argv:
        configure(argv[argv.index("--version") + 1])
    text, rep, doc, R = build()
    if "--check" in argv:
        ok = OUT_JSON.is_file() and OUT_JSON.read_text(encoding="utf-8") == text
        ok_r = OUT_REPORT.is_file() and OUT_REPORT.read_text(encoding="utf-8") == rep
        print(OUT_JSON.name + " " + ("matches" if ok else "DIFFERS") + "; " + OUT_REPORT.name + " " + ("matches" if ok_r else "DIFFERS"))
        return 0 if ok and ok_r else 1
    OUT_JSON.write_text(text, encoding="utf-8")
    OUT_REPORT.write_text(rep, encoding="utf-8")
    T = doc["totals"]
    print(f"master {T['master_s']} s ({T['master_mmss']}), {T['master_frames']} frames; wrote {OUT_JSON.name} and {OUT_REPORT.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
