"""The local VCSL composition route: 0 CU, 0 US$, a real imported `music` job, deterministic from the score arc, the
CC0 samples read in place and verified offline. No network, no provider; rates, ledgers and roots are tmp_path data."""
import ast
import copy
import hashlib
import json
import shutil
import wave
from pathlib import Path

import pytest

from eav import budget, cli, colab_jobs, compose, cue, importer, makeinputs, record, scorearc, stylepacks
from eav.importer import ImportHeld
from eav.record import Record

from tests._makeharness import network_blocked
from tests.test_cli import run
from tests.test_colab_jobs import RATES
from tests.test_p3_characterization import MUSIC_SPEC, bundle_sha, frozen
from tests.test_shotplan import _title

SOFTWARE = Path(__file__).resolve().parents[1]
SID = "f01s014"
SECONDS = 9.0


CONFIRMED = {}      # the score arc the scripted owner has confirmed for the title under test (set by _local_title)


@pytest.fixture(autouse=True)
def _owner_confirmation(monkeypatch):
    """`job music --local` composes the owner-CONFIRMED arc only (makeinputs.require). These tests are about the
    composition, so the confirmation is stood in for here; the gate itself is tested in test_film_consumers."""
    orig = makeinputs.require
    CONFIRMED.clear()

    def fake(rec, root, slot, packs_dir=None, **kw):
        if slot == "score_arc" and "arc" in CONFIRMED:
            return CONFIRMED["arc"]
        return orig(rec, root, slot, packs_dir, **kw)
    monkeypatch.setattr(makeinputs, "require", fake)
    yield
    CONFIRMED.clear()


def _arc(tmp_path, sid=SID, seconds=SECONDS, pack_id="fable"):
    plan = {"plan": {"films": [{"scenes": [{"scene_id": sid, "seconds": seconds}]}]}}
    return scorearc.propose(tmp_path, stylepacks.load(pack_id), plan, None, "ed1")


def _keys(arc, sid=SID):
    base = arc["motif"]["seed"]
    return {role: f"{sid}-{role}-{base + k}" for k, role in enumerate(cue.ROLES)}


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _tmp_kit(tmp_path, damage=None):
    """A copy of the kit's manifest with symlinks to the real samples; `damage` is a sample file replaced by a
    one-byte-different real copy."""
    kit = tmp_path / "kit"
    kit.mkdir()
    shutil.copy2(compose.KIT / "manifest.json", kit / "manifest.json")
    for p in compose.KIT.iterdir():
        if p.suffix == ".wav":
            (kit / p.name).symlink_to(p)
    if damage:
        (kit / damage).unlink()
        data = bytearray((compose.KIT / damage).read_bytes())
        data[-1] ^= 1
        (kit / damage).write_bytes(bytes(data))
    return kit


# ------------------------------------------------------------------------------------------------ the kit
def test_kit_verified_offline(tmp_path):
    with network_blocked():
        assert compose.check_kit() == []
        kit = _tmp_kit(tmp_path, damage="piano-D3.wav")
        errs = compose.check_kit(kit)
    assert len(errs) == 1 and "piano-D3.wav" in errs[0]


def test_kit_fails_closed(tmp_path):
    assert compose.check_kit(tmp_path / "absent")                          # no manifest
    kit = _tmp_kit(tmp_path)
    (kit / "harp-A4.wav").unlink()
    assert any("harp-A4.wav" in e for e in compose.check_kit(kit))         # a missing sample
    doc = json.loads((kit / "manifest.json").read_text(encoding="utf-8"))
    doc["license"] = "CC-BY-4.0"
    (kit / "manifest.json").write_text(json.dumps(doc), encoding="utf-8")
    assert any("CC0-1.0" in e for e in compose.check_kit(kit))             # a non-CC0 kit
    kit2 = _tmp_kit(tmp_path / "b" if (tmp_path / "b").mkdir() is None else tmp_path)
    doc = json.loads((kit2 / "manifest.json").read_text(encoding="utf-8"))
    doc["samples"][0]["license"] = "CC-BY-4.0"
    (kit2 / "manifest.json").write_text(json.dumps(doc), encoding="utf-8")
    assert any(doc["samples"][0]["file"] in e and "CC0-1.0" in e for e in compose.check_kit(kit2))


# ------------------------------------------------------------------------------------------------ the render
def test_render_deterministic(tmp_path):
    arc = _arc(tmp_path)
    edges = [{"kind": "end_sting", "scene": SID, "at_s": SECONDS - 3.0, "dur_s": 3.0}]
    with network_blocked():
        a = compose.render(arc, SID, SECONDS, tmp_path / "a", edges=edges)
        b = compose.render(arc, SID, SECONDS, tmp_path / "b", edges=edges)
    assert a == b and set(a["files"]) >= set(_keys(arc).values()) | {f"{SID}-end_sting"}
    for key, digest in a["files"].items():
        assert _sha(tmp_path / "a" / f"{key}.wav") == digest == _sha(tmp_path / "b" / f"{key}.wav")
    for role, key in _keys(arc).items():
        with wave.open(str(tmp_path / "a" / f"{key}.wav")) as w:
            assert (w.getframerate(), w.getnchannels()) == (48000, 2)
            assert abs(w.getnframes() - round(SECONDS * 48000)) <= 1
    with wave.open(str(tmp_path / "a" / f"{SID}-end_sting.wav")) as w:
        assert abs(w.getnframes() - round(3.0 * 48000)) <= 1
    assert a["seconds"] == SECONDS
    # a different arc (another pack) is other music
    other = compose.render(_arc(tmp_path / "x" if (tmp_path / "x").mkdir() is None else tmp_path, pack_id="history"),
                           SID, SECONDS, tmp_path / "c")
    assert other["files"] != {k: v for k, v in a["files"].items() if k in other["files"]}


def test_render_writes_the_record_and_manifest(tmp_path):
    arc = _arc(tmp_path)
    out = tmp_path / "o"
    r = compose.render(arc, SID, SECONDS, out, job_id="music-x", input_zip_sha256="e" * 64)
    man = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert man["schema"] == importer.OUTPUTS_SCHEMA and man["status"] == "COMPLETE" and man["kind"] == "music"
    assert man["job_id"] == "music-x" and man["input_zip_sha256"] == "e" * 64
    assert man["model"]["model"] == compose.COMPOSER == "eav-compose-vcsl/1"
    assert man["outputs"] == {f"{k}.wav": v for k, v in r["files"].items()} | \
        {"licences.json": _sha(out / "licences.json")}
    assert all(len(s["sha256"]) == 64 for s in man["samples"])
    lic = json.loads((out / "licences.json").read_text(encoding="utf-8"))
    for key in _keys(arc).values():
        rec = lic[f"{key}.wav"]
        assert cue.licence_ok(rec, local_music=True) == "owned-composition"
        assert rec["licence"] == "Earnalism original composition"
        assert rec["basis"]["samples"] and all(s["licence"] == "CC0-1.0" for s in rec["basis"]["samples"])
        kit = {s["file"]: s["sha256"] for s in json.loads((compose.KIT / "manifest.json").read_text())["samples"]}
        assert all(kit[s["file"]] == s["sha256"] for s in rec["basis"]["samples"])


def test_stems_are_pickable(tmp_path):
    arc = _arc(tmp_path, seconds=12.0)
    edges = [{"kind": "end_sting", "scene": SID, "at_s": 8.0, "dur_s": 4.0}]
    compose.render(arc, SID, 12.0, tmp_path / "o", edges=edges)
    keys = _keys(arc)
    roles = {k: r for r, k in keys.items()}
    tonic = compose.scene_motif(arc, SID)["tonic"]      # the scene's own palette, not the home key
    pick = cue.pick_stems(tmp_path / "o", tonic, roles)
    assert pick == keys
    pc = cue._tonic_pc(tonic)
    for key in keys.values():
        assert cue.stem_features(tmp_path / "o" / f"{key}.wav", pc)["tonic_in_top2"], key


def test_render_refuses_a_bad_kit_and_a_scored_scene(tmp_path):
    arc = _arc(tmp_path)
    kit = _tmp_kit(tmp_path, damage="piano-E3.wav")
    with pytest.raises(ValueError, match="piano-E3.wav"):
        compose.render(arc, SID, SECONDS, tmp_path / "o", kit=kit)
    assert not (tmp_path / "o").exists()
    scored = dict(arc, skip_scenes=[SID])
    with pytest.raises(ValueError, match="already scored"):
        compose.render(scored, SID, SECONDS, tmp_path / "p")
    with pytest.raises(ValueError, match="vcsl"):
        compose.render(dict(arc, route="ace-step"), SID, SECONDS, tmp_path / "q")


# ------------------------------------------------------------------------------------------------ the job
def _local_title(tmp_path, seconds=SECONDS):
    root, run_ = _title(tmp_path)
    arc = _arc(tmp_path / "arcdir" if (tmp_path / "arcdir").mkdir() is None else tmp_path, seconds=seconds)
    CONFIRMED["arc"] = arc
    spec = tmp_path / "local.json"
    spec.write_text(json.dumps({"scene": SID, "seconds": seconds}), encoding="utf-8")
    rates = tmp_path / "rates.json"
    rates.write_text(json.dumps(RATES), encoding="utf-8")
    return root, run_, arc, spec, rates


def _ledger_rows(root):
    rec = Record.load(root)
    path = (root / rec.data["ledger"]).resolve()
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def test_local_job_is_zero_cu_and_imports(tmp_path):
    root, run_, arc, spec, rates = _local_title(tmp_path)
    before = _ledger_rows(root)
    code, out = run_("job", "music", "--root", root, "--rates", rates, "--spec", spec, "--local")
    assert code == 0, out
    rec = Record.load(root)
    job = next(j for j in cli._jobs(rec) if j["kind"] == "music")
    jid = job["job_id"]
    assert job["forecast_units"] == 0.0 and not job["imported"]
    assert _ledger_rows(root) == before                                    # no CU, no US$: no row at all
    target = next(e["detail"] for e in rec.data["events"] if e["stage"] == "cli" and e["result"] == "job_target")
    assert target["route"] == "local" and target["scene"] == SID
    import zipfile
    with zipfile.ZipFile(job["inputs_zip"]) as z:
        j = json.loads(z.read("job.json"))
    assert j["repo"] == j["model"] == compose.COMPOSER and j["route"] == "local" and j["runner"] == "local"
    assert j["compute"] == {"cu": 0, "gpu_seconds": 0} and j["arc"] == arc
    build = json.loads(job["manifest"].read_text(encoding="utf-8"))
    assert build["route"] == "local" and build["runner"] == "local" and build["compute"] == {"cu": 0, "gpu_seconds": 0}
    code, out = run_("import", jid, "--root", root, "--from", root / "jobs" / jid / "outputs")
    assert code == 0, out
    rec = Record.load(root)
    job = next(j for j in cli._jobs(rec) if j["job_id"] == jid)
    assert job["imported"] and job["kind"] == "music"
    assert _ledger_rows(root) == before
    code, out = run_("cue", "--root", root, "--film", 1, "--scene", SID, "--stems", jid, "--pick", "--tonic",
                     arc["motif"]["tonic"])
    assert code == 0, out
    assert run_("status", "--root", root)[0] == 0
    assert json.loads((root / "music" / jid / "cue-pick.json").read_text())["drone"] == _keys(arc)["drone"]


def test_local_job_refusals(tmp_path):
    root, run_, arc, spec, rates = _local_title(tmp_path)
    code, out = run_("job", "stills", "--root", root, "--rates", rates, "--spec", spec, "--local")
    assert code == 2 and "music" in out
    doc = json.loads(spec.read_text())
    CONFIRMED["arc"] = dict(arc, route="ace-step")       # the owner confirmed the paid route: nothing is composed here
    code, out = run_("job", "music", "--root", root, "--rates", rates, "--spec", spec, "--local")
    assert code == 2 and "vcsl" in out
    CONFIRMED["arc"] = arc
    spec.write_text(json.dumps(dict(doc, arc="arc.json")), encoding="utf-8")     # a spec never names its own arc
    code, out = run_("job", "music", "--root", root, "--rates", rates, "--spec", spec, "--local")
    assert code == 2 and "confirmed" in out
    assert not [j for j in cli._jobs(Record.load(root)) if j["kind"] == "music"]


def test_ace_step_bundle_unchanged(tmp_path):
    assert bundle_sha("music", MUSIC_SPEC, tmp_path / "m") == frozen()["music_bundle"]
    # an explicit non-local route key is not a local job either: still the Colab bundle shape
    spec = dict(MUSIC_SPEC)
    got = bundle_sha("music", spec, tmp_path / "n")
    assert got == frozen()["music_bundle"]


def test_local_bundle_is_not_an_ace_step_bundle(tmp_path):
    root, run_, arc, spec, rates = _local_title(tmp_path)
    ledger = budget.Ledger(tmp_path / "led.json")
    rec = Record.load(root)
    s = {"route": "local", "scene": SID, "seconds": SECONDS, "arc": arc, "job_id": "music-loc"}
    res = colab_jobs.build_job("music", rec, s, ledger, RATES, root / "jobs")
    assert res["forecast_units"] == 0.0 and ledger._load() == []
    build = json.loads(Path(res["manifest"]).read_text(encoding="utf-8"))
    assert build["model"]["repo"] == compose.COMPOSER and build["runner"] == "local"
    assert build["compute"] == {"cu": 0, "gpu_seconds": 0}


# ------------------------------------------------------------------------------------------------ the importer
def test_importer_refuses_composer_on_a_colab_job(tmp_path):
    rec = Record.create(tmp_path / "rec", "garden-book", {"x": 1})
    ledger = budget.Ledger(tmp_path / "ledger.json")
    out = tmp_path / "rec" / "jobs"
    out.mkdir()
    job = colab_jobs.build_job("music", rec, dict(MUSIC_SPEC), ledger, RATES, out, month="2026-11")
    dl = tmp_path / "dl"
    dl.mkdir()
    (dl / "m.wav").write_bytes(b"RIFFxxxx")
    (dl / "manifest.json").write_text(json.dumps({
        "schema": importer.OUTPUTS_SCHEMA, "job_id": job["job_id"], "kind": "music", "status": "COMPLETE",
        "input_zip_sha256": _sha(job["inputs_zip"]), "model": {"model": compose.COMPOSER},
        "packages": {"numpy": "2"}, "outputs": {"m.wav": _sha(dl / "m.wav")}}), encoding="utf-8")
    with pytest.raises(ImportHeld, match="route"):
        importer.import_job(rec, job, dl, ledger, 1.0)
    assert not (rec.root / "music").exists()
    assert ledger._load()[0]["state"] == "reserved"


def _imported_ready(tmp_path):
    root, run_, arc, spec, rates = _local_title(tmp_path)
    assert run_("job", "music", "--root", root, "--rates", rates, "--spec", spec, "--local")[0] == 0
    jid = next(j for j in cli._jobs(Record.load(root)) if j["kind"] == "music")["job_id"]
    return root, run_, jid


def test_importer_refuses_a_local_job_with_tampered_samples(tmp_path):
    root, run_, jid = _imported_ready(tmp_path)
    folder = root / "jobs" / jid / "outputs"
    man = json.loads((folder / "manifest.json").read_text())
    man["samples"][0]["sha256"] = "0" * 64
    (folder / "manifest.json").write_text(json.dumps(man))
    code, out = run_("import", jid, "--root", root, "--from", folder)
    assert code == 4 and "sample" in out
    assert not (root / "music" / jid).exists()


def test_importer_refuses_a_local_job_that_names_another_model(tmp_path):
    root, run_, jid = _imported_ready(tmp_path)
    folder = root / "jobs" / jid / "outputs"
    man = json.loads((folder / "manifest.json").read_text())
    man["model"] = {"model": "ACE-Music/ACE-Step-v1-3.5B"}
    (folder / "manifest.json").write_text(json.dumps(man))
    code, out = run_("import", jid, "--root", root, "--from", folder)
    assert code == 4 and "compose" in out.lower()


# ------------------------------------------------------------------------------------------------ the licence (R6)
def _r6():
    kit = json.loads((compose.KIT / "manifest.json").read_text(encoding="utf-8"))
    samples = [{"file": s["file"], "sha256": s["sha256"], "licence": "CC0-1.0"} for s in kit["samples"][:3]]
    return {"title": "x", "licence": "Earnalism original composition", "author": "Earnalism",
            "basis": {"rule": "owned-composition", "samples": samples,
                      "source": {"collection": kit["collection"], "licence": "CC0-1.0", "revision": kit["revision"]}}}


def test_owned_composition_licence():
    assert cue.licence_ok(_r6(), local_music=True) == "owned-composition"
    bad = copy.deepcopy(_r6())
    bad["basis"]["samples"][1]["licence"] = "CC-BY-4.0"
    assert cue.licence_ok(bad, local_music=True) is None
    assert "licence" in " ".join(cue.owned_composition_missing(bad))


@pytest.mark.parametrize("mutate,words", [
    (lambda r: r["basis"].pop("samples"), "sample set"),
    (lambda r: r["basis"].update(samples=[]), "sample set"),
    (lambda r: r["basis"]["samples"][0].pop("sha256"), "sha256"),
    (lambda r: r["basis"]["samples"][2].update(sha256="abc"), "sha256"),
    (lambda r: r["basis"]["samples"][0].pop("file"), "file"),
    (lambda r: r["basis"].pop("source"), "source"),
    (lambda r: r["basis"]["source"].update(licence="CC-BY-4.0"), "source"),
    (lambda r: r["basis"]["source"].pop("collection"), "source"),
    (lambda r: r.update(licence="CC0-1.0"), "licence"),
])
def test_owned_composition_refused_naming_what_is_missing(mutate, words):
    rec = copy.deepcopy(_r6())
    mutate(rec)
    assert cue.licence_ok(rec, local_music=True) is None
    assert words in " ".join(cue.owned_composition_missing(rec))


def test_other_licences_behave_as_before():
    assert cue.licence_ok({"licence": "CC0-1.0"}) == "cc0"
    assert cue.licence_ok({"licence": "CC0", "basis": {"rule": "cc0-synthesis"}}) == "cc0-synthesis"
    assert cue.licence_ok({"licence": "Public Domain", "basis": {"rule": "author-release"}}) == "author-release"
    assert cue.licence_ok({"licence": "CC-BY-4.0"}) is None
    assert cue.licence_ok({"licence": "Public Domain"}) is None
    # a CC0 licence cannot borrow the owned-composition rule, nor the rule a CC0 licence
    assert cue.licence_ok({"licence": "CC0-1.0", "basis": {"rule": "owned-composition"}}, local_music=True) is None
    assert cue.licence_ok(None) is None and cue.licence_ok("CC0") is None


def test_cue_refuses_a_local_stem_without_its_sample_record(tmp_path):
    root, run_, jid = _imported_ready(tmp_path)
    folder = root / "jobs" / jid / "outputs"
    assert run_("import", jid, "--root", root, "--from", folder)[0] == 0
    lic = root / "music" / jid / "licences.json"
    doc = json.loads(lic.read_text())
    first = sorted(doc)[0]
    del doc[first]["basis"]["samples"][0]["sha256"]
    lic.write_text(json.dumps(doc))
    code, out = run_("cue", "--root", root, "--film", 1, "--scene", SID, "--stems", jid, "--pick", "--tonic", "D")
    assert code == 2 and "sha256" in out and first in out


# ------------------------------------------------------------------------------------------------ guards
def test_compose_is_offline_and_reads_the_kit_in_place():
    src = (SOFTWARE / "eav" / "compose.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    assert not imported & {"socket", "urllib", "http", "requests", "subprocess", "scorearc"}
    assert "earnalism-video" in compose.KIT.parts and "skills" in compose.KIT.parts
    skill = SOFTWARE.parent
    assert not [p for p in skill.rglob("*") if p.suffix == ".wav" and "vcsl" in str(p).lower()]
    assert not [p for p in skill.rglob("vcsl*")]


# ------------------------------------------------------------------------------------------------ the job id
def _local_run(tmp_path, *extra):
    root, run_, arc, spec, rates = _local_title(tmp_path)
    (root / "SENTINEL").write_text("keep", encoding="utf-8")
    (root / "jobs").mkdir(exist_ok=True)
    victim = root.parent / "x"                 # where jobs/../../x points
    victim.mkdir(exist_ok=True)
    (victim / "SENTINEL").write_text("keep", encoding="utf-8")
    sib = root / "sibling"
    sib.mkdir(exist_ok=True)
    (sib / "SENTINEL").write_text("keep", encoding="utf-8")
    code, out = run_("job", "music", "--root", root, "--rates", rates, "--spec", spec, "--local", *extra)
    return root, code, out


def _survives(root):
    assert (root / "record.json").is_file() and (root / "SENTINEL").read_text() == "keep"
    assert (root / "sibling" / "SENTINEL").read_text() == "keep"
    assert (root.parent / "x" / "SENTINEL").read_text() == "keep"


def test_local_music_job_refuses_dotdot_id_and_deletes_nothing(tmp_path):
    root, code, out = _local_run(tmp_path, "--job-id=..")
    assert code == 2, out
    _survives(root)
    assert (root / "jobs").is_dir() or not (root / "jobs").exists()
    assert not [j for j in cli._jobs(Record.load(root)) if j["kind"] == "music"]


@pytest.mark.parametrize("bad", ["../../x", "/tmp/abs-job", "a/b", "", ".", "A_b", "-x"])
def test_local_music_job_refuses_traversal_id(tmp_path, bad):
    root, code, out = _local_run(tmp_path, f"--job-id={bad}")
    _survives(root)
    if bad:      # an empty --job-id is the default (a fresh id): that one is built, everything else is refused
        assert code == 2, out
        assert not [j for j in cli._jobs(Record.load(root)) if j["kind"] == "music"]


def test_local_music_job_never_deletes_preexisting_job_dir(tmp_path):
    root, run_, arc, spec, rates = _local_title(tmp_path)
    pre = root / "jobs" / "mine"
    pre.mkdir(parents=True)
    (pre / "SENTINEL").write_text("keep", encoding="utf-8")
    code, out = run_("job", "music", "--root", root, "--rates", rates, "--spec", spec, "--local", "--job-id", "mine")
    assert code == 2 and "already exists" in out, out
    assert (pre / "SENTINEL").read_text() == "keep"


def test_local_music_job_cleans_up_only_its_own_dir_on_error(tmp_path, monkeypatch):
    root, run_, arc, spec, rates = _local_title(tmp_path)
    (root / "SENTINEL").write_text("keep", encoding="utf-8")
    other = root / "jobs" / "other-job"
    other.mkdir(parents=True)
    (other / "SENTINEL").write_text("keep", encoding="utf-8")

    def boom(*a, **k):
        raise ValueError("render failed")
    monkeypatch.setattr(compose, "render", boom)
    code, out = run_("job", "music", "--root", root, "--rates", rates, "--spec", spec, "--local", "--job-id", "mine")
    assert code == 2 and "render failed" in out, out
    assert not (root / "jobs" / "mine").exists()                 # its own half-built dir is gone
    assert (other / "SENTINEL").read_text() == "keep" and (root / "SENTINEL").read_text() == "keep"
    assert not [j for j in cli._jobs(Record.load(root)) if j["kind"] == "music"]


# ------------------------------------------------------------------------------------------------ where the licence is accepted
def _imported_local(tmp_path):
    root, run_, jid = _imported_ready(tmp_path)
    assert run_("import", jid, "--root", root, "--from", root / "jobs" / jid / "outputs")[0] == 0
    return root, run_, jid, root / "music" / jid


def _pick(run_, root, jid):
    return run_("cue", "--root", root, "--film", 1, "--scene", SID, "--stems", jid, "--pick", "--tonic", "D")


def test_owned_composition_refused_for_sound_licence_paths_outside_local_music(tmp_path):
    """No licence path but the local music import accepts owned-composition: not the default of licence_ok, not the
    ambience/foley sound licence, not a music folder of a job that was not composed locally."""
    assert cue.licence_ok(_r6()) is None
    assert cue.licence_ok(_r6(), local_music=True) == "owned-composition"
    snd = tmp_path / "fx"
    snd.mkdir()
    (snd / "rain.wav").write_bytes(b"x")
    (snd / "licences.json").write_text(json.dumps({"rain.wav": _r6()}), encoding="utf-8")
    with pytest.raises(ValueError, match="owned-composition"):
        cue.sound_licence(snd / "rain.wav")
    assert cue.sound_licence(snd / "rain.wav", [snd])["basis"] == "owned-composition"   # a composed job's own folder
    bad = _r6()
    bad["basis"]["samples"][0]["sha256"] = "0" * 64
    (snd / "licences.json").write_text(json.dumps({"rain.wav": bad}), encoding="utf-8")
    with pytest.raises(ValueError, match="kit"):
        cue.sound_licence(snd / "rain.wav", [snd])
    stems = tmp_path / "stems"
    stems.mkdir()
    (stems / "a-drone-1.wav").write_bytes(b"x")
    (stems / "licences.json").write_text(json.dumps({"a-drone-1.wav": _r6()}), encoding="utf-8")
    assert cue.stem_licence_problems(stems) and "composed locally" in " ".join(cue.stem_licence_problems(stems))
    assert cue.stem_licence_problems(stems, composed=True) == []   # the same record, in the one place it is accepted


def test_composition_stem_without_licence_record_is_refused_at_mix(tmp_path):
    root, run_, jid, folder = _imported_local(tmp_path)
    assert _pick(run_, root, jid)[0] == 0
    (folder / "licences.json").unlink()
    code, out = _pick(run_, root, jid)
    assert code == 2 and "licences.json" in out and "composed" in out
    doc = {n: _r6() for n in ("x.wav",)}          # a record for another file is no record for these stems
    (folder / "licences.json").write_text(json.dumps(doc), encoding="utf-8")
    code, out = _pick(run_, root, jid)
    assert code == 2 and "no licence record" in out


def test_composition_sample_hash_mismatch_refused_at_mix(tmp_path, monkeypatch):
    root, run_, jid, folder = _imported_local(tmp_path)
    lic = folder / "licences.json"
    good = json.loads(lic.read_text())
    doc = copy.deepcopy(good)
    first = sorted(doc)[0]
    doc[first]["basis"]["samples"][0]["sha256"] = "0" * 64      # well-formed, but not the kit's sample
    lic.write_text(json.dumps(doc), encoding="utf-8")
    code, out = _pick(run_, root, jid)
    assert code == 2 and first in out and "kit" in out
    lic.write_text(json.dumps(good), encoding="utf-8")
    assert _pick(run_, root, jid)[0] == 0
    monkeypatch.setattr(compose, "check_kit", lambda kit=compose.KIT: ["a.wav: sha256 differs from the manifest"])
    code, out = _pick(run_, root, jid)
    assert code == 2 and "kit does not verify" in out


# ------------------------------------------------------------------------------------------------ one read per sample
def _flaky_reader(monkeypatch, *, tamper_from=2):
    """compose._read_bytes returns the real bytes on a path's first read and different bytes from the `tamper_from`th."""
    real = compose._read_bytes
    reads = {}

    def reader(path):
        k = str(path)
        reads[k] = reads.get(k, 0) + 1
        data = real(path)
        return data if reads[k] < tamper_from else bytes(reversed(data))
    monkeypatch.setattr(compose, "_read_bytes", reader)
    return reads


def test_compose_hashes_the_bytes_it_decodes(tmp_path, monkeypatch):
    arc = _arc(tmp_path)
    clean = compose.render(arc, SID, SECONDS, tmp_path / "clean")
    compose._CACHE.clear()
    reads = _flaky_reader(monkeypatch)
    swapped = compose.render(arc, SID, SECONDS, tmp_path / "swapped")
    assert swapped == clean                               # the later (swapped) bytes were never used
    assert reads and set(reads.values()) == {1}           # every sample is read exactly once
    for key, digest in clean["files"].items():
        assert _sha(tmp_path / "swapped" / f"{key}.wav") == digest


def test_compose_refuses_a_sample_whose_read_bytes_differ(tmp_path, monkeypatch):
    arc = _arc(tmp_path)
    _flaky_reader(monkeypatch, tamper_from=1)
    with pytest.raises(ValueError, match="sha256 differs"):
        compose.render(arc, SID, SECONDS, tmp_path / "o")
    assert not (tmp_path / "o").exists()


def test_scene_motif_takes_the_scene_palette_and_keeps_the_leitmotif(tmp_path):
    arc = _arc(tmp_path)
    arc["scenes"][SID]["palette"] = {"tonic": "A", "mode": "aeolian", "tempo_bpm": 54.0, "instrumentation": "x"}
    m = compose.scene_motif(arc, SID)
    assert (m["tonic"], m["mode"], m["tempo_bpm"]) == ("A", "aeolian", 54.0)
    assert m["degrees"] == arc["motif"]["degrees"] and m["seed"] == arc["motif"]["seed"]   # one theme, new colour
    assert arc["motif"]["tonic"] != "A" or arc["motif"]["mode"] != "aeolian"               # the arc itself is untouched
    del arc["scenes"][SID]["palette"]
    assert compose.scene_motif(arc, SID) == arc["motif"]                                    # no palette: the home one


def test_two_moods_render_different_stems_and_record_the_palette(tmp_path):
    a, b = _arc(tmp_path / "a"), _arc(tmp_path / "b")
    a["scenes"][SID]["palette"] = {"tonic": "D", "mode": "dorian", "tempo_bpm": 60.0}
    b["scenes"][SID]["palette"] = {"tonic": "C", "mode": "ionian", "tempo_bpm": 88.0}
    ra = compose.render(a, SID, 8.0, tmp_path / "oa")
    rb = compose.render(b, SID, 8.0, tmp_path / "ob")
    assert ra["files"] != rb["files"]                  # same seed and seconds, different colour: different bytes
    lic = json.loads((tmp_path / "oa" / "licences.json").read_text(encoding="utf-8"))
    pal = next(iter(lic.values()))["basis"]["palette"]
    assert pal == {"tonic": "D", "mode": "dorian", "tempo_bpm": 60.0}


# ------------------------------------------------------------------------------------------------ a quoted tune
TUNE = {"id": "test-scale", "title": "A test scale (not a song)", "tonic": "D", "tempo_bpm": 72,
        "notes": [[0, 1], [2, 1], [4, 1], [5, 1], [7, 2], [None, 1], [12, 2], [7, 1], [4, 1], [0, 3]],
        "source": "test fixture", "pd_basis": "test fixture: a plain scale, no song"}


def _tune_arc(tmp_path, tune=TUNE):
    arc = _arc(tmp_path)
    arc["scenes"][SID] = dict(arc["scenes"][SID], tune=copy.deepcopy(tune))
    return arc


def test_tune_scene_renders_the_tune_deterministically_and_records_its_basis(tmp_path):
    plain, tuned = _arc(tmp_path), _tune_arc(tmp_path)
    with network_blocked():
        a = compose.render(tuned, SID, SECONDS, tmp_path / "a")
        b = compose.render(tuned, SID, SECONDS, tmp_path / "b")
        p = compose.render(plain, SID, SECONDS, tmp_path / "p")
    assert a == b
    keys = _keys(tuned)
    assert a["files"][keys["solo"]] != p["files"][keys["solo"]]          # the solo plays the tune, not the seed motif
    assert a["files"][keys["phrase"]] != p["files"][keys["phrase"]]
    lic = json.loads((tmp_path / "a" / "licences.json").read_text())
    basis = lic[f"{keys['solo']}.wav"]["basis"]
    assert basis["tune"] == {"id": "test-scale", "title": TUNE["title"], "source": "test fixture",
                             "pd_basis": TUNE["pd_basis"]}
    assert "tune" not in json.loads((tmp_path / "p" / "licences.json").read_text())[f"{keys['solo']}.wav"]["basis"]
    assert basis["palette"]["tonic"] == "D" and basis["palette"]["tempo_bpm"] == 72


def test_a_tune_in_another_key_than_its_palette_is_refused(tmp_path):
    arc = _tune_arc(tmp_path)
    arc["scenes"][SID]["palette"] = dict(arc["scenes"][SID]["palette"], tonic="A")
    with pytest.raises(ValueError, match="palette's tonic"):
        compose.render(arc, SID, SECONDS, tmp_path / "x")


@pytest.mark.parametrize("mutate,words", [
    (lambda t: t.pop("source"), "source"),
    (lambda t: t.pop("pd_basis"), "pd_basis"),
    (lambda t: t.update(source="  "), "source"),
    (lambda t: t.update(notes=[[0, 1]] * 3), "notes"),
    (lambda t: t.update(notes=[[0, 1], [2, 0], [4, 1], [5, 1]]), "note"),
    (lambda t: t.update(notes=[[None, 1]] * 5), "rest"),
    (lambda t: t.update(tempo_bpm=0), "tempo_bpm"),
    (lambda t: t.update(tonic="H"), "tonic"),
])
def test_a_tune_without_its_source_and_basis_is_refused(tmp_path, mutate, words):
    tune = copy.deepcopy(TUNE)
    mutate(tune)
    with pytest.raises(ValueError, match=words):
        compose.render(_tune_arc(tmp_path, tune), SID, SECONDS, tmp_path / "x")
    assert not (tmp_path / "x").exists()


def test_a_scene_without_a_tune_is_untouched_by_a_tune_on_another_scene(tmp_path):
    plan = {"plan": {"films": [{"scenes": [{"scene_id": SID, "seconds": SECONDS},
                                           {"scene_id": "f01s015", "seconds": SECONDS}]}]}}
    arc = scorearc.propose(tmp_path, stylepacks.load("fable"), plan, None, "ed1")
    base = compose.render(arc, "f01s015", SECONDS, tmp_path / "base")
    arc["scenes"][SID] = dict(arc["scenes"][SID], tune=copy.deepcopy(TUNE))
    after = compose.render(arc, "f01s015", SECONDS, tmp_path / "after")
    assert base == after
