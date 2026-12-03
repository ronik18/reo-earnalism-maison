"""The pilot fixture title: synthetic, labelled, en with translations[bn] (eav make P6, task 1)."""
import hashlib
import json
from pathlib import Path

from eav import cli, langtext, make, scenes, sources
from eav import text as text_mod

PILOT = "pilot-lantern-ferry"
HERE = Path(__file__).resolve().parent
FX = HERE / "fixtures" / "make" / PILOT
SKILL = HERE.parents[1]
REPO = SKILL.parents[1]


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def test_pilot_fixture_is_synthetic_and_dedicated():
    src = json.loads((FX / "source.json").read_text(encoding="utf-8"))
    assert src["fixture"] == "synthetic" and src["public_domain_evidence"] is True
    r = json.loads((FX / "rights.json").read_text(encoding="utf-8"))
    assert r["schema"] == "eav.source-rights/1" and r["basis"] == "public_domain"
    assert set(r["regions"]) == {"IN", "US", "GB", "SG", "PH", "TH"}
    assert all(v["status"] == "public_domain" for v in r["regions"].values())
    note = (FX / "evidence.txt").read_text(encoding="utf-8")
    assert "synthetic" in note and "CC0" in note and "No third-party work" in note
    assert r["evidence"][0]["sha256"] == sha256_file(FX / "evidence.txt")
    assert "Synthetic fixture text, CC0, written for tests" in (FX / "README.md").read_text(encoding="utf-8")


def test_pilot_export_validates_and_plans_two_scenes():
    src = cli._validate_export(FX / "source.json")
    assert src["edition_id"] == f"e-fixture-{PILOT}" and src["assets"] == [] and src["timing_maps"] == []
    assert [len(f["scenes"]) for f in scenes.plan_film(src, wpm=120)["films"]] == [2]
    digest = hashlib.sha256(json.dumps(src["units"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    assert src["content_sha256"] == digest


def test_pilot_shape_follows_the_giant_fixture():
    src = json.loads((FX / "source.json").read_text(encoding="utf-8"))
    assert len(src["units"]) == 1
    lens = [len(p["text"]) for p in src["units"][0]["paragraphs"]]
    for got, want in zip(lens, [105, 430, 330, 85, 195, 11]):
        assert abs(got - want) <= max(1, want * 0.10), lens


def test_pilot_bn_aligns_to_the_en_plan():
    src = json.loads((FX / "source.json").read_text(encoding="utf-8"))
    assert langtext.translation(src, "bn") is not None
    assert {"title", "author", "closing"} <= set(src["translations"]["bn"])
    plan = scenes.plan_film(src, wpm=120)
    assert langtext.scene_texts({"plan": plan}, src["translations"]["bn"], "bn")
    for u, tu in zip(src["units"], src["translations"]["bn"]["units"]):
        assert u["unit_id"] == tu["unit_id"]
        assert [p["anchor_id"] for p in u["paragraphs"]] == [p["anchor_id"] for p in tu["paragraphs"]]
        for p, tp in zip(u["paragraphs"], tu["paragraphs"]):
            assert len(text_mod.sentences(tp["text"])) == len(text_mod.sentences(p["text"]))
    letters = [c for p in tu["paragraphs"] for c in p["text"] if c.isalpha()]
    assert sum("ঀ" <= c <= "৿" for c in letters) / len(letters) > 0.9   # Bengali script


def test_pilot_text_leg_is_the_same_text():
    blocks = sources.parse_markdown((FX / "pilot.md").read_text(encoding="utf-8"))
    src = json.loads((FX / "source.json").read_text(encoding="utf-8"))
    assert [b["text"] for b in blocks if b["kind"] == "paragraph"] == \
        [p["text"] for u in src["units"] for p in u["paragraphs"] if p["kind"] == "paragraph"]


def test_pilot_rights_bind_the_text_leg_input():
    spec = make.source_spec(source=str(FX / "pilot.md"), series=False, slug=PILOT, source_lang="en", rights=None)
    assert json.loads((FX / "rights.json").read_text())["input_sha256"] == make._adapt(spec)["adapter"]["input_sha256"]


def test_title_only_in_tests():
    title = json.loads((FX / "frames.json").read_text(encoding="utf-8"))["title"]
    for base in (SKILL / "software" / "eav", SKILL / "references", SKILL / "SKILL.md"):
        files = [base] if base.is_file() else [p for p in base.rglob("*") if p.is_file()]
        assert not [p for p in files if title in p.read_text(encoding="utf-8", errors="ignore")
                    or PILOT in p.read_text(encoding="utf-8", errors="ignore")]


def test_fixture_not_copied_from_production():
    paras = [p["text"][:60] for u in json.loads((FX / "source.json").read_text())["units"] for p in u["paragraphs"]
             if len(p["text"]) > 40]
    prod = [p for p in (REPO / "production").rglob("*") if p.suffix in (".json", ".md") and p.is_file()]
    assert not [p for p in prod for s in paras if s in p.read_text(encoding="utf-8", errors="ignore")]
