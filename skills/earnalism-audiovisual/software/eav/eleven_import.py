"""import-take --manifest: file an ElevenLabs narration job from the takes of a takes plan, as take manifest v2.

Design §8/§9 (docs/superpowers/specs/2026-11-30-elevenlabs-narration-design.md) with the lane decisions root
confirmed on 30 Nov 2026:
- A take is one contiguous same-voice run (split-takes). Its voice id, voice name and settings come from the takes
  plan's `voices`, never from a flag; its credits, generation ids and round from the ElevenLabs ledger row that
  settled exactly its script (eleven settle); the roster's `post.atempo` of its voice (0.9-1.2, fail closed) is
  applied once with ffmpeg's pitch-preserving atempo before slicing and before any duration check, and recorded
  with the downloaded file's sha256.
- Each take is cut at its own silences into pieces, one per span, named `<unit_key>#<segment>` (take.slice_take).
  A unit of one piece is that piece sample for sample; a unit of several pieces is joined with punctuation-sized
  room-tone seams (passages.seam_lengths, passages.join_passages); segment_gaps_ms records the seams.
- Each take is voicechecked against its voice's profile, film/<target>/voice/takes/voicecheck-profile.<voice>.json,
  measured from the first import and reused on every redo, with the ElevenLabs limits (voicecheck engine "elevenlabs",
  ruling 2 Dec 2026): only a wrong voice, clipping, a dropout, truncation, silent or corrupt audio blocks; pitch,
  brightness, join and jumps beyond Parler's numbers are takes[].voicecheck.flags [{code, t_s, value}] for the owner's
  listen. The result lives at takes[].voicecheck.pass.
- All or nothing: a missing or invalid file, an unsettled take or a failed voicecheck files nothing (no job, no
  profile, no record row). A failed take is reported with the units of its scene it blocks and its codes; the
  other scenes passed. `--accept TAKE_ID=reason` records the owner's acceptance after listening.
- The summary (`cast`) is gated (`gated: true`) and never carries Parler's `expressive`; narrator segments carry
  `speaker: null`.
- A redo (`--redo-of <job>`) is a NEW job `<job>-u<k>`: the takes in --audio whose file differs from the one in
  use are the redone takes; the units holding their pieces are rebuilt (with the pieces in use for the rest) and
  each is recorded as narration/unit_replaced, so _replacements, _redo_history and the three-round cap apply.
- A retimed take (owner feedback of 12 Dec 2026, a pause the owner asked for at a word boundary, $0): in a redo, a
  `<take_id>.wav` with `<take_id>.retime.json` (schema eav.take-retime/1: take_id, source_audio_sha256, plan
  [[start_s, end_s, target_s], ...], why) is the take in use re-timed by eav.retime.retime with exactly that plan
  (room tone inside, 40 ms equal-power joins; never a hand edit). Import re-renders it from the take in use and
  refuses any other audio; it keeps that take's generation and ledger row (0 credits, no new round) and records
  `derived` on the take.
- Recorded cut points (a root cut_at decision, $0): a `<take_id>.cuts.json` beside a take (schema eav.take-cuts/1:
  take_id, audio_sha256 of that very file, cuts [{after: <piece before the cut>, at_s}], why) replaces those
  boundaries' computed cuts (take.slice_take `cuts`: each in a quiet frame by the slicer's own rule, strictly
  increasing; times on the audio as sliced, after any post step); the take records `cuts` and each boundary method
  "override". With --redo-of and a file identical to the take in use, it re-slices that take: the same generation
  and ledger row (0 credits, no new round) and `derived` (method eav.take.slice_take, the take in use's own
  `derived` kept as audio_derived). The take audio is never changed.

This module never calls ElevenLabs and makes no network call. `c` is the cli module (its record and Stop).
"""
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import colab_jobs, eleven, languages, passages, retime, take, voicecheck
from .jobunits import V2
from .record import sha256_file
from .voice import TAKE_SCENE_PAUSE_MS, voice_units

METHOD = "eav.take.slice_take+eav.passages.join_passages"
ATEMPO_RANGE = (0.9, 1.2)
MODEL = "eleven_v3"
# the job's unit grid (review C1): the default voice units, the grid cast.json is annotated on and split-takes cuts
UNIT_GRID = "eav.voice default sentence units, clause-split over MAX_UNIT_CHARS (the grid of cast.json and split-takes)"


def piece_name(unit_key: str, segment: int) -> str:
    return f"{unit_key}#{segment}"


def _one_audio(c, folder: Path, tid: str):
    found = [folder / f"{tid}{ext}" for ext in c.TAKE_AUDIO if (folder / f"{tid}{ext}").is_file()]
    if len(found) > 1:
        raise c.Stop(f"more than one take file for {tid} in {folder}", "Keep exactly one <take_id>.mp3 (or .wav)")
    return found[0] if found else None


RETIME_SCHEMA = "eav.take-retime/1"
CUTS_SCHEMA = "eav.take-cuts/1"


def _derived_retime(c, rec, audio: Path, tid: str, f, eff: dict):
    """The `derived` record of a retimed take (module docstring), or None when <tid>.retime.json is absent."""
    p = audio / f"{tid}.retime.json"
    if not p.is_file():
        return None
    Stop = c.Stop
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Stop(f"{p.name} is unreadable ({e})", "Write it again (schema eav.take-retime/1)")
    plan = doc.get("plan") if isinstance(doc, dict) else None
    ok = (isinstance(doc, dict) and doc.get("schema") == RETIME_SCHEMA and doc.get("take_id") == tid
          and isinstance(doc.get("why"), str) and doc["why"].strip() and isinstance(plan, list) and plan
          and all(isinstance(x, list) and len(x) == 3 and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                                               and math.isfinite(v) for v in x)
                  and 0 <= x[0] < x[1] and x[2] > 0 for x in plan))
    if not ok:
        raise Stop(f"{p.name} is not an {RETIME_SCHEMA} plan for {tid} (take_id, source_audio_sha256, plan "
                   "[[start_s, end_s, target_s], ...] with start < end and target > 0, why)", "Fix it")
    old = eff.get(tid)
    if old is None:
        raise Stop(f"{p.name}: {tid} has no take in use to re-time", "A retimed take is a redo of a take in use")
    if old.get("post"):
        raise Stop(f"{p.name}: the take in use of {tid} carries a post step ({old['post'].get('method')}); a retime "
                   "of it is not supported", "Redo the take as a new generation")
    src = rec.root / old["audio"]
    if doc.get("source_audio_sha256") != old["audio_sha256"] or not src.is_file() or sha256_file(src) != old["audio_sha256"]:
        raise Stop(f"{p.name}: source_audio_sha256 is not the take in use of {tid} ({old['audio_sha256'][:12]}), or "
                   f"{old['audio']} no longer matches it", "Re-time the take in use")
    if f.suffix != ".wav":
        raise Stop(f"{tid}: a retimed take is the .wav eav.retime wrote, not {f.name}", "Pass the retimed .wav")
    with tempfile.TemporaryDirectory() as td:
        again = Path(td) / f"{tid}.wav"
        retime.retime(src, again, [tuple(float(v) for v in x) for x in plan], [])
        import numpy as np
        if not np.array_equal(retime.read(again), retime.read(f)):
            raise Stop(f"{f.name} is not eav.retime's output for the take in use of {tid} with {p.name}'s plan",
                       "Render it with eav.retime.retime from the take in use; never edit a take by hand")
    gen = (old.get("generation") or {}).get("generation_id")
    return {"method": "eav.retime.retime", "plan": plan, "source_audio": old["audio"],
            "source_audio_sha256": old["audio_sha256"], "retime_json_sha256": sha256_file(p),
            "why": doc["why"].strip(), "generation_id": gen}


def _cut_overrides(c, audio: Path, tid: str, f):
    """The recorded cut points of take tid ({after: seconds}, the record kept on the take), or (None, None) when
    <tid>.cuts.json is absent (module docstring). Stop when the file is not an eav.take-cuts/1 record of exactly f."""
    p = audio / f"{tid}.cuts.json"
    if not p.is_file():
        return None, None
    Stop = c.Stop
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Stop(f"{p.name} is unreadable ({e})", f"Write it again (schema {CUTS_SCHEMA})")
    cuts = doc.get("cuts") if isinstance(doc, dict) else None
    ok = (isinstance(doc, dict) and doc.get("schema") == CUTS_SCHEMA and doc.get("take_id") == tid
          and isinstance(doc.get("why"), str) and doc["why"].strip() and isinstance(cuts, list) and cuts
          and all(isinstance(x, dict) and set(x) == {"after", "at_s"} and isinstance(x["after"], str)
                  and isinstance(x["at_s"], (int, float)) and not isinstance(x["at_s"], bool)
                  and math.isfinite(x["at_s"]) and x["at_s"] > 0 for x in cuts)
          and len({x["after"] for x in cuts}) == len(cuts))
    if not ok:
        raise Stop(f"{p.name} is not an {CUTS_SCHEMA} record for {tid} (take_id, audio_sha256, cuts [{{after, at_s}}, "
                   "...] with one entry per boundary and at_s > 0, why)", "Fix it")
    if doc.get("audio_sha256") != sha256_file(f):
        raise Stop(f"{p.name}: audio_sha256 is not {f.name}'s ({sha256_file(f)[:12]}); recorded cut points belong "
                   "to one exact take", "Measure the cut points on this take and write its sha256")
    over = {x["after"]: float(x["at_s"]) for x in cuts}
    return over, {"overrides": over, "why": doc["why"].strip(), "cuts_json_sha256": sha256_file(p)}


def _derived_reslice(c, rec, tid: str, f, eff: dict, cut_doc: dict):
    """The `derived` record of a re-slice of the take in use (module docstring), or None when f is another file."""
    old = eff.get(tid)
    if old is None or sha256_file(f) != old["audio_sha256"]:
        return None
    src = rec.root / old["audio"]
    if not src.is_file() or sha256_file(src) != old["audio_sha256"]:
        raise c.Stop(f"{tid}: {old['audio']} no longer matches the take in use", "Restore it from its job")
    return {"method": "eav.take.slice_take", "source_audio": old["audio"], "source_audio_sha256": old["audio_sha256"],
            "why": cut_doc["why"], "generation_id": (old.get("generation") or {}).get("generation_id"),
            **({"audio_derived": old["derived"]} if old.get("derived") else {})}


def _flags(c, args):
    if args.voice_id or args.voice_name:
        raise c.Stop("--voice-id/--voice-name are not used with --manifest: each take's voice comes from the takes "
                     "plan's voices", "Drop --voice-id and --voice-name")
    if args.credits is not None:
        raise c.Stop("--credits is not used with --manifest: each take's credits come from the ElevenLabs ledger "
                     "row that settled it", "Drop --credits; pass --eleven-ledger <elevenlabs-ledger.json>")
    if args.engine != "elevenlabs" or args.model != MODEL:
        raise c.Stop(f"engine/model {args.engine}/{args.model} is not the take-manifest route",
                     f"Use --engine elevenlabs --model {MODEL}")
    if args.no_retime or args.scene or args.transcripts or args.profile:
        raise c.Stop("--no-retime, --scene, --transcripts and --profile are Eleven v4 passage flags",
                     "Drop them (a take plan imports its whole film, with each voice's saved profile)")
    if not args.eleven_ledger:
        raise c.Stop("--manifest needs --eleven-ledger: the credits and generation of every take come from it",
                     "Pass --eleven-ledger <production/audiovisual/elevenlabs-ledger.json>")


def _takes_plan(c, args, rec):
    path = Path(args.manifest)
    try:
        raw = path.read_bytes()
        tplan = json.loads(raw)
    except (OSError, ValueError) as e:
        raise c.Stop(f"--manifest {path} is not a readable takes plan ({e})", "Pass the takes-plan.json split-takes wrote")
    if not isinstance(tplan, dict) or tplan.get("schema") != eleven.PLAN_SCHEMA:
        raise c.Stop(f"{path} is not an {eleven.PLAN_SCHEMA} takes plan", "Pass the takes-plan.json split-takes wrote")
    s = rec.data["source"]
    stale = [k for k, want in (("title_slug", rec.data["title_slug"]), ("edition_id", s.get("edition_id")),
                               ("source_sha256", s.get("content_sha256")), ("model", MODEL))
             if tplan.get(k) != want]
    if stale:
        raise c.Stop(f"{path} does not fit this title's current source: {', '.join(stale)} differ",
                     f"Split the takes again ({c.PROG} split-takes ...) for the current source")
    return tplan, c.hashlib.sha256(raw).hexdigest()


def _roster_entry(roster: dict, lang: str, label: str):
    lang_ = roster.get(lang) or {}
    if label == "narrator":
        return lang_.get("narrator")
    gender, _, n = label.rpartition("-")
    slots = lang_.get(gender) or []
    return slots[int(n) - 1] if n.isdigit() and 1 <= int(n) <= len(slots) else None


def _voices(c, tplan, labels, lang):
    """label -> {voice_id, voice_name, settings[, post]}: the plan's voice, its post.atempo from the roster."""
    try:
        roster, roster_sha = eleven._roster()
    except ValueError as e:
        raise c.Stop(f"voice roster: {e}", "Restore references/voices-elevenlabs.json")
    out = {}
    for label in labels:
        v = (tplan.get("voices") or {}).get(label)
        if not isinstance(v, dict) or not eleven._VOICE_ID.fullmatch(str(v.get("voice_id") or "")):
            raise c.Stop(f"the takes plan has no voice id for {label!r}", "Split the takes again with the chosen roster")
        r = _roster_entry(roster, lang, label)
        if not isinstance(r, dict) or r.get("voice_id") != v["voice_id"]:
            raise c.Stop(f"the takes plan's {label} voice {v['voice_id']} is not the roster's "
                         f"{(r or {}).get('voice_id')!r}", "Split the takes again with the current roster")
        out[label] = {"voice_id": v["voice_id"], "voice_name": v.get("voice_name"), "settings": v.get("settings") or {}}
        post = r.get("post")
        if post is not None:
            a = post.get("atempo") if isinstance(post, dict) else post
            if isinstance(a, bool) or not isinstance(a, (int, float)) or not math.isfinite(a) \
                    or not ATEMPO_RANGE[0] <= a <= ATEMPO_RANGE[1]:
                raise c.Stop(f"the roster's {lang} {label} post.atempo is {a!r}, outside {ATEMPO_RANGE[0]}-"
                             f"{ATEMPO_RANGE[1]}; nothing was imported",
                             "Set the owner's pick (a number from 0.9 to 1.2) in references/voices-elevenlabs.json")
            out[label]["post"] = {"atempo": float(a)}
    return out, roster_sha


def _layout(c, rec, todo, lang, cast, tplan):
    """(units, pieces {name: {...}}, scene takes {scene: [take]}) on ONE unit grid: the default voice units
    (eav.voice, clause-split over MAX_UNIT_CHARS), the grid cast.json is annotated on and split-takes cuts its
    pieces from (eleven._pieces). Each unit: {unit_key, scene, text, voice, segments, edges, gap_after}; each
    segment's text is its piece's text exactly. `edges` says whether the unit's head/tail is a take edge, and
    `gap_after` {kind, ms} what follows it: "take" (0 ms, the take's own pause), "seam" (a take seam on a unit
    edge: a punctuation-sized room-tone pause, passages.seam_lengths seeded with the take id, design §7) or
    "scene" (TAKE_SCENE_PAUSE_MS of room tone); the last unit of the film has "end"."""
    cast_units = (cast or {}).get("units") or {}
    by_scene = {}
    for t in tplan.get("takes") or []:
        by_scene.setdefault(t["scene"], []).append(t)
    units, pieces = [], {}
    for key, sc in todo:
        takes = by_scene.get(key) or []
        if not takes:
            raise c.Stop(f"the takes plan has no take for scene {key}", "Split the takes again for this film")
        try:
            text, ps = eleven._pieces(sc, lang, cast_units)
        except ValueError as e:
            raise c.Stop(f"scene {key}: {e}", "Split the takes again for the current cast and source")
        at = {(p["unit_key"], p["segment"]): p for p in ps}
        owner = {}
        for t in takes:
            spans = [(s["unit_key"], s["segment"]) for s in t.get("spans") or []]
            if not spans or any(s not in at or s in owner for s in spans):
                raise c.Stop(f"take {t['take_id']} spans {spans} do not fit scene {key}",
                             "Split the takes again for the current cast and source")
            if text[at[spans[0]]["start"]:at[spans[-1]]["end"]] != t.get("text"):
                raise c.Stop(f"take {t['take_id']}: its text is not the scene text it spans",
                             "Split the takes again for the current source")
            for s in spans:
                owner[s] = t
        if set(owner) != set(at):
            raise c.Stop(f"the takes of scene {key} do not cover every piece of its text",
                         "Split the takes again for the current cast")
        _, headings = c._scene_text(sc, lang)
        mine = []
        for u in voice_units(sc, {"description": ""}, None, lang):   # the grid of cast.json and split-takes
            segs = cast_units.get(u["unit_key"]) or [{"text": u["text"], "role": "narrator"}]
            row_segs = []
            for i, seg in enumerate(segs):
                p = at.get((u["unit_key"], i))
                if p is None:
                    raise c.Stop(f"unit {u['unit_key']} segment {i} has no piece", "Split the takes again")
                body = text[p["start"]:p["end"]]
                if seg["text"].strip() != body:
                    raise c.Stop(f"unit {u['unit_key']} segment {i}: its text is not its piece's text",
                                 "Split the takes again for the current cast and source")
                t = owner[(u["unit_key"], i)]
                name = piece_name(u["unit_key"], i)
                role = seg.get("role", "narrator")
                row = {"text": seg["text"], "role": role, "speaker": seg.get("speaker") if role == "character" else None}
                row.update({k: seg[k] for k in ("emotion",) if k in seg})
                row.update(voice=t["voice"], take_id=t["take_id"], piece=name)
                row_segs.append(row)
                pieces[name] = {"text": body, "take_id": t["take_id"], "unit_key": u["unit_key"]}
            if "".join(s["text"] for s in row_segs) != u["text"]:
                raise c.Stop(f"unit {u['unit_key']}: its segments do not spell its text", "Check specs/cast.json")
            voice = "narrator" if any(s["voice"] == "narrator" for s in row_segs) else row_segs[0]["voice"]
            mine.append({"unit_key": u["unit_key"], "scene": key, "text": u["text"], "voice": voice,
                         "segments": row_segs})
        if "".join("".join(u["text"].split()) for u in mine) != "".join(text.split()):   # no dropped word
            raise c.Stop(f"the units of scene {key} do not spell its text", "Report as a bug")
        for i, u in enumerate(mine):
            first, last = u["segments"][0]["take_id"], u["segments"][-1]["take_id"]
            prev = mine[i - 1]["segments"][-1]["take_id"] if i else None
            nxt = mine[i + 1]["segments"][0]["take_id"] if i + 1 < len(mine) else None
            u["edges"] = {"head": prev != first, "tail": nxt != last}
            if nxt is None:
                u["gap_after"] = {"kind": "scene", "ms": TAKE_SCENE_PAUSE_MS}
            elif nxt == last:
                u["gap_after"] = {"kind": "take", "ms": 0}
            else:
                seam = passages.seam_lengths([u["text"], mine[i + 1]["text"]], [last], headings)[0]
                u["gap_after"] = {"kind": "seam", "ms": int(round(seam * 1000))}
        units += mine
    if units:
        units[-1]["gap_after"] = {"kind": "end", "ms": 0}
    return units, pieces, by_scene


def _ledger_rows(c, path, tplan):
    try:
        return eleven._load(path)["rows"]
    except (OSError, ValueError) as e:
        raise c.Stop(f"--eleven-ledger {path}: {e}", "Pass the ElevenLabs ledger the takes were settled on")


def _settled(rows, tplan, t, sha):
    hits = [r for r in rows if r["status"] == "generated" and r["take_id"] == t["take_id"]
            and r.get("title") == tplan["title_slug"] and r["voice"] == t["voice"] and r["script_sha256"] == sha]
    return max(hits, key=lambda r: (r.get("round") or 0, r.get("settled_at") or "")) if hits else None


def _redo_source(c, rec, args, target, tplan_sha):
    """(source job, logical job, chain of manifests in force: source first, then its live redos in order)."""
    jobs = c._jobs(rec)
    src = next((j for j in jobs if j["job_id"] == args.redo_of), None)
    if src is None or src["kind"] != "narration" or src["redo"] or src["target"] != target:
        raise c.Stop(f"--redo-of {args.redo_of} is not a {target} narration job (a redo names the source job)",
                     f"{c.PROG} status --root {rec.root}")
    if not src["imported"] or src["retired"] or c._ended(src):
        raise c.Stop(f"{args.redo_of} is not an imported, current narration job", c.next_action(rec.root))
    chain = []
    for j in [src] + sorted((j for j in jobs if j["redo"] and j["redo"]["source_job_id"] == src["job_id"]
                             and j["imported"] and not j["retired"]), key=lambda j: j["order"]):
        try:
            m = json.loads(Path(j["manifest"]).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise c.Stop(f"take manifest of {j['job_id']} is unreadable ({e})", f"Restore {j['manifest']}")
        if m.get("schema") != V2:
            raise c.Stop(f"{j['job_id']} is not a take manifest v2 job; only its own route redoes it",
                         f"{c.PROG} status --root {rec.root}")
        chain.append(m)
    if chain[0].get("takes_plan_sha256") != tplan_sha:
        raise c.Stop(f"{args.redo_of} was imported from another takes plan", "Pass the takes-plan.json it was imported from")
    return src, c._find(rec, src["job_id"]), chain


def _seconds(path: Path) -> float:
    x, rate = take.decode(path)
    return len(x) / rate


def _atempo(src: Path, dst: Path, a: float):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:a:0", "-filter:a", f"atempo={a:g}",
                    "-c:a", "pcm_s16le", str(dst)], check=True, capture_output=True)


ROOM_DB_RANGE = (-70.0, -45.0)   # a measured take floor outside this is not used as room tone (the default is)


def _floor_db(path: Path):
    """The median level (dBFS) of a take's quiet 10 ms frames (take._silences' rule), or None."""
    import numpy as np
    x, rate = take.decode(path)
    hop = max(1, int(round(take.FRAME_S * rate)))
    if len(x) < 2 * hop:
        return None
    db = take._frame_db(x, hop)
    quiet = db[db < db.max() - take.SILENCE_REL_DB]
    quiet = quiet[quiet > -100]   # digital zero is no room tone
    return float(np.median(quiet)) if len(quiet) else None


def measured_room_tone(levels: list):
    """The room tone the takes give (median of their floors), or None when they give none usable."""
    import statistics
    got = [v for v in levels if v is not None and ROOM_DB_RANGE[0] <= v <= ROOM_DB_RANGE[1]]
    if not got:
        return None
    from .jobunits import DEFAULT_ROOM_TONE
    return {**DEFAULT_ROOM_TONE, "dbfs": round(statistics.median(got), 2),
            "measured_from": "the median floor of the takes' quiet frames (eav.eleven_import._floor_db)"}


VOICECHECK_RAN = ("duration", "pitch_median", "pitch_spread", "monotone", "no_breath", "tail", "clicks",
                  "digital_zero", "clipping", "silent")


def _ran(res: dict, prof: dict, prev) -> list:
    """The voicecheck codes that actually ran on a take (ruling 30 Nov: voicecheck.ran)."""
    ran = list(VOICECHECK_RAN)
    if "brightness_db" in prof:
        ran.append("brightness")
    if "jump_rate" in prof:
        ran.append("jumps")
    if prev is not None:
        ran.append("join")
    if "words" not in (res.get("not_run") or []):
        ran.append("words")
    return sorted(ran, key=voicecheck.CODES.index)


STAGE_PREFIX = ".take-"


def _clean_stale_stages(root: Path):
    """Remove staging folders a killed import left (its pid is gone, or it has none and is over an hour old)."""
    import os
    import time
    for d in Path(root).glob(f"{STAGE_PREFIX}*"):
        if not d.is_dir():
            continue
        pid_file = d / ".pid"
        try:
            pid = int(pid_file.read_text()) if pid_file.is_file() else None
        except (OSError, ValueError):
            pid = None
        if pid is not None:
            try:
                os.kill(pid, 0)
                continue          # still running
            except ProcessLookupError:
                pass
            except PermissionError:
                continue
        elif time.time() - d.stat().st_mtime < 3600:
            continue
        shutil.rmtree(d, ignore_errors=True)


def frames_in_use(c, rec, job) -> dict:
    """kind -> the spoken frame (title, author, closing) a v2 job uses now: its own, or a live redo's."""
    if job is None or job.get("kind") != "narration" or job.get("redo") or job.get("chunk") or job.get("of") \
            or job.get("inputs_zip") or not job.get("manifest"):
        return {}
    try:
        if json.loads(Path(job["manifest"]).read_text(encoding="utf-8")).get("schema") != V2:
            return {}
    except (OSError, ValueError, AttributeError):
        return {}
    out = {}
    jobs = [job] + sorted((j for j in c._jobs(rec) if j["redo"] and j["redo"]["source_job_id"] == job["job_id"]
                           and j["imported"] and not j["retired"]), key=lambda j: j["order"])
    for j in jobs:
        if not j.get("manifest") or j.get("inputs_zip"):
            return {}
        try:
            m = json.loads(Path(j["manifest"]).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return out
        if m.get("schema") != V2:
            return {}
        out.update({f["kind"]: f for f in m.get("frames") or []})
    return out


def import_manifest(c, args):
    Stop = c.Stop
    _flags(c, args)
    rec = c._record(args.root)
    _clean_stale_stages(rec.root)
    plan = c._plan(rec)
    lang = plan["language"]
    tplan, tplan_sha = _takes_plan(c, args, rec)
    target, todo = c._take_target(rec, plan, args.target)
    if not target.startswith("film-") or target != tplan.get("target"):
        raise Stop(f"the takes plan is for {tplan.get('target')}, not {target}", f"Pass {tplan.get('target')}")
    try:
        cast, cast_sha = eleven._cast(rec.root, rec.data, plan)
    except ValueError as e:
        raise Stop(f"cast: {e}", "Fix specs/cast.json for the current source")
    cv = rec.root / "specs" / "cast-voices.json"
    cv_sha = sha256_file(cv) if cv.is_file() else None
    if (cast_sha, cv_sha) != (tplan.get("cast_sha256"), tplan.get("cast_voices_sha256")):
        raise Stop("specs/cast.json or specs/cast-voices.json changed since the takes were split",
                   "Split the takes again for the current cast")
    units, pieces, by_scene = _layout(c, rec, todo, lang, cast, tplan)
    plan_takes = [t for key, _ in todo for t in by_scene[key]]
    plan_frames = [dict(f, voice="narrator") for f in tplan.get("frames") or []]
    voices, roster_sha = _voices(c, tplan, ["narrator"] + sorted({t["voice"] for t in plan_takes} - {"narrator"}), lang)
    scripts, audio = Path(args.scripts), Path(args.audio)
    for d, what in ((scripts, "--scripts"), (audio, "--audio")):
        if not d.is_dir():
            raise Stop(f"{what} {d} is not a folder", f"Pass {what} <folder>")
    redo = src = logical = None
    eff_takes, eff_pieces, eff_frames = {}, {}, {}
    if args.redo_of:
        src, logical, chain = _redo_source(c, rec, args, target, tplan_sha)
        changed = sorted(k for k, v in voices.items()
                         if v.get("post") != ((chain[0].get("voices") or {}).get(k) or {}).get("post"))
        if changed:
            raise Stop(f"the roster's post.atempo of {', '.join(changed)} changed since {src['job_id']} was imported; "
                       "a redo would give its units another tempo than the rest of the title",
                       "Restore the roster's post value, or import the whole title again as a new job")
        for m in chain:
            eff_takes.update({t["take_id"]: t for t in m["takes"]})
            eff_frames.update({f["take_id"]: f for f in m.get("frames") or []})
            for u in m["units"]:
                for s in u["segments"]:
                    eff_pieces[s["piece"].rsplit("/", 1)[-1][:-4]] = s
        eff = {**eff_takes, **eff_frames}
        work = []
        for t in plan_takes + plan_frames:
            f = _one_audio(c, audio, t["take_id"])
            if f is not None and (sha256_file(f) != (eff.get(t["take_id"]) or {}).get("audio_sha256")
                                  or (audio / f"{t['take_id']}.cuts.json").is_file()):
                work.append(t)
        if not work:
            raise Stop(f"no take in {audio} differs from the takes {args.redo_of} uses now; nothing to redo",
                       "Download each redone take over its old <take_id>.mp3, then rerun")
    else:
        waiting = [j["job_id"] for j in c._jobs(rec) if j["kind"] == "narration" and j["target"] == target
                   and (j["unfinished"] or (not j["imported"] and not c._ended(j)))]
        if waiting:
            raise Stop(f"{target} has narration job(s) {', '.join(waiting)} built and not ended",
                       f"{c.PROG} supersede <job_id> --root {rec.root} --reason \"<why>\", then rerun import-take")
        work = list(plan_takes) + plan_frames
    rows = _ledger_rows(c, args.eleven_ledger, tplan)
    missing, found, settled, derived, cut_over = [], [], {}, {}, {}
    for t in work:
        tid = t["take_id"]
        sp = scripts / "frames" / f"{t['frame']}.txt" if "frame" in t else scripts / f"{tid}.txt"
        f = _one_audio(c, audio, tid)
        if not sp.is_file():
            missing.append(f"{tid}: no tagged script {sp.relative_to(scripts)} in {scripts}")
            continue
        if f is None:
            missing.append(f"{tid}: no take {tid}.mp3 (or .wav) in {audio}")
            continue
        script = sp.read_text(encoding="utf-8").strip()
        found.append((t, script))
        over, cut_doc = _cut_overrides(c, audio, tid, f)
        if over is not None and "frame" in t:
            raise Stop(f"{tid}.cuts.json: a spoken frame is not sliced", f"Remove {tid}.cuts.json")
        if over is not None:
            cut_over[tid] = (over, cut_doc)
        d = None
        if over is not None and not (audio / f"{tid}.retime.json").is_file() and src is not None:
            d = _derived_reslice(c, rec, tid, f, {**eff_takes, **eff_frames}, cut_doc)
        if d is not None:
            r = next((x for x in rows if x["status"] == "generated" and x.get("generation_id") == d["generation_id"]
                      and x["take_id"] == tid), None)
            if r is None or r["script_sha256"] != eleven.script_sha256(script):
                missing.append(f"{tid}: the re-sliced take's script is not the one its generation "
                               f"{d['generation_id']} settled on the ledger")
                continue
            derived[tid] = d
            settled[tid] = (r, sp, f)
            continue
        if (audio / f"{tid}.retime.json").is_file():
            if src is None:
                raise Stop(f"{tid}.retime.json: a retimed take is only a redo of a take in use", "Pass --redo-of <job>")
            d = _derived_retime(c, rec, audio, tid, f, {**eff_takes, **eff_frames})
            r = next((x for x in rows if x["status"] == "generated" and x.get("generation_id") == d["generation_id"]
                      and x["take_id"] == tid), None)
            if r is None or r["script_sha256"] != eleven.script_sha256(script):
                missing.append(f"{tid}: the retimed take's script is not the one its generation "
                               f"{d['generation_id']} settled on the ledger")
                continue
            derived[tid] = d
            settled[tid] = (r, sp, f)
            continue
        r = _settled(rows, tplan, t, eleven.script_sha256(script))
        if r is None:
            missing.append(f"{tid}: no generated row on the ElevenLabs ledger for this script "
                           f"({eleven.script_sha256(script)[:12]})")
            continue
        if r.get("voice_id") != voices[t["voice"]]["voice_id"] or r.get("model") != MODEL:
            missing.append(f"{tid}: the ledger row voiced {r.get('model')}/{r.get('voice_id')}, not the plan's "
                           f"{MODEL}/{voices[t['voice']]['voice_id']}")
            continue
        old = ({**eff_takes, **eff_frames}.get(tid) or {}).get("generation") or {}
        if src is not None and old.get("generation_id") == r.get("generation_id"):
            missing.append(f"{tid}: the ledger has no new generation (still {r.get('generation_id')})")
            continue
        settled[tid] = (r, sp, f)
    if missing:
        raise Stop("import refused, nothing was written: " + "; ".join(missing),
                   "Reserve, generate and settle each listed take or frame (eleven reserve/issue/settle) and download "
                   "it as <take_id>.mp3, then rerun")
    try:
        eleven.check_scripts(tplan, found)
    except ValueError as e:
        raise Stop(f"tagged scripts rejected: {e}", "Fix the tagged scripts so the words are exactly the book's")
    accepts = c._reasons(args.accept, "--accept")
    unknown = sorted(set(accepts) - {t["take_id"] for t in work})
    if unknown:
        raise Stop(f"--accept names {', '.join(unknown)}, which is not a take of this run", "Name take ids of this run")
    jobs = c._jobs(rec)
    if src is not None:
        k = sum(1 for j in jobs if j["redo"] and j["redo"]["source_job_id"] == src["job_id"]) + 1
        taken = {j["job_id"] for j in jobs}
        while colab_jobs.redo_job_id(src["job_id"], k) in taken:
            k += 1
        job_id = colab_jobs.redo_job_id(src["job_id"], k)
    else:
        job_id = args.job_id or tplan.get("job_draft")
    if not job_id or not c.SLUG.fullmatch(job_id) or any(j["job_id"] == job_id for j in jobs):
        raise Stop(f"job id {job_id!r} is not new or not lowercase letters, digits and hyphens",
                   "Pass --job-id narration-elevenlabs-<new 8 hex>")
    wav_dest, job_dest = rec.root / "narration" / job_id, rec.root / "jobs" / job_id
    if wav_dest.exists() or job_dest.exists():
        raise Stop(f"{wav_dest} or {job_dest} already exists", "Pass a new --job-id")
    ledger = c._ledger(rec, args)
    rel = f"jobs/{job_id}"
    prof_dir = rec.root / "film" / target / "voice" / "takes"
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=STAGE_PREFIX))
    try:
        import os
        (stage / ".pid").write_text(str(os.getpid()))
        sj = stage / "job"
        (stage / "wav").mkdir()
        for sub in ("scripts", "takes", "post", "pieces", "voicecheck"):
            (sj / sub).mkdir(parents=True)
        out_takes, out_frames, srcs, floors = [], [], {}, []
        for t in work:
            tid = t["take_id"]
            r, sp, f = settled[tid]
            name = f"{tid}.txt"
            shutil.copy2(sp, sj / "scripts" / name)
            shutil.copy2(f, sj / "takes" / f.name)
            a_sha = sha256_file(f)
            if sha256_file(sj / "takes" / f.name) != a_sha or sha256_file(sj / "scripts" / name) != sha256_file(sp):
                raise Stop(f"the copy of {tid} differs from its source", "Rerun import-take")
            body = sj / "takes" / f.name
            post = None
            a = (voices[t["voice"]].get("post") or {}).get("atempo")
            if a is not None:   # the English tempo: once, before slicing and every duration check
                body = sj / "post" / f"{tid}.wav"
                try:
                    _atempo(sj / "takes" / f.name, body, a)
                except subprocess.CalledProcessError as e:
                    raise Stop(f"take {f.name}: atempo {a:g} failed ({(e.stderr or b'').decode()[-200:]})",
                               "Check it is the complete downloaded take, then rerun")
                post = {"atempo": a, "source_audio_sha256": a_sha, "audio": f"{rel}/post/{tid}.wav",
                        "audio_sha256": sha256_file(body), "method": "ffmpeg atempo (pitch-preserving)"}
            s_ = r.get("settings") or {}
            dv = derived.get(tid)
            entry = {"take_id": tid, "voice": t["voice"],
                     "script": f"{rel}/scripts/{name}", "script_sha256": sha256_file(sp),
                     "audio": f"{rel}/takes/{f.name}", "audio_sha256": a_sha,
                     "chars_billed": 0 if dv else r["chars"], "credits": 0 if dv else r["credits"],
                     "generation": {"flow_id": r.get("flow_id"), "session_id": r.get("session_id"),
                                    "generation_id": r.get("generation_id"), "model_id": r.get("model"),
                                    "voice_id": r.get("voice_id"), "speed": s_.get("speed", 1.0),
                                    "generations_count": 1, "ledger_key": r.get("key"), "round": r.get("round"),
                                    "reason": r.get("reason"),
                                    **({"spoken": r["spoken"]} if r.get("spoken") else {})},
                     **({"derived": {k: v for k, v in dv.items() if k != "generation_id"}} if dv else {}),
                     **({"cuts": cut_over[tid][1]} if tid in cut_over else {}),
                     "post": post}
            srcs[tid] = body
            if "frame" in t:   # a spoken frame: not sliced, not a unit (ruling 30 Nov)
                x, rate = take.decode(body)
                out_frames.append({"kind": t["frame"], **entry, "rate": rate, "channels": int(x.shape[1]),
                                   "samples": len(x)})
                continue
            spans = [piece_name(s["unit_key"], s["segment"]) for s in t["spans"]]
            try:
                info = take.slice_take(body, [{"unit_key": n, "text": pieces[n]["text"]} for n in spans], sj / "pieces",
                                       cuts=(cut_over.get(tid) or (None,))[0])
            except (ValueError, subprocess.CalledProcessError) as e:
                raise Stop(f"take {f.name} not sliced: {e}", "Check it is the complete downloaded take, then rerun")
            floors.append(_floor_db(body))
            out_takes.append({**entry, "scene": t["scene"], "role": t["role"], "speaker": t.get("speaker"),
                              "spans": [{"unit_key": s["unit_key"], "segment": s["segment"]} for s in t["spans"]],
                              "rate": info["rate"], "channels": info["channels"], "samples": info["samples"],
                              "boundaries": info["boundaries"], "estimated": info["estimated"]})
            # the key order of design §8
            out_takes[-1] = {k: out_takes[-1][k] for k in (
                "take_id", "scene", "voice", "role", "speaker", "script", "script_sha256", "audio", "audio_sha256",
                "chars_billed", "credits", "generation", "post", "spans", "rate", "channels", "samples",
                "boundaries", "estimated") + tuple(k for k in ("derived", "cuts") if k in out_takes[-1])}
        # ---- voicecheck, per voice (design §9.1); frames against the narrator's profile
        by_voice, profiles, new_profiles = {}, {}, {}
        for t in out_takes:
            by_voice.setdefault(t["voice"], []).append(t)
        if out_frames:
            by_voice.setdefault("narrator", [])
        for v, ts in by_voice.items():
            p = prof_dir / f"voicecheck-profile.{v}.json"
            if p.is_file():
                try:
                    profiles[v] = json.loads(p.read_text(encoding="utf-8"))
                except (OSError, ValueError) as e:
                    raise Stop(f"{p} is not a readable voicecheck profile ({e})", f"Restore {p}")
            elif src is not None or not ts:
                raise Stop(f"{p} is missing; a redo is checked against the profile of the first import",
                           f"Restore {p}")
            else:
                profiles[v] = new_profiles[v] = voicecheck.profile([srcs[t["take_id"]] for t in ts])
        lengths = {tid: m["samples"] / m["rate"] for tid, m in eff_takes.items()}
        lengths.update({t["take_id"]: t["samples"] / t["rate"] for t in out_takes})
        chars = {t["take_id"]: t["chars"] for t in plan_takes + plan_frames}
        expected, measured, rate_of = {}, {}, {}
        for v in by_voice:
            ids = [t["take_id"] for t in plan_takes if t["voice"] == v and t["take_id"] in lengths]
            cps = tplan.get("cps") or languages.passage_cps(lang)
            exp, ok = passages.expected_durations([chars[i] for i in ids], [lengths[i] for i in ids], cps)
            expected.update(zip(ids, exp))
            measured[v] = ok
            rate_of[v] = (sum(chars[i] for i in ids) / sum(lengths[i] for i in ids)) if ids and ok else cps
        for fr in out_frames:   # a frame's duration is a guess from the narrator's rate: a warning at most
            expected[fr["take_id"]] = chars[fr["take_id"]] / rate_of["narrator"]
        failed, prev = {}, {}
        for t in out_takes + out_frames:
            tid, v = t["take_id"], t["voice"]
            scene = t.get("scene", "frames")
            pv = prev.get((scene, v)) if "scene" in t else None
            res = voicecheck.check(srcs[tid], expected[tid], profiles[v], pv, engine="elevenlabs")
            if ("kind" in t or not measured[v]) and "duration" in res["failures"]:   # a guessed rate: a warning only
                res["failures"] = [x for x in res["failures"] if x != "duration"]
                res["warnings"] = res.get("warnings", []) + ["duration"]
                res["pass"] = False if res["failures"] else (None if res.get("not_run") else True)
            res["expected_s"] = round(expected[tid], 3)
            if res["failures"] and tid in accepts:   # the owner's acceptance after listening: recorded, never a pass
                res["accepted"] = {"reason": accepts[tid], "failures": res["failures"]}
                res["failures"], res["pass"] = [], None
            res["ran"] = _ran(res, profiles[v], pv)
            (sj / "voicecheck" / f"{tid}.voicecheck.json").write_text(
                json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
            # pass None (words not run) with no failure counts as passing (ruling 30 Nov): `passed`
            t["voicecheck"] = {"path": f"{rel}/voicecheck/{tid}.voicecheck.json", "pass": res["pass"],
                               "passed": not res["failures"], "ran": res["ran"],
                               "failures": res["failures"], "warnings": res.get("warnings", []),
                               "flags": res.get("flags", []), "not_run": res.get("not_run", []),
                               **({"accepted": res["accepted"]} if res.get("accepted") else {})}
            if res["failures"]:
                failed.setdefault(scene, []).append(f"{tid} ({', '.join(res['failures'])})")
            prev[(scene, v)] = srcs[tid]
        if failed:
            listing = "; ".join(
                (f"scene {sc}: {', '.join(fs)} blocks unit(s) "
                 f"{', '.join(u['unit_key'] for u in units if u['scene'] == sc)}") if sc != "frames" else
                f"spoken frames: {', '.join(fs)}" for sc, fs in failed.items())
            raise Stop(f"take(s) failed voicecheck: {listing}. Every other scene passed. Nothing was imported (all or "
                       "nothing)", "Redo only the listed takes (eleven reserve --redo <take_id>=<codes>), download each "
                       "over its old file and rerun; or, after an independent review, rerun with --accept <take_id>=\"<reason>\"")
        # ---- units
        redone = {t["take_id"] for t in out_takes}
        if src is not None:
            units = [u for u in units if any(s["take_id"] in redone for s in u["segments"])]
        for u in units:
            paths = []
            for s in u["segments"]:
                name = s["piece"]
                if s["take_id"] in redone:
                    p = sj / "pieces" / f"{name}.wav"
                    s["piece"], s["piece_sha256"] = f"{rel}/pieces/{name}.wav", sha256_file(p)
                else:
                    was = eff_pieces.get(name)
                    p = rec.root / was["piece"] if was else None
                    if p is None or not p.is_file() or sha256_file(p) != was["piece_sha256"]:
                        raise Stop(f"piece {name} in use is missing or no longer matches its sha256",
                                   f"Restore it from its job ({was['piece'] if was else 'unknown'})")
                    s["piece"], s["piece_sha256"] = was["piece"], was["piece_sha256"]
                paths.append(p)
            out = stage / "wav" / f"{u['unit_key']}.wav"
            if len(paths) == 1:   # a unit of one piece is its slice, sample for sample
                shutil.copyfile(paths[0], out)
                u["segment_gaps_ms"] = []
            else:   # seams seeded with the take id before each seam (design §7)
                seams = passages.seam_lengths([s["text"].strip() for s in u["segments"]],
                                              [s["take_id"] for s in u["segments"]])
                try:
                    u["join"] = passages.join_passages(paths, out, seams)
                except (ValueError, subprocess.CalledProcessError) as e:
                    raise Stop(f"unit {u['unit_key']} not joined: {e}", "Check its takes, then rerun")
                u["segment_gaps_ms"] = [int(round(x * 1000)) for x in seams]
            u["wav"], u["wav_sha256"] = f"narration/{job_id}/{u['unit_key']}.wav", sha256_file(out)
        estimated = [b for t in out_takes for b in t["estimated"]]
        credits = sum(t["credits"] for t in out_takes + out_frames)
        room = (chain[0]["cast"].get("room_tone") if src is not None else measured_room_tone(floors))
        summary = {"schema": "eav.cast/1", "gated": True, "engine": "elevenlabs", "narrator_voice": "narrator",
                   **({"tone": cast["tone"]} if cast and "tone" in cast else {}),
                   **({"room_tone": room} if room else {})}
        files = {u["wav"]: u["wav_sha256"] for u in units}
        for p in sorted(sj.rglob("*")):
            if p.is_file():
                files[f"{rel}/{p.relative_to(sj).as_posix()}"] = sha256_file(p)
        manifest = {"schema": V2, "job_id": job_id, "kind": "narration", "target": target, "engine": "elevenlabs",
                    "model": MODEL, "method": METHOD, "voice_style": None, "unit_grid": UNIT_GRID, "voices": voices,
                    "roster_sha256": roster_sha, "cast_sha256": cast_sha, "cast_voices_sha256": cv_sha,
                    "takes_plan_sha256": tplan_sha, "credits": credits, "takes": out_takes, "frames": out_frames,
                    "units": [{k: v for k, v in u.items() if k != "scene"} for u in units], "cast": summary,
                    "estimated_boundaries": estimated, "files": files}
        if src is not None:
            redo = {"source_job_id": src["job_id"], "unit_keys": [u["unit_key"] for u in units]}
            redone_all = redone | {f["take_id"] for f in out_frames}
            manifest["redo"] = dict(redo, takes=sorted(redone_all))
            manifest["replaced_takes"] = {tid: [{**eff_takes, **eff_frames}[tid]["audio_sha256"]]
                                          for tid in sorted(redone_all)}
        c._write_json(sj / "take-manifest.json", manifest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    _file(c, rec, ledger, args, stage, job_id, target, manifest, voices, new_profiles, prof_dir, logical, redo)


def _file(c, rec, ledger, args, stage, job_id, target, manifest, voices, new_profiles, prof_dir, logical, redo):
    """File the staged job all or nothing: folders, profiles, record rows and, last, the 0 CU allowance entry (so a
    failed filing leaves no ledger row)."""
    month = c._month()
    wav_dest, job_dest = rec.root / "narration" / job_id, rec.root / "jobs" / job_id
    edition_id = rec.data["source"].get("edition_id")
    here = Path(c.os.path.relpath(rec.root.resolve(), ledger.path.parent.resolve())).as_posix()
    snapshot = (list(rec.data["artifacts"]), list(rec.data["events"]))
    made = [p for p in (wav_dest.parent, job_dest.parent, prof_dir) if not p.exists()]
    written = []
    nar = voices["narrator"]
    try:
        for p in (wav_dest.parent, job_dest.parent):
            p.mkdir(parents=True, exist_ok=True)
        (stage / "wav").rename(wav_dest)
        (stage / "job").rename(job_dest)
        if new_profiles:
            prof_dir.mkdir(parents=True, exist_ok=True)
            for v, prof in new_profiles.items():
                p = prof_dir / f"voicecheck-profile.{v}.json"
                p.write_text(json.dumps(prof, indent=1), encoding="utf-8")
                written.append(p)
        meta = {"job_id": job_id, "job_kind": "narration", "engine": "elevenlabs", "model": MODEL}
        rec.add_artifact(c.TAKE_JOB, job_dest / "take-manifest.json",
                         {**meta, "forecast_units": 0.0, "month": month, "manifest": f"jobs/{job_id}/take-manifest.json",
                          "take_manifest": V2, **({"redo": redo} if redo else {})})
        rec.event("cli", "job_target", {"job_id": job_id, "target": target, "kind": "narration",
                                        "voice_style": None, "engine": "elevenlabs", "model": MODEL,
                                        "voice": nar["voice_name"], "voice_id": nar["voice_id"],
                                        "voices": {k: v["voice_id"] for k, v in voices.items()},
                                        "credits": manifest["credits"], "takes_plan_sha256": manifest["takes_plan_sha256"],
                                        "estimated_boundaries": manifest["estimated_boundaries"],
                                        **({"redo": redo} if redo else {})})
        arts = [rec.add_artifact("narration", rec.root / u["wav"], meta) for u in manifest["units"]]
        for t in manifest["takes"]:
            rec.add_artifact("take_audio", rec.root / t["audio"], {**meta, "key": t["take_id"]})
            rec.add_artifact("take_script", rec.root / t["script"], {**meta, "key": t["take_id"]})
        for f in manifest.get("frames") or []:
            rec.add_artifact("take_audio", rec.root / f["audio"], {**meta, "key": f["take_id"], "frame": f["kind"]})
            rec.add_artifact("take_script", rec.root / f["script"], {**meta, "key": f["take_id"], "frame": f["kind"]})
        for p in written:
            rec.add_artifact("voicecheck_profile", p, {**meta, "voice": p.name.split(".")[1]})
        takes = manifest["takes"] + (manifest.get("frames") or [])
        rec.event("import", "takes_checked", {
            "job_id": job_id, "target": target, "model": MODEL, "credits": manifest["credits"],
            "takes": {t["take_id"]: t["audio_sha256"] for t in takes},
            "voicecheck": {t["take_id"]: t["voicecheck"]["pass"] for t in takes},
            "warnings": {t["take_id"]: t["voicecheck"]["warnings"] for t in takes if t["voicecheck"]["warnings"]},
            "accepted": {t["take_id"]: t["voicecheck"]["accepted"]["reason"] for t in takes
                         if t["voicecheck"].get("accepted")},
            "atempo": {t["take_id"]: t["post"]["atempo"] for t in takes if t["post"]}})
        rec.event("import", "accepted", {"job_id": job_id, "kind": "narration", "actual_units": 0,
                                         "engine": "elevenlabs", "credits": manifest["credits"],
                                         "manifest_sha256": sha256_file(job_dest / "take-manifest.json"),
                                         "files": [a["path"] for a in arts],
                                         "estimated_boundaries": manifest["estimated_boundaries"]})
        if redo:
            before = c._replacements(rec, logical)
            src_id = redo["source_job_id"]
            for u in manifest["units"]:
                k = u["unit_key"]
                path = rec.root / u["wav"]
                original = rec.root / "narration" / src_id / f"{k}.wav"
                rec.event("narration", "unit_replaced", {
                    "job_id": job_id, "source_job_id": src_id, "unit_key": k, "path": u["wav"],
                    "sha256": u["wav_sha256"], "seconds": round(_seconds(path), 3),
                    "original_path": f"narration/{src_id}/{k}.wav",
                    "original_sha256": sha256_file(original) if original.is_file() else None,
                    "previous_path": before[k]["path"] if k in before else f"narration/{src_id}/{k}.wav",
                    "takes": sorted({s["take_id"] for s in u["segments"]})})
        try:   # last: the 0 CU allowance entry, so nothing before it can leave a ledger row behind
            ledger.reserve(rec.data["title_slug"], month, 0, job_id, edition_id=edition_id,
                           root=here if edition_id else None)
        except (ValueError, c.budget.BudgetExceeded) as e:
            raise c.Stop(f"take job not filed: {e}", f"{c.PROG} status --root {rec.root}")
        ledger.settle(job_id, 0)
    except BaseException:
        try:
            rec.rollback(snapshot)
        finally:
            for p in (wav_dest, job_dest, stage):
                shutil.rmtree(p, ignore_errors=True)
            for p in written:
                p.unlink(missing_ok=True)
            for p in reversed(made):
                try:
                    p.rmdir()
                except OSError:
                    pass
        raise
    shutil.rmtree(stage, ignore_errors=True)
    n = len(manifest["takes"])
    what = (f"redo {job_id} of {redo['source_job_id']}: {n} redone take(s), unit(s) {', '.join(redo['unit_keys'])} "
            "replaced (narration/unit_replaced)" if redo else
            f"ElevenLabs narration job {job_id} for {target}: {n} take(s) in {len(voices)} voice(s), "
            f"{len(manifest['units'])} unit WAVs")
    print(f"Imported {what}; {manifest['credits']:g} credits from the ledger, 0 Colab CU. Every take voicechecked "
          f"against its voice's profile ({rec.root / 'film' / target / 'voice' / 'takes'}).")
    if manifest["estimated_boundaries"]:
        print("Estimated cuts (no usable silence; listen there): after " + ", ".join(manifest["estimated_boundaries"]))
    accepted = [t["take_id"] for t in manifest["takes"] if t["voicecheck"].get("accepted")]
    if accepted:
        print(f"Accepted after listening (--accept, recorded): {', '.join(accepted)}")
