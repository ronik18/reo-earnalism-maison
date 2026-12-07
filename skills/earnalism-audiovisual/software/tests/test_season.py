"""season: numbered episodes, a playlist and a weekly slot per language, two native vertical Shorts per episode; plans only."""
import contextlib
import io
import json

import pytest

from eav import cli, reel, season


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def inp(**kw):
    d = {"schema": season.INPUT_SCHEMA, "title": "ঠাকুর্দ্দা", "languages": ["bn", "en"],
         "episodes": [{"n": 1, "titles": {"bn": "দাদুর ঘর", "en": "Grandfather's House"}},
                      {"n": 2, "titles": {"bn": "পুরোনো চিঠি", "en": "The Old Letter"}},
                      {"n": 3, "titles": {"bn": "শেষ কথা", "en": "The Last Word"}}],
         "slots": {"bn": {"weekday": "saturday", "time": "19:00", "tz": "Asia/Kolkata", "start": "2026-12-07"},
                   "en": {"weekday": "Sunday", "time": "18:30", "tz": "Asia/Kolkata", "start": "2026-12-07"}}}
    d.update(kw)
    return d


def test_plan_episodes_playlists_and_weekly_slots():
    doc = season.plan(inp())
    assert doc["schema"] == season.SCHEMA and [e["n"] for e in doc["episodes"]] == [1, 2, 3]
    assert doc["playlists"] == [{"language": "bn", "title": "ঠাকুর্দ্দা", "episodes": [1, 2, 3]},
                                {"language": "en", "title": "ঠাকুর্দ্দা", "episodes": [1, 2, 3]}]
    bn = [e["releases"]["bn"]["date"] for e in doc["episodes"]]
    assert bn == ["2026-12-12", "2026-12-19", "2026-12-26"]   # the first Saturday on or after the start, then weekly
    assert doc["episodes"][0]["releases"]["en"]["date"] == "2026-12-13"
    assert doc["episodes"][0]["releases"]["bn"]["shorts"] == ["2026-12-14", "2026-12-16"]
    assert doc["episodes"][0]["film"] == "film-01" and doc["episodes"][2]["next"] is None
    assert "plans only" in doc["note"]


def test_two_native_vertical_shorts_with_loop_close():
    doc = season.plan(inp())
    for e in doc["episodes"]:
        assert len(e["shorts"]) == 2
        assert all(s["route"] == "reel" and s["native_vertical"] and s["size"] == [reel.W, reel.H] == [1080, 1920]
                   for s in e["shorts"])
    assert [s["ends_on"] for s in doc["episodes"][0]["shorts"]] == ["open_loop", "next_episode"]
    assert [s["ends_on"] for s in doc["episodes"][-1]["shorts"]] == ["open_loop", "open_loop"]


def script(**kw):
    s = {"length": 60, "language": "en", "hook": "A letter waited forty years.",
         "loop_close": "And the letter waited again."}
    s["lines"] = [s["hook"], "x", s["loop_close"]]
    s.update(kw)
    return s


def test_check_short_loop_close_rule():
    doc = season.plan(inp())
    a, b = doc["episodes"][0]["shorts"]
    assert season.check_short(script(), a, doc, "en") == []
    assert any("next_pointer" in e for e in season.check_short(script(), b, doc, "en"))
    assert season.check_short(script(next_pointer="Episode 2 is out on Saturday"), b, doc, "en") == []
    assert season.check_short(script(next_pointer="Next: The Old Letter"), b, doc, "en") == []
    assert season.check_short(script(next_pointer="পর্ব ২ আসছে"), b, doc, "bn") == []
    assert season.check_short(script(next_pointer="Episode 12"), b, doc, "en")   # 12 is not 2
    broken = script()
    broken["lines"] = ["x", broken["loop_close"]]
    assert any("hook" in e for e in season.check_short(broken, a, doc, "en"))


def test_refusals():
    with pytest.raises(ValueError, match="1..N"):
        season.plan(inp(episodes=[{"n": 2, "title": "x"}]))
    with pytest.raises(ValueError, match="slots.en"):
        season.plan(inp(slots={"bn": inp()["slots"]["bn"]}))
    with pytest.raises(ValueError, match="no title in en"):
        season.plan(inp(episodes=[{"n": 1, "titles": {"bn": "x"}}]))


def test_cli_smoke_with_outline(tmp_path):
    outline = tmp_path / "outline.md"
    outline.write_text("---\n" + json.dumps({"schema": "eav.series-outline/1", "title": "Tides", "language": "en",
                       "episodes": [{"n": 1, "title": "The Moon", "script": "episodes/01.md"},
                                    {"n": 2, "title": "The Shore", "script": "episodes/02.md"}],
                       "sources": [{"n": 1, "ref": "A book"}]}) + "\n---\nnotes\n", encoding="utf-8")
    spec = tmp_path / "season.json"
    spec.write_text(json.dumps(inp(title="Tides", languages=["en"], episodes=[],
                                   slots={"en": inp()["slots"]["en"]})), encoding="utf-8")
    root = tmp_path / "root"
    code, out = run("season", "--root", root, "--input", spec, "--outline", outline)
    assert code == 0, out
    assert "nothing is scheduled or posted" in out
    doc = json.loads((root / "make" / "season" / "season.json").read_text(encoding="utf-8"))
    assert [e["titles"]["en"] for e in doc["episodes"]] == ["The Moon", "The Shore"]
    assert sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()) == ["make/season/season.json"]


def test_release_order_moves_dates_not_numbers():
    doc = season.plan(inp(release_order=[2, 3, 1]))
    eps = {e["n"]: e for e in doc["episodes"]}
    assert [e["n"] for e in doc["episodes"]] == [1, 2, 3]
    assert [e["next"] for e in doc["episodes"]] == [2, 3, None]
    assert [p["episodes"] for p in doc["playlists"]] == [[1, 2, 3], [1, 2, 3]]   # the playlist stays chronological
    assert eps[2]["releases"]["bn"]["date"] == "2026-12-12"   # the first slot date
    assert eps[3]["releases"]["bn"]["date"] == "2026-12-19"
    assert eps[1]["releases"]["bn"]["date"] == "2026-12-26"   # released last
    assert eps[1]["releases"]["en"]["date"] == "2026-12-27"
    assert [eps[n]["release_index"] for n in (1, 2, 3)] == [3, 1, 2]
    assert eps[1]["releases"]["bn"]["shorts"] == ["2026-12-28", "2026-12-30"]   # Shorts follow their episode's own date
    assert [s["ends_on"] for s in eps[1]["shorts"]] == ["open_loop", "next_episode"]   # check_short rules unchanged
    assert doc["slots"]["bn"]["first"] == "2026-12-12"


def test_pointer_unreleased_flag():
    doc = season.plan(inp(release_order=[2, 3, 1]))
    eps = {e["n"]: e for e in doc["episodes"]}
    assert eps[1]["pointer_unreleased"] is False   # released last, its next (2) is already out
    assert eps[3]["pointer_unreleased"] is False   # released second, no next episode
    assert eps[2]["pointer_unreleased"] is True    # released first, its next (3) comes later
    straight = season.plan(inp(release_order=[1, 2, 3]))
    assert [e["pointer_unreleased"] for e in straight["episodes"]] == [True, True, False]


@pytest.mark.parametrize("order, words", [([1, 2, 2], "repeat"), ([1, 3], "omit"), ([1, 2, 3, 9], "9"),
                                          ([1, 2, 9], "9"), ([1, 2, True], "whole"), ("123", "list")])
def test_release_order_must_be_a_permutation(order, words):
    with pytest.raises(ValueError, match=words):
        season.plan(inp(release_order=order))


def test_without_release_order_output_is_unchanged():
    doc = season.plan(inp())
    assert [e["releases"]["bn"]["date"] for e in doc["episodes"]] == ["2026-12-12", "2026-12-19", "2026-12-26"]
    assert all("release_index" not in e and "pointer_unreleased" not in e for e in doc["episodes"])
    assert doc == season.plan(inp(release_order=None))
    assert set(doc) == {"schema", "title", "languages", "playlists", "slots", "episodes", "note"}


def test_cli_reads_release_order(tmp_path):
    spec = tmp_path / "season.json"
    spec.write_text(json.dumps(inp(release_order=[3, 1, 2])), encoding="utf-8")
    root = tmp_path / "root"
    code, out = run("season", "--root", root, "--input", spec)
    assert code == 0, out
    doc = json.loads((root / "make" / "season" / "season.json").read_text(encoding="utf-8"))
    assert [e["release_index"] for e in doc["episodes"]] == [2, 3, 1]
    assert doc["episodes"][2]["releases"]["bn"]["date"] == "2026-12-12"
