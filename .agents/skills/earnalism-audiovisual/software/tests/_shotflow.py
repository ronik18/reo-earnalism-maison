"""A title root for the shot score's flow tests: two scenes through an approved paper edit (shot 1 a static still, shot 2 a
Wan shot), the film-wide stills job built by the REAL `job --film-wide` and imported with small real images and their
gate.json files. Nothing is spent: the job is inert and the import is the record event."""
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from eav import adherence, cli
from tests.test_cli import run
from tests.test_orchestrate import RATES as BASE_RATES, Title

FILM_RATES = {"film_clips": {"clip_s_hd": 900, "clip_s_hd_a100": 215, "clip_s_sd": 435, "units_per_hour_l4": 2.4,
                             "units_per_hour_a100": 4.5, "decode_s": 300, "export_s": 60}}
SLUG = "the-garden"
STILLS, CLIPS = f"{SLUG}-stills-f01", f"{SLUG}-film-clips-f01"
GATE_OK = {"eyes": 0, "hands_detached": False, "anachronisms": [], "anchor_similarity": None, "pass": True,
           "needs_review": False, "notes": []}


def noise_png(path, seed, size=(1344, 768)):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    Image.fromarray(rng.integers(0, 255, (size[1], size[0], 3), dtype=np.uint8)).save(path)
    return path


def new_title(tmp_path) -> Title:
    t = Title(tmp_path, rates={**BASE_RATES, **FILM_RATES})
    (t.root / "specs").mkdir(exist_ok=True)
    for k, sid in enumerate(t.sids):
        for f in (t.voice, t.timing, t.paper_edit, t.approve):
            f(sid)
        (t.root / "specs" / f"{sid}.stills.json").write_text(json.dumps({"scene": sid, "items": [
            {"key": f"{sid}-1", "prompt": f"a quiet room {k}", "seed": 7 + k, "candidates": 1}]}), encoding="utf-8")
    return t


def build_stills(t, gate=None, import_it=True):
    """The film-wide stills job through the real command, then its images (one candidate per key) and gate.json."""
    code, out = run("job", "stills", "--root", t.root, "--film", 1, "--rates", t.rates, "--job-id", STILLS,
                    "--film-wide", "--candidates", 1)
    assert code == 0, out
    folder = t.root / "stills" / STILLS
    folder.mkdir(parents=True, exist_ok=True)
    for k, sid in enumerate(t.sids):
        noise_png(folder / f"{sid}-1--c1.png", seed=k + 1)
        g = gate(sid) if callable(gate) else (gate if gate is not None else GATE_OK)
        if g is not None:
            (folder / f"{sid}-1--c1.gate.json").write_text(json.dumps(g), encoding="utf-8")
    if import_it:
        t.imported(STILLS)
    return STILLS


def real_runner(argv):
    code, out = run(*argv)
    return code, out


def write_review(root, family, k=1, per_key=None, **common):
    """What root's session writes for batch `k` of `family`: one entry per request entry, hashes copied."""
    req = json.loads(adherence.request_path(root, family, k).read_text())
    entries = []
    for e in req["shots"]:
        base = {"key": e["key"], "take": e.get("take"), "media_sha256": e["media_sha256"],
                "plan_line_sha256": e["plan_line_sha256"], "adherence": "match", "notes": "", "period": "clean",
                "hands": "ok" if e.get("take") else None, "hook": False, **common}
        entries.append({**base, **(per_key or {}).get(e["key"], {})})
    doc = {"schema": adherence.REVIEW_SCHEMA, "job_id": family, "batch": k, "shots": entries,
           "reviewer": adherence.REVIEWER, "model": "claude-test", "at": "2026-12-02T08:00:00Z"}
    path = adherence.review_path(root, family, k)
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def tiny_clip(path, frames=12, colour="gray"):
    """A small real mp4 (24 fps) so the gates that decode a take have one."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=320x176:r=24:d={frames / 24}",
                    "-pix_fmt", "yuv420p", str(path)], check=True)
    return Path(path)
