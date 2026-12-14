"""langtext: a derived language's text from the export's translations only, aligned to the source plan by anchor, and
its labelled child root. Nothing here translates, and nothing reaches a network or a provider."""
import ast
import copy
import io
import json
import tokenize
from pathlib import Path

import pytest

from eav import cli, languages, langtext, scenes
from eav.makestate import AI_LABEL
from eav.record import Record, sha256_file
from tests.test_cli import run

EN = "The red bird sat on the old wall and sang a long clear song to the whole quiet town today."
BN = "লাল পাখিটি পুরনো দেয়ালে বসে সারা শান্ত শহরকে একটি লম্বা গান শোনাল।"
SHORT_EN, SHORT_BN = "A small start.", "একটি ছোট শুরু।"
LONG_N = 30   # sentences of one paragraph: long enough that the planner splits it across scenes


def paras(n, en=True):
    return " ".join([EN if en else BN] * n)


def make_source(lang_bn=True, long_bn_n=LONG_N):
    units = [{"unit_id": "u-1", "title": "One", "paragraphs": [
        {"anchor_id": "a-head", "kind": "heading", "text": "Part one."},
        {"anchor_id": "a-short", "kind": "paragraph", "text": SHORT_EN},
        {"anchor_id": "a-long", "kind": "paragraph", "text": paras(LONG_N)}]}]
    src = {"language": "en", "edition_id": "e-1", "revision_id": "r-1", "content_sha256": "c" * 64,
           "rights": {"reader": ["preview", "read"]}, "public_domain_evidence": True, "state": "live",
           "assets": [], "timing_maps": [], "units": units}
    if lang_bn:
        src["translations"] = {"bn": {"title": "শিরোনাম", "units": [{"unit_id": "u-1", "paragraphs": [
            {"anchor_id": "a-head", "kind": "heading", "text": "প্রথম অংশ।"},
            {"anchor_id": "a-short", "kind": "paragraph", "text": SHORT_BN},
            {"anchor_id": "a-long", "kind": "paragraph", "text": paras(long_bn_n, en=False)}]}]}}
    return src


def plan_of(src):
    return {"plan": scenes.plan_film(src), "voice": {}, "wpm": 120, "language": src["language"]}


@pytest.fixture
def src():
    return make_source()


def init_root(tmp_path, src, name="titles/demo"):
    p = tmp_path / "export.json"
    p.write_text(json.dumps(src, ensure_ascii=False), encoding="utf-8")
    root = tmp_path / name
    assert run("init", "--pipeline", "legacy", p, "--root", root, "--slug", "demo")[0] == 0
    assert run("plan", "--root", root)[0] == 0
    return root


def test_fixture_plan_splits_the_long_paragraph(src):
    blocks = [b["anchor_id"] for f in plan_of(src)["plan"]["films"] for s in f["scenes"] for b in s["blocks"]]
    assert blocks.count("a-long") >= 2, "the fixture must exercise a paragraph split across scenes"


def test_text_only_from_translations(src):
    assert langtext.translation(src, "bn") is src["translations"]["bn"]
    assert langtext.translation(src, "en") is None             # the source language's units are never read
    none = {k: v for k, v in src.items() if k != "translations"}
    assert langtext.translation(none, "bn") is None
    empty = copy.deepcopy(src)
    empty["translations"]["bn"]["units"] = [{"unit_id": "u-1", "paragraphs": []}]
    assert langtext.translation(empty, "bn") is None
    blank = copy.deepcopy(src)
    blank["translations"]["bn"]["units"][0]["paragraphs"][0]["text"] = "  "
    assert langtext.translation(blank, "bn") is not None       # the other paragraphs still carry text
    for bad in ({"translations": []}, {"translations": {"bn": "text"}}, {"translations": None}):
        assert langtext.translation({**src, **bad}, "bn") is None


BANNED = ("translate", "googletrans", "deep_translator", "deepl", "openai", "anthropic", "requests", "urllib", "http",
          "socket", "subprocess", "eleven", "modal", "httpx", "ssl")


def test_never_invents_text(tmp_path, src):
    code = Path(langtext.__file__).read_text(encoding="utf-8")
    tree = ast.parse(code)
    names = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            names += [n.module or ""] + [a.name for a in n.names]
        elif isinstance(n, ast.Call):
            f = n.func
            names.append(f.id if isinstance(f, ast.Name) else getattr(f, "attr", ""))
    for name in names:
        assert not any(b in name.lower() for b in BANNED), name
    for tok in tokenize.generate_tokens(io.StringIO(code).readline):
        if tok.type == tokenize.STRING:
            assert "http" not in tok.string.lower()
    root = init_root(tmp_path, make_source(lang_bn=False))
    with pytest.raises(langtext.NoTranslation):
        langtext.derived_src(root, "bn")


def test_scene_texts_by_anchor(src):
    plan = plan_of(src)
    out = langtext.scene_texts(plan, src["translations"]["bn"], "bn")
    tr = {p["anchor_id"]: p["text"] for p in src["translations"]["bn"]["units"][0]["paragraphs"]}
    got = {}
    for sc in out.values():
        for b in sc["blocks"]:
            got.setdefault(b["anchor_id"], []).append(b["text"])
    assert " ".join(got["a-head"]) == tr["a-head"] and " ".join(got["a-short"]) == tr["a-short"]
    assert " ".join(got["a-long"]) == tr["a-long"] and len(got["a-long"]) >= 2
    for f in plan["plan"]["films"]:
        for sc in f["scenes"]:
            o = out[sc["scene_id"]]
            assert [b["anchor_id"] for b in o["blocks"]] == [b["anchor_id"] for b in sc["blocks"]]
            assert [b["kind"] for b in o["blocks"]] == [b["kind"] for b in sc["blocks"]]
            assert o["text"] == "\n\n".join(b["text"] for b in o["blocks"])
    # a split paragraph is cut at the source's sentence index
    first = next(s for s in plan["plan"]["films"][0]["scenes"] if any(b["anchor_id"] == "a-long" for b in s["blocks"]))
    n = len(langtext.sentences(next(b for b in first["blocks"] if b["anchor_id"] == "a-long")["text"]))
    assert len(langtext.sentences(next(b for b in out[first["scene_id"]]["blocks"]
                                       if b["anchor_id"] == "a-long")["text"])) == n


def test_missing_anchor_is_unaligned(src):
    bad = copy.deepcopy(src["translations"]["bn"])
    del bad["units"][0]["paragraphs"][1]
    with pytest.raises(langtext.Unaligned) as e:
        langtext.scene_texts(plan_of(src), bad, "bn")
    assert e.value.anchor == "a-short"


def test_split_paragraph_needs_equal_sentences(src):
    for n in (LONG_N - 1, LONG_N + 1):
        with pytest.raises(langtext.Unaligned) as e:
            langtext.scene_texts(plan_of(src), make_source(long_bn_n=n)["translations"]["bn"], "bn")
        assert e.value.anchor == "a-long" and "sentence count differs" in e.value.why
    ok = langtext.scene_texts(plan_of(src), make_source(long_bn_n=LONG_N)["translations"]["bn"], "bn")
    assert ok


def test_whole_paragraph_needs_no_equal_sentences(src):
    tr = copy.deepcopy(src["translations"]["bn"])
    tr["units"][0]["paragraphs"][1]["text"] = SHORT_BN + " " + SHORT_BN      # the short paragraph is whole in a scene
    out = langtext.scene_texts(plan_of(src), tr, "bn")
    assert any(SHORT_BN + " " + SHORT_BN in s["text"] for s in out.values())


def test_wrong_script_refused(src):
    bad = copy.deepcopy(src["translations"]["bn"])
    bad["units"][0]["paragraphs"][1]["text"] = SHORT_EN
    with pytest.raises(langtext.Unaligned) as e:
        langtext.scene_texts(plan_of(src), bad, "bn")
    assert e.value.anchor == "a-short" and "script" in e.value.why
    assert languages.script("en") is None   # a language with no script block is never refused for its script


def test_child_src_is_labelled(tmp_path, src):
    root = init_root(tmp_path, src)
    doc = langtext.derived_src(root, "bn")
    assert doc["ai_translation"] is True and doc["label"] == AI_LABEL == "AI translation"
    assert doc["language"] == "bn" and doc["edition_id"] == src["edition_id"]
    assert doc["derived_from"] == {"root": "../..", "edition_id": "e-1", "lang": "bn",
                                   "source_sha256": sha256_file(root / "source.json")}
    assert doc["units"] == src["translations"]["bn"]["units"]
    for k in ("rights", "public_domain_evidence", "state", "revision_id", "content_sha256"):
        assert doc[k] == src[k]
    out = root / "langs" / "bn" / "make" / "src.json"
    cli._write_json(out, doc)
    assert cli._validate_export(out)["language"] == "bn"


def child_src_path(tmp_path, src):
    root = init_root(tmp_path, src)
    out = root / "langs" / "bn" / "make" / "src.json"
    cli._write_json(out, langtext.derived_src(root, "bn"))
    return root, out


@pytest.mark.parametrize("mutate", [
    lambda d: d.update(ai_translation=False),
    lambda d: d.update(label="Translation"),
    lambda d: d["derived_from"].update(source_sha256="0" * 64),
    lambda d: d["units"][0]["paragraphs"][0].update(text="অন্য পাঠ।"),
    lambda d: d["derived_from"].update(root="../nowhere"),
])
def test_forged_child_src_refused(tmp_path, src, mutate):
    _, out = child_src_path(tmp_path, src)
    doc = json.loads(out.read_text(encoding="utf-8"))
    mutate(doc)
    cli._write_json(out, doc)
    with pytest.raises(cli.Stop):
        cli._validate_export(out)


def test_child_plan_same_scene_ids(tmp_path, src):
    root = init_root(tmp_path, src)
    code, out = run("lang-root", "--root", root, "--lang", "bn")
    assert code == 0, out
    child = root / "langs" / "bn"
    sp, cp = json.loads((root / "plan.json").read_text()), json.loads((child / "plan.json").read_text())
    assert cp["language"] == "bn" and cp["wpm"] == sp["wpm"]
    assert [f["unit_ids"] for f in cp["plan"]["films"]] == [f["unit_ids"] for f in sp["plan"]["films"]]
    ids = lambda p: [(s["scene_id"], s["anchor_ids"], s["flag"]) for f in p["plan"]["films"] for s in f["scenes"]]
    assert ids(cp) == ids(sp)
    assert all(s["text"] != t["text"] for f, g in zip(cp["plan"]["films"], sp["plan"]["films"])
               for s, t in zip(f["scenes"], g["scenes"]))
    assert cp["voice"]["profile"] == languages.story_profile("bn") != sp["voice"]["profile"]
    rec = Record.load(child)
    assert rec.data["source"]["ai_translation"] is True and rec.data["source"]["label"] == AI_LABEL
    assert rec.data["source"]["derived_from"]["source_sha256"] == sha256_file(root / "source.json")
    ev = [(e["stage"], e["result"]) for e in rec.data["events"]]
    assert ev[:3] == [("init", "ok"), ("plan", "ok"), ("lang", "derived")] or ev[-3:] == [
        ("init", "ok"), ("plan", "ok"), ("lang", "derived")]
    d = next(e["detail"] for e in rec.data["events"] if e["stage"] == "lang")
    assert d == {"lang": "bn", "source_sha256": sha256_file(root / "source.json"),
                 "plan_sha256": sha256_file(child / "plan.json")}
    assert json.loads((child / "source.json").read_text())["language"] == "bn"


def test_lang_root_never_overwrites(tmp_path, src):
    root = init_root(tmp_path, src)
    assert run("lang-root", "--root", root, "--lang", "bn")[0] == 0
    child = root / "langs" / "bn"
    before = {p: p.read_bytes() for p in child.rglob("*") if p.is_file()}
    code, out = run("lang-root", "--root", root, "--lang", "bn")   # the same source: a no-op
    assert code == 0 and "nothing changed" in out
    assert before == {p: p.read_bytes() for p in child.rglob("*") if p.is_file()}
    old = sha256_file(root / "source.json")
    changed = json.loads((root / "source.json").read_text(encoding="utf-8"))
    changed["translations"]["bn"]["units"][0]["paragraphs"][1]["text"] = "একটি অন্য শুরু।"
    cli._write_json(root / "source.json", changed)
    code, out = run("lang-root", "--root", root, "--lang", "bn")
    assert code == 2 and old in out and sha256_file(root / "source.json") in out
    assert before == {p: p.read_bytes() for p in child.rglob("*") if p.is_file()}


def test_lang_root_holds_without_text_and_without_alignment(tmp_path):
    root = init_root(tmp_path, make_source(lang_bn=False))
    code, out = run("lang-root", "--root", root, "--lang", "bn")
    assert code == 2 and "held_no_text" in out and not (root / "langs").exists()
    root2 = init_root(tmp_path, make_source(long_bn_n=LONG_N - 1), name="titles/other")
    code, out = run("lang-root", "--root", root2, "--lang", "bn")
    assert code == 2 and "a-long" in out and not (root2 / "langs").exists()


def test_lang_root_of_an_unfinished_child_is_refused(tmp_path, src):
    root = init_root(tmp_path, src)
    assert run("lang-root", "--root", root, "--lang", "bn")[0] == 0
    rec_p = root / "langs" / "bn" / "record.json"
    doc = json.loads(rec_p.read_text())
    doc["events"] = [e for e in doc["events"] if e["stage"] != "lang"]
    rec_p.write_text(json.dumps(doc))
    code, out = run("lang-root", "--root", root, "--lang", "bn")
    assert code == 2 and "unfinished" in out


def test_derived_src_needs_the_source_anchors_and_units_in_order(tmp_path, src):
    root = init_root(tmp_path, src)
    cur = json.loads((root / "source.json").read_text(encoding="utf-8"))
    ps = cur["translations"]["bn"]["units"][0]["paragraphs"]
    ps[0], ps[1] = ps[1], ps[0]
    cli._write_json(root / "source.json", cur)
    with pytest.raises(langtext.Unaligned) as e:
        langtext.derived_src(root, "bn")
    assert e.value.anchor == "a-head"
    ps[0], ps[1] = ps[1], ps[0]
    cur["translations"]["bn"]["units"][0]["unit_id"] = "u-9"
    cli._write_json(root / "source.json", cur)
    with pytest.raises(langtext.Unaligned):
        langtext.derived_src(root, "bn")
