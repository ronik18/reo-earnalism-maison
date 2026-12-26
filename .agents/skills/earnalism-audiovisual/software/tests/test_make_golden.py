"""Dry-run goldens of `eav make`: The Selfish Giant (en) and ঠাকুর্দ্দা (bn, with the English AI translation) walked from
`make` to the owner's G6 wait with stub providers, no network and no spend, every owner wait met by a scripted owner.

The goldens (tests/fixtures/make/<slug>/golden.json) are the transcript of waits `make` printed, in order. They are
rewritten only by `EAV_UPDATE_GOLDENS=1`, which fails under CI; read a rewritten golden against design section 4.7 (the gate
order) before keeping it. The fixture sources are the first paragraphs of the production exports (public domain,
read once; edition_id e-fixture-<slug>, a recomputed content_sha256, no assets or timing maps)."""
import hashlib
import json
import os
import re
import shutil
import socket
import sys
import threading
from pathlib import Path
from unittest import mock

import pytest

from eav import (cli, eleven, make, makeinputs, makequote, makereview, makestate, narrorder, orchestrate, promo,
                 record as record_mod, rubric, scenes, sources, stylepacks)
from eav.record import Record

from tests import _media
from tests._makeharness import FIXTURES, OWNER, WEAK, Harness, StubRunner

CASES = {"the-selfish-giant": ["en"], "thakurda": ["bn", "en"], "text-giant": ["en"], "series-tides": ["en"]}
BNEN = "thakurda-bnen"   # P4: thakurda with a cleared translations.en, so en is a derived language with its own lane
GOLDENS = {**CASES, BNEN: ["bn", "en"]}
KINDS = {"the-selfish-giant": "maison_export", "thakurda": "maison_export", "text-giant": "text",
         "series-tides": "series", BNEN: "maison_export"}
ADAPTERS = ("text-giant", "series-tides")
# P5 (Task 12): the P5-aware drives, each golden under fixtures/make/<name>/golden.json, walked with Harness(p5=True):
# the deliberately weak two-episode title (its rubric holds G5 until the named actors fix it), the Giant and bn+en
P5_GOLDENS = {"weak-giant": {"slug": "weak-giant", "langs": ["en"], "faults": WEAK},
              "giant-p5": {"slug": "the-selfish-giant", "langs": ["en"], "faults": ()},
              "thakurda-bnen-p5": {"slug": BNEN, "langs": ["bn", "en"], "faults": ()}}
ROOT_TOKEN, SHA_TOKEN, TMP_TOKEN = "@@ROOT@@", "@@SHA@@", "@@TMP@@"
# the owner's waits, in design section 4.7 order (see test below): P3 first has the owner confirm the treatment with its
# style pack, the cast and the score arc (three steps, R7), each a wait with no gate, then the quote and the rest as in P2
INPUT_WAITS = [("quote", None, "reviewer")] * 3
DESIGNED_ORDER = ["confirm", "confirm", "confirm", "G2", "G3", "G2", "pick", "G5", "G6"]


# ------------------------------------------------------------------------------------------------ golden plumbing
def update_requested() -> bool:
    """EAV_UPDATE_GOLDENS=1 asks to rewrite the goldens; it is refused under CI (a CI run only ever compares)."""
    if os.environ.get("EAV_UPDATE_GOLDENS") != "1":
        return False
    if os.environ.get("CI"):
        pytest.fail("EAV_UPDATE_GOLDENS=1 is not allowed under CI: goldens are rewritten by hand, read, and committed")
    return True


def pattern_of(text, root, base=None) -> str:
    """A regex for one `next` text: the root path, the checkout it sits in (the owner's own folder for a text or
    series source lives there) and any 64-hex sha become placeholders, the rest is literal."""
    t = str(text).replace(str(root), ROOT_TOKEN)
    if base is not None:
        t = t.replace(str(base), TMP_TOKEN)
    t = re.sub(r"[0-9a-f]{64}", SHA_TOKEN, t)
    return re.escape(t).replace(ROOT_TOKEN, "<ROOT>").replace(TMP_TOKEN, "<TMP>").replace(SHA_TOKEN, "[0-9a-f]{64}")


def matches(pattern, text, root, base=None) -> bool:
    pattern = pattern.replace("<ROOT>", re.escape(str(root)))
    if base is not None:
        pattern = pattern.replace("<TMP>", re.escape(str(base)))
    return re.fullmatch(pattern, text) is not None


# The toolchain the committed make goldens (and the P4/P5 pins of their waits) match exactly on: the numpy/ffmpeg/Python
# block fixtures/p3/frozen.json (scene_mix) and fixtures/p5/frozen.json (cards) record, the pilot golden's too
# (test_goldens_toolchain_is_the_recorded_one). The goldens carry figures make measures on the harness's synthetic
# media (mask_measured); those are compared exactly only on this toolchain.
GOLDENS_TOOLCHAIN = {"numpy": "2.5.3",
                     "ffmpeg": "ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2023 the FFmpeg developers",
                     "python": "3.13"}
_NUM = r"\d+(?:\\?\.\d+)?"   # a figure, plain or as pattern_of escapes it ("3.3111" or "3\.3111")
# The figures a wait text carries that come from the timing measured on the synthetic narration and media (numpy
# tones, ffmpeg renders), not from the fixture text or the script: a film's measured quote figure and its CU, any US$
# amount (the measured quote and the shot plans' re-priced worst case) and the episode score. Credit counts ("at most N
# credits"), shot counts and keys, seeds, scene and film numbers are text or script derived and stay exact.
MEASURED = re.compile(r"(figure_(?:usd|cu)\\? |US\\?\$|episode\\? score\\? )" + _NUM)


def mask_measured(text) -> str:
    """A wait text or next_pattern with each measured figure (MEASURED) made <N>; everything else is kept."""
    return MEASURED.sub(lambda m: m.group(1) + "<N>", str(text))


def mask_measured_tree(obj):
    """mask_measured over every string of a JSON-able value."""
    if isinstance(obj, str):
        return mask_measured(obj)
    if isinstance(obj, dict):
        return {k: mask_measured_tree(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [mask_measured_tree(v) for v in obj]
    return obj


def next_matches(pattern, text, root, base=None, exact=True) -> bool:
    """A golden's next_pattern against a live `next` text: exactly on the goldens' recorded toolchain (`exact`), else
    equal once the measured figures are masked on both sides (the structure, every other figure and word exact)."""
    if exact:
        return matches(pattern, text, root, base)
    return mask_measured(pattern_of(text, root, base)) == mask_measured(pattern)


_LIVE_PATTERNS = {}   # golden name -> the first live walk's patterns this process compared off the recorded toolchain


def golden_doc(h, rows) -> dict:
    q = h.first_quote
    return {"slug": h.slug, "source_kind": h.kind, "langs": h.langs,
            "quote": {"credits": q["eleven"]["credits"], "complete": q["complete"],
                      "basis": make._quote_block(q)["basis"]},
            "transcript": [{"stage": r["stage"], "gate": r["gate"], "waiting_on": r["waiting_on"],
                            **({"lang": r["lang"]} if r.get("lang") else {}),
                            "next_pattern": pattern_of(r["next"], h.root, h.d)} for r in rows]}


def golden_path(slug) -> Path:
    return FIXTURES / slug / "golden.json"


def frozen_goldens() -> dict:
    """The five goldens P5 must not change ({slug: their pinned sha256, rows, patterns}), from fixtures/p5/frozen.json."""
    from tests.test_p5_characterization import frozen
    return frozen()["goldens"]


def write_golden(name, doc) -> None:
    """The update helper (EAV_UPDATE_GOLDENS=1 only): writes the golden of `name`, and refuses the five P5 froze."""
    if name in frozen_goldens():
        pytest.fail(f"{name} is one of the five goldens P5 froze (fixtures/p5/frozen.json): it is never rewritten")
    golden_path(name).parent.mkdir(exist_ok=True)
    golden_path(name).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def load_golden(slug) -> dict:
    return json.loads(golden_path(slug).read_text(encoding="utf-8"))


def walk(tmp_path, slug):
    """The harness walked from the first make run to the owner's G6 wait (bn+en: the source, then the en lane); a P5
    golden (P5_GOLDENS) as a P5-aware title (walk_p5)."""
    if slug in P5_GOLDENS:
        return walk_p5(tmp_path, slug)[:2]
    h = Harness(tmp_path, slug, GOLDENS[slug], source_kind=KINDS[slug])
    return h, h.drive(until_gate="G6", max_runs=80)


@pytest.fixture(scope="module")
def walked(tmp_path_factory):
    """Each golden title walked once for the module: {slug: (harness, transcript rows)} (the walks take seconds each;
    the tests that change the run build their own)."""
    cache = {}

    def get(slug):
        if slug not in cache:
            cache[slug] = walk(tmp_path_factory.mktemp(slug), slug)
        return cache[slug]
    return get


def assert_matches_golden(h, rows, name=None):
    """The walk against the committed golden: row for row, each next text matching its pattern exactly on the goldens'
    recorded toolchain; on another numpy/ffmpeg build the measured figures are masked (next_matches) and, when this
    process walks the same golden again, the two walks' patterns must be identical figures and all (determinism)."""
    g = load_golden(name or h.slug)
    exact = _media.on_recorded_toolchain(GOLDENS_TOOLCHAIN)
    assert [r["stage"] for r in rows] == [t["stage"] for t in g["transcript"]]
    for n, (r, t) in enumerate(zip(rows, g["transcript"]), 1):
        assert (r["stage"], r["gate"], r["waiting_on"]) == (t["stage"], t["gate"], t["waiting_on"]), f"row {n}"
        assert r.get("lang") == t.get("lang"), f"row {n}"
        assert next_matches(t["next_pattern"], r["next"], h.root, h.d, exact), \
            f"row {n}: {r['next']!r} vs {t['next_pattern']!r}"
    assert len(rows) == len(g["transcript"])
    if not exact:
        live = [pattern_of(r["next"], h.root, h.d) for r in rows]
        assert _LIVE_PATTERNS.setdefault(name or h.slug, live) == live, "two walks measured different figures"
    doc = golden_doc(h, rows)
    assert (doc["slug"], doc["langs"], doc["quote"]) == (g["slug"], g["langs"], g["quote"])
    assert doc["source_kind"] == g.get("source_kind", "maison_export")


def expected_order(slug) -> list:
    """The designed waits of a title, money, rights, publishing (the owner) and creative (an independent reviewer):
    G1 first (the rights evidence or the script sign-off) for an adapter source; a derived language (bn+en) adds its
    own G3 and G5 after the source's G5, before G6 (no standing approval)."""
    if slug == BNEN:
        return DESIGNED_ORDER[:-1] + ["G3", "G5"] + DESIGNED_ORDER[-1:]
    if slug in P5_GOLDENS:   # P5: each language's promo drafts (bn, then en) are reviewed before G6
        return expected_order(P5_GOLDENS[slug]["slug"] if slug != "weak-giant" else "the-selfish-giant")[:-1] + [
            "promo"] * len(P5_GOLDENS[slug]["langs"]) + ["G6"]
    return (["G1"] if slug in ADAPTERS else []) + DESIGNED_ORDER


def is_designed(r) -> bool:
    """Every wait on the owner, and every creative wait on a reviewer. The reviewer's own checks that were never the
    owner's (the fact-check at a series' G1, a scene's shot plan at G4) are not counted."""
    return r["waiting_on"] == "owner" or (r["waiting_on"] == "reviewer" and r["gate"] not in ("G1", "G4"))


def is_act(x) -> bool:
    return x["actor"] in ("owner", "reviewer") and x["what"] != "factcheck" and not x["what"].startswith("approve ")


def designed_waits(h, rows) -> list:
    """The designed waits in transcript order, named by gate or, for a wait with no gate, by what is picked or decided."""
    return [r["gate"] or ("confirm" if "make-confirm --root" in r["next"] else
                          "pick" if "eav.cli pick" in r["next"] else
                          "promo" if "--slot promo" in r["next"] else "estimate") for r in rows if is_designed(r)]


def owner_waits(h, rows) -> list:
    return designed_waits(h, [r for r in rows if r["waiting_on"] == "owner"])


def owner_only(order) -> list:
    """What stays the owner's of a designed order: rights (G1), money (G2) and publishing (G6)."""
    return [g for g in order if g in ("G1", "G2", "G6")]


@pytest.mark.parametrize("slug", sorted(GOLDENS))
def test_goldens_are_written_only_on_request(walked, slug):
    """The one place a golden is rewritten: EAV_UPDATE_GOLDENS=1, never under CI. Without it this test compares."""
    h, rows = walked(slug)
    if update_requested() and slug not in frozen_goldens():   # P5 froze all five: compared only, never rewritten
        write_golden(slug, golden_doc(h, rows))
    assert_matches_golden(h, rows)


def test_update_is_refused_under_ci(monkeypatch):
    monkeypatch.setenv("CI", "true")
    monkeypatch.setenv("EAV_UPDATE_GOLDENS", "1")
    with pytest.raises(pytest.fail.Exception, match="not allowed under CI"):
        update_requested()
    monkeypatch.delenv("CI")
    assert update_requested() is True
    monkeypatch.delenv("EAV_UPDATE_GOLDENS")
    assert update_requested() is False


# ------------------------------------------------------------------------------------------------ measured figures
# Which committed goldens carry a measured figure (MEASURED), row by row (0-based) and of which kind: each title's
# measured G2 reopen (figure_usd, figure_cu), each G5 (the episode score) and the pilot's shot-plan re-price (US$).
# Pinned so a new measured figure in a golden is seen, and masked off the recorded toolchain, never missed.
OTHER_BUILD = {**GOLDENS_TOOLCHAIN, "ffmpeg": "ffmpeg version 0.0-another-build"}
_KINDS = (("figure_usd", "figure_usd"), ("figure_cu", "figure_cu"), ("US", "US$"), ("episode", "episode score"))
MEASURED_IN_GOLDENS = {
    **{s: [(7, "figure_usd"), (7, "figure_cu"), (21, "episode score")]
       for s in ("the-selfish-giant", "thakurda", "giant-p5")},
    "text-giant": [(8, "figure_usd"), (8, "figure_cu"), (22, "episode score")],
    "series-tides": [(9, "figure_usd"), (9, "figure_cu"), (23, "episode score")],
    **{s: [(7, "figure_usd"), (7, "figure_cu"), (21, "episode score"), (27, "episode score")]
       for s in (BNEN, "thakurda-bnen-p5")},
    "weak-giant": [(7, "figure_usd"), (7, "figure_cu"), (28, "episode score")],
    "pilot-lantern-ferry": [(15, "figure_usd"), (15, "figure_cu"), (19, "US$"), (19, "US$"), (30, "episode score"),
                            (36, "episode score")],
}


def _measured_rows(transcript) -> list:
    return [(n, next(k for p, k in _KINDS if m.group(1).startswith(p)))
            for n, t in enumerate(transcript) for m in MEASURED.finditer(t["next_pattern"])]


def _text_of(pattern, root, base) -> str:
    """A next text a pattern matches (shas a fixed hex, the escapes undone, the tokens made the given paths)."""
    t = re.sub(r"\\(.)", r"\1", pattern.replace("[0-9a-f]{64}", "ab" * 32), flags=re.S)
    return t.replace("<ROOT>", root).replace("<TMP>", base)


def _perturbed(text) -> str:
    """The same text with every measured figure another number (what another numpy/ffmpeg build may print)."""
    return MEASURED.sub(lambda m: m.group(1) + "97.125", text)


def test_goldens_toolchain_is_the_recorded_one():
    from tests.test_p5_characterization import frozen as p5_frozen
    p3 = json.loads((Path(__file__).resolve().parent / "fixtures" / "p3" / "frozen.json").read_text(encoding="utf-8"))
    assert GOLDENS_TOOLCHAIN == p3["scene_mix"]["toolchain"]
    assert GOLDENS_TOOLCHAIN == {k: v for k, v in p5_frozen()["cards"]["toolchain"].items() if k != "pillow"}
    assert GOLDENS_TOOLCHAIN == json.loads(golden_path("pilot-lantern-ferry").read_text(encoding="utf-8"))["toolchain"]
    assert set(GOLDENS_TOOLCHAIN) == set(_media.toolchain_fingerprint())


def test_which_goldens_carry_measured_figures():
    got = {p.parent.name: _measured_rows(json.loads(p.read_text(encoding="utf-8"))["transcript"])
           for p in sorted(FIXTURES.glob("*/golden.json"))}
    assert got == MEASURED_IN_GOLDENS


@pytest.mark.parametrize("name", sorted(MEASURED_IN_GOLDENS))
def test_measured_figures_pinned_on_the_recorded_toolchain_masked_on_another(name):
    """On the recorded toolchain a measured figure is pinned exactly; on another build only it may differ: a changed
    word, gate text or any other figure (a credit count, a film number, a shot key) still fails."""
    root, base = "/x/R00T/production/audiovisual/t", "/x/B4SE"
    pats = [t["next_pattern"] for t in load_golden(name)["transcript"]]
    for n, p in enumerate(pats):
        text = _text_of(p, root, base)
        assert pattern_of(text, root, base) == p, (name, n)   # the text is the one the pattern was made from
        assert next_matches(p, text, root, base, exact=True) and next_matches(p, text, root, base, exact=False)
        other = _perturbed(text)
        if other != text:
            assert not next_matches(p, other, root, base, exact=True), (name, n)
            assert next_matches(p, other, root, base, exact=False), (name, n)
        broken = re.sub(r"\b(film|at most|order-00)(\s?)(\d)", lambda m: m.group(1) + m.group(2) + "9", other, count=1)
        broken = broken if broken != other else other + " (and one more word)"
        assert not next_matches(p, broken, root, base, exact=False), (name, n, broken[:120])


def test_another_build_compares_structure_not_measured_figures(monkeypatch):
    """assert_matches_golden off the recorded toolchain: perturbed measured figures pass, a changed row fails."""
    name = "the-selfish-giant"
    g = load_golden(name)
    root, base = Path("/x/B4SE/production/audiovisual/t"), Path("/x/B4SE")
    rows = [{"stage": t["stage"], "gate": t["gate"], "waiting_on": t["waiting_on"], "lang": t.get("lang"),
             "next": _perturbed(_text_of(t["next_pattern"], str(root), str(base)))} for t in g["transcript"]]
    h = mock.Mock(slug=name, root=root, d=base, kind=g["source_kind"], langs=g["langs"],
                  first_quote={"eleven": {"credits": g["quote"]["credits"]}, "complete": g["quote"]["complete"]})
    monkeypatch.setattr(make, "_quote_block", lambda q: {"basis": g["quote"]["basis"]})
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: GOLDENS_TOOLCHAIN)
    with pytest.raises(AssertionError):
        assert_matches_golden(h, rows)   # the recorded toolchain pins the figures
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: OTHER_BUILD)
    monkeypatch.setattr(sys.modules[__name__], "_LIVE_PATTERNS", {})
    assert_matches_golden(h, rows)
    again = [dict(r) for r in rows]
    again[7]["next"] = again[7]["next"].replace("97.125", "12.5", 1)
    with pytest.raises(AssertionError, match="two walks measured different figures"):
        assert_matches_golden(h, again)   # a second walk of the same golden must measure the same figures
    monkeypatch.setattr(sys.modules[__name__], "_LIVE_PATTERNS", {})
    for k, bad in (("gate", "G4"), ("waiting_on", "operator"), ("lang", "bn")):
        broken = [dict(r) for r in rows]
        broken[7][k] = bad
        with pytest.raises(AssertionError):
            assert_matches_golden(h, broken)
    broken = [dict(r) for r in rows]
    broken[4]["next"] = broken[4]["next"].replace("ElevenLabs ledger", "Modal ledger")
    assert broken[4]["next"] != rows[4]["next"]
    with pytest.raises(AssertionError):
        assert_matches_golden(h, broken)


@pytest.mark.parametrize("name", sorted(GOLDENS) + sorted(P5_GOLDENS))
def test_live_walk_holds_in_structural_mode(walked, name, monkeypatch):
    """This build's walk passes the structural comparison too (the masks hide only the measured figures)."""
    h, rows = walked(name)
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: OTHER_BUILD)
    monkeypatch.setattr(sys.modules[__name__], "_LIVE_PATTERNS", {})
    assert_matches_golden(h, rows, name)


# ------------------------------------------------------------------------------------------------ the required tests
@pytest.mark.parametrize("slug", ["the-selfish-giant", "thakurda"])
def test_fixture_sources_are_clean_cuts_that_plan_to_two_scenes(slug):
    src_path = FIXTURES / slug / "source.json"
    src = cli._validate_export(src_path)   # init's own checks
    assert src["edition_id"] == f"e-fixture-{slug}" and src["public_domain_evidence"] is True
    assert src["assets"] == [] and src["timing_maps"] == [] and len(src["units"]) == 1
    digest = hashlib.sha256(json.dumps(src["units"], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    assert src["content_sha256"] == digest   # recomputed for the cut text, not the export's
    films = scenes.plan_film(src, wpm=120)["films"]
    assert [len(f["scenes"]) for f in films] == [2]   # two scenes in one film



def test_selfish_giant_reaches_first_wait(tmp_path):
    row = Harness(tmp_path, "the-selfish-giant").step()
    assert (row["stage"], row["waiting_on"], row["gate"]) == ("quote", "reviewer", None)   # the treatment, before the quote
    assert "make-confirm" in row["next"] and "treatment+style_pack" in row["next"]


def test_selfish_giant_transcript_matches_golden(walked):
    h, rows = walked("the-selfish-giant")
    assert h.langs == ["en"]
    assert_matches_golden(h, rows)
    assert designed_waits(h, rows) == DESIGNED_ORDER
    assert owner_waits(h, rows) == owner_only(DESIGNED_ORDER)   # money and publishing only
    assert rows[-1]["gate"] == "G6" and rows[-1]["waiting_on"] == "owner"


def test_thakurda_transcript_matches_golden(walked):
    h, rows = walked("thakurda")
    q = h.first_quote
    assert q["complete"] is False
    en = next(x for x in q["langs"] if x["lang"] == "en")
    assert (en["status"], en["credits"], en["ai_translation"], en["label"]) == ("pending_p4", None, True, "AI translation")
    assert next(x for x in q["langs"] if x["lang"] == "bn")["credits"] > 0
    assert any("the en text (the AI translation, P4)" in m for m in q["missing"])
    assert "AI translation" in "\n".join(makequote.text_lines(q))
    state = makestate.load(h.root)
    assert [(x["lang"], x["label"]) for x in state["langs"]] == [("bn", None), ("en", "AI translation")]
    events = [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.QUOTE_EVENT]
    assert events[0]["accepted_incomplete"] is True and events[0]["langs"] == ["bn"]   # the owner accepted it incomplete
    assert [(x["actor"], x["what"]) for x in h.log if is_act(x) and not x["what"].startswith("confirm")][:2] == [
        ("owner", "G2"), ("reviewer", "G3")]   # the owner decided the spend, an independent review the takes; never make
    assert_matches_golden(h, rows)
    assert designed_waits(h, rows) == DESIGNED_ORDER


@pytest.mark.parametrize("slug", sorted(GOLDENS) + sorted(P5_GOLDENS))
def test_every_designed_wait_is_reached_by_make_not_skipped(walked, slug):
    h, rows = walked(slug)
    want = expected_order(slug)
    assert designed_waits(h, rows) == want   # none skipped, none reordered: the rights, the quote, the takes, ...
    assert owner_waits(h, rows) == owner_only(want)   # the owner is waited on for rights, money and publishing only
    # per language: the derived language's G3 and G5 are its own waits, met in its own root (P5: and the review of its
    # promo drafts, a wait with no gate)
    lang_waits = [(r["gate"], r["lang"]) for r in rows if is_designed(r) and r.get("lang")]
    derived = slug == BNEN or (slug in P5_GOLDENS and len(P5_GOLDENS[slug]["langs"]) > 1)
    assert lang_waits == ([("G3", "en"), ("G5", "en")] + ([(None, "en")] if slug in P5_GOLDENS else [])
                          if derived else [])
    if slug in P5_GOLDENS:
        assert_p5_designed_waits(h, rows)
        lang_waits = [(g or "promo", lang) for g, lang in lang_waits]
    acts = [x for x in h.log if is_act(x)]
    assert [x["what"] for x in acts if len(x["what"].split()) == 2
            and x["what"].split()[1] in h.langs[1:]] == [f"{g} {lang}" for g, lang in lang_waits]
    assert [x["what"].split()[0] for x in acts] == [g for g in want if g != "G6"]
    assert [x["what"].split()[0] for x in acts if x["actor"] == "owner"] == [g for g in owner_only(want) if g != "G6"]
    for i, r in enumerate(rows):
        if not is_designed(r):
            continue
        mine = [x for x in acts if x["after_run"] == r["run"] and x["actor"] == r["waiting_on"]]
        if r is rows[-1]:   # G6: the owner's wait is where the walk ends; nothing runs past it
            assert not mine
            continue
        assert len(mine) == 1, f"row {r['run']} ({r['gate']}): nobody the row waits on acted before the next run"
        nxt = rows[i + 1]
        assert (nxt["stage"], nxt["gate"], nxt["next"]) != (r["stage"], r["gate"], r["next"]), "the wait did not move"
    # and no designed act happened without make having waited on that role at that run
    assert {(x["after_run"], x["actor"]) for x in acts} <= {(r["run"], r["waiting_on"]) for r in rows if is_designed(r)}
    # the gates in the record: money passed only by owner events, creative gates by the independent reviewer recorded as
    # itself (never as the owner, never quoted), and none of them by make
    events = Record.load(h.root).data["events"]
    money = [e for e in events if (e["stage"], e["result"]) in (make.QUOTE_EVENT, ("film_estimate", "owner_decided"))]
    assert money and {e["detail"]["by"] for e in money} == {OWNER}
    assert not [e for e in events if (e["stage"], e["result"]) == ("episodes", "owner_approved")]
    creative = [e for e in events if (e["stage"], e["result"]) in (make.INPUT_EVENT, ("episodes", "review_approved"),
                                                                    makereview.PROMO_EVENT)]
    assert creative and all(e["detail"]["by"] == "stub-reviewer-agent" and e["detail"]["independent_review"]
                            and "quote" not in e["detail"] for e in creative)
    # the film-estimate hold was decided by the owner, in the same act that re-recorded the measured quote
    holds = [e for e in events if (e["stage"], e["result"]) == ("film_estimate", "owner_decided")]
    assert len(holds) == 1
    assert len([e for e in events if (e["stage"], e["result"]) == make.INPUT_EVENT]) == 3   # the three confirmations
    assert not [e for e in events if e["stage"] == "make" and e["result"] not in ("quote_decided", "input_confirmed")
                and (e["stage"], e["result"]) != makereview.PROMO_EVENT and "by" in e["detail"]]
    st = makestate.load(h.root)
    assert st["gates"]["G2"]["status"] == st["gates"]["G3"]["status"] == st["gates"]["G5"]["status"] == "passed"
    if slug in ADAPTERS:   # G1 was passed by the rights file the scripted owner wrote, never by make
        assert st["gates"]["G1"]["status"] == "passed" and st["source"]["kind"] == KINDS[slug]
    assert st["gates"]["G6"]["status"] == "waiting"
    if slug not in P5_GOLDENS:   # a title from before P5: no rubric, no draft, no review anywhere
        assert "review" not in st and not (h.root / "make" / "review").exists() and not (h.root / "make" / "promo").exists()


class Interrupt(StubRunner):
    """A run killed (Ctrl-C) once, inside the plan stage."""
    fired = False

    def __call__(self, argv):
        if argv[0] == "plan" and not self.fired:
            self.fired = True
            raise KeyboardInterrupt
        return super().__call__(argv)


def test_resume_mid_transcript(tmp_path):
    h = Harness(tmp_path, "the-selfish-giant", ["en"])
    h.runner = Interrupt(h)
    with pytest.raises(KeyboardInterrupt):
        h.step()
    events = Record.load(h.root).data["events"] if (h.root / "record.json").is_file() else []
    started = [e for e in Record.load(h.root).data["events"] if e["stage"] == "make" and e["result"] == "stage_started"
               and e["detail"]["stage"] == "plan"]
    assert len(started) == 1 and not (h.root / "plan.json").exists() and events   # killed after the plan stage started
    rows = h.drive(until_gate="G6")
    assert_matches_golden(h, rows)
    plans = [e for e in Record.load(h.root).data["events"] if e["stage"] == "make" and e["result"] == "stage_started"
             and e["detail"]["stage"] == "plan"]
    assert len(plans) == 2 and plans[1]["detail"].get("rerun_of") == plans[0]["detail"]["run_id"]   # rerun once
    assert [c[0] for c in h.runner.calls].count("plan") == 1   # the killed call raised before it was counted


class Slow(StubRunner):
    """Holds a make inside its plan stage until the test lets it go."""

    def __init__(self, harness):
        super().__init__(harness)
        self.inside, self.release, self.plans = threading.Event(), threading.Event(), 0

    def __call__(self, argv):
        if argv[0] == "plan":
            self.plans += 1
            self.inside.set()
            assert self.release.wait(30)
        return super().__call__(argv)


def test_concurrent_make_in_harness(tmp_path):
    h = Harness(tmp_path, "the-selfish-giant", ["en"])
    h.runner = slow = Slow(h)
    first = {}
    t = threading.Thread(target=lambda: first.update(row=h.step()))
    t.start()
    try:
        assert slow.inside.wait(30)
        row = h.step()   # the second make on the same root, while the first holds it inside `plan`
        assert row["waiting_on"] == "operator" and "another make holds" in row["next"] and row["gate"] is None
        assert "Next:" not in row["next"] and "\n" not in row["next"]
    finally:
        slow.release.set()
        t.join(30)
    assert (first["row"]["gate"], first["row"]["waiting_on"]) == (None, "reviewer") and slow.plans == 1   # exactly one ran
    assert len([e for e in Record.load(h.root).data["events"] if e["stage"] == "make" and e["result"] == "run_started"]) == 1
    h.runs = 0
    rows = h.drive(until_gate="G6")
    assert_matches_golden(h, rows)


# ------------------------------------------------------------------------------------------------ Task 8: no idle rows
# The waits of the P1 goldens (owner, reviewer, root, compute), frozen from the committed goldens before the idle rows
# were tidied away: (stage, gate, waiting_on) in transcript order. Both titles walk the same gates.
P1_WAITS = [("quote", "G2", "owner"), ("narration", None, "root"), ("voice_listen", "G3", "reviewer"),
            ("quote", "G2", "owner"), ("film", "G4", "reviewer"), ("film", "G4", "reviewer"),
            ("film", None, "compute"), ("film", None, "root"), ("film", None, "reviewer"), ("film", None, "compute"),
            ("film", None, "root"), ("film", None, "compute"), ("watch", "G5", "reviewer"), ("publish", "G6", "owner")]


@pytest.mark.parametrize("slug", sorted(GOLDENS))
def test_no_golden_row_is_idle(slug):
    for n, r in enumerate(load_golden(slug)["transcript"]):
        assert r["waiting_on"] != "nobody", f"row {n}"
        assert "nobody waits on it" not in r["next_pattern"].replace("\\", ""), f"row {n}"
        assert not re.search(r"run.*make.*again", r["next_pattern"].replace("\\", "")), f"row {n}"


def g1_of(slug):
    return {"text-giant": [("source", "G1", "owner")],
            "series-tides": [("source", "G1", "reviewer"), ("source", "G1", "owner")]}.get(slug, [])


def kept_waits(rows):
    return [(r["stage"], r["gate"], r["waiting_on"]) for r in rows if r["waiting_on"] in ("owner", "reviewer", "root", "compute")]


# the same waits for a title whose owner confirmed the score arc on its default vcsl route (the goldens): the music is
# composed locally at 0 CU, so the last compute row (the ACE-Step music job) is not there; every other wait is P1's
P1_WAITS_VCSL_ARC = P1_WAITS[:-3] + P1_WAITS[-2:]


@pytest.mark.parametrize("slug", sorted(CASES))
def test_goldens_keep_every_wait_of_p1(slug):
    """The goldens (a confirmed vcsl arc): P1's waits, the three input waits, and no music compute row (ruling, Task 12)."""
    kept = kept_waits(load_golden(slug)["transcript"])
    assert P1_WAITS[-3] == ("film", None, "compute") and P1_WAITS_VCSL_ARC.count(("film", None, "compute")) == 2
    assert kept == g1_of(slug) + INPUT_WAITS + P1_WAITS_VCSL_ARC   # an adapter source adds only its G1 waits


@pytest.mark.parametrize("slug", sorted(CASES))
def test_no_arc_title_keeps_every_wait_of_p1(tmp_path, slug):
    """A title with no confirmed score arc (decided before any proposal existed) walks P1's waits exactly, the ACE-Step
    music compute row included, and has no input wait."""
    h = Harness(tmp_path, slug, CASES[slug], source_kind=KINDS[slug])
    rows = h.walk_before_p3()
    assert kept_waits(rows) == g1_of(slug) + P1_WAITS
    assert not [r for r in rows if "make-confirm" in r["next"]]


# ------------------------------------------------------------------------------------------------ Task 9: text and series
def test_text_giant_first_row_is_g1_owner(tmp_path):
    row = Harness(tmp_path, "text-giant", source_kind="text").step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("source", "G1", "owner")


def test_text_source_g1_waits_until_owner_evidence(tmp_path):
    h = Harness(tmp_path, "text-giant", source_kind="text")
    assert not (h.owner_dir / "rights.json").exists()   # the harness never pre-places the evidence
    for _ in range(2):   # make alone never passes G1, however often it runs
        row = h.step()
        assert (row["stage"], row["gate"], row["waiting_on"]) == ("source", "G1", "owner")
    assert not (h.root / "record.json").exists() and not (h.root / "make" / "src.json").exists()   # before init
    assert not (h.owner_dir / "rights.json").exists() and h.log == []
    h.actors.owner.write_rights()   # the scripted owner supplies the evidence
    assert [x["actor"] for x in h.log] == ["owner"]
    row = h.step()
    assert (row["stage"], row["gate"], row["waiting_on"]) == ("quote", None, "reviewer")   # the treatment confirm, then G2
    st = makestate.load(h.root)
    assert st["gates"]["G1"]["status"] == "passed" and st["source"]["rights"]["basis"] == "public_domain"
    assert (h.root / "make" / "src.json").is_file()


def test_text_giant_transcript_matches_golden(walked):
    h, rows = walked("text-giant")
    assert h.langs == ["en"] and h.kind == "text"
    assert [(r["stage"], r["gate"], r["waiting_on"]) for r in rows[:2]] == [("source", "G1", "owner"),
                                                                           ("quote", None, "reviewer")]
    assert_matches_golden(h, rows)
    assert designed_waits(h, rows) == ["G1"] + DESIGNED_ORDER
    # after G1 the stages are the Selfish Giant's, wait for wait
    giant = [(r["stage"], r["gate"], r["waiting_on"]) for r in load_golden("the-selfish-giant")["transcript"]]
    assert [(r["stage"], r["gate"], r["waiting_on"]) for r in rows[1:]] == giant
    assert rows[-1]["gate"] == "G6" and rows[-1]["waiting_on"] == "owner"


def test_series_g1_waits_for_factcheck_then_signoff(tmp_path):
    h = Harness(tmp_path, "series-tides", source_kind="series")
    first = h.step()
    assert (first["stage"], first["gate"], first["waiting_on"]) == ("source", "G1", "reviewer")
    assert h.step()["waiting_on"] == "reviewer"   # nothing moves until the reviewer writes the fact-check
    assert not (h.owner_dir / "factcheck.json").exists() and not (h.owner_dir / "signoff.json").exists()
    h.actors.owner.write_rights()   # the owner's sign-off cannot stand in for the reviewer's fact-check
    row = h.step()
    assert (row["gate"], row["waiting_on"]) == ("G1", "reviewer")
    (h.owner_dir / "signoff.json").unlink()   # (the sign-off is the owner's to write again once the fact-check is in)
    h.actors.reviewer.write_factcheck()
    second = h.step()
    assert (second["stage"], second["gate"], second["waiting_on"]) == ("source", "G1", "owner")
    assert not (h.root / "record.json").exists()   # still before init
    h.actors.owner.write_rights()
    third = h.step()
    assert (third["stage"], third["gate"], third["waiting_on"]) == ("quote", None, "reviewer")
    assert [x["actor"] for x in h.log] == ["owner", "reviewer", "owner"]


def test_series_tides_transcript_matches_golden(walked):
    h, rows = walked("series-tides")
    assert h.langs == ["en"] and h.kind == "series"
    assert [(r["stage"], r["gate"], r["waiting_on"]) for r in rows[:3]] == [
        ("source", "G1", "reviewer"), ("source", "G1", "owner"), ("quote", None, "reviewer")]
    assert_matches_golden(h, rows)
    assert designed_waits(h, rows) == ["G1"] + DESIGNED_ORDER
    assert [x["actor"] for x in h.log][:2] == ["reviewer", "owner"]   # the fact-check before the sign-off
    assert rows[-1]["gate"] == "G6" and rows[-1]["waiting_on"] == "owner"


def test_series_quote_carries_no_citation_text(walked):
    h, rows = walked("series-tides")
    src = json.loads((h.root / "make" / "src.json").read_text(encoding="utf-8"))
    assert src["citations"] and not re.search(r"\[\d+\]", json.dumps(src["units"], ensure_ascii=False))
    plan = json.loads((h.root / "plan.json").read_text(encoding="utf-8"))["plan"]
    scs = [sc for f in plan["films"] for sc in f["scenes"]]
    spoken_text = [eleven.scene_text(sc, "en")[0] for sc in scs]   # what the voice is sent (and so what is billed)
    assert not [t for t in spoken_text if re.search(r"\[\d+\]", t)]
    for u in src["units"]:   # every spoken paragraph is in the scenes, whole
        for para in u["paragraphs"]:
            assert any(para["text"] in t for t in spoken_text), para["text"]
    spoken = sum(len(t) for t in spoken_text)
    lang = next(x for x in h.first_quote["langs"] if x["lang"] == "en")   # the quote the owner first read at G2
    frames, _gone = makequote._frames(cli._json(h.root / "source.json"), orchestrate.load_config(h.root), "en")
    assert not [t for t in frames.values() if re.search(r"\[\d+\]", t)]
    assert lang["credits"] == spoken + sum(len(v) for v in frames.values())   # the spoken scenes and the title frames   # the characters of the spoken text, no [n] markers


def test_harness_places_no_evidence_and_no_other_actor_writes_it(walked):
    for slug in ADAPTERS:
        h, _ = walked(slug)
        who = [x["actor"] for x in h.log if x["what"] in ("G1", "factcheck")]
        assert who == (["reviewer", "owner"] if slug == "series-tides" else ["owner"])


@pytest.mark.parametrize("slug", ADAPTERS)
def test_adapter_drives_spend_nothing(tmp_path, slug):
    from tests.test_make import REPO_AV, _tree
    policy = REPO_AV.parents[1] / "contracts" / "publication-policy.json"
    watched = [REPO_AV / "allowance-ledger.json", REPO_AV / "elevenlabs-ledger.json", policy]
    before = {p: p.read_bytes() for p in watched}
    modal_before = _tree(REPO_AV / "modal-requests")
    h = Harness(tmp_path, slug, CASES[slug], source_kind=KINDS[slug])
    rows = h.drive(until_gate="G6")
    assert rows[-1]["gate"] == "G6"
    assert {p: p.read_bytes() for p in watched} == before   # the real ledgers and the real policy: untouched
    assert _tree(REPO_AV / "modal-requests") == modal_before
    assert h.policy.read_bytes() != b"" and h.policy != policy
    led = json.loads(h.eleven_ledger.read_text())
    assert not [r for r in led["rows"] if r.get("status") == "generated" and (r.get("credits") or 0) > 0]


# ------------------------------------------------------------------------------------------------ Task 12: P3 goldens
def test_input_waits_sit_immediately_before_the_first_g2():
    """Three confirm rows (R7: the treatment with its style pack is one step), each a wait with no gate on the reviewer,
    in CONFIRM_ORDER, immediately before the quote's G2. Nothing else is new in a golden against P2's waits."""
    for slug in sorted(CASES):
        rows = load_golden(slug)["transcript"]
        g2 = next(i for i, r in enumerate(rows) if r["gate"] == "G2")
        before = rows[g2 - 3:g2]
        assert [(r["stage"], r["gate"], r["waiting_on"]) for r in before] == INPUT_WAITS
        slots = [re.search(r"--slot (\S+?) --record", r["next_pattern"].replace("\\", "")).group(1) for r in before]
        assert slots == ["treatment+style_pack", "cast", "score_arc"]
        assert not [r for i, r in enumerate(rows) if "make\\-confirm" in r["next_pattern"] and not g2 - 3 <= i < g2]
    assert [k for k in makestate.CONFIRM_ORDER if k != "style_pack"] == ["treatment", "cast", "score_arc"]


@pytest.mark.parametrize("slug", sorted(CASES))
def test_golden_quote_credits_unchanged(tmp_path, slug):
    """The quote's ElevenLabs credits did not move with P3: the golden's equals Task 1's frozen value (the two Maison
    titles) and, for every title, the credits of the quote the same title gets with no proposal at all."""
    credits = load_golden(slug)["quote"]["credits"]
    frozen = json.loads((FIXTURES.parent / "p3" / "frozen.json").read_text(encoding="utf-8"))["quote"]
    if slug in frozen:
        assert credits == frozen[slug]["credits"]
    h = Harness(tmp_path, slug, CASES[slug], source_kind=KINDS[slug])
    h.walk_before_p3()
    q = json.loads((h.root / "make" / "quote.json").read_text(encoding="utf-8"))
    assert q["eleven"]["credits"] == credits


@pytest.mark.parametrize("slug", sorted(CASES))
def test_reviewer_confirms_each_input_in_order_once(walked, slug):
    """The actor log: the scripted reviewer confirmed the three steps in CONFIRM_ORDER, each right after the run that printed
    its wait, and the record holds exactly those three events, each by the reviewer under its own name, never the owner."""
    h, rows = walked(slug)
    acts = [x for x in h.log if x["actor"] == "reviewer" and x["what"].startswith("confirm")]
    assert [x["what"] for x in acts] == ["confirm treatment+style_pack", "confirm cast", "confirm score_arc"]
    runs = {r["run"]: r for r in rows}
    for x in acts:
        wait = runs[x["after_run"]]
        assert wait["waiting_on"] == "reviewer" and wait["gate"] is None and f"--slot {x['what'].split()[1]} " in wait["next"]
    ev = [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.INPUT_EVENT]
    assert [d["slot"] for d in ev] == ["treatment", "cast", "score_arc"]
    assert {d["by"] for d in ev} == {"stub-reviewer-agent"} and all(d["independent_review"] and "quote" not in d for d in ev)


# ------------------------------------------------------------------------------------------------ one proposal golden per pack
STUB = FIXTURES.parent / "stylepacks" / "stub-text.md"
PROPOSALS = FIXTURES.parent / "stylepacks" / "proposals"


def proposals_for(tmp_path, pack):
    """The four proposal documents for stylepacks/stub-text.md with the owner choosing `pack` at the treatment step (the
    classifier's own proposal is overridden by --choose, so each pack's own plan is shown), made by the code `make` runs
    and read off the proposal files (the style pack as the owner's choice resolves it): treatment and style pack, then the cast and score arc proposed from the confirmed
    pack, up to the score-arc wait. The confirmations are the scripted owner's events, written as make-confirm would."""
    fx = FIXTURES.parent / "stylepacks"
    root = Path(tmp_path) / "title"
    (root / "specs").mkdir(parents=True)
    for name, dest in (("plan.json", "plan.json"), ("record.json", "record.json"), ("cast.json", "specs/cast.json")):
        shutil.copy(fx / name, root / dest)
    doc = json.loads((root / "record.json").read_text(encoding="utf-8"))
    doc["schema"] = record_mod.SCHEMA   # the shared fixture record predates the live schema name
    (root / "record.json").write_text(json.dumps(doc), encoding="utf-8")
    blocks = sources.parse_markdown(STUB.read_text(encoding="utf-8"))
    units = [{"title": "u", "paragraphs": [{"kind": b["kind"], "text": b["text"]} for b in blocks]}]
    src = sources.emit(units, kind="text", slug="stub", language="en", input_sha="0" * 64, clearance=None,
                       adapter={"id": "text"})
    (root / "source.json").write_text(json.dumps(src), encoding="utf-8")
    with mock.patch.object(eleven, "ROSTER", fx / "roster.json"):
        for step in makeinputs.STEPS:
            rec = Record.load(root)
            for slot in make.STEP_SLOTS[step]:
                makeinputs.write_proposal(root, slot, make._proposal_for(root, slot, rec, ["en"]))
            if step == "score_arc":
                break   # the score-arc wait: the owner has not confirmed it
            makeinputs.record_confirmation(rec, root, step, makeinputs._step_sha(root, step), OWNER, "confirmed (scripted)",
                                           choose=pack if step == "treatment" else None, roster_path=fx / "roster.json")
    docs = {slot: makeinputs.read_proposal(root, slot)[0] for slot in makestate.CONFIRM_ORDER}
    docs["style_pack"] = makeinputs.resolved_doc(Record.load(root), root, "style_pack")   # the proposal with the owner's --choose
    return docs


def proposal_golden_path(pack) -> Path:
    return PROPOSALS / f"{pack}.golden.json"


@pytest.mark.parametrize("pack", stylepacks.ids())
def test_pack_proposal_goldens(tmp_path, pack):
    got = proposals_for(tmp_path, pack)
    assert list(got) == ["treatment", "style_pack", "cast", "score_arc"] and all(d["status"] == "proposal" for d in got.values())
    assert got["style_pack"]["proposed"]["pack"] == pack   # forced through the owner's --choose
    assert str(tmp_path) not in json.dumps(got)   # no path of this run in a golden
    text = json.dumps(got, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if update_requested():
        PROPOSALS.mkdir(exist_ok=True)
        proposal_golden_path(pack).write_text(text, encoding="utf-8")
    assert text == proposal_golden_path(pack).read_text(encoding="utf-8")


def test_every_pack_has_a_proposal_golden():
    assert sorted(p.name for p in PROPOSALS.glob("*.golden.json")) == [f"{i}.golden.json" for i in sorted(stylepacks.ids())]


def test_two_packs_produce_different_plans(tmp_path):
    """Design section 5, P3 'done when': the same stub text under two packs gives a different visual, voice and score plan."""
    a, b = (proposals_for(tmp_path / n, n) for n in ("fable", "science-explainer"))
    va, vb = (d["style_pack"]["proposed"]["definition"]["visual"] for d in (a, b))
    assert va["prompt_prefix"] != vb["prompt_prefix"]
    na, nb = (d["cast"]["proposed"]["en"]["narrator"] for d in (a, b))
    assert (na["voice_id"], na["why"]) != (nb["voice_id"], nb["why"])
    sa, sb = a["score_arc"], b["score_arc"]
    assert sa["prompt_anchor"] != sb["prompt_anchor"]
    assert {k: v["palette"] for k, v in sa["scenes"].items()} != {k: v["palette"] for k, v in sb["scenes"].items()}


def tree_hashes(root) -> dict:
    root = Path(root)
    files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file()) if root.is_dir() else []
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


@pytest.mark.parametrize("slug", ["the-selfish-giant", "series-tides", BNEN])
def test_harness_spends_nothing_and_touches_no_real_file(tmp_path, slug):
    """A full drive (every P3 confirm, the local composition, the whole film; bn+en: the en lane's narration orders,
    root's ElevenLabs step on the child's tmp ledger and the adoption) leaves the real roster, ElevenLabs ledger, rates,
    allowance ledger, modal requests, contracts and the VCSL kit byte-identical: the drive uses tmp_path copies of the
    roster, rates, ledgers and policy, and the kit is read in place."""
    from eav import compose
    from tests.test_make import REPO_AV
    repo = REPO_AV.parents[1]
    watched = [Path(eleven.ROSTER), REPO_AV / "allowance-ledger.json", REPO_AV / "elevenlabs-ledger.json",
               REPO_AV / "rates.json", REPO_AV / "modal-requests", repo / "contracts", Path(compose.KIT)]
    before = {str(w): tree_hashes(w) for w in watched}
    h = Harness(tmp_path, slug, GOLDENS[slug], source_kind=KINDS[slug])
    assert h.roster != Path(eleven.ROSTER)   # the drive's roster is the tmp copy of the fixture, never the real one
    rows = h.drive(until_gate="G6", max_runs=80)
    assert rows[-1]["gate"] == "G6"
    assert {str(w): tree_hashes(w) for w in watched} == before
    assert before[str(watched[0])] and before[str(watched[-1])]   # (the real roster and the kit exist: the comparison bites)
    assert before[str(REPO_AV / "rates.json")] and before[str(repo / "contracts")]
    if slug == BNEN:   # the en lane spent only on the child's tmp ledger, at zero real credits
        child_ledger = make._eleven_ledger(Record.load(h.root_of("en")))
        assert Path(child_ledger).is_relative_to(tmp_path) and eleven._load(child_ledger)["rows"]


# ------------------------------------------------------------------------------------------------ P4 Task 12: bn+en
NARRATION_ROOT = ("narration", None, "root")


def p4_frozen() -> dict:
    from tests.test_p4_characterization import frozen
    return frozen()


@pytest.mark.parametrize("slug", sorted(CASES))
def test_goldens_keep_every_wait_of_p3(slug):
    """Each of the four goldens keeps Task 1's frozen waits row for row; the only row whose next text may differ is the
    narration root row (found by its index). The four titles have no translations[lang], so no row is a derived
    language's."""
    want = p4_frozen()["waits"][slug]
    got = load_golden(slug)["transcript"]
    assert [(t["stage"], t["gate"], t["waiting_on"]) for t in got] == [tuple(w[:3]) for w in want]
    nar = [i for i, w in enumerate(want) if tuple(w[:3]) == NARRATION_ROOT]
    assert len(nar) == 1
    differ = [i for i, (t, w) in enumerate(zip(got, want)) if t["next_pattern"] != w[3]]
    assert set(differ) <= set(nar), differ
    assert not [t for t in got if "lang" in t]


@pytest.mark.parametrize("slug", sorted(CASES))
def test_golden_quote_shas_unchanged(tmp_path, slug):
    """The quote each golden title's owner first reads (at its first G2 wait) is Task 1's: the same sha256 (the two
    Maison exports; an adapter source's quote embeds its tmp source path, so there every other frozen figure is
    compared), and the golden's own quote block carries the same credits and completeness."""
    from tests.test_p4_characterization import quote_block
    got, want = quote_block(tmp_path, slug), p4_frozen()["quote"][slug]
    if want["sha256"]:
        assert got["sha256"] == want["sha256"]
    assert {k: v for k, v in got.items() if k != "sha256"} == {k: v for k, v in want.items() if k != "sha256"}
    g = load_golden(slug)["quote"]
    assert (g["credits"], g["complete"]) == (want["credits"], want["complete"])


def test_bnen_golden_is_thakurda_then_the_en_lane(walked):
    """bn+en: the source's waits are thakurda's to its G5; then the en narration order (root's), en's own G3, the
    reviewer's en G4 rows, the operator's en episodes (no compute row: the pictures are adopted), en's own G5, then G6."""
    h, rows = walked(BNEN)
    assert_matches_golden(h, rows)
    thak = [(t["stage"], t["gate"], t["waiting_on"]) for t in load_golden("thakurda")["transcript"]]
    g5 = next(i for i, r in enumerate(rows) if r["gate"] == "G5")
    src_g5 = thak.index(("watch", "G5", "reviewer"))
    assert [(r["stage"], r["gate"], r["waiting_on"]) for r in rows[:g5 + 1]] == thak[:src_g5 + 1]
    assert not [r for r in rows[:g5 + 1] if r.get("lang")]
    lane = [(r["stage"], r["gate"], r["waiting_on"], r.get("lang")) for r in rows[g5 + 1:]]
    assert lane == [("narration", None, "root", "en"), ("voice_listen", "G3", "reviewer", "en"),
                    ("film", "G4", "reviewer", "en"), ("film", "G4", "reviewer", "en"), ("film", None, "operator", "en"),
                    ("watch", "G5", "reviewer", "en"), ("publish", "G6", "operator", None),
                    ("publish", "G6", "operator", "en"), ("publish", "G6", "owner", None)]
    assert "voices order make/narration/order-001.json" in rows[g5 + 1]["next"]
    assert all(r["next"].startswith("en (AI translation): ") for r in rows[g5 + 1:] if r.get("lang"))


def _quote(h, langs):
    from datetime import datetime, timezone
    with mock.patch.object(eleven, "ROSTER", h.roster):
        return makequote.quote(h.root, langs, h.rates, eleven_ledger=h.eleven_ledger,
                               now=datetime(2026, 12, 3, tzinfo=timezone.utc))


def test_bn_en_quote_prices_visuals_once(walked):
    """One visual set: the bn+en quote's films, Modal and Colab are a bn-only quote's of the same root; the credits are
    bn's plus en's, and en's are its first pass (the derived row prices no picture)."""
    h, _ = walked(BNEN)
    both, bn = _quote(h, ["bn", "en"]), _quote(h, ["bn"])
    for part in ("films", "modal", "colab"):
        assert both[part] == bn[part], part
    en = next(r for r in both["langs"] if r["lang"] == "en")
    assert both["eleven"]["credits"] == bn["eleven"]["credits"] + en["credits"]
    src = json.loads((h.root / "source.json").read_text(encoding="utf-8"))
    with mock.patch.object(eleven, "ROSTER", h.roster):
        assert en["credits"] == makequote.derived_first_pass(src, cli._plan(Record.load(h.root)), "en")
    first = next(r for r in h.first_quote["langs"] if r["lang"] == "en")
    assert first["credits"] == en["credits"] and "status" not in first
    line = next(x for x in makequote.text_lines(h.first_quote) if x.startswith("ElevenLabs en "))
    assert "(AI translation)" in line and "pictures shared with bn: it adds US$0.00 and 0.0 CU" in line
    assert not [x for x in makequote.text_lines(h.first_quote) if x.startswith("ElevenLabs bn") and "shared" in x]


def test_one_visual_set_two_voice_sets(walked):
    """Design section 5, P4 "done when": one stills job and one film_clips job, imported in the source root; the child
    holds only adopted pictures (and adopted music); two narration chains, bn (the source root's) and en (the child's,
    from its own orders), with no order or take in common."""
    h, rows = walked(BNEN)
    child = h.root_of("en")
    src, crec = Record.load(h.root), Record.load(child)
    built = [j for j in cli._jobs(src) if j["kind"] in ("stills", "film_clips") and j["imported"]]
    assert sorted(j["kind"] for j in built) == ["film_clips", "stills"] and not [j for j in built if j["adopted"]]
    assert not [j for j in cli._jobs(crec) if j["kind"] in ("stills", "film_clips", "music") and not j["adopted"]]
    assert {j["kind"] for j in cli._jobs(crec) if j["adopted"]} == {"stills", "film_clips", "music"}
    pictures = [a for a in crec.data["artifacts"] if a["kind"] in ("stills", "film_clips")]
    assert pictures and all(a["meta"].get("adopted") is True for a in pictures)
    bn_job, en_job = (cli._latest_job(r, "narration", "film-01") for r in (src, crec))
    assert bn_job and en_job and bn_job["job_id"] != en_job["job_id"]
    en_orders = [d for d, _ in narrorder.read_all(child)]
    assert en_orders and {(o["lang"], o["role"]) for o in en_orders} == {("en", "translation")}
    assert [d for d, _ in narrorder.read_all(h.root)] == []   # bn's chain is the source root's own (root's import)
    drafts = {o["takes_plan"]["job_draft"] for o in en_orders}
    assert not [r for r in eleven._load(h.eleven_ledger)["rows"] if r.get("job_draft") in drafts]
    assert eleven._load(make._eleven_ledger(crec))["rows"]


def test_label_on_every_surface(walked):
    """The AI-translation label on every en surface (state, quote row and line, each order, the child record, the
    film's end card), and on no bn one."""
    from eav import film as film_mod
    h, _ = walked(BNEN)
    child = h.root_of("en")
    st = makestate.load(h.root)
    bn, en = (next(x for x in st["langs"] if x["lang"] == c) for c in ("bn", "en"))
    assert (en["label"], en["ai_translation"]) == (makestate.AI_LABEL, True) and bn["label"] is None
    q = {r["lang"]: r for r in h.first_quote["langs"]}
    assert q["en"]["label"] == makestate.AI_LABEL and q["bn"]["label"] is None
    lines = makequote.text_lines(h.first_quote)
    assert makestate.AI_LABEL in next(x for x in lines if x.startswith("ElevenLabs en "))
    assert makestate.AI_LABEL not in next(x for x in lines if x.startswith("ElevenLabs bn"))
    orders = [d for d, _ in narrorder.read_all(child)]
    assert orders and all(o["label"] == makestate.AI_LABEL for o in orders)
    crec, src = Record.load(child), Record.load(h.root)
    assert (crec.data["source"]["label"], crec.data["source"]["ai_translation"]) == (makestate.AI_LABEL, True)
    assert "label" not in src.data["source"]
    label = cli._film_label(crec)
    assert label == makestate.AI_LABEL and cli._film_label(src) is None
    card = film_mod._label_filter(label, "en", (1920, 1080))
    assert film_mod.label_line(label, "en") in card and film_mod._label_filter(None, "bn", (1920, 1080)) == ""
    assert any(a["kind"] == "film" for a in crec.data["artifacts"])   # the en film was cut (its card carries the label)


def test_redo_loop_in_golden_drive(tmp_path):
    """The en lane with a scripted truncation on its first narrator take in round 1 and the owner's redo share stated:
    make orders one redo of that take (auto:score-...), root voices it, then en's own G3. No ledger row of an order
    exceeds that order's max_credits."""
    h = Harness(tmp_path, BNEN, GOLDENS[BNEN])
    rates = json.loads(h.rates.read_text(encoding="utf-8"))
    # the test's own share (the en first pass is 1433 credits; 0.25 sets aside 359, enough for the 312-character take
    # f01s001-t01 once; 0.15 would leave 215 and the loop stops at the owner's accept instead, as it must)
    h.rates.write_text(json.dumps({**rates, makequote.REDO_SHARE_KEY: 0.25}), encoding="utf-8")
    first = "f01s001-t01"
    h.providers.faults = {first: "truncate"}
    rows = h.drive(until_gate="G6", max_runs=80, stop=lambda r: r.get("lang") == "en" and r["gate"] == "G3")
    lane = [(r["stage"], r["gate"], r["waiting_on"], r.get("lang")) for r in rows if r.get("lang")]
    assert lane == [("narration", None, "root", "en"), ("narration", None, "root", "en"),
                    ("voice_listen", "G3", "reviewer", "en")]
    child = h.root_of("en")
    orders = [d for d, _ in narrorder.read_all(child)]
    assert [o["kind"] for o in orders] == ["first", "redo"]
    assert [(t["take_id"], t["round"]) for t in orders[1]["takes"]] == [(first, 2)]
    assert orders[1]["takes"][0]["reason"].startswith("auto:score-")
    assert "voices order make/narration/order-002.json" in [r for r in rows if r.get("lang")][1]["next"]
    led = eleven._load(make._eleven_ledger(Record.load(child)))["rows"]
    shas = {o["n"]: sha for o, sha in narrorder.read_all(child)}
    assert led and all(r.get("order_sha256") in shas.values() for r in led)
    for o in orders:
        assert sum(r["chars"] for r in led if r["order_sha256"] == shas[o["n"]]) <= o["max_credits"]
    assert [x["what"] for x in h.log if x["actor"] == "root" and x["what"].startswith("order")] == ["order en 1",
                                                                                                    "order en 2"]


# ------------------------------------------------------------------------------------------------ P5 Task 12: P5 goldens
# Three P5-aware drives (Harness(p5=True)), each a golden of its own: the deliberately weak two-episode title (one shot
# scored 60, the film 2.5 LU too quiet, no recap on episode 2), whose rubric holds G5 until the operator and root fix
# what it names; the Giant; and bn+en, a rubric report and a promo review per language (en labelled). Nothing is spent,
# uploaded or published, and the five goldens P5 froze are never rewritten.
HOLD = ("watch", None, "root")
WEAK_ITEMS = ["picture.shot_scores", "sound.loudness", "story.hook_recap"]
LABEL = makestate.AI_LABEL


def p5_golden_doc(name, h, rows) -> dict:
    return {"golden": name, "p5": True, "faults": list(P5_GOLDENS[name]["faults"]), **golden_doc(h, rows)}


def real_fingerprint() -> dict:
    """The real files a no-spend drive must leave as they are: the ElevenLabs ledger, rates, title caps and allowance
    ledger (sha256), modal-requests/ and contracts/ (every file's sha256), every real title's maison/ (each file's size
    and mtime: large media), and the absence of make/promo and make/review under every real title."""
    from tests.test_make import REPO_AV
    repo = REPO_AV.parents[1]
    out = {str(p): tree_hashes(p) for p in [REPO_AV / n for n in ("elevenlabs-ledger.json", "rates.json", "title-caps.json",
                                                                   "allowance-ledger.json")]
           + [REPO_AV / "modal-requests", repo / "contracts"]}
    for m in sorted(REPO_AV.glob("*/maison")):
        out[str(m)] = {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(m.rglob("*")) if p.is_file()}
    out["make dirs"] = sorted(str(p) for k in ("promo", "review") for p in REPO_AV.glob(f"*/make/{k}"))
    return out


def walk_p5(tmp_path, name):
    """The P5 golden `name` walked to the owner's G6 wait, with what the no-spend test reads kept on the harness
    (h.p5_drive): the real files before and after, the sockets opened, and each root's jobs at its G5 and at the end."""
    cfg = P5_GOLDENS[name]
    before = real_fingerprint()
    h = Harness(tmp_path, cfg["slug"], cfg["langs"], p5=True, p5_faults=cfg["faults"])
    opened, at_g5 = [], {}
    real_init, real_step = socket.socket.__init__, h.step

    def counted(self, *a, **k):
        opened.append(a)
        return real_init(self, *a, **k)

    def jobs(lang):
        return sorted(j["job_id"] for j in cli._jobs(Record.load(h.root_of(lang))))

    def step():
        row = real_step()
        if row["gate"] == "G5" and row["waiting_on"] == "reviewer":
            at_g5[row.get("lang")] = jobs(row.get("lang"))
        return row
    h.step = step
    with mock.patch.object(socket.socket, "__init__", counted):
        rows = h.drive(until_gate="G6", max_runs=80)
    h.p5_drive = {"before": before, "after": real_fingerprint(), "sockets": len(opened), "jobs_at_g5": at_g5,
                  "jobs_end": {k: jobs(k) for k in at_g5}}
    return h, rows, h.p5_drive


def assert_p5_designed_waits(h, rows):
    """A P5 drive's own waits: each G5 carries its rubric report as a proposal; each language's promo review is its
    own wait, after that language's G5 and in --langs order, met by the reviewer's make-review on exactly the
    current manifest, in that language's root; G6 waits last; the rubric's waiver is offered, never taken by make."""
    g5 = [i for i, r in enumerate(rows) if r["gate"] == "G5" and r["waiting_on"] == "reviewer"]
    for i in g5:
        assert "is attached: a proposal, not an approval" in rows[i]["next"]
    promos = [i for i, r in enumerate(rows) if r["waiting_on"] == "reviewer" and r["gate"] is None
              and "--slot promo" in r["next"]]
    assert [rows[i].get("lang") for i in promos] == [None] + h.langs[1:]   # the source's, then each derived language's
    assert len(promos) == len(g5) and all(a < b for a, b in zip(g5, promos)) and promos[-1] < len(rows) - 1
    assert (rows[-1]["gate"], rows[-1]["waiting_on"]) == ("G6", "owner")
    for i, lang in zip(promos, h.langs):
        root = h.root_of(lang)
        doc, sha = promo.current(root, lang)
        assert doc["status"] == "draft" and sha in rows[i]["next"] and "nothing is uploaded, staged or published" in rows[i]["next"]
        assert [x["what"] for x in h.log if x["after_run"] == rows[i]["run"]] == [f"promo {lang}"]
        reviews = [e["detail"] for e in Record.load(root).data["events"] if (e["stage"], e["result"]) == makereview.PROMO_EVENT]
        assert [(d["lang"], d["manifest_sha256"], d["by"]) for d in reviews] == [(lang, sha, "stub-reviewer-agent")]
    for lang in h.langs:
        assert not [e for e in Record.load(h.root_of(lang)).data["events"]
                    if (e["stage"], e["result"]) == makereview.WAIVE_EVENT]   # no waiver: the weak title was fixed
    for r in rows:
        if (r["stage"], r["gate"], r["waiting_on"]) == HOLD:   # the waiver is offered to the owner, who did not take it
            assert f"make-review --root {h.root} --slot rubric --target film-01" in r["next"]
            assert not [x for x in h.log if x["after_run"] == r["run"] and x["actor"] == "owner"]


@pytest.mark.parametrize("name", sorted(P5_GOLDENS))
def test_p5_goldens_are_written_only_on_request(walked, name):
    h, rows = walked(name)
    if update_requested():
        write_golden(name, p5_golden_doc(name, h, rows))
    assert_matches_golden(h, rows, name)
    g = load_golden(name)
    assert (g["golden"], g["p5"], g["faults"]) == (name, True, list(P5_GOLDENS[name]["faults"]))


def test_update_helper_refuses_the_five_frozen_goldens(tmp_path):
    assert sorted(frozen_goldens()) == sorted(GOLDENS) and not set(P5_GOLDENS) & set(GOLDENS)
    for slug in frozen_goldens():
        before = golden_path(slug).read_bytes()
        with pytest.raises(pytest.fail.Exception, match="never rewritten"):
            write_golden(slug, {"slug": slug})
        assert golden_path(slug).read_bytes() == before


@pytest.mark.parametrize("slug", sorted(GOLDENS))
def test_existing_goldens_unchanged_by_p5(walked, slug):
    """The five committed goldens are the bytes Task 1 froze, and walking each again as a title from before P5
    (p5=False) gives them row for row, with no P5 marker, rubric report or draft in its record."""
    want = frozen_goldens()[slug]
    assert hashlib.sha256(golden_path(slug).read_bytes()).hexdigest() == want["sha256"]
    h, rows = walked(slug)
    assert h.p5 is False
    assert_matches_golden(h, rows)
    assert [[r["stage"], r["gate"], r["waiting_on"], r.get("lang")] for r in rows] == want["rows"]
    roots = [h.root_of(lang) for lang in h.langs if (h.root_of(lang) / "record.json").is_file()]
    events = [(e["stage"], e["result"]) for root in roots for e in Record.load(root).data["events"]]
    assert not set(events) & {make.P5_AWARE_EVENT, make.RUBRIC_EVENT, make.PROMO_DRAFTED_EVENT, makereview.PROMO_EVENT}


def test_rubric_blocks_weak_fixture(walked):
    """Design section 5, P5 "done when": the weak title never reaches the owner's G5 while a blocking item fails. Its
    one hold row (watch, no gate, root) attaches the blocked report and names each failing item with its fix; the
    operator and root fix them; only then does the G5 review come, with the ready report attached."""
    h, rows = walked("weak-giant")
    proj = [(r["stage"], r["gate"], r["waiting_on"]) for r in rows]
    assert proj.count(HOLD) == 1
    hold = proj.index(HOLD)
    g5 = [i for i, r in enumerate(rows) if r["gate"] == "G5"]
    assert g5 and min(g5) == hold + 1 and [rows[i]["waiting_on"] for i in g5] == ["reviewer"]
    assert not [r for r in rows[:hold] if r["stage"] in ("watch", "publish")]
    plan = json.loads((h.root / "film" / "film-01" / "episodes.plan.json").read_text(encoding="utf-8"))
    assert len(plan["episodes"]) == 2   # the weak title has the second episode whose recap it drops
    events = [e["detail"] for e in Record.load(h.root).data["events"] if (e["stage"], e["result"]) == make.RUBRIC_EVENT]
    blocked, ready = events[0], events[-1]
    assert (blocked["verdict"], blocked["blocking_fails"]) == ("blocked", WEAK_ITEMS)
    assert (ready["verdict"], ready["blocking_fails"]) == ("ready_for_owner", [])
    nxt = rows[hold]["next"]
    assert nxt.startswith("The quality rubric holds film-01 before its review: 3 blocking item(s) are not met")
    assert f"report {rubric.report_path(h.root, 'film-01')}, sha256 {blocked['sha256']}" in nxt   # the report attached
    assert "never passes G5" in nxt
    rub = {i["id"]: i for i in rubric.load()["items"]}
    for item in WEAK_ITEMS:   # each named, with its fix and who acts
        m = re.search(rf"\[{re.escape(item)}\] [^\[]*?; fix \((\w+)\): ([^\[]*)", nxt)
        assert m and m.group(1) == rub[item]["fix"]["who"], item
        assert rub[item]["fix"]["text"].split("{")[0] in m.group(2), item
    assert [(x["actor"], x["what"]) for x in h.log if x["after_run"] == rows[hold]["run"]] == [
        ("operator", "fix story.hook_recap"), ("root", "fix picture.shot_scores"), ("root", "fix sound.loudness"),
        ("root", "film")]
    assert blocked["sha256"] not in rows[g5[0]]["next"] and ready["sha256"] in rows[g5[0]]["next"]
    report, sha, _ = rubric.read_report(h.root, "film-01")
    assert sha == ready["sha256"] and report["verdict"] == "ready_for_owner"
    cue = json.loads((h.root / "film" / "film-01" / "film.episodes.json").read_text(encoding="utf-8"))
    assert cue["episodes"][1]["recap"] is not None   # the recap is back, in the film the owner watched
    assert not h.p5_faults


def test_owner_waiver_path_never_lifts_a_label_or_licence_item(tmp_path):
    """The rubric's waiver path, scripted: at a hold on one low shot and a film without its AI disclosure, the owner's
    make-review refuses a waiver of the failing label item (not waivable, alone or beside a waivable one) and of any
    other label or licence item (nothing recorded); the owner's waiver of the shot item, bound to that report, is
    recorded, and make still holds the film on the label item alone: G5 waits. make never writes the waiver."""
    h = Harness(tmp_path, "the-selfish-giant", p5=True, p5_faults=("shot", "disclosure"))
    rows = h.drive(until_gate="G5", stop=lambda r: (r["stage"], r["gate"]) == HOLD[:2])
    held = rows[-1]["next"]
    assert (rows[-1]["stage"], rows[-1]["gate"]) == HOLD[:2] and "[picture.shot_scores]" in held and "[label.disclosure]" in held
    waived = lambda: [e["detail"] for e in Record.load(h.root).data["events"]   # noqa: E731
                      if (e["stage"], e["result"]) == makereview.WAIVE_EVENT]
    for items in (["label.disclosure"], ["picture.shot_scores", "label.disclosure"]):   # failing, and still not waivable
        with pytest.raises(AssertionError, match="label.disclosure.*not waivable|not waivable.*label.disclosure"):
            h.actors.owner_waives(items)
    for item in ("label.licences", "label.ai_translation"):
        with pytest.raises(AssertionError, match="make-review exited"):
            h.actors.owner_waives([item])
        with pytest.raises(AssertionError, match="make-review exited"):
            h.actors.owner_waives(["picture.shot_scores", item])   # not even beside a waivable one
    assert waived() == [] and not [x for x in h.log if x["what"].startswith("waive")]
    _, sha, _ = rubric.read_report(h.root, "film-01")
    h.actors.owner_waives(["picture.shot_scores"])
    assert [(d["items"], d["report_sha256"], d["by"], d["reason"]) for d in waived()] == [
        (["picture.shot_scores"], sha, OWNER, "stub: true")]
    row = h.step()
    assert (row["stage"], row["gate"]) == HOLD[:2] and row["waiting_on"] != "owner"   # still held, on the label alone
    assert "1 blocking item(s)" in row["next"] and "[label.disclosure]" in row["next"]
    assert "[picture.shot_scores]" not in row["next"]
    st = makestate.load(h.root)
    assert st["gates"]["G5"]["status"] == "waiting" and len(waived()) == 1
    assert [x["what"] for x in h.log if x["actor"] == "owner" and x["what"].startswith("waive")] == ["waive picture.shot_scores"]


@pytest.mark.parametrize("name", sorted(P5_GOLDENS))
def test_p5_goldens_deterministic(walked, tmp_path, name):
    """Two drives of each P5 golden give the same transcript, and the same promo manifests' asset hashes."""
    h1, rows1 = walked(name)
    h2, rows2, _ = walk_p5(tmp_path, name)
    assert golden_doc(h1, rows1) == golden_doc(h2, rows2)
    for lang in h1.langs:
        a, b = (promo.current(h.root_of(lang), lang)[0] for h in (h1, h2))
        assert {k: v["sha256"] for k, v in a["assets"].items()} == {k: v["sha256"] for k, v in b["assets"].items()}


def test_label_on_every_derived_asset(walked):
    """thakurda-bnen-p5: the AI-translation label on the en rubric report, the en manifest, the trailer and reel END
    cards, the reel's VTT NOTE and post text, and thumbnail.json; on no bn surface."""
    from eav import film as film_mod, filmreel, trailer
    h, _ = walked("thakurda-bnen-p5")
    for lang, label in (("bn", None), ("en", LABEL)):
        root = h.root_of(lang)
        line = film_mod.label_line(LABEL, "en")
        report, _, _ = rubric.read_report(root, "film-01")
        assert (report["lang"], report["label"]) == (lang, label)
        doc, _ = promo.current(root, lang)
        assert doc["label"] == label and doc["role"] == ("source" if label is None else "translation")
        assert [a.get("label") for a in doc["assets"].values()] == [label] * len(promo.KINDS)
        d = root / "make" / "promo" / lang / f"draft-{doc['n']:03d}"
        mp4 = promo.film_source(Record.load(root), root, "film-01")["mp4"]
        for mod, kind in ((trailer, "trailer"), (filmreel, "reel")):   # the END card of each cut
            segs = [{k: s[k] for k in ("t0", "t1")} for s in doc["assets"][kind]["segments"]]
            g = mod.graph(mp4, segs, d / "cards", label=label, language=lang, role=doc["role"])
            assert (line in g["video"]) is (label is not None), kind
        vtt = (d / "reel.vtt").read_text(encoding="utf-8")
        post = (d / "reel-post.txt").read_text(encoding="utf-8")
        th = json.loads((d / "thumbnail.json").read_text(encoding="utf-8"))
        if label:
            assert vtt.split("\n")[2] == f"NOTE {line}" and post.rstrip("\n").endswith(line) and th["label"] == line
        else:
            assert "NOTE" not in vtt and LABEL not in post and th["label"] is None
            assert LABEL not in json.dumps(doc) and LABEL not in json.dumps(report)


@pytest.mark.parametrize("name", sorted(P5_GOLDENS))
def test_promo_drive_touches_no_real_file(walked, name):
    """Extends test_harness_spends_nothing...: a P5 drive (the rubric, its fixes, the drafts cut and reviewed) leaves
    the real ElevenLabs ledger, rates, title caps, allowance ledger, modal-requests/, contracts/ and every title's maison/
    as they were, adds no job to any tmp record after its G5, opens no socket, and runs nothing that bundles, uploads,
    posts or publishes."""
    from tests.test_make import REPO_AV
    h, rows = walked(name)
    x = h.p5_drive
    assert x["after"] == x["before"]
    assert x["before"][str(REPO_AV / "rates.json")] and x["before"][str(REPO_AV.parents[1] / "contracts")]
    assert x["sockets"] == 0
    assert set(x["jobs_at_g5"]) == {None, *h.langs[1:]} and x["jobs_end"] == x["jobs_at_g5"]
    refused = ("bundle-film", "social", "r2-upload", "r2-probe", "make-review", "promo", "publish")
    assert not [c for c in h.runner.calls if c[0] in refused or "--record" in c or "--waive" in c]
    for lang in h.langs:   # the drafts stay in make/promo/<lang>; nothing is bundled or staged
        root = h.root_of(lang)
        assert not (root / "maison" / "bundle").exists() and not list(root.glob("**/film-bundle*"))
        assert sorted(p.name for p in (root / "make" / "promo").iterdir()) == [lang]
        assert not [e for e in Record.load(root).data["events"] if e["stage"] in ("social", "r2", "publish", "upload")]


def test_single_film_title_keeps_one_draft_set_at_the_draft_top(walked):
    """One draft set per film, named by film index (root's ruling): a title of one film (every golden title) keeps its
    one set at the top of make/promo/<lang>/draft-NNN/, its manifest with `film`, `rubric` and `assets` as before and no
    `films` list, so its drafts, manifest bytes and goldens are as they were. A title of several films is
    test_promo's (test_two_film_title_gets_one_draft_set_per_film_named_by_index)."""
    h, _ = walked("thakurda-bnen-p5")
    for lang in h.langs:
        root = h.root_of(lang)
        rec = Record.load(root)
        assert make._promo_targets(rec) == promo.targets(rec) == [cli._film_target(1)] == ["film-01"]
        doc, _ = promo.current(root, lang)
        assert doc["film"]["target"] == "film-01" and doc["rubric"]["path"] == "make/review/rubric-film-01.json"
        assert "films" not in doc and promo.entries(doc) == [("", doc)]
        assert [p.name for p in promo.lang_dir(root, lang).iterdir() if p.is_dir()] == ["draft-001"]
        d = promo.lang_dir(root, lang) / "draft-001"
        assert not [p for p in d.iterdir() if p.is_dir() and p.name.startswith("film-")]
        assert all((d / a["file"]).is_file() for a in doc["assets"].values())
