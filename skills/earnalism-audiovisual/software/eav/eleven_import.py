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
  measured from the first import and reused on every redo. The result lives at takes[].voicecheck.pass.
- All or nothing: a missing or invalid file, an unsettled take or a failed voicecheck files nothing (no job, no
  profile, no record row). A failed take is reported with the units of its scene it blocks and its codes; the
  other scenes passed. `--accept TAKE_ID=reason` records the owner's acceptance after listening.
- The summary (`cast`) is gated (`gated: true`) and never carries Parler's `expressive`; narrator segments carry
  `speaker: null`.
- A redo (`--redo-of <job>`) is a NEW job `<job>-u<k>`: the takes in --audio whose file differs from the one in
  use are the redone takes; the units holding their pieces are rebuilt (with the pieces in use for the rest) and
  each is recorded as narration/unit_replaced, so _replacements, _redo_history and the three-round cap apply.

This module never calls ElevenLabs and makes no network call. `c` is the cli module (its record and Stop).
"""
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import colab_jobs, eleven, passages, take, voicecheck
from .jobunits import V2
from .record import sha256_file
from .voice import CONTINUOUS, voice_units

METHOD = "eav.take.slice_take+eav.passages.join_passages"
ATEMPO_RANGE = (0.9, 1.2)
MODEL = "eleven_v3"


def piece_name(unit_key: str, segment: int) -> str:
    return f"{unit_key}#{segment}"


def _one_audio(c, folder: Path, tid: str):
    found = [folder / f"{tid}{ext}" for ext in c.TAKE_AUDIO if (folder / f"{tid}{ext}").is_file()]
    if len(found) > 1:
        raise c.Stop(f"more than one take file for {tid} in {folder}", "Keep exactly one <take_id>.mp3 (or .wav)")
    return found[0] if found else None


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
    """(units [{unit_key, text, voice, segments}], pieces {name: {...}}, scene takes {scene: [take]})."""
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
        for u in voice_units(sc, {"description": ""}, None, lang, CONTINUOUS):
            segs = cast_units.get(u["unit_key"]) or [{"text": u["text"], "role": "narrator"}]
            row_segs = []
            for i, seg in enumerate(segs):
                p = at.get((u["unit_key"], i))
                if p is None:
                    raise c.Stop(f"unit {u['unit_key']} segment {i} has no piece", "Split the takes again")
                t = owner[(u["unit_key"], i)]
                name = piece_name(u["unit_key"], i)
                role = seg.get("role", "narrator")
                row = {"text": seg["text"], "role": role, "speaker": seg.get("speaker") if role == "character" else None}
                row.update({k: seg[k] for k in ("emotion",) if k in seg})
                row.update(voice=t["voice"], take_id=t["take_id"], piece=name)
                row_segs.append(row)
                pieces[name] = {"text": text[p["start"]:p["end"]], "take_id": t["take_id"], "unit_key": u["unit_key"]}
            if "".join(s["text"] for s in row_segs) != u["text"]:
                raise c.Stop(f"unit {u['unit_key']}: its segments do not spell its text", "Check specs/cast.json")
            voice = "narrator" if any(s["voice"] == "narrator" for s in row_segs) else row_segs[0]["voice"]
            units.append({"unit_key": u["unit_key"], "scene": key, "text": u["text"], "voice": voice,
                          "segments": row_segs})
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


def import_manifest(c, args):
    Stop = c.Stop
    _flags(c, args)
    rec = c._record(args.root)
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
    voices, roster_sha = _voices(c, tplan, ["narrator"] + sorted({t["voice"] for t in plan_takes} - {"narrator"}), lang)
    scripts, audio = Path(args.scripts), Path(args.audio)
    for d, what in ((scripts, "--scripts"), (audio, "--audio")):
        if not d.is_dir():
            raise Stop(f"{what} {d} is not a folder", f"Pass {what} <folder>")
    redo = src = logical = None
    eff_takes, eff_pieces = {}, {}
    if args.redo_of:
        src, logical, chain = _redo_source(c, rec, args, target, tplan_sha)
        for m in chain:
            eff_takes.update({t["take_id"]: t for t in m["takes"]})
            for u in m["units"]:
                for s in u["segments"]:
                    eff_pieces[s["piece"].rsplit("/", 1)[-1][:-4]] = s
        work = []
        for t in plan_takes:
            f = _one_audio(c, audio, t["take_id"])
            if f is not None and sha256_file(f) != (eff_takes.get(t["take_id"]) or {}).get("audio_sha256"):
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
        work = list(plan_takes)
    rows = _ledger_rows(c, args.eleven_ledger, tplan)
    missing, found, settled = [], [], {}
    for t in work:
        tid = t["take_id"]
        sp, f = scripts / f"{tid}.txt", _one_audio(c, audio, tid)
        if not sp.is_file():
            missing.append(f"{tid}: no tagged script {sp.name} in {scripts}")
            continue
        if f is None:
            missing.append(f"{tid}: no take {tid}.mp3 (or .wav) in {audio}")
            continue
        script = sp.read_text(encoding="utf-8").strip()
        found.append((t, script))
        r = _settled(rows, tplan, t, eleven.script_sha256(script))
        if r is None:
            missing.append(f"{tid}: no generated row on the ElevenLabs ledger for this script "
                           f"({eleven.script_sha256(script)[:12]})")
            continue
        if r.get("voice_id") != voices[t["voice"]]["voice_id"] or r.get("model") != MODEL:
            missing.append(f"{tid}: the ledger row voiced {r.get('model')}/{r.get('voice_id')}, not the plan's "
                           f"{MODEL}/{voices[t['voice']]['voice_id']}")
            continue
        old = (eff_takes.get(tid) or {}).get("generation") or {}
        if src is not None and old.get("generation_id") == r.get("generation_id"):
            missing.append(f"{tid}: the ledger has no new generation (still {r.get('generation_id')})")
            continue
        settled[tid] = (r, sp, f)
    if missing:
        raise Stop("import refused, nothing was written: " + "; ".join(missing),
                   "Reserve, generate and settle each listed take (eleven reserve/issue/settle) and download it as "
                   "<take_id>.mp3, then rerun")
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
    stage = Path(tempfile.mkdtemp(dir=rec.root, prefix=".take-"))
    try:
        sj = stage / "job"
        (stage / "wav").mkdir()
        for sub in ("scripts", "takes", "post", "pieces", "voicecheck"):
            (sj / sub).mkdir(parents=True)
        out_takes, srcs = [], {}
        for t in work:
            tid = t["take_id"]
            r, sp, f = settled[tid]
            shutil.copy2(sp, sj / "scripts" / sp.name)
            shutil.copy2(f, sj / "takes" / f.name)
            a_sha = sha256_file(f)
            if sha256_file(sj / "takes" / f.name) != a_sha or sha256_file(sj / "scripts" / sp.name) != sha256_file(sp):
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
            spans = [piece_name(s["unit_key"], s["segment"]) for s in t["spans"]]
            try:
                info = take.slice_take(body, [{"unit_key": n, "text": pieces[n]["text"]} for n in spans], sj / "pieces")
            except (ValueError, subprocess.CalledProcessError) as e:
                raise Stop(f"take {f.name} not sliced: {e}", "Check it is the complete downloaded take, then rerun")
            srcs[tid] = body
            s_ = r.get("settings") or {}
            out_takes.append({
                "take_id": tid, "scene": t["scene"], "voice": t["voice"], "role": t["role"], "speaker": t.get("speaker"),
                "script": f"{rel}/scripts/{sp.name}", "script_sha256": sha256_file(sp),
                "audio": f"{rel}/takes/{f.name}", "audio_sha256": a_sha,
                "chars_billed": r["chars"], "credits": r["credits"],
                "generation": {"flow_id": r.get("flow_id"), "session_id": r.get("session_id"),
                               "generation_id": r.get("generation_id"), "model_id": r.get("model"),
                               "voice_id": r.get("voice_id"), "speed": s_.get("speed", 1.0), "generations_count": 1,
                               "ledger_key": r.get("key"), "round": r.get("round"), "reason": r.get("reason")},
                "post": post, "spans": [{"unit_key": s["unit_key"], "segment": s["segment"]} for s in t["spans"]],
                "rate": info["rate"], "channels": info["channels"], "samples": info["samples"],
                "boundaries": info["boundaries"], "estimated": info["estimated"]})
        # ---- voicecheck, per voice (design §9.1)
        by_voice, profiles, new_profiles = {}, {}, {}
        for t in out_takes:
            by_voice.setdefault(t["voice"], []).append(t)
        for v, ts in by_voice.items():
            p = prof_dir / f"voicecheck-profile.{v}.json"
            if p.is_file():
                try:
                    profiles[v] = json.loads(p.read_text(encoding="utf-8"))
                except (OSError, ValueError) as e:
                    raise Stop(f"{p} is not a readable voicecheck profile ({e})", f"Restore {p}")
            elif src is not None:
                raise Stop(f"{p} is missing; a redo is checked against the profile of the first import",
                           f"Restore {p}")
            else:
                profiles[v] = new_profiles[v] = voicecheck.profile([srcs[t["take_id"]] for t in ts])
        lengths = {tid: m["samples"] / m["rate"] for tid, m in eff_takes.items()}
        lengths.update({t["take_id"]: t["samples"] / t["rate"] for t in out_takes})
        chars = {t["take_id"]: t["chars"] for t in plan_takes}
        expected, measured = {}, {}
        for v in by_voice:
            ids = [t["take_id"] for t in plan_takes if t["voice"] == v and t["take_id"] in lengths]
            exp, ok = passages.expected_durations([chars[i] for i in ids], [lengths[i] for i in ids],
                                                  tplan.get("cps") or passages.CPS_BN)
            expected.update(zip(ids, exp))
            measured[v] = ok
        failed, prev = {}, {}
        for t in out_takes:
            tid, v = t["take_id"], t["voice"]
            res = voicecheck.check(srcs[tid], expected[tid], profiles[v], prev.get((t["scene"], v)))
            if not measured[v] and "duration" in res["failures"]:   # a guessed rate: a warning only
                res["failures"] = [x for x in res["failures"] if x != "duration"]
                res["warnings"] = res.get("warnings", []) + ["duration"]
                res["pass"] = False if res["failures"] else (None if res.get("not_run") else True)
            res["expected_s"] = round(expected[tid], 3)
            if res["failures"] and tid in accepts:   # the owner's acceptance after listening: recorded, never a pass
                res["accepted"] = {"reason": accepts[tid], "failures": res["failures"]}
                res["failures"], res["pass"] = [], None
            (sj / "voicecheck" / f"{tid}.voicecheck.json").write_text(
                json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
            t["voicecheck"] = {"path": f"{rel}/voicecheck/{tid}.voicecheck.json", "pass": res["pass"],
                               "failures": res["failures"], "warnings": res.get("warnings", []),
                               "not_run": res.get("not_run", []),
                               **({"accepted": res["accepted"]} if res.get("accepted") else {})}
            if res["failures"]:
                failed.setdefault(t["scene"], []).append(f"{tid} ({', '.join(res['failures'])})")
            prev[(t["scene"], v)] = srcs[tid]
        if failed:
            listing = "; ".join(
                f"scene {sc}: {', '.join(fs)} blocks unit(s) "
                f"{', '.join(u['unit_key'] for u in units if u['scene'] == sc)}" for sc, fs in failed.items())
            raise Stop(f"take(s) failed voicecheck: {listing}. Every other scene passed. Nothing was imported (all or "
                       "nothing)", "Redo only the listed takes (eleven reserve --redo <take_id>=<codes>), download each "
                       "over its old file and rerun; or, after the owner listens, rerun with --accept <take_id>=\"<reason>\"")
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
            else:
                seams = passages.seam_lengths([s["text"].strip() for s in u["segments"]],
                                              [s["piece"] for s in u["segments"]])
                try:
                    u["join"] = passages.join_passages(paths, out, seams)
                except (ValueError, subprocess.CalledProcessError) as e:
                    raise Stop(f"unit {u['unit_key']} not joined: {e}", "Check its takes, then rerun")
                u["segment_gaps_ms"] = [int(round(x * 1000)) for x in seams]
            u["wav"], u["wav_sha256"] = f"narration/{job_id}/{u['unit_key']}.wav", sha256_file(out)
        estimated = [b for t in out_takes for b in t["estimated"]]
        credits = sum(t["credits"] for t in out_takes)
        summary = {"schema": "eav.cast/1", "gated": True, "engine": "elevenlabs", "narrator_voice": "narrator",
                   **({"tone": cast["tone"]} if cast and "tone" in cast else {})}
        files = {u["wav"]: u["wav_sha256"] for u in units}
        for p in sorted(sj.rglob("*")):
            if p.is_file():
                files[f"{rel}/{p.relative_to(sj).as_posix()}"] = sha256_file(p)
        manifest = {"schema": V2, "job_id": job_id, "kind": "narration", "target": target, "engine": "elevenlabs",
                    "model": MODEL, "method": METHOD, "voice_style": dict(CONTINUOUS), "voices": voices,
                    "roster_sha256": roster_sha, "cast_sha256": cast_sha, "cast_voices_sha256": cv_sha,
                    "takes_plan_sha256": tplan_sha, "credits": credits, "takes": out_takes,
                    "units": [{k: v for k, v in u.items() if k != "scene"} for u in units], "cast": summary,
                    "estimated_boundaries": estimated, "files": files}
        if src is not None:
            redo = {"source_job_id": src["job_id"], "unit_keys": [u["unit_key"] for u in units]}
            manifest["redo"] = dict(redo, takes=sorted(redone))
            manifest["replaced_takes"] = {tid: [eff_takes[tid]["audio_sha256"]] for tid in sorted(redone)}
        c._write_json(sj / "take-manifest.json", manifest)
    except BaseException:
        shutil.rmtree(stage, ignore_errors=True)
        raise
    _file(c, rec, ledger, args, stage, job_id, target, manifest, voices, new_profiles, prof_dir, logical, redo)


def _file(c, rec, ledger, args, stage, job_id, target, manifest, voices, new_profiles, prof_dir, logical, redo):
    """File the staged job all or nothing: folders, profiles and record rows; the 0 CU entry is settled either way."""
    month = c._month()
    wav_dest, job_dest = rec.root / "narration" / job_id, rec.root / "jobs" / job_id
    edition_id = rec.data["source"].get("edition_id")
    here = Path(c.os.path.relpath(rec.root.resolve(), ledger.path.parent.resolve())).as_posix()
    try:
        ledger.reserve(rec.data["title_slug"], month, 0, job_id, edition_id=edition_id, root=here if edition_id else None)
    except (ValueError, c.budget.BudgetExceeded) as e:
        shutil.rmtree(stage, ignore_errors=True)
        raise c.Stop(f"take job not filed: {e}", f"{c.PROG} status --root {rec.root}")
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
                                        "voice_style": dict(CONTINUOUS), "engine": "elevenlabs", "model": MODEL,
                                        "voice": nar["voice_name"], "voice_id": nar["voice_id"],
                                        "voices": {k: v["voice_id"] for k, v in voices.items()},
                                        "credits": manifest["credits"], "takes_plan_sha256": manifest["takes_plan_sha256"],
                                        "estimated_boundaries": manifest["estimated_boundaries"],
                                        **({"redo": redo} if redo else {})})
        arts = [rec.add_artifact("narration", rec.root / u["wav"], meta) for u in manifest["units"]]
        for t in manifest["takes"]:
            rec.add_artifact("take_audio", rec.root / t["audio"], {**meta, "key": t["take_id"]})
            rec.add_artifact("take_script", rec.root / t["script"], {**meta, "key": t["take_id"]})
        for p in written:
            rec.add_artifact("voicecheck_profile", p, {**meta, "voice": p.name.split(".")[1]})
        takes = manifest["takes"]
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
            ledger.settle(job_id, 0)
        raise
    ledger.settle(job_id, 0)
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
