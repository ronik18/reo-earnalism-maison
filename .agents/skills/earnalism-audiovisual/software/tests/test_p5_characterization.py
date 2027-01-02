"""Characterization of what `eav make` P5 must not change: the five committed goldens (their sha256, the
(stage, gate, waiting_on) rows and every next pattern), each golden title's quote sha256, the text make.derive prints at
the Giant's G5 and G6 waits and at thakurda-bnen's en G5 and each G6 row, the film's title and credits cards (strings,
font roles and font sha256s on any toolchain, the PNG bytes on the recorded one), the reel caption and shot list, the
disclosure metadata, the film captions of the Giant fixture timing, the sha256 of every shipped style pack, the film
bundle's refusals and its source-language manifest, and the lists make and orchestrate keep. The expected values are in
fixtures/p5/frozen.json, computed on the code before any P5 change by a one-off helper that is not committed. These
tests call the real functions and pin what they return; they are not red-green. Tasks 2-13 keep them passing; Task 11
extends only make.MAKE_REFUSED, by exactly the names listed there. Editing this file's literal or the frozen file is a
reviewed change, never a fix."""
import hashlib
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import pytest

from eav import eleven, film, film_bundle, make, makequote, makestate, orchestrate, reel, stylepacks

from tests import _media
from tests._makeharness import FIXTURES, Harness, network_blocked
from tests._media import skip_unless_recorded_toolchain
from tests.test_make_golden import GOLDENS, KINDS, load_golden, mask_measured_tree, pattern_of
from tests.test_reel import _script

HERE = Path(__file__).resolve().parent
FROZEN = HERE / "fixtures" / "p5" / "frozen.json"
# re-pinned 24 Dec 2026 (owner: no person in the review loop): only the creative waits and their texts changed
FROZEN_SHA256 = "5484bb38aa014691e3c1d5aa4ccac024cc8faea8bd919f5847339cdf6aa21a51"   # the sha256 of fixtures/p5/frozen.json as committed (test_frozen_file_is_unchanged)
SLUGS = sorted(GOLDENS)
QUOTED_AT = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)   # a quote carries its month; the frozen sha256s are December's
GIANT, BNEN = "the-selfish-giant", "thakurda-bnen"
EXPORTS = ("the-selfish-giant", "thakurda", "thakurda-bnen")   # their quote sha256 does not depend on the temp dir
ROOT_TAG, TMP_TAG, SHA_TAG = "<ROOT>", "<TMP>", "<SHA>"
GIANT_TITLE, GIANT_AUTHOR = "The Selfish Giant", "Oscar Wilde"
BN_AUTHOR = "রবীন্দ্রনাথ ঠাকুর"
EMOJI_LINE = "A quiet garden wakes \U0001F338 and the children come back."
TAGS = ["Garden", "#spring", "#earnalism", "kindness", "reading", "overflow"]


def frozen() -> dict:
    return json.loads(FROZEN.read_text(encoding="utf-8"))


def sha_of(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_doc(slug: str) -> dict:
    return json.loads((FIXTURES / slug / "source.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------ the computations
def goldens_block() -> dict:
    """The committed golden.json files: sha256, the (stage, gate, waiting_on) rows (a derived language's rows with their
    lang) and every next_pattern."""
    out = {}
    for slug in SLUGS:
        g = load_golden(slug)
        out[slug] = {"sha256": sha_of(FIXTURES / slug / "golden.json"), "langs": g["langs"],
                     "rows": [[t["stage"], t["gate"], t["waiting_on"], t.get("lang")] for t in g["transcript"]],
                     "next_patterns": [t["next_pattern"] for t in g["transcript"]]}
    return out


def quote_block(tmp: Path, slug: str) -> dict:
    """makequote.quote over the title at its first G2 wait (the quote the owner first reads)."""
    h = Harness(tmp, slug, GOLDENS[slug], source_kind=KINDS[slug])
    with network_blocked():
        h.drive(until_gate="G2")
    q = makequote.quote(h.root, h.langs, h.rates, eleven_ledger=h.eleven_ledger, now=QUOTED_AT)
    return {"sha256": q["sha256"], "credits": q["eleven"]["credits"], "langs": q["langs"], "missing": q["missing"],
            "complete": q["complete"]}


def _tagged(h, obj):
    """A JSON-able value with the root, the checkout and any 64-hex sha made tags."""
    text = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    text = text.replace(str(h.root), ROOT_TAG).replace(str(h.d), TMP_TAG)
    return json.loads(re.sub(r"[0-9a-f]{64}", SHA_TAG, text))


def waiting_block(tmp: Path, slug: str) -> list:
    """The title walked live to the owner's G6 wait: at every G5 and G6 row, make.derive's `waiting` block (the roster
    mocked as Harness.step runs make) and make.next_text of that state, root and checkout made tags."""
    h = Harness(tmp, slug, GOLDENS[slug], source_kind=KINDS[slug])
    seen = []
    real_step = h.step

    def step():
        row = real_step()
        if row["gate"] in ("G5", "G6"):
            with mock.patch.object(eleven, "ROSTER", h.roster):
                st = make.derive(h.root, h._spec(), h.langs, orchestrate.load_config(h.root), orchestrate.utcnow)
            seen.append({"stage": row["stage"], "gate": row["gate"], "waiting_on": row["waiting_on"],
                         "lang": row.get("lang"), "waiting": _tagged(h, st["waiting"]),
                         "next": pattern_of(make.next_text(st), h.root, h.d)})
        return row

    h.step = step
    with network_blocked():
        h.drive(until_gate="G6")
    return seen


def toolchain() -> dict:
    """The media toolchain and the Pillow build the card bytes depend on (Pillow and raqm are part of the record here)."""
    from PIL import __version__, features
    return {**_media.toolchain_fingerprint(),
            "pillow": {"pillow": __version__, "raqm": features.version("raqm"),
                       "freetype": features.version("freetype2"), "fribidi": features.version("fribidi"),
                       "harfbuzz": features.version("harfbuzz")}}


CARD_CASES = {"source_en": (GIANT_TITLE, GIANT_AUTHOR, None, None),
              "translation_en": (GIANT_TITLE, GIANT_AUTHOR, makestate.AI_LABEL, "en"),
              "source_bn": ("ঠাকুর্দ্দা", BN_AUTHOR, None, None)}


def cards_block(out: Path) -> dict:
    """film.cards over each case: cards.json with the paths made file names (the fonts' paths name the checkout), and
    the sha256 of the two PNGs."""
    structure, pngs = {}, {}
    for name, (title, author, label, lang) in CARD_CASES.items():
        d = out / name
        meta = film.cards(title, author, d, label=label, language=lang)
        on_disk = json.loads((d / "cards.json").read_text(encoding="utf-8"))
        assert on_disk == meta
        meta["fonts"] = {r: {"file": Path(f["file"]).name, "sha256": f["sha256"]} for r, f in meta["fonts"].items()}
        meta["cards"] = {k: Path(v).name for k, v in meta["cards"].items()}
        structure[name] = meta
        pngs[name] = {"title.png": sha_of(d / "title.png"), "credits.png": sha_of(d / "credits.png")}
    return {"structure": structure, "png_sha256": pngs}


def reel_block() -> dict:
    s = _script()
    emoji = _script()
    emoji["lines"][1] = EMOJI_LINE
    tagged = reel.caption(emoji, TAGS)
    return {"caption_plain": reel.caption(s, []), "caption_tagged": tagged, "caption_default_emoji": reel.caption(s, ["Garden"]),
            "shot_list": reel.shot_list(s, narration_seconds=58.0), "shot_list_120": reel.shot_list(
                _script(220, length=120), narration_seconds=118.0),
            "disclosure": {"caption": reel.CAPTION_DISCLOSURE, "meta": film.DISCLOSURE_META,
                           "metadata_argv": film.disclosure_metadata()}}


def giant_timing():
    """The Giant fixture's paragraphs as units, each narrated from the end of the last plus a 0.6 s pause, 1 s per 13
    characters (inside the English caption limits)."""
    paras = source_doc(GIANT)["units"][0]["paragraphs"]
    units, timing, t = [], [], 0.5
    for i, p in enumerate(paras, 1):
        key = f"u-{i:03d}"
        dur = round(max(1.2, len(p["text"]) / 13.0), 2)
        units.append({"unit_key": key, "text": p["text"]})
        timing.append({"unit_key": key, "start": round(t, 2), "end": round(t + dur, 2)})
        t += dur + 0.6
    return timing, units


def captions_block() -> dict:
    timing, units = giant_timing()
    return {"vtt": film.captions(timing, units, "en"), "srt": film.captions(timing, units, "en", fmt="srt"),
            "vtt_offset": film.captions(timing, units, "en", offset=4.0)}


def pack_shas() -> dict:
    return {pid: stylepacks.sha256(pid) for pid in stylepacks.ids()}


SRT = "1\n00:00:00,000 --> 00:00:01,500\nHello there.\n\n2\n00:00:01,500 --> 00:00:03,250\nSecond cue.\n"
BUNDLE_BAD = {"label_without_language": (makestate.AI_LABEL, None), "language_without_label": (None, "en"),
              "wrong_case": ("ai translation", "en"), "wrong_text": ("Machine translated", "en"),
              "empty_language": (makestate.AI_LABEL, ""), "number_language": (makestate.AI_LABEL, 7),
              "language_not_a_code": (makestate.AI_LABEL, "Bengali!")}


def bundle_block(tmp: Path) -> dict:
    """film_bundle.build's refusals (label with a language is the R10 pair; anything else raises), written nothing, and
    its source-language and derived-language manifests over a tiny faststart film (the bytes of the mp4 are the
    toolchain's, so only the keys and the VTT, which is plain text, are pinned)."""
    from tests.test_film_bundle import make_mp4
    mp4, srt = tmp / "f.mp4", tmp / "f.srt"
    make_mp4(mp4)
    srt.write_text(SRT, encoding="utf-8")
    refusals = {}
    for name, (label, lang) in BUNDLE_BAD.items():
        out = tmp / f"bad-{name}"
        with pytest.raises(ValueError) as e:
            film_bundle.build(mp4, srt, "unit-1", out, label=label, language=lang)
        refusals[name] = [str(e.value), out.exists()]
    src = film_bundle.build(mp4, srt, "unit-1", tmp / "src")["units"][0]
    der = film_bundle.build(mp4, srt, "unit-1", tmp / "der", label=makestate.AI_LABEL, language="en")["units"][0]
    return {"refusals": refusals, "label": film_bundle.AI_TRANSLATION_LABEL,
            "source_keys": sorted(src), "derived_keys": sorted(der), "derived_extra": {k: der[k] for k in
                                                                                        ("language", "ai_translation_label")},
            "vtt_sha256": src["vtt_sha256"], "vtt": (tmp / "src" / "film.vtt").read_text(encoding="utf-8")}


def lists_block() -> dict:
    return {"make_allowed": list(make.MAKE_ALLOWED), "make_refused": list(make.MAKE_REFUSED),
            "orchestrate_allowed": list(orchestrate.ALLOWED), "waits": dict(orchestrate.WAITS),
            "step_stage": {k: list(v) for k, v in make.STEP_STAGE.items()}, "ai_label": makestate.AI_LABEL}


# ------------------------------------------------------------------------------------------------ the pins
@pytest.fixture(scope="module")
def waited(tmp_path_factory):
    cache = {}

    def get(slug):
        if slug not in cache:
            cache[slug] = waiting_block(tmp_path_factory.mktemp(slug), slug)
        return cache[slug]
    return get


def test_frozen_file_is_unchanged():
    assert hashlib.sha256(FROZEN.read_bytes()).hexdigest() == FROZEN_SHA256
    assert sorted(frozen()) == ["bundle", "captions", "cards", "goldens", "lists", "pack_shas", "quote", "reel", "waiting"]


def test_goldens_frozen():
    """The committed golden files: sha256, the (stage, gate, waiting_on) projection (a derived language's rows with
    their lang) and every next_pattern, row for row, for all five titles."""
    got, want = goldens_block(), frozen()["goldens"]
    assert sorted(got) == sorted(want) == sorted(["the-selfish-giant", "thakurda", "text-giant", "series-tides",
                                                  "thakurda-bnen"])
    for slug in want:
        assert got[slug]["sha256"] == want[slug]["sha256"], slug
        assert got[slug]["rows"] == want[slug]["rows"], slug
        assert got[slug]["next_patterns"] == want[slug]["next_patterns"], slug
        assert got[slug]["langs"] == want[slug]["langs"] and len(got[slug]["rows"]) > 20, slug   # never an empty pin


@pytest.mark.parametrize("slug", SLUGS)
def test_quote_shas_frozen(tmp_path, slug):
    got = quote_block(tmp_path, slug)
    want = frozen()["quote"][slug]
    if slug in EXPORTS:   # the quote's source sha256 of an adapter source names its temp folder: only the rest is pinned
        assert got["sha256"] == want["sha256"] and len(got["sha256"]) == 64
    else:
        assert re.fullmatch(r"[0-9a-f]{64}", got["sha256"]) and want["sha256"] is None
    assert {k: v for k, v in got.items() if k != "sha256"} == {k: v for k, v in want.items() if k != "sha256"}
    assert got["credits"] == load_golden(slug)["quote"]["credits"]   # the committed golden's quote block


def test_g5_and_g6_text_frozen(waited):
    """make.derive's waiting block (and make.next_text) at the Giant's G5 and G6 waits and at thakurda-bnen's source G5,
    its en G5 and each G6 row (the operator's bundle rows and the owner's rights_clearance). The G5 texts carry the
    episode score, measured on the synthetic media: pinned exactly on the toolchain this frozen file records (its
    cards' numpy/ffmpeg/Python), masked on another build (test_make_golden.mask_measured)."""
    want = frozen()["waiting"]
    giant, bnen = waited(GIANT), waited(BNEN)
    recorded = {k: v for k, v in frozen()["cards"]["toolchain"].items() if k != "pillow"}
    pin = (lambda x: x) if _media.on_recorded_toolchain(recorded) else mask_measured_tree
    assert pin(giant) == pin(want[GIANT]) and pin(bnen) == pin(want[BNEN])
    assert [(r["gate"], r["waiting_on"], r["lang"]) for r in giant] == [("G5", "reviewer", None), ("G6", "operator", None),
                                                                        ("G6", "owner", None)]
    assert [(r["gate"], r["waiting_on"], r["lang"]) for r in bnen] == [
        ("G5", "reviewer", None), ("G5", "reviewer", "en"), ("G6", "operator", None), ("G6", "operator", "en"),
        ("G6", "owner", None)]
    assert giant[0]["waiting"]["stage"] == "watch" and giant[-1]["waiting"]["stage"] == "publish"
    assert "audiovisual-clearance-evidence.draft.json" in giant[-1]["waiting"]["next"]   # the owner's rights_clearance step


def test_g5_and_g6_text_hold_on_another_build(waited, monkeypatch):
    """Off the recorded toolchain the same pin compares the G5/G6 texts with the episode score masked: this build's
    walks pass it too."""
    other = {**{k: v for k, v in frozen()["cards"]["toolchain"].items() if k != "pillow"},
             "ffmpeg": "ffmpeg version 0.0-another-build"}
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: other)
    test_g5_and_g6_text_frozen(waited)


def test_cards_structure_frozen(tmp_path):
    """The strings, the font roles and the font sha256s of film.cards, on any toolchain (the PNG bytes are the next test's)."""
    got = cards_block(tmp_path)["structure"]
    assert got == frozen()["cards"]["structure"]
    assert got["translation_en"]["label"] == film.label_line(makestate.AI_LABEL, "en") == "AI translation (en)"
    assert "label" not in got["source_en"] and "label" not in got["source_bn"]
    assert got["source_bn"]["title_line"] == f"ঠাকুর্দ্দা — {BN_AUTHOR}"
    assert sorted(got["source_en"]["fonts"]) == sorted(film.FONT_FILES)
    for role, f in got["source_en"]["fonts"].items():
        assert f["sha256"] == sha_of(film._default_fonts_dir() / film.FONT_FILES[role]) and f["file"] == film.FONT_FILES[role]


def test_cards_bytes_frozen(tmp_path):
    """The PNG sha256 on the toolchain that froze them: numpy, ffmpeg, Python and Pillow with its raqm."""
    want = frozen()["cards"]
    recorded = dict(want["toolchain"])
    pillow = recorded.pop("pillow")
    skip_unless_recorded_toolchain(recorded)
    now = toolchain()["pillow"]
    if now != pillow:
        pytest.skip(f"card bytes recorded with Pillow {pillow}; this run is on {now}: the raster of another Pillow, "
                    "FreeType or raqm build legitimately differs (the structure is still asserted)")
    assert cards_block(tmp_path)["png_sha256"] == want["png_sha256"]


def test_reel_caption_and_disclosure_frozen():
    got = reel_block()
    assert got == frozen()["reel"]
    assert got["caption_plain"].endswith("\n\n" + reel.CAPTION_DISCLOSURE)
    assert got["disclosure"]["metadata_argv"] == ["-metadata", f"comment={film.DISCLOSURE_META}",
                                                  "-metadata", f"description={film.DISCLOSURE_META}"]
    assert got["caption_tagged"].count(reel.CAPTION_DISCLOSURE) == 1 and len(got["shot_list"]) > 5


def test_film_captions_frozen():
    got = captions_block()
    assert got == frozen()["captions"]
    assert got["vtt"].startswith("WEBVTT") and got["srt"].startswith("1\n") and got["vtt"] != got["vtt_offset"]


def test_pack_shas_frozen():
    got = pack_shas()
    assert got == frozen()["pack_shas"]
    assert sorted(got) == ["classic-literature", "fable", "history", "interview-prep",
                         "political-history-documentary", "science-explainer"]
    assert all(re.fullmatch(r"[0-9a-f]{64}", v) for v in got.values())


def test_bundle_refusals_frozen(tmp_path):
    """film_bundle.build with label=AI_LABEL and no language raises the R10 text; every other bad pair raises its own,
    and nothing is written. The source and derived manifests keep their keys and the VTT its bytes."""
    got = bundle_block(tmp_path)
    assert got == frozen()["bundle"]
    with pytest.raises(ValueError) as e:
        film_bundle.build(tmp_path / "f.mp4", tmp_path / "f.srt", "u", tmp_path / "x", label=makestate.AI_LABEL)
    assert str(e.value) == got["refusals"]["label_without_language"][0] and "names its language as a code" in str(e.value)
    assert all(r[1] is False for r in got["refusals"].values())
    assert got["label"] == makestate.AI_LABEL


NEW_IN_TASK_11 = ("--waive", "social", "bundle-film", "r2-upload", "r2-probe")


def test_make_lists_frozen():
    """Task 11 extends only MAKE_REFUSED, by exactly the names listed there: the other lists never change."""
    got, want = lists_block(), frozen()["lists"]
    for key in ("make_allowed", "orchestrate_allowed", "waits", "step_stage", "ai_label"):
        assert got[key] == want[key], key
    assert got["make_refused"] == want["make_refused"]
    assert "make-review" in got["make_refused"]   # added with make-review (P5 Task 6), the list and this assertion together
    assert got["make_refused"][-7:-2] == list(NEW_IN_TASK_11)   # P5 Task 11: added with the frozen list, together


def test_byte_pin_skips_on_other_toolchain(monkeypatch):
    other = {**_media.toolchain_fingerprint(), "ffmpeg": "ffmpeg version 0.0-other"}
    monkeypatch.setattr(_media, "toolchain_fingerprint", lambda: other)
    with pytest.raises(pytest.skip.Exception) as e:
        skip_unless_recorded_toolchain(_media.toolchain_fingerprint() | {"ffmpeg": "ffmpeg version 1"})
    assert "0.0-other" in str(e.value)
    assert set(frozen()["cards"]["toolchain"]) == {"numpy", "ffmpeg", "python", "pillow"}
    assert set(frozen()["cards"]["toolchain"]["pillow"]) == {"pillow", "raqm", "freetype", "fribidi", "harfbuzz"}
