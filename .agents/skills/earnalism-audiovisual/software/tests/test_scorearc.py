"""The score arc: one motif and prompt anchor for the film, episode-edge cues and an end sting, scored scenes
untouched. No network, no spend: rates, records and the root are tmp_path data."""
import ast
import copy
import json
import re
from pathlib import Path

import pytest

from eav import budget, colab_jobs, cue, episodes, makestate, modal_run, record, scorearc, stylepacks

SOFTWARE = Path(__file__).resolve().parents[1]
REPO = next(p for p in Path(__file__).resolve().parents if (p / "AGENTS.md").is_file())
FIX = Path(__file__).resolve().parent / "fixtures" / "stylepacks"
PROD_RATES = json.loads((REPO / "production" / "audiovisual" / "rates.json").read_text(encoding="utf-8"))
RATES = {"music": {"s_per_step": 2.0, "units_per_hour": 5.0, "decode_s": 10, "export_s": 5},
         "modal_usd_per_hour": PROD_RATES["modal_usd_per_hour"]}
SCENES = ["f01s001", "f01s002", "f01s003", "f01s004", "f01s005", "f01s006"]


def _plan(n=6, seconds=40.0):
    return {"plan": {"films": [{"scenes": [{"scene_id": s, "seconds": seconds} for s in SCENES[:n]]}]}}


def _eps(groups):
    return {"episodes": [{"n": i + 1, "scenes": g} for i, g in enumerate(groups)]}


@pytest.fixture
def pack():
    return stylepacks.load("fable")


@pytest.fixture
def root(tmp_path):
    (tmp_path / "specs").mkdir()
    return tmp_path


def _ace(pack, root, **kw):
    p = copy.deepcopy(pack)
    p["score"]["route"] = "ace-step"
    return scorearc.propose(root, p, _plan(), kw.get("cast"), "ed1")


def _record(root, scenes, ended=False):
    events = [{"stage": "cli", "result": "job_target", "detail": {"job_id": "m1", "target": "film-01",
                                                                "scene": scenes[0]} if len(scenes) == 1
               else {"job_id": "m1", "target": "film-01", "scenes": scenes}},
              {"stage": "import", "result": "accepted", "detail": {"job_id": "m1"}}]
    if ended:
        events.append({"stage": "job", "result": "closed", "detail": {"job_id": "m1"}})
    doc = {"schema": record.SCHEMA, "created_at": "x", "title_slug": "t", "source": {}, "events": events,
           "artifacts": [{"kind": "colab_job", "path": "m1.zip", "meta": {"job_id": "m1", "job_kind": "music"}}]}
    (root / "record.json").write_text(json.dumps(doc), encoding="utf-8")


def test_one_motif_reused_across_scenes(pack, root):
    arc = _ace(pack, root)
    seed = arc["motif"]["seed"]
    for sid in SCENES:
        spec = scorearc.music_spec(arc, sid, 40.0)
        assert [i["role"] for i in spec["items"]] == list(cue.ROLES)
        for k, it in enumerate(spec["items"]):
            assert it["prompt"].startswith(arc["prompt_anchor"] + "; ")
            assert it["seed"] == seed + k and it["duration_s"] == 40.0


def test_seed_is_deterministic_and_title_free(pack, root):
    assert scorearc.motif_seed("ed1", "p", "1") == scorearc.motif_seed("ed1", "p", "1")
    assert scorearc.motif_seed("ed1", "p", "1") != scorearc.motif_seed("ed1", "p", "2")
    assert scorearc.motif_seed("ed1", "p", "1") != scorearc.motif_seed("ed2", "p", "1")
    a = scorearc.propose(root, pack, _plan(), None, "ed1")
    assert a == scorearc.propose(root, pack, _plan(), None, "ed1")
    v2 = dict(pack, version="2")
    assert scorearc.propose(root, v2, _plan(), None, "ed1")["motif"]["seed"] != a["motif"]["seed"]
    src = (SOFTWARE / "eav" / "scorearc.py").read_text(encoding="utf-8")
    imported = {a.name.split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module.split(".")[0] for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom) and n.module}
    assert not imported & {"time", "random", "datetime", "urllib", "requests", "socket"}
    import tests.test_title_literals as tl
    assert not [w for w in tl.forbidden() if w and re.search(re.escape(w), src, re.I)]


def test_edges_from_episode_plan(pack, root):
    arc = scorearc.propose(root, pack, _plan(), None, "ed1")
    assert episodes.RECAP_S[0] <= arc["edges"]["recap_bed_s"] <= episodes.RECAP_S[1]
    starts = [0.0, 40.0, 80.0, 120.0, 160.0, 200.0]
    cues = scorearc.edge_cues(arc, _eps([SCENES[:2], SCENES[2:4], SCENES[4:]]), starts, [40.0] * 6)
    kinds = [c["kind"] for c in cues]
    assert kinds.count("recap_bed") == 2 and kinds.count("cliffhanger_sting") == 2 and kinds.count("end_sting") == 1
    e = arc["edges"]
    want = [("recap_bed", "f01s003", 80.0, e["recap_bed_s"]), ("recap_bed", "f01s005", 160.0, e["recap_bed_s"]),
            ("cliffhanger_sting", "f01s002", 80.0 - e["cliffhanger_sting_s"], e["cliffhanger_sting_s"]),
            ("cliffhanger_sting", "f01s004", 160.0 - e["cliffhanger_sting_s"], e["cliffhanger_sting_s"]),
            ("end_sting", "f01s006", 240.0 - e["end_sting_s"], e["end_sting_s"])]
    got = sorted((c["kind"], c["scene"], c["at_s"], c["dur_s"]) for c in cues)
    assert got == sorted(want)
    # the film's last scene end given as one number places the same cues
    assert scorearc.edge_cues(arc, _eps([SCENES[:2], SCENES[2:4], SCENES[4:]]), starts, 240.0) == cues


def test_arc_never_touches_scored_scenes(pack, root):
    _record(root, ["f01s002"])
    arc = _ace(pack, root)
    assert arc["skip_scenes"] == ["f01s002"] and arc["route"] == "ace-step"
    assert scorearc.music_spec(arc, "f01s002", 40.0) is None
    assert scorearc.music_spec(arc, "f01s001", 40.0) is not None
    starts = [0.0, 40.0, 80.0, 120.0, 160.0, 200.0]
    cues = scorearc.edge_cues(arc, _eps([SCENES[:2], SCENES[2:4], SCENES[4:]]), starts, [40.0] * 6)
    assert cues and "f01s002" not in {c["scene"] for c in cues}
    assert "f01s002" not in {j["scenes"][0] for j in scorearc.music_jobs(arc, _plan(), RATES)}


def test_cue_spec_and_ended_jobs(pack, root):
    (root / "specs" / "f01s004.cue.json").write_text("{}", encoding="utf-8")
    _record(root, ["f01s001"], ended=True)    # a closed job scores nothing
    assert scorearc.propose(root, pack, _plan(), None, "ed1")["skip_scenes"] == ["f01s004"]


def test_all_scored_is_existing_and_free(pack, root):
    _record(root, SCENES)
    arc = _ace(pack, root)
    assert arc["route"] == "existing" and set(arc["skip_scenes"]) == set(SCENES)
    assert scorearc.music_jobs(arc, _plan(), RATES) == []
    assert all(scorearc.music_spec(arc, s, 40.0) is None for s in SCENES)


def test_vcsl_route_prices_nothing(pack, root):
    arc = scorearc.propose(root, pack, _plan(), None, "ed1")
    assert arc["route"] == "vcsl"
    assert scorearc.music_jobs(arc, _plan(), RATES) == []
    assert scorearc.music_jobs(arc, _plan(), {}) == []       # no rates file needed: nothing is priced
    assert scorearc.music_spec(arc, "f01s001", 40.0) is None


def test_ace_step_jobs_priced_from_rates(pack, root):
    arc = _ace(pack, root)
    jobs = scorearc.music_jobs(arc, _plan(), RATES)
    assert [j["scenes"] for j in jobs] == [[s] for s in SCENES]
    for j in jobs:
        spec = scorearc.music_spec(arc, j["scenes"][0], 40.0)
        compute = colab_jobs.derive_compute("music", spec, RATES, 3)
        secs = budget.gpu_seconds(compute, RATES)
        assert j["kind"] == "music" and j["seconds"] == round(secs, 1)
        assert j["usd"] == modal_run.usd_estimate(secs, ["L4"], RATES)
        assert j["cu"] == budget.forecast(compute, RATES) and j["usd"] > 0 and j["cu"] > 0
    with pytest.raises(ValueError, match="rates.json"):
        scorearc.music_jobs(arc, _plan(), {"stills": {}})


def test_moods_read_from_cast(pack, root):
    units = {f"f01s001-00{n}": [] for n in range(1, 4)} | {"f01s002-001": []}
    cast = {"units": units, "narration_moods": {"f01s001-001": "sad", "f01s001-002": "sad"}}
    arc = scorearc.propose(root, pack, _plan(2), cast, "ed1")
    assert arc["scenes"]["f01s001"]["mood"] == "sad"
    assert arc["scenes"]["f01s001"]["palette"] == pack["score"]["palette"]["sad"]
    assert arc["scenes"]["f01s002"]["mood"] == "calm"
    none = scorearc.propose(root, pack, _plan(2), None, "ed1")
    assert {s["mood"] for s in none["scenes"].values()} == {"calm"}
    assert none["scenes"]["f01s001"]["palette"] == pack["score"]["palette"]["calm"]
    assert none["bound"]["cast"] is None and arc["bound"]["cast"] != none["bound"]["cast"]


def test_two_packs_give_different_arcs(root):
    a = scorearc.propose(root, stylepacks.load("fable"), _plan(), None, "ed1")
    b = scorearc.propose(root, stylepacks.load("history"), _plan(), None, "ed1")
    assert a["prompt_anchor"] != b["prompt_anchor"]
    assert a["motif"]["mode"] != b["motif"]["mode"]
    assert a["scenes"]["f01s001"]["palette"]["instrumentation"] != b["scenes"]["f01s001"]["palette"]["instrumentation"]
    assert a["motif"]["degrees"] and all(1 <= d <= 7 for d in a["motif"]["degrees"])


def test_proposal_only_never_above_proposed(pack, root):
    arc = scorearc.propose(root, pack, _plan(), None, "ed1")
    assert arc["status"] == "proposal" and arc["decision"] is None
    assert not {"by", "quote", "approved"} & set(arc)


def test_write_records_slot_as_proposed(pack, root):
    # a make state exists once make has run; build the smallest valid one through its own writer
    makestate.write(root, makestate.new("t", "ed1", "real", {"kind": "maison_export"},
                                        [{"lang": "en", "role": "source", "label": None}]))
    arc = scorearc.propose(root, pack, _plan(), None, "ed1")
    doc = scorearc.write(root, arc)
    slot = doc["inputs"]["score_arc"]
    assert slot["status"] == "proposed" and slot["schema"] == "eav.score-arc/1"
    assert slot["sha256"] == scorearc.sha256_doc(arc)
    assert makestate.load(root)["inputs"]["score_arc"]["status"] == "proposed"
    assert "confirmed" not in (root / "make" / "inputs" / "score-arc.json").read_text(encoding="utf-8")


def test_arc_changes_nothing_without_confirmation():
    """No module outside scorearc, make (which only PROPOSES the arc, Task 9), makequote (which only PRICES the
    confirmed arc, Task 10) and cli (the operator's `score-arc` command, which reads only the owner-confirmed arc,
    Task 11) imports it: cue, mix, colab_jobs, compose and the build never see an arc."""
    for f in (SOFTWARE / "eav").glob("*.py"):
        if f.name in ("scorearc.py", "make.py", "makequote.py", "cli.py"):
            continue
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.ImportFrom):
                names = [a.name for a in node.names] + [node.module or ""]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            assert "scorearc" not in names, f"{f.name} imports scorearc"
