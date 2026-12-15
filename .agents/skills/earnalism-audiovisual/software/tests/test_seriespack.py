"""The series release pack: a hold unless the claims, the faceless stills, the owner's sensitivity items and the legal
clearance all pass, and even then only `ready_for_owner_review`. Synthetic fixtures under tmp_path only."""
import hashlib
import json

import pytest

from eav import calibrate, cli, facegate, series, seriespack, sourcerights
from tests.test_claims import CHAPTER, _doc

REAL_SCENE_FACE_MEDIA = cli._scene_face_media

SCRIPT = b"Film one's script, word for word.\n"
INPUT = hashlib.sha256(SCRIPT).hexdigest()    # the clearance binds the film's own script bytes (episodes/01.md)
FORBIDDEN_KEYS = {"approved", "published", "scheduled"}


def _media_path(root, key):
    return next((root / "media").glob(key + ".*"))


def _sha(root, key):
    return hashlib.sha256(_media_path(root, key).read_bytes()).hexdigest()


def _keys(shot, sid="f01s014"):
    key = f"{sid}-{shot['n']}"
    return [key, key + "-c1"] if shot["motion"] == "wan" else [key]


@pytest.fixture
def title(tmp_path, monkeypatch):
    """A title root: film 1 with one approved shot plan, a passing claims ledger, a clean faceless verdict for every
    shot, a verified clearance and every sensitivity item cleared."""
    from tests.test_shotplan import _title
    root, run = _title(tmp_path)
    assert run("plan-shots", "--root", root, "--film", 1, "--scene", "f01s014", "--approve", "--by", "claude",
               "--reviewer", "rev")[0] == 0
    (root / "source").mkdir()
    (root / "source" / "ch.txt").write_text(CHAPTER, encoding="utf-8")
    film = root / "film" / "film-01"
    (film / "claims.json").write_text(json.dumps(_doc([])), encoding="utf-8")
    _bind(root, CHAPTER)
    plan = json.loads((film / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    (root / "media").mkdir()
    for s in plan["shots"]:
        for key in _keys(s):
            (root / "media" / (key + (".mp4" if s["motion"] == "wan" else ".png"))).write_bytes(b"media " + key.encode())
            _face(root, key)

    def current_picks(rec, t, sid):   # what cli._scene_face_media reads from the record, as the files are now
        found = [{"scene": sid, "shot": s["n"], "kind": "clip" if s["motion"] == "wan" else "still", "key": key,
                  "path": _media_path(root, key).relative_to(root).as_posix(), "sha256": _sha(root, key),
                  "expect_face": False} for s in plan["shots"] for key in _keys(s)]
        return found, []
    monkeypatch.setattr(cli, "_scene_face_media", current_picks)
    (root / "episodes").mkdir()
    (root / "episodes" / "01.md").write_bytes(SCRIPT)
    _record_film(root)
    ev = tmp_path / "evidence"
    ev.mkdir()
    (ev / "deed.txt").write_text("the deed\n", encoding="utf-8")
    regions = {c: {"status": "owned"} for c in sourcerights.active_regions()[0]}
    (ev / "rights.json").write_text(json.dumps({
        "schema": sourcerights.SCHEMA, "basis": "owned_original", "by": "owner", "quote": "I own it", "at": "2026-12-06",
        "input_sha256": INPUT, "regions": regions,
        "evidence": [{"path": "deed.txt", "sha256": hashlib.sha256(b"the deed\n").hexdigest()}]}), encoding="utf-8")
    res = sourcerights.check(ev / "rights.json", INPUT)
    assert res["ok"], res["reasons"]
    (root / "clearance.json").write_text(json.dumps(res["clearance"]), encoding="utf-8")
    ids = [i["id"] for i in json.loads(seriespack.SENSITIVITY.read_text(encoding="utf-8"))["items"]]
    (film / "sensitivity.json").write_text(json.dumps({"cleared": ids, "by": "owner", "quote": "read and cleared"}),
                                           encoding="utf-8")
    return root, run, plan


MANUSCRIPT_SHA = "cd" * 32
OUTLINE = ('---\n{"schema": "eav.series-outline/1", "title": "T", "language": "en",\n'
           ' "episodes": [{"n": 1, "title": "One", "script": "episodes/01.md"}],\n'
           ' "sources": [{"n": 1, "ref": "r"}]}\n---\n\nNotes, not spoken.\n')


def _record_film(root):
    """What `make --series` leaves: <root>/outline.md beside episodes/, and the production record's
    source.adapter.input_sha256 equal to series.scripts_sha256 of them (the film was built from these scripts)."""
    (root / "outline.md").write_text(OUTLINE, encoding="utf-8")
    _set_recorded(root, series.scripts_sha256(root / "outline.md"))


def _set_recorded(root, value, *, adapter=True):
    """Set (or, adapter=False, remove) the production record's adapter.input_sha256 as `make` stores it."""
    p = root / "record.json"
    rec = json.loads(p.read_text(encoding="utf-8"))
    if adapter:
        rec["source"]["adapter"] = {"id": "series", "version": 1, "input_sha256": value}
    else:
        rec["source"].pop("adapter", None)
    p.write_text(json.dumps(rec), encoding="utf-8")


def _bind(root, chapter_text, n=1, **over):
    """The scaffold's manifest and chapter text at the title root: chapter n is the text the ledger must cite."""
    (root / "chapters").mkdir(exist_ok=True)
    (root / "chapters" / f"{n:02d}.txt").write_bytes(chapter_text.encode())
    (root / "manifest.json").write_text(json.dumps({
        "schema": "eav.series-manifest/1", "title": "T", "source_ref": "r", "manuscript_sha256": MANUSCRIPT_SHA,
        "chapters": [{"n": n, "file": f"chapters/{n:02d}.txt",
                      "sha256": hashlib.sha256(chapter_text.encode()).hexdigest()}], **over}), encoding="utf-8")


def _face(root, key, scene="f01s014", **over):
    doc = {"key": key, "file": key + ".png", "kind": "still", "sha256": _sha(root, key), "sampled": 1, "pass": True,
           "needs_review": False, "expect_no_face": True, "faces_found": 0, "unreadable": False,
           "thresholds_calibrated": False, "calibrated_on": None, "version": facegate.VERSION,
           "code_sha256": facegate.CODE_SHA256, "thresholds": json.loads(json.dumps(facegate.THRESHOLDS)), **over}
    d = root / "qc" / "faces" / scene
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{key}.face.json").write_text(json.dumps(doc), encoding="utf-8")


def _first_key(plan):
    return f"f01s014-{plan['shots'][0]['n']}"


def test_no_clearance_is_held_with_reason(title):
    root, _, _ = title
    (root / "clearance.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    assert any("clearance" in r for r in pack["reasons"])


@pytest.mark.parametrize("body", ["{not json", "[]", '{"schema": "wrong"}', "{}", '"x"'])
def test_malformed_clearance_fails_closed(title, body):
    root, _, _ = title
    (root / "clearance.json").write_text(body, encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    assert any("clearance" in r for r in pack["reasons"])


def test_clearance_that_misses_an_active_region_holds(title):
    root, _, _ = title
    c = json.loads((root / "clearance.json").read_text(encoding="utf-8"))
    c["regions"] = c["regions"][:-1]
    (root / "clearance.json").write_text(json.dumps(c), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    assert any("clearance" in r and "region" in r for r in pack["reasons"])


def test_changed_evidence_voids_the_clearance(title, tmp_path):
    root, _, _ = title
    (tmp_path / "evidence" / "rights.json").write_text("{}", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False


def _clearance_reasons(pack):
    return [r for r in pack["reasons"] if r.startswith("clearance")]


def _script_reasons(pack):
    return [r for r in pack["reasons"] if r.startswith("script:")]


def test_a_film_built_from_the_scripts_on_disk_is_ready_with_script_ok(title):
    root, _, _ = title
    pack = seriespack.build(root, 1)
    now = series.scripts_sha256(root / "outline.md")
    assert pack["status"] == "ready_for_owner_review" and pack["script_ok"] is True and _script_reasons(pack) == []
    assert pack["script_binding"] == {"recorded": now, "now": now}
    saved = json.loads((root / "film" / "film-01" / "release-pack.json").read_text(encoding="utf-8"))
    assert saved["script_ok"] is True and saved["script_binding"] == pack["script_binding"]


def test_a_script_edited_after_the_record_was_built_holds(title):
    root, _, _ = title
    recorded = series.scripts_sha256(root / "outline.md")
    (root / "episodes" / "01.md").write_bytes(SCRIPT + b"One more sentence.\n")
    now = series.scripts_sha256(root / "outline.md")
    pack = seriespack.build(root, 1)
    why = _script_reasons(pack)
    assert pack["status"] == "held" and pack["script_ok"] is False and len(why) == 1, pack["reasons"]
    assert recorded[:12] in why[0] and now[:12] in why[0] and "rebuilt" in why[0] and "re-bound" in why[0]
    assert pack["script_binding"] == {"recorded": recorded, "now": now}


def test_an_edited_outline_holds_too(title):
    root, _, _ = title
    (root / "outline.md").write_text(OUTLINE.replace('"title": "T"', '"title": "T2"'), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and len(_script_reasons(pack)) == 1


def test_scripts_edited_and_the_clearance_rebound_still_holds(title, tmp_path):
    root, _, _ = title
    edited = SCRIPT + b"One more sentence.\n"
    (root / "episodes" / "01.md").write_bytes(edited)
    new = hashlib.sha256(edited).hexdigest()
    ev = tmp_path / "evidence" / "rights.json"
    doc = json.loads(ev.read_text(encoding="utf-8"))
    doc["input_sha256"] = new
    ev.write_text(json.dumps(doc), encoding="utf-8")
    res = sourcerights.check(ev, new)
    assert res["ok"], res["reasons"]
    (root / "clearance.json").write_text(json.dumps(res["clearance"]), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["clearance_ok"] is True                      # the owner's clearance now matches the edited script
    assert pack["status"] == "held" and pack["script_ok"] is False and len(_script_reasons(pack)) == 1   # the film is stale


def test_a_missing_outline_holds(title):
    root, _, _ = title
    (root / "outline.md").unlink()
    pack = seriespack.build(root, 1)
    why = _script_reasons(pack)
    assert pack["status"] == "held" and pack["script_ok"] is False and len(why) == 1 and "outline.md" in why[0], why
    assert pack["script_binding"]["now"] is None and pack["script_binding"]["recorded"] is not None


def test_an_outline_that_cannot_be_hashed_holds(title):
    root, _, _ = title
    (root / "episodes" / "01.md").unlink()                   # the outline names a script that is not there
    pack = seriespack.build(root, 1)
    why = _script_reasons(pack)
    assert pack["script_ok"] is False and any("ValueError" in r for r in why), why


def test_a_missing_production_record_holds(title):
    root, _, _ = title
    (root / "record.json").unlink()
    pack = seriespack.build(root, 1)
    why = _script_reasons(pack)
    assert pack["status"] == "held" and pack["script_ok"] is False and why and "record.json" in why[0], why
    assert pack["script_binding"]["recorded"] is None


@pytest.mark.parametrize("body", ["{torn", "null", "[]", '"x"', "{}", '{"source": []}', '{"source": {"adapter": "series"}}'])
def test_a_record_with_no_adapter_hash_holds(title, body):
    root, _, _ = title
    (root / "record.json").write_text(body, encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and len(_script_reasons(pack)) >= 1


def test_a_record_without_an_adapter_holds(title):
    root, _, _ = title
    _set_recorded(root, None, adapter=False)
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and _script_reasons(pack)


@pytest.mark.parametrize("bad", [12345, [1, 2], True, 0, {"x": 1}, None, ""])
def test_an_adapter_hash_of_the_wrong_type_holds(title, bad):
    root, _, _ = title
    _set_recorded(root, bad)
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and _script_reasons(pack), pack["reasons"]
    assert pack["script_binding"]["recorded"] is None


def test_an_adapter_hash_that_is_not_64_lowercase_hex_holds(title):
    root, _, _ = title
    good = series.scripts_sha256(root / "outline.md")
    for bad in (good[:63], good + "0", good.upper(), good[:63] + "g", " " + good, good + "\n"):
        _set_recorded(root, bad)
        pack = seriespack.build(root, 1)
        assert pack["status"] == "held" and pack["script_ok"] is False and _script_reasons(pack), bad


def test_a_script_edited_after_the_clearance_holds(title):
    root, _, _ = title
    (root / "episodes" / "01.md").write_bytes(SCRIPT + b"One more sentence.\n")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    why = _clearance_reasons(pack)
    assert len(why) == 1 and "script" in why[0] and "episodes/01.md" in why[0], why
    assert INPUT[:12] in why[0] and hashlib.sha256(SCRIPT + b"One more sentence.\n").hexdigest()[:12] in why[0]
    assert "re-clear" in why[0]


def test_a_clearance_bound_to_another_input_holds(title, tmp_path):
    root, _, _ = title
    other = hashlib.sha256(b"some other text\n").hexdigest()
    ev = tmp_path / "evidence" / "rights.json"
    doc = json.loads(ev.read_text(encoding="utf-8"))
    doc["input_sha256"] = other
    ev.write_text(json.dumps(doc), encoding="utf-8")
    res = sourcerights.check(ev, other)
    assert res["ok"], res["reasons"]               # a valid clearance, for a different text
    (root / "clearance.json").write_text(json.dumps(res["clearance"]), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    assert any("script" in r and other[:12] in r for r in _clearance_reasons(pack)), pack["reasons"]


def test_a_missing_script_holds_and_says_where_to_copy_it_from(title):
    root, _, _ = title
    (root / "episodes" / "01.md").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False
    why = _clearance_reasons(pack)
    assert len(why) == 1 and "episodes/01.md" in why[0] and "scaffold" in why[0], why
    assert pack["clearance_binding"] == {"script": "episodes/01.md", "sha256": None}


def test_a_script_that_cannot_be_read_holds(title):
    root, _, _ = title
    (root / "episodes" / "01.md").unlink()
    (root / "episodes" / "01.md").mkdir()           # a directory where the script should be
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and any("episodes/01.md" in r for r in _clearance_reasons(pack))


def test_the_script_name_comes_from_the_manifest_row(title):
    root, _, _ = title
    row = {"n": 1, "file": "chapters/001.txt", "sha256": "0" * 64}
    (root / "manifest.json").write_text(json.dumps({"chapters": [row]}), encoding="utf-8")
    assert any("episodes/001.md" in r for r in seriespack._clearance(root, None, 1)[0])   # 01.md is not the name here
    (root / "episodes" / "01.md").rename(root / "episodes" / "001.md")
    assert seriespack._clearance(root, None, 1)[0] == []


def test_the_script_name_falls_back_to_two_digits_without_a_manifest_row(title):
    root, _, _ = title
    for body in (None, "{torn", json.dumps({"chapters": []}), json.dumps({"chapters": [{"n": 1, "file": "x.txt"}]})):
        if body is None:
            (root / "manifest.json").unlink()
        else:
            (root / "manifest.json").write_text(body, encoding="utf-8")
        assert seriespack._clearance(root, None, 1)[0] == []


def test_the_pack_records_the_script_the_clearance_is_bound_to(title):
    root, _, _ = title
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review"
    assert pack["clearance_binding"] == {"script": "episodes/01.md", "sha256": INPUT}
    assert json.loads((root / "film" / "film-01" / "release-pack.json").read_text(encoding="utf-8"))["clearance_binding"] \
        == pack["clearance_binding"]
    (root / "episodes" / "01.md").write_bytes(b"changed")     # the binding records the script as it is now
    assert seriespack.build(root, 1)["clearance_binding"]["sha256"] == hashlib.sha256(b"changed").hexdigest()


def test_a_clearance_without_an_input_hash_holds_once(title):
    root, _, _ = title
    c = json.loads((root / "clearance.json").read_text(encoding="utf-8"))
    c.pop("input_sha256")
    (root / "clearance.json").write_text(json.dumps(c), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and len(_clearance_reasons(pack)) == 1, pack["reasons"]


@pytest.mark.parametrize("bad", [12345, [1, 2], 0, True, {"x": 1}])
def test_a_clearance_hash_of_the_wrong_type_holds(title, bad):
    root, _, _ = title
    c = json.loads((root / "clearance.json").read_text(encoding="utf-8"))
    c["input_sha256"] = bad
    (root / "clearance.json").write_text(json.dumps(c), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["clearance_ok"] is False and _clearance_reasons(pack), pack["reasons"]


def test_clearance_may_sit_in_a_clearance_key(title):
    root, _, _ = title
    c = json.loads((root / "clearance.json").read_text(encoding="utf-8"))
    (root / "clearance.json").write_text(json.dumps({"clearance": c}), encoding="utf-8")
    assert seriespack.build(root, 1)["clearance_ok"] is True


def test_open_sensitivity_item_holds(title):
    root, _, _ = title
    p = root / "film" / "film-01" / "sensitivity.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    left = doc["cleared"].pop()
    p.write_text(json.dumps(doc), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held"
    assert pack["sensitivity"][left] == "open"
    assert sum(v == "cleared" for v in pack["sensitivity"].values()) == len(doc["cleared"])
    assert any(left in r for r in pack["reasons"])


def test_no_sensitivity_file_leaves_every_item_open(title):
    root, _, _ = title
    (root / "film" / "film-01" / "sensitivity.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and set(pack["sensitivity"].values()) == {"open"}
    assert len(pack["sensitivity"]) >= 7


@pytest.mark.parametrize("doc", [{"cleared": "all", "by": "o", "quote": "q"}, {"cleared": [], "by": "", "quote": "q"},
                                 {"cleared": [1], "by": "o", "quote": "q"}, {"cleared": ["x"], "by": "o"}, [1]])
def test_malformed_sensitivity_file_clears_nothing(title, doc):
    root, _, _ = title
    ids = json.loads(seriespack.SENSITIVITY.read_text(encoding="utf-8"))["items"]
    p = root / "film" / "film-01" / "sensitivity.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and set(pack["sensitivity"].values()) == {"open"}
    assert any("sensitivity" in r for r in pack["reasons"]) and len(pack["sensitivity"]) == len(ids)


def test_cleared_needs_the_owners_name_and_words(title):
    root, _, _ = title
    p = root / "film" / "film-01" / "sensitivity.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    p.write_text(json.dumps({"cleared": doc["cleared"] + ["not-an-item"], "by": "owner", "quote": "ok"}), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review" and "not-an-item" not in pack["sensitivity"]


def test_missing_face_json_is_not_faceless(title):
    root, _, plan = title
    (root / "qc" / "faces" / "f01s014" / f"{_first_key(plan)}.face.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False
    assert any(_first_key(plan) in r for r in pack["reasons"])


def test_unreadable_still_is_not_faceless(title):
    root, _, plan = title
    _face(root, _first_key(plan), unreadable=True, **{"pass": False, "sampled": 0, "faces_found": 0})
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False
    # the same verdict even if a (wrong) pass flag were recorded
    _face(root, _first_key(plan), unreadable=True)
    assert seriespack.build(root, 1)["faceless_ok"] is False


def test_unreadable_json_verdict_is_not_faceless(title):
    root, _, plan = title
    (root / "qc" / "faces" / "f01s014" / f"{_first_key(plan)}.face.json").write_text("{torn", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False


@pytest.mark.parametrize("over", [{"faces_found": 1, "pass": False}, {"faces_found": 2}, {"pass": False},
                                  {"needs_review": True}, {"expect_no_face": False}, {"sampled": 0},
                                  {"faces_found": None}, {"pass": "yes"}])
def test_a_verdict_that_is_not_a_clean_faceless_pass_holds(title, over):
    root, _, plan = title
    _face(root, _first_key(plan), **over)
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False


def _wan_shot(plan):
    return next(s for s in plan["shots"] if s["motion"] == "wan")


def _still_shot(plan):
    return next(s for s in plan["shots"] if s["motion"] != "wan")


def test_a_face_in_any_clip_of_a_chain_holds(title):
    root, _, plan = title
    key = _keys(_wan_shot(plan))[1]
    _face(root, key, faces_found=1, **{"pass": False})
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False and any(key in r for r in pack["reasons"])


def test_a_stale_verdict_after_the_still_changed_holds(title):
    root, _, plan = title
    key = _keys(_still_shot(plan))[0]
    _media_path(root, key).write_bytes(b"the still was replaced")   # the old verdict judged other bytes
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False
    assert any(key in r and "stale" in r for r in pack["reasons"]), pack["reasons"]
    _face(root, key)   # re-judged: the verdict now binds the current bytes
    assert seriespack.build(root, 1)["status"] == "ready_for_owner_review"


def test_a_verdict_with_no_recorded_sha_is_stale(title):
    root, _, plan = title
    key = _keys(_still_shot(plan))[0]
    _face(root, key, sha256=None)
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and any(key in r and "stale" in r for r in pack["reasons"])


def test_a_partly_judged_wan_chain_holds(title):
    root, _, plan = title
    shot = _wan_shot(plan)
    base, tail = _keys(shot)
    (root / "qc" / "faces" / "f01s014" / f"{tail}.face.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False
    assert any(f"shot {shot['n']}" in r and "partly judged" in r for r in pack["reasons"]), pack["reasons"]
    assert any(tail in r for r in pack["reasons"])


def test_a_chain_clip_replaced_after_judging_holds(title):
    root, _, plan = title
    tail = _keys(_wan_shot(plan))[1]
    _media_path(root, tail).write_bytes(b"a new take")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and any(tail in r and "stale" in r for r in pack["reasons"])


def test_chain_verdicts_do_not_stand_in_for_a_missing_still_verdict(title):
    root, _, plan = title
    key = _keys(_still_shot(plan))[0]
    (root / "qc" / "faces" / "f01s014" / f"{key}.face.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and any(key in r and "missing" in r for r in pack["reasons"])


def test_a_shot_with_no_current_pick_holds(title, monkeypatch):
    root, _, plan = title
    real = cli._scene_face_media
    monkeypatch.setattr(cli, "_scene_face_media",
                        lambda rec, t, sid: ([m for m in real(rec, t, sid)[0] if m["key"] != _keys(_still_shot(plan))[0]], []))
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and any(f"shot {_still_shot(plan)['n']}" in r for r in pack["reasons"])


def test_media_the_picks_could_not_find_holds(title, monkeypatch):
    root, _, _ = title
    monkeypatch.setattr(cli, "_scene_face_media", lambda rec, t, sid: ([], ["shot 3: clip x is missing"]))
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and any("shot 3: clip x is missing" in r for r in pack["reasons"])


def test_a_pick_reader_that_fails_holds(title, monkeypatch):
    root, _, _ = title

    def boom(rec, t, sid):
        raise cli.Stop("picked still changed since it was picked", "pick again")
    monkeypatch.setattr(cli, "_scene_face_media", boom)
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False and any("picked still changed" in r for r in pack["reasons"])


def test_the_real_pick_reader_is_the_one_used(title, monkeypatch):
    """Unpatched, cli._scene_face_media reads the record: the Wan shots have no imported clips here, so they hold; a still
    put in the film's stills folder is found and judged by its sha256."""
    root, _, plan = title
    monkeypatch.setattr(cli, "_scene_face_media", REAL_SCENE_FACE_MEDIA)
    stills = root / "film" / "film-01" / "stills"
    stills.mkdir()
    for s in plan["shots"]:
        if s["motion"] != "wan":
            key = _keys(s)[0]
            (stills / f"{key}.png").write_bytes(_media_path(root, key).read_bytes())
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False
    assert any("film_clips" in r for r in pack["reasons"])
    skey = _keys(_still_shot(plan))[0]
    assert not any(skey in r for r in pack["reasons"]), pack["reasons"]
    (stills / f"{skey}.png").write_bytes(b"replaced")
    assert any(skey in r and "stale" in r for r in seriespack.build(root, 1)["reasons"])


def test_facegate_over_the_assembled_stills_folder_writes_the_verdicts_the_pack_reads(title, monkeypatch, tmp_path):
    """series-build.md's face-verdict instruction: a pick is a `<key>--cN` file, and `film --shots` links it into
    film/film-NN/stills as `<scene>-<n>` (os.link, else a copy: the same bytes). `facegate --expect-no-face --out
    qc/faces/<scene>` over that folder writes `<scene>-<n>.face.json` with the pick's sha256, which the pack accepts; the
    gate run over the pick itself writes `<key>--cN.face.json`, which the pack never reads."""
    import os
    import cv2
    import numpy as np
    root, run, plan = title
    monkeypatch.setattr(cli, "_scene_face_media", REAL_SCENE_FACE_MEDIA)
    picks, stills = root / "stills" / "job-1", root / "film" / "film-01" / "stills"
    picks.mkdir(parents=True)
    stills.mkdir()
    img = np.full((360, 640, 3), (90, 120, 150), np.uint8)
    keys = [_keys(s)[0] for s in plan["shots"] if s["motion"] != "wan"]
    for key in keys:
        (root / "qc" / "faces" / "f01s014" / f"{key}.face.json").unlink()
        pick = picks / f"{key}--c2.png"
        cv2.imwrite(str(pick), img)
        try:
            os.link(pick, stills / f"{key}.png")
        except OSError:
            (stills / f"{key}.png").write_bytes(pick.read_bytes())
    code, out = run("facegate", stills, "--out", root / "qc" / "faces" / "f01s014", "--expect-no-face")
    assert code == 0, out
    for key in keys:
        doc = json.loads((root / "qc" / "faces" / "f01s014" / f"{key}.face.json").read_text(encoding="utf-8"))
        assert doc["sha256"] == hashlib.sha256((picks / f"{key}--c2.png").read_bytes()).hexdigest()
        assert seriespack._verdict_problem(doc) is None
    reasons = seriespack.build(root, 1)["reasons"]
    assert not any(k in r for k in keys for r in reasons), reasons
    # the trap: gating the pick itself names the verdict after the candidate file, not the shot key
    assert run("facegate", picks / f"{keys[0]}--c2.png", "--out", tmp_path / "trap", "--expect-no-face")[0] == 0
    assert [p.name for p in (tmp_path / "trap").glob("*.face.json")] == [f"{keys[0]}--c2.face.json"]


def test_uncalibrated_face_gate_is_a_visible_note_not_a_certificate(title, tmp_path, monkeypatch):
    root, _, _ = title
    # the face calibration was carried over to the current facegate on 7 Dec 2026 (9ecb328), so the real record now
    # reads calibrated: this case points the gate at a missing record, the state the note exists for
    monkeypatch.setattr(calibrate, "CALIBRATION_DIR", tmp_path / "no-calibration")
    assert calibrate.status("face", dict(facegate.THRESHOLDS))["thresholds_calibrated"] is False
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review"
    assert pack["face_gate"]["thresholds_calibrated"] is False
    assert any("calibrat" in n.lower() and "not" in n.lower() for n in pack["notes"])


def _all_faces(root, plan, **over):
    for s in plan["shots"]:
        for key in _keys(s):
            _face(root, key, **over)


def test_a_verdict_files_own_calibrated_flag_is_not_trusted(title, monkeypatch):
    """The verdicts say thresholds_calibrated true, but the calibration record does not match the current gate."""
    root, _, plan = title
    _all_faces(root, plan, thresholds_calibrated=True, calibrated_on="cd" * 32)
    monkeypatch.setattr(calibrate, "status", lambda gate, thresholds, path=None: {"thresholds_calibrated": False,
                                                                                   "calibrated_on": None})
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review"          # a screening result: a note, not a hold
    assert pack["face_gate"]["thresholds_calibrated"] is False
    assert any("not calibrated" in n.lower() for n in pack["notes"])


def test_calibrated_is_recomputed_from_the_record_for_the_current_gate(title, monkeypatch):
    root, _, plan = title
    seen = []

    def status(gate, thresholds, path=None):
        seen.append((gate, thresholds))
        return {"thresholds_calibrated": True, "calibrated_on": "ab" * 32}
    monkeypatch.setattr(calibrate, "status", status)
    pack = seriespack.build(root, 1)
    assert pack["face_gate"]["thresholds_calibrated"] is True and seen == [("face", dict(facegate.THRESHOLDS))]
    assert not any("not calibrated" in n.lower() for n in pack["notes"])
    assert pack["face_gate"]["version"] == facegate.VERSION and pack["face_gate"]["code_sha256"] == facegate.CODE_SHA256
    # a held pack is never called calibrated, whatever the record says
    (root / "qc" / "faces" / "f01s014" / f"{_first_key(plan)}.face.json").unlink()
    held = seriespack.build(root, 1)
    assert held["status"] == "held" and held["face_gate"]["thresholds_calibrated"] is False


@pytest.mark.parametrize("over, word", [
    ({"version": facegate.VERSION - 1}, "version"),
    ({"code_sha256": "0" * 64}, "code"),
    ({"code_sha256": None}, "code"),
    ({"thresholds": {"step": 99}}, "thresholds"),
])
def test_a_verdict_of_another_gate_holds(title, over, word):
    root, _, plan = title
    _face(root, _first_key(plan), **over)
    pack = seriespack.build(root, 1)
    why = [r for r in pack["reasons"] if _first_key(plan) in r]
    assert pack["status"] == "held" and pack["faceless_ok"] is False, pack["reasons"]
    assert len(why) == 1 and "judge it again" in why[0] and word in why[0], why


@pytest.mark.parametrize("drop", ["version", "code_sha256", "thresholds"])
def test_a_verdict_without_the_gate_identity_fails_closed(title, drop):
    root, _, plan = title
    key = _first_key(plan)
    p = root / "qc" / "faces" / "f01s014" / f"{key}.face.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    del doc[drop]
    p.write_text(json.dumps(doc), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["faceless_ok"] is False


def test_a_verdict_named_after_a_pick_is_found_with_a_hint(title):
    """facegate names a verdict after the gated file's stem: <key>--c2.face.json is never read as <key>.face.json."""
    root, _, plan = title
    key = _first_key(plan)
    d = root / "qc" / "faces" / "f01s014"
    (d / f"{key}.face.json").rename(d / f"{key}--c2.face.json")
    pack = seriespack.build(root, 1)
    why = [r for r in pack["reasons"] if key in r and "no face verdict" in r]
    assert pack["status"] == "held" and len(why) == 1, pack["reasons"]
    assert f"{key}--c2.face.json" in why[0] and "stem" in why[0] and "<scene>-<n>" in why[0], why[0]


def test_a_missing_verdict_with_no_other_files_has_no_hint(title):
    root, _, plan = title
    key = _first_key(plan)
    (root / "qc" / "faces" / "f01s014" / f"{key}.face.json").unlink()
    why = [r for r in seriespack.build(root, 1)["reasons"] if key in r and "no face verdict" in r]
    assert len(why) == 1 and "found other verdicts" not in why[0]


def test_l12_advice_is_shown_with_the_pack_and_is_not_a_hold(title):
    root, _, plan = title
    from eav import claims
    sp = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    want = claims.l12_advice([sp], [])
    assert want, "the fixture's plan asks for faces in some shot, so the lint advises"
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review"          # advice, never a hold
    assert pack["l12_advice"] == want
    assert any("L12?" in n and all(line in n for line in want) for n in pack["notes"]), pack["notes"]
    saved = json.loads((root / "film" / "film-01" / "release-pack.json").read_text(encoding="utf-8"))
    assert saved["l12_advice"] == want


def test_l12_advice_reads_the_ledgers_people(title):
    root, _, plan = title
    from eav import claims
    ledger = root / "film" / "film-01" / "claims.json"
    doc = json.loads(ledger.read_text(encoding="utf-8"))
    before = seriespack.build(root, 1)["l12_advice"]
    sp = json.loads((root / "film" / "film-01" / "shots" / "f01s014.json").read_text(encoding="utf-8"))
    doc["people"] = ["Gandhiji"]
    ledger.write_text(json.dumps(doc), encoding="utf-8")
    assert seriespack.build(root, 1)["l12_advice"] == claims.l12_advice([sp], ["Gandhiji"]) and len(before) >= 1


def test_l12_lines_are_printed_by_series_pack(title):
    root, run, plan = title
    code, out = run("series-pack", "--root", root, "--film", 1)
    assert code == 0, out
    assert "L12?" in out and "asks for a face or a real person's likeness" in out, out


def test_claims_failure_holds(title):
    root, _, plan = title
    bad = _doc([{"id": "c1", "shot": _first_key(plan), "kind": "date", "text": "1998", "cite": "not in the chapter",
                 "hedge": None}])
    (root / "film" / "film-01" / "claims.json").write_text(json.dumps(bad), encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False
    assert any("cite not found" in r for r in pack["reasons"])


def test_missing_ledger_or_unapproved_plan_holds(title):
    root, _, _ = title
    (root / "film" / "film-01" / "claims.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False and any("claims" in r for r in pack["reasons"])
    (root / "film" / "film-01" / "claims.json").write_text(json.dumps(_doc([])), encoding="utf-8")
    assert seriespack.build(root, 1)["claims_ok"] is True
    (root / "film" / "film-01" / "shots" / "f01s014.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False and pack["faceless_ok"] is False


def test_a_pack_without_a_manifest_holds(title):
    root, _, _ = title
    (root / "manifest.json").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False
    assert any("manifest" in r for r in pack["reasons"]), pack["reasons"]


def test_an_unreadable_manifest_holds(title):
    root, _, _ = title
    (root / "manifest.json").write_text("{torn", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False and any("manifest" in r for r in pack["reasons"])


def test_a_manifest_bound_to_another_chapter_text_holds(title):
    root, _, _ = title
    _bind(root, "another chapter's words")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False
    assert any("manifest" in r and "chapter 1" in r for r in pack["reasons"]), pack["reasons"]
    _bind(root, CHAPTER, n=2)              # the right text, but as chapter 2: film 1 has no row
    assert seriespack.build(root, 1)["status"] == "held"
    _bind(root, CHAPTER)
    assert seriespack.build(root, 1)["status"] == "ready_for_owner_review"


def test_an_explicit_manifest_path_is_read(title, tmp_path):
    root, _, _ = title
    other = tmp_path / "m.json"
    (root / "manifest.json").rename(other)
    assert seriespack.build(root, 1)["status"] == "held"
    assert seriespack.build(root, 1, manifest_path=str(other))["status"] == "ready_for_owner_review"


def test_the_pack_rehashes_the_manifests_chapter_file(title):
    root, _, _ = title
    (root / "chapters" / "01.txt").write_text("edited after the scaffold", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False
    assert any("chapters/01.txt" in r and "sha256" in r for r in pack["reasons"]), pack["reasons"]
    (root / "chapters" / "01.txt").unlink()
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and any("chapters/01.txt" in r for r in pack["reasons"]), pack["reasons"]


@pytest.mark.parametrize("over", [{"manuscript_sha256": None}, {"title": ""}, {"source_ref": None}])
def test_a_stub_manifest_holds_the_pack(title, over):
    root, _, _ = title
    _bind(root, CHAPTER, **over)
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["claims_ok"] is False and any("manifest" in r for r in pack["reasons"])


def test_the_pack_records_the_manifest_it_read(title):
    root, _, _ = title
    pack = seriespack.build(root, 1)
    assert pack["manifest"] == {"path": "manifest.json", "manuscript_sha256": MANUSCRIPT_SHA,
                                "sha256": hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()}
    (root / "manifest.json").unlink()
    assert seriespack.build(root, 1)["manifest"] is None


def test_all_green_is_ready_for_owner_review_only(title):
    root, _, _ = title
    pack = seriespack.build(root, 1)
    assert pack["status"] == "ready_for_owner_review" and pack["reasons"] == []
    assert pack["claims_ok"] and pack["faceless_ok"] and pack["clearance_ok"]
    assert set(pack["sensitivity"].values()) == {"cleared"}
    assert set(pack) & FORBIDDEN_KEYS == set()
    assert json.loads((root / "film" / "film-01" / "release-pack.json").read_text(encoding="utf-8")) == pack
    assert pack["schema"] == "eav.release-pack/1"


def test_the_pack_never_claims_more_than_review(title):
    root, _, _ = title
    for text in (json.dumps(seriespack.build(root, 1)),
                 json.dumps(seriespack.build(root, 1, clearance_path=str(root / "nope.json")))):
        assert not any(w in text.lower() for w in ("published", "ready to publish", '"approved"', "scheduled"))
    assert seriespack.build(root, 1, clearance_path=str(root / "nope.json"))["status"] == "held"


def test_owner_files_are_never_edited(title):
    root, _, _ = title
    files = [root / "clearance.json", root / "film" / "film-01" / "sensitivity.json",
             root / "film" / "film-01" / "claims.json"]
    before = [f.read_bytes() for f in files]
    seriespack.build(root, 1)
    assert [f.read_bytes() for f in files] == before


def test_explicit_paths_override_the_defaults(title, tmp_path):
    root, _, _ = title
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "s.json").write_text(json.dumps({"cleared": [], "by": "o", "quote": "q"}), encoding="utf-8")
    pack = seriespack.build(root, 1, sensitivity_path=str(other / "s.json"))
    assert pack["status"] == "held" and set(pack["sensitivity"].values()) == {"open"}


def test_reference_list_covers_the_required_topics():
    doc = json.loads(seriespack.SENSITIVITY.read_text(encoding="utf-8"))
    assert doc["schema"] == "eav.series-sensitivity/1"
    ids = [i["id"] for i in doc["items"]]
    assert len(ids) == len(set(ids)) >= 7 and all(isinstance(i["text"], str) and i["text"] for i in doc["items"])
    text = " ".join(i["text"] for i in doc["items"])
    for w in ("Kashmir", "1984", "Emergency", "communal", "reconstruction", "synthetic", "IN, US, GB, SG, PH, TH",
              "graded wording", "private conversation", "living leader"):
        assert w.lower() in text.lower() or w == "graded wording", w


def test_film_not_in_the_plan_is_an_error(title):
    root, _, _ = title
    with pytest.raises(ValueError):
        seriespack.build(root, 9)


# ----------------------------------------------------------------------------- CLI
def test_series_pack_cli_prints_held_and_writes_the_pack(title):
    root, run, _ = title
    (root / "clearance.json").unlink()
    code, out = run("series-pack", "--root", root, "--film", 1)
    assert code == 5, out   # a hold is never read as success by an exit-code gate
    assert "held" in out and "clearance" in out and "Traceback" not in out
    assert json.loads((root / "film" / "film-01" / "release-pack.json").read_text(encoding="utf-8"))["status"] == "held"


def test_series_pack_cli_ready_and_explicit_files(title, tmp_path):
    root, run, _ = title
    code, out = run("series-pack", "--root", root, "--film", 1, "--clearance", root / "clearance.json",
                    "--sensitivity", root / "film" / "film-01" / "sensitivity.json")
    assert code == 0 and "ready_for_owner_review" in out, out
    assert "published" not in out.lower() and "approved" not in out.lower()


def test_series_pack_cli_film_not_in_the_plan_exits_2(title):
    root, run, _ = title
    code, out = run("series-pack", "--root", root, "--film", 9)
    assert code == 2 and "Traceback" not in out


def test_series_pack_cli_stops_without_a_title(tmp_path):
    from tests.test_cli import run
    code, out = run("series-pack", "--root", tmp_path / "none", "--film", 1)
    assert code == 2 and "Traceback" not in out


# ----------------------------------------------------------------------------- the reference list itself
@pytest.mark.parametrize("items", [[], [{"id": "a", "text": "t"}, {"id": "a", "text": "u"}], [{"id": "", "text": "t"}],
                                   [{"id": "a", "text": " "}], [{"id": "a"}], ["a"], [{"id": 1, "text": "t"}], None])
def test_a_malformed_reference_list_is_refused(title, tmp_path, monkeypatch, items):
    root, run, _ = title
    ref = tmp_path / "ref.json"
    ref.write_text(json.dumps({"schema": "eav.series-sensitivity/1", "items": items}), encoding="utf-8")
    monkeypatch.setattr(seriespack, "SENSITIVITY", ref)
    with pytest.raises(ValueError, match="sensitivity"):
        seriespack.build(root, 1)
    assert not (root / "film" / "film-01" / "release-pack.json").exists()
    code, out = run("series-pack", "--root", root, "--film", 1)
    assert code == 2 and "sensitivity" in out and "Traceback" not in out


def test_a_wrong_schema_or_unreadable_reference_list_is_refused(title, tmp_path, monkeypatch):
    root, _, _ = title
    ref = tmp_path / "ref.json"
    ref.write_text(json.dumps({"schema": "x", "items": [{"id": "a", "text": "t"}]}), encoding="utf-8")
    monkeypatch.setattr(seriespack, "SENSITIVITY", ref)
    with pytest.raises(ValueError, match="sensitivity"):
        seriespack.build(root, 1)
    monkeypatch.setattr(seriespack, "SENSITIVITY", tmp_path / "absent.json")
    with pytest.raises(ValueError, match="sensitivity"):
        seriespack.build(root, 1)


def _rebuilt_from(root, outline_text):
    """A film built from another outline: the record's hash is that outline's scripts_sha256, as `make --series` would store."""
    (root / "outline.md").write_text(outline_text, encoding="utf-8")
    _set_recorded(root, series.scripts_sha256(root / "outline.md"))


def test_an_outline_that_does_not_list_the_films_own_script_holds(title):
    root, _, _ = title
    (root / "episodes" / "other.md").write_bytes(b"Some other script.\n")
    _rebuilt_from(root, OUTLINE.replace("episodes/01.md", "episodes/other.md"))   # hash matches; episodes/01.md is unlisted
    pack = seriespack.build(root, 1)
    why = _script_reasons(pack)
    assert pack["status"] == "held" and pack["script_ok"] is False and len(why) == 1, pack["reasons"]
    assert "episodes/other.md" in why[0] and "episodes/01.md" in why[0]
    assert pack["script_binding"]["recorded"] == pack["script_binding"]["now"]     # the hashes agree; the entry does not


def test_an_outline_without_an_episode_numbered_n_holds(title):
    root, _, _ = title
    (root / "episodes" / "02.md").write_bytes(b"Two.\n")
    _rebuilt_from(root, OUTLINE.replace('"n": 1, "title"', '"n": 2, "title"').replace("episodes/01.md", "episodes/02.md"))
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and len(_script_reasons(pack)) == 1, pack["reasons"]


def test_the_outline_entry_is_found_by_n_not_by_position(title):
    root, _, _ = title
    (root / "episodes" / "02.md").write_bytes(b"Two.\n")
    outline = OUTLINE.replace('"episodes": [', '"episodes": [{"n": 2, "title": "Two", "script": "episodes/02.md"},')
    _rebuilt_from(root, outline)                      # film 1 is the second list entry: still its own script
    pack = seriespack.build(root, 1)
    assert pack["script_ok"] is True and pack["status"] == "ready_for_owner_review", pack["reasons"]


def test_a_json_null_record_holds(title):
    root, _, _ = title
    (root / "record.json").write_text("null", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and len(_script_reasons(pack)) == 1, pack["reasons"]


def test_a_deeply_nested_record_or_outline_holds_without_raising(title):
    root, _, _ = title
    (root / "record.json").write_text("[" * 200000, encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and any("RecursionError" in r for r in _script_reasons(pack))
    (root / "record.json").write_text(json.dumps({"source": {"adapter": {"input_sha256": "0" * 64}}}), encoding="utf-8")
    (root / "outline.md").write_text("---\n" + "[" * 200000 + "\n---\n", encoding="utf-8")
    pack = seriespack.build(root, 1)
    assert pack["status"] == "held" and pack["script_ok"] is False and any("RecursionError" in r for r in _script_reasons(pack))


def test_a_script_path_with_a_lone_surrogate_holds_and_the_pack_is_written(title):
    root, _, _ = title
    (root / "outline.md").write_text(OUTLINE.replace("episodes/01.md", "episodes/\\ud800"), encoding="utf-8")
    pack = seriespack.build(root, 1)           # raises UnicodeEncodeError if a reason echoes the path
    assert pack["status"] == "held" and pack["script_ok"] is False and _script_reasons(pack)
    saved = json.loads((root / "film" / "film-01" / "release-pack.json").read_bytes().decode("utf-8"))
    assert saved["script_ok"] is False
