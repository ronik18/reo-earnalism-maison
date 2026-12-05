import json

from eav import cli, identityfilm as idf


def shot(n, cos=0.8, off=(), judged=True):
    if not judged:
        return {"shot": n, "vs_anchor": None, "verdict": "review"}
    return {"shot": n, "verdict": "review" if off else "pass",
            "vs_anchor": {"identity_cos": cos, "off": list(off), "ear_ratio": 1.0, "torso_red_delta": 0.0}}


def scene(sid, shots, who="mother", not_run=None):
    doc = {"schema": "earnalism.audiovisual-identity.v1", "scene": sid, "not_run": not_run,
           "characters": {} if not_run else {who: {"shots": shots}}}
    return doc


def test_a_clean_film_passes():
    r = [scene(f"s{i}", [shot(1), shot(2)]) for i in range(5)]
    d = idf.roll_up(r)
    assert d["verdict"] == "pass" and not d["reasons"] and d["characters"]["mother"]["judged_scenes"] == 5


def test_a_scene_that_drifts_together_is_named_though_its_own_gate_only_reviews():
    r = [scene("s1", [shot(1), shot(2)]),
         scene("s2", [shot(1, off=["torso_red_delta"]), shot(2, off=["torso_red_delta"]), shot(3)]),   # 2 of 3 off
         scene("s3", [shot(1), shot(2, off=["ear_ratio"])])]   # 1 of 2 is exactly half: drifts
    d = idf.roll_up(r)
    assert d["verdict"] == "review"
    assert d["characters"]["mother"]["costume_drift"] == ["s2", "s3"]
    assert d["characters"]["mother"]["scenes"]["s2"]["costume_drift"] == ["torso_red_delta off the anchor in 2 of 3 judged shot(s)"]
    assert any("costume drifts from the anchor in scene(s) s2, s3" in x for x in d["reasons"])
    r2 = [scene("s1", [shot(1), shot(2), shot(3, off=["ear_ratio"])])]   # 1 of 3: one stray shot is not drift
    assert idf.roll_up(r2)["characters"]["mother"]["costume_drift"] == []


def test_a_face_outlier_needs_four_scenes_and_is_advisory():
    cos = [0.80, 0.82, 0.79, 0.81, 0.35]
    d = idf.roll_up([scene(f"s{i}", [shot(1, c)]) for i, c in enumerate(cos)])
    assert d["characters"]["mother"]["face_outliers"] == ["s4"] and d["verdict"] == "review"
    assert any("advisory" in x for x in d["reasons"])
    few = idf.roll_up([scene(f"s{i}", [shot(1, c)]) for i, c in enumerate(cos[:3] + [0.2])][:3])
    assert few["characters"]["mother"]["face_outliers"] == []   # under four scenes: nothing is flagged


def test_unjudged_and_not_run_scenes_are_never_a_pass():
    r = [scene("s1", [shot(1)]), scene("s2", [shot(1, judged=False)]), scene("s3", [], not_run="weights missing")]
    d = idf.roll_up(r)
    assert d["verdict"] == "review" and d["characters"]["mother"]["unjudged"] == ["s2"]
    assert d["not_run_scenes"] == {"s3": "weights missing"}
    assert idf.roll_up([scene("s1", [], not_run="weights missing")])["verdict"] == "not_run"
    assert idf.roll_up([])["verdict"] == "not_run"
    assert idf.roll_up([scene("s1", [shot(1, judged=False)])])["verdict"] == "not_run"   # nothing was ever judged


def test_two_characters_are_rolled_up_separately():
    a = scene("s1", [shot(1, off=["ear_ratio"])], who="mother")
    a["characters"]["girl"] = {"shots": [shot(1)]}
    d = idf.roll_up([a])
    assert d["characters"]["mother"]["costume_drift"] == ["s1"] and d["characters"]["girl"]["costume_drift"] == []


def test_the_command_reads_reports_and_writes_one_file(tmp_path, capsys):
    ident = tmp_path / "qc" / "identity"
    ident.mkdir(parents=True)
    for i in range(2):
        d = scene(f"s{i}", [shot(1, off=["ear_ratio"] if i else [])])
        (ident / f"s{i}.json").write_text(json.dumps(d))
    (ident / "stray.json").write_text(json.dumps({"schema": "other"}))   # not an identity report: ignored
    assert cli.main(["identity-film", "--root", str(tmp_path)]) == 0
    out = json.loads((tmp_path / "qc" / "identity-film.json").read_text())
    assert out["schema"] == idf.SCHEMA and out["scenes"] == ["s0", "s1"] and out["verdict"] == "review"
    assert "Film identity: review" in capsys.readouterr().out
