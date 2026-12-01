"""bundle-audio --narration-only (owner decision 29 Nov 2026, docs/OWNER_TASKS.md: "Go with second").

The owner-approved narration of a title goes on Maison Listen without its films, qc or a score bed.
Only bundle-audio's film/qc precondition is waived, and only for the exact take set the owner
approved in <root>/maison/narration-only-approval.json. Everything else stays:

- the narration quality score gate (gated titles: Parler's expressive layer or ElevenLabs takes; a fresh score of
  at least 80 on the actual takes, and no ElevenLabs take whose voicecheck failed unaccepted); --accept-score is
  refused on this path;
- the approval names each current job id with the FULL takes_set_sha256 and the exact score, and
  the owner's record (recorded_in) holds a line with the job id and the digest's first 12 hex;
  any take change voids it;
- the suspect-truncation gate (--accept-qc only for units the owner heard);
- the score-truncation gate: a line the current score flags with category `truncation` (no speech, or
  a far-too-fast rate: words cut off) is refused (exit 5) unless the owner accepted exactly that unit
  with --accept-qc after listening;
- the exact-text check and the -16 LUFS / -1 dBTP master (`_write_audio_bundle`, as --dry).

`cli` is imported lazily: cli.py only dispatches here (one flag, one call)."""
import json
import shutil
from pathlib import Path

APPROVAL_FILE = "narration-only-approval.json"
APPROVAL_SCHEMA = "earnalism.narration-only-approval.v1"
APPROVAL_REL = f"maison/{APPROVAL_FILE}"
CMD = "bundle-audio --narration-only"


def _owner_record(root: Path, rel: str):
    """The file rel resolves to from the nearest ancestor of root (root itself first) holding it."""
    if not isinstance(rel, str) or not rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
        return None
    for anc in [root, *root.parents]:
        if (anc / rel).is_file():
            return anc / rel
    return None


def _check_approval(cli, rec, current: dict) -> tuple:
    """current: {job_id: {"job_id", "takes_set_sha256", "score"}} of the takes as they are now.
    Returns (approval document, its sha256); refuses (exit 2) unless it names exactly these takes."""
    path = rec.root / "maison" / APPROVAL_FILE
    expected = "; ".join(f"{j}: takes_set_sha256 {c['takes_set_sha256']}, score {c['score']:.1f}"
                         for j, c in current.items())
    fix = (f"The owner approves the exact current takes first: {APPROVAL_REL} (schema {APPROVAL_SCHEMA}, "
           f"edition_slug {rec.data['title_slug']}, jobs {expected}), recorded in the owner's record; "
           "never written for the owner")

    def refuse(why):
        raise cli.Stop(f"{CMD}: {APPROVAL_REL} {why}", fix)

    if not path.is_file():
        refuse("is missing")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        refuse(f"cannot be read ({e})")
    if not isinstance(doc, dict) or doc.get("schema") != APPROVAL_SCHEMA:
        refuse(f"has schema {doc.get('schema') if isinstance(doc, dict) else None!r}, expected {APPROVAL_SCHEMA}")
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
    for part in ("narration_approval", "release_decision"):
        block = doc.get(part)
        rel = block.get("recorded_in") if isinstance(block, dict) else None
        if not isinstance(block, dict) or not block.get("quote"):
            refuse(f"has no {part} quote")
        owner = _owner_record(rec.root, rel)
        if owner is None:
            refuse(f"{part}.recorded_in {rel!r} is not a file above {rec.root}")
        lines = owner.read_text(encoding="utf-8").splitlines()
        for jid, c in current.items():
            if not any(jid in ln and c["takes_set_sha256"][:12] in ln for ln in lines):
                refuse(f"{part}: {rel} ({owner}) has no line naming {jid} with takes "
                       f"{c['takes_set_sha256'][:12]}")
    return doc, cli.sha256_file(path)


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


def cmd(args) -> None:
    from eav import cli  # lazy: cli imports nothing from here
    rec = cli._record(args.root)
    plan, src = cli._plan(rec), cli._json(rec.root / "source.json")
    lang = plan["language"]
    bundle = Path(args.out)
    if bundle.exists() and any(bundle.iterdir()):
        raise cli.Stop(f"{bundle} is not empty", "Pass a new --out directory")
    if (getattr(args, "score_dir", None) or getattr(args, "score_route", None)
            or getattr(args, "accept_score", None) is not None):
        raise cli.Stop("narration-only takes no score bed and no accepted score: the owner approved "
                       "takes that pass the gate",
                       f"Drop --score-dir, --score-route and --accept-score and rerun {CMD}")
    scene_film = {}
    for i, f in enumerate(plan["plan"]["films"], 1):
        for sc in f["scenes"]:
            scene_film[sc["scene_id"]] = (i, sc)
    groups, all_units, current, results = [], [], {}, []
    r = f"--root {rec.root}"
    for i, f in enumerate(plan["plan"]["films"], 1):
        job = cli._latest_job(rec, "narration", cli._film_target(i))
        if not job:
            raise cli.Stop(f"{CMD}: {cli._film_target(i)} has no imported narration",
                           cli.next_action(rec.root))
        style = job.get("style")  # the audiovisual lane's voice_units takes the job's voice style
        units = [u for sc in f["scenes"]
                 for u in cli.voice_units(sc, {"description": ""}, None, lang,
                                          *([style] if style is not None else []))]
        all_units += units
        groups.append((job, units))
        st = cli._quality_state(rec, job, actual=True)
        if st is None:
            raise cli.Stop(f"{CMD}: narration-only needs a narration quality score: {job['job_id']} is "
                           "not a gated narration (no gate to hold the takes to)",
                           f"{cli.PROG} bundle-audio {r} with the films and qc, or voice the title with "
                           "the expressive layer or as ElevenLabs takes (import-take --manifest)")
        if not st["fresh"]:
            raise cli.Stop(f"{CMD}: narration {job['job_id']} has "
                           + ("no quality score" if not st["event"] else
                              f"a quality score ({st['score']:.1f}) of other takes than the current ones")
                           + f" (gate ≥ {cli.quality.QUALITY_MIN:g})",
                           cli._score_hint(job, r))
        cli._voicecheck_refusal(CMD, job, st, r)
        if not st["passed"]:
            raise cli.Stop(f"QC failure: {CMD}: narration quality {st['score']:.1f}/100 of {job['job_id']} "
                           f"is below {cli.quality.QUALITY_MIN:g}; no --accept-score on this path",
                           cli._score_hint(job, r), code=5)
        results.append(st["result"])
        current[job["job_id"]] = {"job_id": job["job_id"], "takes_set_sha256": st["digest"],
                                  "score": st["score"]}
    approval, approval_sha = _check_approval(cli, rec, current)
    args.qc_accepted = cli._accept_qc(args, all_units)
    score_truncated = _score_truncated(results)
    args.suspect_truncated = cli._truncation_gate(
        rec, groups, _score_truncation_gate(cli, rec, groups, score_truncated, args.qc_accepted), CMD)
    args.dry = True
    args.score_dir = args.score_route = None
    args.profile = "film"  # the audiovisual lane's bundle-audio --profile: the film-level master
    args.frame_dir = None
    args.quality = {j: {"score": c["score"], "takes_set_sha256": c["takes_set_sha256"], "accepted": False}
                    for j, c in current.items()}
    jobs = [current[j] for j in sorted(current)]
    created = not bundle.exists()
    try:
        cli._write_audio_bundle(rec, plan, src, lang, bundle, scene_film, args)
        draft_path = rec.root / "maison" / cli.EVIDENCE_DRAFT
        draft = cli._json(draft_path)
        draft["narration_only_release"] = {
            "approval_file": APPROVAL_REL, "approval_sha256": approval_sha, "jobs": jobs,
            "films_required": False, "score_bed": None,
            "decision": approval["release_decision"]["quote"]}
        cli._write_json(draft_path, draft)
        rec.add_artifact("evidence_draft", draft_path, {"bundle": str(bundle),
                                                        "audio_sha256": draft["audio_sha256"],
                                                        "narration_only": True})
        rec.event("bundle_audio", "narration_only", {
            "bundle": str(bundle), "audio_sha256": draft["audio_sha256"],
            "timing_json_sha256": draft["timing_json_sha256"], "approval_sha256": approval_sha,
            "jobs": jobs, "suspect_truncated": args.suspect_truncated, "score_truncated": score_truncated,
            "qc_accepted": sorted(args.qc_accepted)})
    except BaseException:  # the bundle was empty: leave nothing half-written behind
        if created:
            shutil.rmtree(bundle, ignore_errors=True)
        elif bundle.is_dir():
            for child in bundle.iterdir():
                shutil.rmtree(child) if child.is_dir() else child.unlink()
        raise
    print(f"Narration-only release (owner approval {APPROVAL_REL}, sha256 {approval_sha[:12]}): no films, "
          f"no score bed; takes {', '.join(c['job_id'] + ' ' + c['takes_set_sha256'][:12] for c in jobs)} "
          "recorded in the evidence draft (narration_only_release).")
