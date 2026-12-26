"""bundle-audio --narration-only (owner decision 29 Nov 2026, docs/OWNER_TASKS.md: "Go with second").

The owner-approved narration of a title goes on Maison Listen without its films, qc or a score bed.
Only bundle-audio's film/qc precondition is waived, and only for the exact take set the owner
approved in <root>/maison/narration-only-approval.json. Everything else stays:

- the narration quality score gate (gated titles: Parler's expressive layer or ElevenLabs takes; a fresh score of
  at least 80 on the actual takes, and no ElevenLabs take whose voicecheck failed unaccepted); --accept-score is
  refused on this path, except with --review (the owner's full listen; the exact current score, recorded); the
  release build then honours that recorded acceptance only for the same takes_set_sha256 and the exact same score;
- the approval names each current job id with the FULL takes_set_sha256 and the exact score, and
  the owner's record (recorded_in) holds a line with the job id and the digest's first 12 hex;
  any take change voids it;
- the suspect-truncation gate (--accept-qc only for units the owner heard);
- the score-truncation gate: a line the current score flags with category `truncation` (no speech, or
  a far-too-fast rate: words cut off) is refused (exit 5) unless the owner accepted exactly that unit
  with --accept-qc after listening;
- the exact-text check and the -16 LUFS / -1 dBTP master (`_write_audio_bundle`, as --dry).

Approval v2 (ElevenLabs plan Task 4, owner decisions 30 Nov 2026) is a superset of v1 for the ElevenLabs titles: the
before-film audiobook with its score. maison/narration-only-approval.json, schema earnalism.narration-only-approval.v2,
adds engine and voices, score_bed ({route, score_sha256 {unit_id: sha}} or null), frames ({title, author, closing:
sha256}, the spoken frames of the job's manifest) and owner_listen ({listened_in_full: true, review_item, file_sha256}).
With it bundle-audio --narration-only builds the audiobook profile (--score-dir/--score-route: a quiet bed throughout
the narration and the music at the opening, part changes and closing; --frame-dir or the job's own frames), and only
when the bundle's chapter MP3s, joined as `--review` joins them, are the very file the owner heard in full
(owner_listen.file_sha256). A v1 approval still builds as before: no score, no frames, the film-level dry master.

`--review` writes that full-listen mix (review-mix.mp3, its sha256 and review.json, which lists the score-flagged lines and
the takes' `voicecheck_flags`: pitch, brightness, join and jumps the owner is to listen for, with their place in the mix)
to --out and nothing else: no
bundle, no evidence draft, no record event, no approval needed. The owner listens to it in full, and the approval names
its hash.

`cli` is imported lazily: cli.py only dispatches here (one flag, one call)."""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import indreview

APPROVAL_FILE = "narration-only-approval.json"
APPROVAL_SCHEMA = "earnalism.narration-only-approval.v1"
APPROVAL_SCHEMA_V2 = "earnalism.narration-only-approval.v2"
APPROVAL_SCHEMAS = (APPROVAL_SCHEMA, APPROVAL_SCHEMA_V2)
APPROVAL_REL = f"maison/{APPROVAL_FILE}"
CMD = "bundle-audio --narration-only"
REVIEW_MIX, REVIEW_SHA, REVIEW_JSON = "review-mix.mp3", "review-mix.sha256", "review.json"
REVIEW_SCHEMA = "eav.narration-review/1"
HEX64 = re.compile(r"[0-9a-f]{64}")


def _owner_record(root: Path, rel: str):
    """The file rel resolves to from the nearest ancestor of root (root itself first) holding it."""
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        return None
    for anc in [root, *root.parents]:
        if (anc / rel).is_file():
            return anc / rel
    return None


def _read_approval(rec):
    """The approval document as written (a dict), or None when the file is missing, unreadable or not an object."""
    try:
        doc = json.loads((rec.root / "maison" / APPROVAL_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _check_approval(cli, rec, current: dict, v2: dict = None) -> tuple:
    """current: {job_id: {"job_id", "takes_set_sha256", "score"}} of the takes as they are now.
    v2: what a v2 approval must also name (engine, voices, score_bed, frames, review_sha256), as the build has it now;
    None for the v1 path. Returns (approval document, its sha256); refuses (exit 2) unless it names exactly these takes
    and, for v2, exactly this mix. v1 and v2 files both read; the v1 path refuses a v2 file and the reverse."""
    path = rec.root / "maison" / APPROVAL_FILE
    schema = APPROVAL_SCHEMA_V2 if v2 is not None else APPROVAL_SCHEMA
    expected = "; ".join(f"{j}: takes_set_sha256 {c['takes_set_sha256']}, score {c['score']:.1f}"
                         for j, c in current.items())
    fix = (f"The release approval of exactly these takes: {APPROVAL_REL} (schema {schema}, "
           f"edition_slug {rec.data['title_slug']}, jobs {expected}) with the owner's release_decision (publishing is "
           "the owner's, never written for the owner); the takes themselves are approved by an independent review "
           f"({indreview.DIR}/*.json, narration_takes, and for v2 narration_review_mix) or the owner's record")

    def refuse(why):
        raise cli.Stop(f"{CMD}: {APPROVAL_REL} {why}", fix)

    if not path.is_file():
        refuse("is missing")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        refuse(f"cannot be read ({e})")
    if not isinstance(doc, dict) or doc.get("schema") not in APPROVAL_SCHEMAS:
        refuse(f"has schema {doc.get('schema') if isinstance(doc, dict) else None!r}, expected {schema}")
    if doc["schema"] != schema:
        refuse(f"has schema {doc['schema']}, expected {schema}" + (
            ": a v1 approval takes no score bed; the owner's v2 approval names the review mix, score and frames"
            if v2 is not None else ": v2 is the before-film audiobook with its score (--profile audiobook "
            "with --frame-dir and --score-dir/--score-route, or --review)"))
    if doc.get("edition_slug") != rec.data["title_slug"]:
        refuse(f"is for edition {doc.get('edition_slug')!r}, expected {rec.data['title_slug']}")
    jobs = doc.get("jobs")
    if not isinstance(jobs, list) or not all(isinstance(j, dict) for j in jobs):
        refuse("has no jobs list")
    ids = [j.get("job_id") for j in jobs]
    if sorted(ids, key=str) != sorted(current) or len(set(ids)) != len(ids):
        refuse(f"names jobs {ids}, expected exactly the current ones {sorted(current)}")
    for j in jobs:
        c = current[j["job_id"]]
        if j.get("takes_set_sha256") != c["takes_set_sha256"]:
            refuse(f"approves takes_set_sha256 {j.get('takes_set_sha256')!r} of {j['job_id']}: other "
                   f"takes than the current ones ({c['takes_set_sha256']})")
        try:
            same = round(float(j.get("score")), 1) == round(float(c["score"]), 1)
        except (TypeError, ValueError):
            same = False
        if not same:
            refuse(f"names score {j.get('score')!r} for {j['job_id']}, expected {c['score']:.1f}")
    for jid, c in current.items():   # a withdrawn job is never approved, whatever the file says (owner, 30 Nov 2026)
        if cli._owner_approval(rec.root, jid, c["takes_set_sha256"])["withdrawn"]:
            refuse(f"names {jid}, which the owner's record withdraws (a `withdrawn: {jid}` line)")
    reviewed = _reviewed(cli, rec, current, doc, v2)
    # releasing is publishing: release_decision stays the owner's own words; the listening approval is not asked of a
    # person when an independent review accepts exactly these takes (and, for v2, exactly this review mix)
    for part in (("release_decision",) if reviewed else ("narration_approval", "release_decision")):
        block = doc.get(part)
        rel = block.get("recorded_in") if isinstance(block, dict) else None
        if not isinstance(block, dict) or not block.get("quote"):
            refuse(f"has no {part} quote")
        owner = _owner_record(rec.root, rel)
        if owner is None:
            refuse(f"{part}.recorded_in {rel!r} is not a file above {rec.root}")
        lines = [ln for ln in owner.read_text(encoding="utf-8").splitlines() if not cli._WITHDRAWN.match(ln)]
        for jid, c in current.items():
            if not any(jid in ln and c["takes_set_sha256"][:12] in ln for ln in lines):
                refuse(f"{part}: {rel} ({owner}) has no line naming {jid} with takes "
                       f"{c['takes_set_sha256'][:12]}")
    if v2 is not None:
        _check_v2(refuse, doc, v2, reviewed)
    return doc, cli.sha256_file(path)


def _reviewed(cli, rec, current: dict, doc: dict, v2: dict):
    """The accepting independent reviews (eav.indreview) of every job's takes and, for v2 (which then carries
    "review_mix_sha256" instead of an owner_listen), of that review mix; else None."""
    language = cli._narration_language(rec.root)
    found = [indreview.find(rec.root, "narration_takes", c["takes_set_sha256"], language)[0] for c in current.values()]
    if v2 is not None and "owner_listen" not in doc:
        found.append(indreview.find(rec.root, "narration_review_mix", doc.get("review_mix_sha256"), language)[0])
    return found if found and all(found) else None


def _check_v2(refuse, doc: dict, want: dict, reviewed=None) -> None:
    """The v2 additions: engine, voices, the score bed with every chapter's score hash, the frames' hashes, and an
    independent review (or the owner's full listen) of exactly this review mix."""
    if doc.get("engine") != want["engine"]:
        refuse(f"names engine {doc.get('engine')!r}, expected {want['engine']!r}")
    voices = doc.get("voices")
    if not voices or not isinstance(voices, (dict, list)):
        refuse("names no voices")
    if want.get("voices") is not None and voices != want["voices"]:
        refuse(f"names voices {voices!r}, expected {want['voices']!r} (the job's voice map)")
    bed, have = doc.get("score_bed"), want["score_bed"]
    if bed != have:
        if bed is None or have is None:
            refuse(f"has score_bed {'null' if bed is None else 'set'}, but this build has "
                   f"{'no score bed' if have is None else 'a score bed (--score-dir/--score-route)'}: the owner "
                   "approved the mix it heard")
        if not isinstance(bed, dict) or bed.get("route") != have["route"]:
            refuse(f"approves score route {bed.get('route') if isinstance(bed, dict) else bed!r}, "
                   f"expected {have['route']!r}")
        refuse(f"approves other score hashes than the --score-dir files: {bed.get('score_sha256')!r}, "
               f"expected {have['score_sha256']!r}")
    if doc.get("frames") != want["frames"]:
        refuse(f"approves frames {doc.get('frames')!r}, expected {want['frames']!r} (title, author, closing: the "
               "sha256 of the spoken frames in use)")
    if reviewed and "owner_listen" not in doc:
        if want["review_sha256"] is not None and doc["review_mix_sha256"] != want["review_sha256"]:
            refuse(f"review_mix_sha256 {doc['review_mix_sha256']} is not this build's review mix "
                   f"({want['review_sha256']}): other audio was reviewed than this bundle carries")
        return
    ol = doc.get("owner_listen")
    if not isinstance(ol, dict) or ol.get("listened_in_full") is not True:
        refuse("has no owner_listen with listened_in_full true: no title is approved from a partial listen "
               "(listen to the whole --review mix first)")
    if not isinstance(ol.get("review_item"), str) or not ol["review_item"].strip():
        refuse("owner_listen has no review_item (what the owner listened on)")
    if not isinstance(ol.get("file_sha256"), str) or not HEX64.fullmatch(ol["file_sha256"]):
        refuse("owner_listen has no file_sha256 (the review mix's sha256)")
    if want["review_sha256"] is not None and ol["file_sha256"] != want["review_sha256"]:
        refuse(f"owner_listen.file_sha256 {ol['file_sha256']} is not this build's review mix "
               f"({want['review_sha256']}): the owner heard other audio than this bundle carries")


def _score_truncated(results) -> list:
    """The unit keys the current scores flag with a `truncation` flag (silent or cut-off lines), in order."""
    return list(dict.fromkeys(
        f["unit_key"] for result in results for f in (result or {}).get("flagged") or []
        if any(x.get("category") == "truncation" for x in f.get("flags") or [])))


def _score_truncation_gate(cli, rec, groups, flagged: list, accepted: set, cmd: str = CMD) -> set:
    """Refuse (exit 5) a score-flagged truncation line the owner has not accepted with --accept-qc.
    Returns the accepted keys the suspect-truncation gate is to see: an acceptance of a score-flagged
    unit that is not also suspect_truncated is this gate's, not a stale acceptance there."""
    open_ = [k for k in flagged if k not in accepted]
    if open_:
        raise cli.Stop(f"QC failure: {cmd}: the narration score flags silent or cut-off line(s) "
                       f"{', '.join(open_)} (category truncation: no speech, or words likely missing)",
                       "Listen to each. If it is complete, rerun with --accept-qc "
                       f"{','.join(open_)} (the owner's listening decision); otherwise voice it again: "
                       f"{cli.PROG} score <job_id> --root {rec.root} (Parler: --rates <rates.json> --redo)", code=5)
    mine = accepted & set(flagged)
    if not mine:
        return accepted
    suspects = set()   # only when needed: which of them the suspect-truncation gate also holds
    for job, units in groups:
        if job.get("engine", "parler") == "parler":
            suspects |= {x["unit_key"] for x in cli.qc.narration_suspects(units, cli._one_dir(rec, job),
                                                                          cli._voices(rec, job))}
    return accepted - (mine - suspects)


def _frames(cli, rec, groups, frame_dir) -> tuple:
    """(frame dir, {kind: sha256}, staged tmp dir or None): the spoken title, author and closing the audiobook opens
    and ends with. A v2 job's own frames (its manifest's `frames`, post-processed audio where it has one) are used:
    title and author of the first film's job, the closing word of the last film's. With --frame-dir the files there
    must be byte-for-byte those frames; a job with none (a v1 take set) needs --frame-dir, which is then what counts."""
    from eav import eleven_import
    want = {}
    for kind in cli.FRAME_UNITS:
        for job, _ in (groups[::-1] if kind == "closing" else groups):
            f = eleven_import.frames_in_use(cli, rec, job).get(kind)
            if f:
                p = rec.root / ((f.get("post") or {}).get("audio") or f["audio"])
                want[kind] = (p, (f.get("post") or {}).get("audio_sha256") or f["audio_sha256"])
                break
    if frame_dir:
        d, shas = Path(frame_dir), {}
        for kind in cli.FRAME_UNITS:
            p = d / f"{kind}.wav"
            if not p.is_file():
                raise cli.Stop(f"{CMD}: --frame-dir {d} has no {kind}.wav",
                               f"Pass --frame-dir <dir> holding {', '.join(k + '.wav' for k in cli.FRAME_UNITS)}")
            shas[kind] = cli.sha256_file(p)
            if kind in want and want[kind][1] != shas[kind]:
                raise cli.Stop(f"{CMD}: {p} is not the {kind} frame of the narration (sha256 {shas[kind][:12]}, the "
                               f"job's is {want[kind][1][:12]}): the spoken frames are takes of the one narration",
                               "Drop --frame-dir to use the job's own frames")
        return d, shas, None
    missing = [k for k in cli.FRAME_UNITS if k not in want]
    if missing:
        raise cli.Stop(f"{CMD}: the narration has no spoken {', '.join(missing)} frame (a v2 take manifest's "
                       "`frames`)", "Pass --frame-dir <dir> with title.wav, author.wav and closing.wav, narrated in "
                       "the book's voice, or generate the frames with the narration (eav split-takes --author --closing)")
    for kind, (p, sha) in want.items():
        if not p.is_file() or cli.sha256_file(p) != sha:
            raise cli.Stop(f"{CMD}: the {kind} frame {p} is missing or changed since import",
                           "Re-import the narration (import-take --manifest)")
    tmp = Path(tempfile.mkdtemp(prefix="eav-frames-"))
    for kind, (p, _) in want.items():
        shutil.copyfile(p, tmp / f"{kind}.wav")   # the bytes as imported (any container: ffmpeg reads by content)
    return tmp, {k: want[k][1] for k in cli.FRAME_UNITS}, tmp


def _scores(cli, rec, src, args) -> dict:
    """None without --score-dir/--score-route, else {"route", "score_sha256": {unit_id: sha256}} of the chapter beds."""
    if not (args.score_dir or args.score_route):
        return None
    if not (args.score_dir and args.score_route):
        raise cli.Stop(f"{CMD}: a score bed needs both --score-dir <dir> (<unit_id>.wav per chapter) and "
                       "--score-route vcsl|ace-step:<music job id>", "Pass both, or neither for no score")
    route = cli._score_route(rec, args.score_route)
    missing = [u["unit_id"] for u in src["units"] if not (Path(args.score_dir) / f"{u['unit_id']}.wav").is_file()]
    if missing:
        raise cli.Stop(f"{CMD}: no chapter score for unit(s) {', '.join(missing)} in {args.score_dir}",
                       "Add <unit_id>.wav for every chapter, or build without a score bed")
    return {"route": route, "score_sha256": {u["unit_id"]: cli.sha256_file(Path(args.score_dir) / f"{u['unit_id']}.wav")
                                             for u in src["units"]}}


def _concat(cli, mp3s: list, out: Path) -> str:
    """The review mix: the chapter MP3s joined without re-encoding (the same bytes the bundle carries), one disclosure
    tag, bit-exact so the same chapters always give the same file. Returns its sha256."""
    with tempfile.TemporaryDirectory() as td:
        lst = Path(td) / "list.txt"
        lst.write_text("".join("file '" + str(Path(p).resolve()).replace("'", "'\\''") + "'\n" for p in mp3s),
                       encoding="utf-8")
        cli._ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-map_metadata", "-1", "-fflags", "+bitexact",
                "-flags:a", "+bitexact", *cli.film.disclosure_metadata(), out)
    return cli.sha256_file(out)


def _review_hash(cli, bundle: Path) -> str:
    with tempfile.TemporaryDirectory() as td:
        return _concat(cli, sorted(bundle.glob("unit-*.mp3")), Path(td) / REVIEW_MIX)


def voicecheck_flags(cli, rec, groups) -> list:
    """The voicecheck flags (takes[].voicecheck.flags, ElevenLabs engine) of the takes and frames the jobs use now, for
    the owner's listen: [{take_id, scene, code, t_s, value, unit_key, offset_s}] ({take_id, frame, code, t_s, value} for a
    spoken frame). t_s is seconds into the take; unit_key and offset_s place it in the voice unit it falls in (the
    take's cut points are in its boundaries)."""
    from eav import jobunits
    out = []
    for job, _ in groups:
        for tid, t in jobunits.takes_in_use(cli._take_manifests(rec, job)).items():
            for f in (t.get("voicecheck") or {}).get("flags") or []:
                row = {"take_id": tid, "code": f["code"], "t_s": f["t_s"], "value": f["value"]}
                if t.get("frame"):
                    out.append({"take_id": tid, "frame": t["frame"], **row})
                    continue
                cuts = [b["at_s"] for b in t.get("boundaries") or []]
                i = sum(1 for c in cuts if c <= f["t_s"])
                spans = t.get("spans") or []
                if spans:
                    row.update(scene=t.get("scene"), unit_key=spans[min(i, len(spans) - 1)]["unit_key"],
                               offset_s=round(f["t_s"] - (cuts[i - 1] if i else 0.0), 3))
                out.append(row)
    return sorted(out, key=lambda r: (r["take_id"], r["t_s"], r["code"]))


def _write_review(cli, rec, bundle: Path, out: Path, info: dict) -> str:
    """review-mix.mp3, review-mix.sha256 and review.json in `out`; returns the mix's sha256."""
    mp3s = sorted(bundle.glob("unit-*.mp3"))
    sha = _concat(cli, mp3s, out / REVIEW_MIX)
    (out / REVIEW_SHA).write_text(f"{sha}  {REVIEW_MIX}\n", encoding="utf-8")
    chapters, t = [], 0.0
    for p, u in zip(mp3s, info["units"]):
        d = cli.film._duration(p)
        chapters.append({"unit_id": u["unit_id"], "start_s": round(t, 3), "end_s": round(t + d, 3)})
        t += d
    start = {c["unit_id"]: c["start_s"] for c in chapters}
    times = {(x["unit_id"], x["unit_key"]): x for x in info["unit_times"]}
    flagged = []
    for f in info["flagged"]:
        hit = [x for (uid, k), x in times.items() if k == f["unit_key"]]
        flagged.append({"unit_key": f["unit_key"], "categories": sorted({x.get("category") for x in f.get("flags") or []}),
                        **({"start_s": round(start[hit[0]["unit_id"]] + hit[0]["start_s"], 3),
                            "end_s": round(start[hit[0]["unit_id"]] + hit[0]["end_s"], 3)} if hit else {})})
    vflags = []
    for f in info.get("voicecheck_flags") or []:
        row = {k: v for k, v in f.items() if k != "offset_s"}
        hit = [x for (uid, k), x in times.items() if k == f.get("unit_key")]
        if hit:   # its place in the review mix: the chapter's start + the unit's start + the offset into the unit
            base = start[hit[0]["unit_id"]]
            row["start_s"] = round(min(base + hit[0]["start_s"] + f["offset_s"], base + hit[0]["end_s"]), 3)
        vflags.append(row)
    doc = {"schema": REVIEW_SCHEMA, "mix": REVIEW_MIX, "file_sha256": sha, "duration_s": round(t, 3),
           "edition_slug": rec.data["title_slug"], "jobs": info["jobs"], "score_bed": info["score_bed"],
           "bed_throughout": info["score_bed"] is not None, "frames": info["frames"], "chapters": chapters,
           "flagged": flagged, "voicecheck_flags": vflags,
           "listen": "an independent review accepts this file by this hash (subject narration_review_mix; the v2 "
                     "approval names it as review_mix_sha256); no person is asked to listen"}
    cli._write_json(out / REVIEW_JSON, doc)
    return sha


def _recorded_acceptances(rec, job_id: str) -> list:
    """The owner's recorded quality/accepted events of a narration job (details, oldest first): read only, the event
    cli._quality_gate writes for --accept-score. Never written here."""
    return [e["detail"] for e in rec.data["events"] if e["stage"] == "quality" and e["result"] == "accepted"
            and e["detail"].get("job_id") == job_id and e["detail"].get("score") is not None
            and e["detail"].get("takes_set_sha256")]


def cmd(args) -> None:
    from eav import cli  # lazy: cli imports nothing from here
    rec = cli._record(args.root)
    plan, src = cli._plan(rec), cli._json(rec.root / "source.json")
    lang = plan["language"]
    bundle = Path(args.out)
    review = bool(getattr(args, "review", False))
    if bundle.exists() and any(bundle.iterdir()):
        raise cli.Stop(f"{bundle} is not empty", "Pass a new --out directory")
    doc = _read_approval(rec)
    v2 = review or (doc or {}).get("schema") == APPROVAL_SCHEMA_V2
    cmd_name = CMD + (" --review" if review else "")
    given = getattr(args, "accept_score", None)
    if given is not None and not review:   # --review: the owner's full listen IS the listen --accept-score records
        raise cli.Stop(f"{cmd_name}: no accepted score on this path: the owner approved takes that pass the gate",
                       f"Drop --accept-score and rerun {CMD}")
    if not v2 and (getattr(args, "score_dir", None) or getattr(args, "score_route", None)):
        raise cli.Stop("narration-only takes no score bed and no accepted score: the owner approved "
                       "takes that pass the gate (a score bed needs the owner's v2 approval: "
                       f"{APPROVAL_SCHEMA_V2}, or --review)",
                       f"Drop --score-dir, --score-route and --accept-score and rerun {CMD}")
    if v2 and getattr(args, "profile", "audiobook") != "audiobook":
        raise cli.Stop(f"{cmd_name}: the v2 approval is for the audiobook profile (Listen), not --profile "
                       f"{args.profile}", "Drop --profile or pass --profile audiobook")
    scene_film = {}
    for i, f in enumerate(plan["plan"]["films"], 1):
        for sc in f["scenes"]:
            scene_film[sc["scene_id"]] = (i, sc)
    groups, all_units, current, results, accepted_jobs = [], [], {}, [], {}
    r = f"--root {rec.root}"
    for i, f in enumerate(plan["plan"]["films"], 1):
        job = cli._latest_job(rec, "narration", cli._film_target(i))
        if not job:
            raise cli.Stop(f"{cmd_name}: {cli._film_target(i)} has no imported narration",
                           cli.next_action(rec.root))
        style = job.get("style")  # the audiovisual lane's voice_units takes the job's voice style
        units = [u for sc in f["scenes"]
                 for u in cli.voice_units(sc, {"description": ""}, None, lang,
                                          *([style] if style is not None else []))]
        all_units += units
        groups.append((job, units))
        st = cli._quality_state(rec, job, actual=True)
        if st is None:
            raise cli.Stop(f"{cmd_name}: narration-only needs a narration quality score: {job['job_id']} is "
                           "not a gated narration (no gate to hold the takes to)",
                           f"{cli.PROG} bundle-audio {r} with the films and qc, or voice the title with "
                           "the expressive layer or as ElevenLabs takes (import-take --manifest)")
        owner_accepted = _recorded_acceptances(rec, job["job_id"])   # read only: the owner's --accept-score events
        if not st["fresh"]:
            raise cli.Stop(f"{cmd_name}: narration {job['job_id']} has "
                           + ("no quality score" if not st["event"] else
                              f"a quality score ({st['score']:.1f}) of other takes than the current ones")
                           + f" (gate ≥ {cli.quality.QUALITY_MIN:g})"
                           + ("; takes_set_sha256 changed since the owner's acceptance (score "
                              f"{owner_accepted[-1]['score']:.1f} of takes {owner_accepted[-1]['takes_set_sha256'][:12]}, "
                              f"now {st['digest'][:12]}): the acceptance does not carry over"
                              if owner_accepted and not st["accepted"] and not st["passed"] else ""),
                           cli._score_hint(job, r))
        cli._voicecheck_refusal(cmd_name, job, st, r)
        if review and given is not None:
            # the owner's --accept-score on the review mix: the one gate and event of film/bundle-audio (cli._quality_gate);
            # it still needs every line to redo voiced again (a capped line is a `listen` line, which the listen covers)
            if not st["passed"] and any(f["action"] == "redo" for f in st["result"]["flagged"]):
                raise cli.Stop(f"QC failure: {cmd_name}: narration quality {st['score']:.1f}/100 of {job['job_id']} "
                               f"is below {cli.quality.QUALITY_MIN:g} and still has lines to redo: voice them again "
                               "before --accept-score (it accepts what the owner listens to)",
                               cli._score_hint(job, r), code=5)
            cli._quality_gate(rec, job, args, cmd_name)   # raises as the normal path does; records the acceptance
        elif not st["passed"] and st["accepted"]:
            # the owner's recorded acceptance of exactly these takes at exactly this score (cli._quality_gate's event)
            print(f"{cmd_name}: quality {st['score']:.1f}/100 below {cli.quality.QUALITY_MIN:g} of {job['job_id']} "
                  "accepted by the owner (--accept-score, recorded for these takes and this score).")
            accepted_jobs[job["job_id"]] = True
        elif not st["passed"]:
            if owner_accepted:
                raise cli.Stop(f"QC failure: {cmd_name}: narration quality score {st['score']:.1f} differs from the "
                               f"owner's accepted {owner_accepted[-1]['score']:.1f} of {job['job_id']} (same takes); "
                               "the owner's acceptance is of that exact score, so it does not carry over",
                               cli._score_hint(job, r), code=5)
            raise cli.Stop(f"QC failure: {cmd_name}: narration quality {st['score']:.1f}/100 of {job['job_id']} "
                           f"is below {cli.quality.QUALITY_MIN:g}; "
                           + (f"the owner's listen to the --review mix can go ahead with --accept-score {st['score']:.1f}"
                              if review else "no --accept-score on this path"),
                           cli._score_hint(job, r), code=5)
        results.append(st["result"])
        current[job["job_id"]] = {"job_id": job["job_id"], "takes_set_sha256": st["digest"],
                                  "score": st["score"]}
    want = staged = None
    try:
        if v2:
            engines = {cli._engine(j) for j, _ in groups}
            if engines != {"elevenlabs"}:
                raise cli.Stop(f"{cmd_name}: the v2 approval and --review are for ElevenLabs narration; the "
                               f"narration here is {', '.join(sorted(engines))} (a Parler title keeps its v1 "
                               "approval)", "")
            frame_dir, frames, staged = _frames(cli, rec, groups, getattr(args, "frame_dir", None))
            events = {e["detail"]["job_id"]: e["detail"] for e in rec.data["events"]
                      if e["stage"] == "cli" and e["result"] == "job_target"}
            want = {"engine": "elevenlabs", "score_bed": _scores(cli, rec, src, args), "frames": frames,
                    "review_sha256": None,   # known only after the build: checked by the after_chapters hook
                    "voices": events.get(groups[0][0]["job_id"], {}).get("voices") if len(groups) == 1 else None}
        else:
            others = sorted({cli._engine(j) for j, _ in groups} - {"parler"})
            if others:   # a v1 approval has no full-listen record and no review-mix hash (design §10)
                raise cli.Stop(f"{cmd_name}: the narration here is {', '.join(others)}; a v1 approval never releases "
                               "it (it records no full listen and no review-mix hash)",
                               f"The owner's v2 approval ({APPROVAL_SCHEMA_V2}, owner_listen.listened_in_full true, "
                               f"file_sha256 of the {CMD} --review mix) in {APPROVAL_REL}; never written for the owner")
        approval, approval_sha = (None, None) if review else _check_approval(cli, rec, current, want)
        args.qc_accepted = cli._accept_qc(args, all_units)
        score_truncated = _score_truncated(results)
        args.suspect_truncated = cli._truncation_gate(
            rec, groups, _score_truncation_gate(cli, rec, groups, score_truncated, args.qc_accepted, cmd_name),
            cmd_name)
        jobs = [current[j] for j in sorted(current)]
        args.quality = {j: {"score": c["score"], "takes_set_sha256": c["takes_set_sha256"],
                                "accepted": bool(accepted_jobs.get(j))}
                        for j, c in current.items()}
        if v2:
            _build_v2(cli, rec, plan, src, lang, bundle, scene_film, args, jobs, want, frame_dir, approval,
                      approval_sha, review, score_truncated, results, voicecheck_flags(cli, rec, groups))
        else:
            _build_v1(cli, rec, plan, src, lang, bundle, scene_film, args, jobs, approval, approval_sha,
                      score_truncated)
    finally:
        if staged:
            shutil.rmtree(staged, ignore_errors=True)


def narration_ref(jobs) -> dict:
    """The evidence draft's "narration" key: the approved job and the digest of its takes (a list and a map by job when
    the title has several). bundle-film writes the same two keys from the scene-voice manifests."""
    if len(jobs) == 1:
        return {"job_id": jobs[0]["job_id"], "takes_set_sha256": jobs[0]["takes_set_sha256"]}
    return {"job_id": [j["job_id"] for j in jobs], "takes_set_sha256": {j["job_id"]: j["takes_set_sha256"] for j in jobs}}


def check_narration(cli, rec, jobs) -> None:
    """Refuse, before anything is written, an evidence draft whose "narration" (from bundle-film) names other takes
    than the approved ones: the draft would silently change what its clearance is about."""
    path = rec.root / "maison" / cli.EVIDENCE_DRAFT
    old = (cli._json(path) if path.is_file() else {}).get("narration")
    new = narration_ref(jobs)
    if old is None or all(old.get(k) == new[k] for k in new):
        return
    raise cli.Stop(f"{CMD}: the evidence draft {path} already names narration job {old.get('job_id')} (takes "
                   f"{str(old.get('takes_set_sha256'))[:12]}), but the approved narration is {new['job_id']} "
                   f"(takes {str(new['takes_set_sha256'])[:12]}): not overwriting it",
                   f"Rebuild bundle-film from the approved narration, or move the draft aside ({path}) and rerun")


def _clean(bundle: Path, created: bool) -> None:
    """The bundle was empty: leave nothing half-written behind."""
    if created:
        shutil.rmtree(bundle, ignore_errors=True)
    elif bundle.is_dir():
        for child in bundle.iterdir():
            shutil.rmtree(child) if child.is_dir() else child.unlink()


def _build_v1(cli, rec, plan, src, lang, bundle, scene_film, args, jobs, approval, approval_sha, score_truncated):
    args.dry = True
    args.score_dir = args.score_route = None
    args.profile = "film"  # the audiovisual lane's bundle-audio --profile: the film-level master
    args.frame_dir = None
    check_narration(cli, rec, jobs)
    created = not bundle.exists()
    try:
        cli._write_audio_bundle(rec, plan, src, lang, bundle, scene_film, args)
        draft_path = rec.root / "maison" / cli.EVIDENCE_DRAFT
        draft = cli._json(draft_path)
        draft["narration_only_release"] = {
            "approval_file": APPROVAL_REL, "approval_sha256": approval_sha, "jobs": jobs,
            "films_required": False, "score_bed": None,
            "decision": approval["release_decision"]["quote"]}
        draft["narration"] = narration_ref(jobs)
        cli._write_json(draft_path, draft)
        rec.add_artifact("evidence_draft", draft_path, {"bundle": str(bundle),
                                                        "audio_sha256": draft["audio_sha256"],
                                                        "narration_only": True})
        rec.event("bundle_audio", "narration_only", {
            "bundle": str(bundle), "audio_sha256": draft["audio_sha256"],
            "timing_json_sha256": draft["timing_json_sha256"], "approval_sha256": approval_sha,
            "jobs": jobs, "suspect_truncated": args.suspect_truncated, "score_truncated": score_truncated,
            "qc_accepted": sorted(args.qc_accepted)})
    except BaseException:
        _clean(bundle, created)
        raise
    print(f"Narration-only release (owner approval {APPROVAL_REL}, sha256 {approval_sha[:12]}): no films, "
          f"no score bed; takes {', '.join(c['job_id'] + ' ' + c['takes_set_sha256'][:12] for c in jobs)} "
          "recorded in the evidence draft (narration_only_release).")


def _build_v2(cli, rec, plan, src, lang, bundle, scene_film, args, jobs, want, frame_dir, approval, approval_sha,
              review, score_truncated, results, vflags=()):
    """The audiobook profile of an ElevenLabs title, before its film: the job's spoken frames, a quiet bed throughout
    when the approval names a score. --review stops after the chapters and writes the review mix to --out."""
    bed = want["score_bed"]
    args.profile, args.frame_dir = "audiobook", str(frame_dir)
    args.dry = bed is None
    args.score_dir = args.score_dir if bed else None
    args.score_route = bed["route"] if bed else None
    args.bed_throughout = bed is not None
    flagged = [f for res in results for f in (res or {}).get("flagged") or []]
    if review:
        args.unit_times = []
        out, work = bundle, Path(tempfile.mkdtemp(prefix="eav-review-"))
        info = {"units": src["units"], "unit_times": args.unit_times, "flagged": flagged, "jobs": jobs,
                "score_bed": bed, "frames": want["frames"], "voicecheck_flags": vflags}
        shas = []

        def stop(b):   # the chapters are built: join them into the review mix and write nothing else
            out.mkdir(parents=True, exist_ok=True)
            shas.append(_write_review(cli, rec, b, out, info))
            return True
        args.after_chapters = stop
        try:
            cli._write_audio_bundle(rec, plan, src, lang, work, scene_film, args)
        except BaseException:
            _clean(out, not out.exists() or not any(out.iterdir()))
            raise
        finally:
            shutil.rmtree(work, ignore_errors=True)
        print(f"Review mix {out / REVIEW_MIX} ({len(src['units'])} chapter(s), sha256 {shas[0]}) and {REVIEW_JSON}: "
              "an independent review accepts it by that hash, and the v2 approval names it as review_mix_sha256. "
              "No bundle and no evidence draft were written.")
        return

    ol = approval.get("owner_listen")
    heard = ol["file_sha256"] if ol else approval["review_mix_sha256"]
    listened = {"owner_listen": ol} if ol else {"independent_review": {
        "review_mix_sha256": heard, **indreview.find(rec.root, "narration_review_mix", heard,
                                                     cli._narration_language(rec.root))[0]}}

    def same_mix(b):   # the bundle's chapters must be, joined, the very file the owner heard in full
        got = _review_hash(cli, b)
        if got != heard:
            raise cli.Stop(f"{CMD}: the bundle's audio (review mix sha256 {got}) is not "
                           + ("the mix the owner heard in full " if ol else "the reviewed mix ")
                           + f"({heard}): other takes, score, frames or mix than the review",
                           f"Rebuild the review ({cli.PROG} bundle-audio --root {rec.root} --out <dir> --review ...) "
                           + ("and have the owner listen to it in full again" if ol else "and have it reviewed again"))
        return False
    args.after_chapters = same_mix
    check_narration(cli, rec, jobs)
    created = not bundle.exists()
    try:
        cli._write_audio_bundle(rec, plan, src, lang, bundle, scene_film, args)
        draft_path = rec.root / "maison" / cli.EVIDENCE_DRAFT
        draft = cli._json(draft_path)
        events = {e["detail"]["job_id"]: e["detail"] for e in rec.data["events"]
                  if e["stage"] == "cli" and e["result"] == "job_target"}
        ev = [events[j["job_id"]] for j in jobs]
        models = sorted({d["model"] for d in ev})
        draft["narration_only_release"] = {
            "approval_file": APPROVAL_REL, "approval_sha256": approval_sha, "approval_schema": APPROVAL_SCHEMA_V2,
            "jobs": jobs, "films_required": False,
            "score_bed": None if bed is None else {**bed, "throughout": True},
            "frames_sha256": want["frames"], **listened,
            "decision": approval["release_decision"]["quote"]}
        draft["narration"] = {
            "engine": "elevenlabs", "model": models[0] if len(models) == 1 else models,
            **narration_ref(jobs),
            "voices": approval["voices"], "credits": sum(d.get("credits") or 0 for d in ev),
            "approval_sha256": approval_sha}
        cli._write_json(draft_path, draft)
        rec.add_artifact("evidence_draft", draft_path, {"bundle": str(bundle),
                                                        "audio_sha256": draft["audio_sha256"],
                                                        "narration_only": True})
        rec.event("bundle_audio", "narration_only", {
            "bundle": str(bundle), "audio_sha256": draft["audio_sha256"],
            "timing_json_sha256": draft["timing_json_sha256"], "approval_sha256": approval_sha,
            "approval_schema": APPROVAL_SCHEMA_V2, "review_sha256": heard, "jobs": jobs,
            "score_bed": None if bed is None else {"route": bed["route"]}, "frames_sha256": want["frames"],
            "suspect_truncated": args.suspect_truncated, "score_truncated": score_truncated,
            "qc_accepted": sorted(args.qc_accepted)})
    except BaseException:
        _clean(bundle, created)
        raise
    print(f"Narration-only release, before the film (owner approval {APPROVAL_REL} v2, sha256 "
          f"{approval_sha[:12]}; " + ("the owner heard this mix in full" if ol else "an independent review accepted this mix")
          + f", review {heard[:12]}): "
          + (f"score bed {bed['route']} throughout" if bed else "no score bed")
          + f"; takes {', '.join(c['job_id'] + ' ' + c['takes_set_sha256'][:12] for c in jobs)} recorded in the "
          "evidence draft (narration_only_release, narration).")
