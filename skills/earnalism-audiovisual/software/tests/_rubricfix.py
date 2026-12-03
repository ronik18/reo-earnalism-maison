"""Fixture records for the rubric tests (P5 Tasks 3 and 4): one small finished film in a temp root, built from the
records and report files the real commands write (shot score files, a film artifact and its film-score event, a qc
report), never from a medium. The pass, weak and notrun variants are built here from data; nothing is rendered."""
import contextlib
import hashlib
import json
import subprocess
from pathlib import Path
from unittest import mock

from eav import cli, film, makestate, rubric, shotscore
from eav.record import Record

TARGET = "film-01"
SCENES = ("s1", "s2")
JOB = "narration-film-01"
DIGEST = "d" * 64


def shot(key, total, kind="stills", motion="pass", status="pass", hook=True):
    sid, _, n = key.rpartition("-")
    comps = {"anatomy": {"checks": {"motion": {"state": motion}}}} if kind == "film_clips" else {}
    return {"key": key, "kind": kind, "job_id": f"{kind}-1", "total": total, "status": status, "verdict": "pass",
            "components": comps, "scene": sid, "shot": int(n), "hook": hook and n == "1"}


GOOD_SCORES = {"s1-1": 92.0, "s1-2": 88.0, "s2-1": 90.0, "s2-2": 86.0}
GOOD_SPANS = [("s1", 1, "push", 4.0, 8.0), ("s1", 2, "push", 8.0, 12.0), ("s2", 1, "push", 12.0, 16.5),
              ("s2", 2, "wan", 16.5, 20.0)]


def spans(rows=GOOD_SPANS):
    return [{"scene_id": s, "n": n, "motion": m, "start": a, "end": b, **({"key": f"{s}-{n}"} if m != "wan" else {})}
            for s, n, m, a, b in rows]


def margin(music=17.0, residual=True, scenes=SCENES):
    return {s: {"music_db": music, "residual_db": 20.0, "music_ok": True, "residual_ok": residual} for s in scenes}


GOOD_VTT = ("WEBVTT\n\n00:00:04.000 --> 00:00:07.000\nA quiet garden wakes.\n\n"
            "00:00:08.000 --> 00:00:11.500\nThe children come back to it.\n\n"
            "00:00:12.000 --> 00:00:15.000\nSpring is slow to arrive.\n")
FAST_VTT = GOOD_VTT + "\n00:00:16.000 --> 00:00:17.000\n" + "x" * 40 + "\n"      # 40 characters in one second
BIBLE = {"period_and_place": "a walled garden of old stone", "clean_frame": "no wires"}
BAD_BIBLE = {"period_and_place": "a lane lit by a gas lamp", "clean_frame": "no wires"}


def tiny_mp4(path, disclosed=True):
    """A one-second mp4 (ffmpeg, a black frame and silence), with the AI disclosure in its metadata or without."""
    meta = [] if not disclosed else film.disclosure_metadata()
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=1", "-f", "lavfi", "-i",
                    "anullsrc=r=16000:cl=mono", "-t", "1", "-c:v", "libx264", "-c:a", "aac", *meta, str(path)], check=True)


def episode_score(totals=(90.0, 88.0)):
    eps = [{"n": i + 1, "total": t} for i, t in enumerate(totals)]
    return {"schema": "earnalism.audiovisual-episode-score.v1", "episodes": eps,
            "score": min(totals), "worst_episode": 1}


def build(root, *, scores=None, lufs=-16.0, true_peak=-3.0, film_score=88.0, span_rows=None, qc=True,
          translation=False, language="en", motion_wan="pass", margin_db=17.0, extra_meta=None, mp4="fake",
          vtt=GOOD_VTT, sync_off=0, cards=True, episodes_doc="good", recap_s=12.0, stems=True, bible=None,
          overrides=None, series=False, hook=True, derived_from=None) -> Record:
    """A root holding the plan, the shot scores, the assembled film, its film-score event, a qc report, its captions,
    cards, cue mixes with licensed stems and its episode score and cue list (each switched off or bent by an option)."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    src = {"language": language, **({"ai_translation": True} if translation else {}),
           **({"adapter": {"id": "series", "input_path": str(root / "outline.md"), "input_sha256": "5" * 64}} if series else {}),
           **({"derived_from": {"root": derived_from}} if derived_from else {})}
    rec = Record.create(root, "stub", src)
    (root / "plan.json").write_text(json.dumps(
        {"language": language, "plan": {"films": [{"scenes": [{"scene_id": s} for s in SCENES]}]}}), encoding="utf-8")
    scores = GOOD_SCORES if scores is None else scores
    by_scene = {}
    for key, total in scores.items():
        kind = "film_clips" if key == "s2-2" else "stills"
        by_scene.setdefault(key.rpartition("-")[0], {})[key] = shot(key, total, kind, motion_wan, hook=hook)
    for sid in SCENES:
        if sid in by_scene:
            shotscore.write_scene(root, sid, by_scene[sid], 1)
    folder = root / "film" / TARGET
    folder.mkdir(parents=True)
    path = folder / f"{TARGET}.mp4"
    if mp4 == "fake":
        path.write_bytes(b"finished film bytes")
    else:
        tiny_mp4(path, disclosed=mp4 == "meta")
    meta = {"target": TARGET, "mode": "shots", "lufs": lufs, "true_peak": true_peak, "scenes": list(SCENES),
            "shot_spans": spans(span_rows or GOOD_SPANS), **(extra_meta or {})}
    if translation and cards:
        (folder / "cards").mkdir()
        c = folder / "cards" / "cards.json"
        doc = {"title": "T"} if cards == "nolabel" else {"title": "T", "label": film.label_line(makestate.AI_LABEL, language)}
        c.write_text(json.dumps(doc), encoding="utf-8")
        meta["cards_sha256"] = hashlib.sha256(c.read_bytes()).hexdigest()
    if vtt is not None:
        (folder / f"{TARGET}.vtt").write_text(vtt, encoding="utf-8")
    art = rec.add_artifact("film", path, meta)
    (root / "quality").mkdir(exist_ok=True)
    if film_score is not None:
        (root / "quality" / f"{TARGET}.json").write_text(json.dumps({"checks": {"sync": {"cues": {
            "loss": 0.0 if not sync_off else 0.5, "value": {"cues": 4, "units": 4, "off": sync_off}}}}}), encoding="utf-8")
        rec.event("quality", "film_scored", {
            "target": TARGET, "score": film_score, "categories": {"picture": 21.5}, "film_sha256": art["sha256"],
            "path": f"quality/{TARGET}.json", "json_sha256": "c" * 64, "passed": film_score >= 80.0})
    if qc:
        (root / "qc").mkdir(exist_ok=True)
        (root / "qc" / "report.json").write_text(json.dumps({"items": {TARGET: {
            "sha256": art["sha256"], "lufs": lufs, "true_peak": true_peak,
            "gates": {"margin": margin(margin_db)}, "not_run": {}}}}), encoding="utf-8")
    if episodes_doc:
        doc = episode_score(*(() if episodes_doc == "good" else ((60.0, 88.0),)))
        (folder / "episodes.plan.json").write_text(json.dumps({"episodes": [
            {"n": 1, "scenes": ["s1"]}, {"n": 2, "scenes": ["s2"]}]}), encoding="utf-8")
        sf = root / "quality" / "episodes-01.json"
        sf.write_text(json.dumps(doc), encoding="utf-8")
        rec.event("episodes", "scored", {"target": TARGET, "film": 1, "score": doc["score"], "passed": doc["score"] >= 80,
                                         "path": "quality/episodes-01.json", "mp4_sha256": art["sha256"],
                                         "json_sha256": hashlib.sha256(sf.read_bytes()).hexdigest()})
        recap = None if recap_s is None else {"start_ms": 20000, "end_ms": 20000 + int(recap_s * 1000)}
        (folder / "film.episodes.json").write_text(json.dumps({"mp4_sha256": art["sha256"], "episodes": [
            {"n": 1, "recap": None, "start_ms": 0, "end_ms": 200000},
            {"n": 2, "recap": recap, "start_ms": 200000, "end_ms": 400000}]}), encoding="utf-8")
    if stems:
        (folder / "audio").mkdir()
        for sid in SCENES:
            job = f"music-{sid}"
            sdir = root / "music" / job
            sdir.mkdir(parents=True)
            (sdir / f"{sid}-drone.wav").write_bytes(b"stem")
            rows = {f"{sid}-drone.wav": {"title": "Drone", "licence": "CC0-1.0", "author": "A"}}
            (sdir / "licences.json").write_text(json.dumps({} if stems == "unlicensed" else rows), encoding="utf-8")
            (folder / "audio" / f"{sid}.mix.json").write_text(json.dumps({
                "scene": sid, "stems_job": job, "fx": {"ambience": [{"path": "/x/rain.wav", "licence": {"basis": "cc0"}}],
                                                      "foley": []}}), encoding="utf-8")
    if bible is not None:
        (root / "specs").mkdir(exist_ok=True)
        (root / "specs" / "world-bible.json").write_text(json.dumps(bible), encoding="utf-8")
    if overrides:
        (root / "picks").mkdir(exist_ok=True)
        (root / "picks" / "gate-overrides.json").write_text(json.dumps(overrides), encoding="utf-8")
    return rec


def reload(root) -> Record:
    return Record.load(root)


def narr_state(score=92.0, takes=3, words_not_run=(), failed=(), fresh=True):
    ev = {"job_id": JOB, "score": score, "path": f"quality/{JOB}.json", "json_sha256": "e" * 64,
          "takes_set_sha256": DIGEST}
    return {"event": ev, "digest": DIGEST, "fresh": fresh, "score": score, "result": None, "accepted": False,
            "passed": False, "voicecheck": {"takes": takes, "failed": [{"take_id": t, "failures": ["words"]} for t in failed],
                                            "ran": ["words"], "words_not_run": list(words_not_run)}}


@contextlib.contextmanager
def narration(state=None, job=True):
    """The narration job and its quality state as the record's readers give them (the job files are not built here)."""
    with mock.patch.object(cli, "_latest_job", return_value=({"job_id": JOB, "kind": "narration", "target": TARGET}
                                                             if job else None)), \
            mock.patch.object(cli, "_quality_state", return_value=state if state is not None else narr_state()):
        yield


def accept_event(rec, score, job_id=JOB, digest=DIGEST):
    rec.event("quality", "accepted", {"job_id": job_id, "score": score, "takes_set_sha256": digest,
                                      "command": "film film-01", "by": cli.QUALITY_ACCEPT_BY})


def tree(root) -> dict:
    """{relative path: bytes} of every file under root (what a pure read must leave equal)."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(Path(root).rglob("*")) if p.is_file()}


def item(report, iid):
    return next(i for i in report["items"] if i["id"] == iid)


def evaluate(root, rec=None, narr=None, **kw):
    with narration(narr):
        return rubric.evaluate(root, TARGET, rec=rec or Record.load(root), **kw)
