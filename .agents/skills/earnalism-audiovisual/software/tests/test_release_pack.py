"""release-pack: the skeleton, one passing pack and one failing case per rule. Tiny ffmpeg media; no network."""
import contextlib
import io
import json
import subprocess
from pathlib import Path

import pytest

from eav import cli, releasepack, site
from eav.record import sha256_file


def run(*argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = cli.main([str(a) for a in argv])
    return code, out.getvalue()


def _ffmpeg(path, color, size, *extra):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s={size}:d=0.2", *extra,
                    str(path)], check=True, stdin=subprocess.DEVNULL)


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    d = tmp_path_factory.mktemp("media")
    for name, color, size in (("film.mp4", "black", "160x90"), ("s1.mp4", "red", "90x160"),
                              ("s2.mp4", "blue", "90x160"), ("wide.mp4", "green", "160x90")):
        _ffmpeg(d / name, color, size, "-pix_fmt", "yuv420p")
    for i, color in enumerate(("red", "green", "blue", "yellow", "white", "gray", "black")):
        _ffmpeg(d / f"p{i}.png", color, "90x160", "-frames:v", "1")
    return {p.name: p.read_bytes() for p in d.iterdir()}


@pytest.fixture
def hidden(tmp_path, monkeypatch):
    contract = tmp_path / "public-site.json"
    contract.write_text(json.dumps({"website_public": False, "site": "https://theearnalism.com",
                                    "address": "theearnalism.com", "brand": "Earnalism",
                                    "hidden_tags": ["#theearnalism"]}))
    monkeypatch.setattr(site, "CONTRACT", contract)
    return contract


@pytest.fixture
def root(tmp_path, media, hidden):
    r = tmp_path / "root"
    (r / "m").mkdir(parents=True)
    for name, data in media.items():
        (r / "m" / name).write_bytes(data)
    return r


def ref(root, name):
    return {"path": f"m/{name}", "sha256": sha256_file(root / "m" / name)}


def full(root) -> dict:
    pack = releasepack.skeleton("earth")
    pack["film_file"] = ref(root, "film.mp4")
    for i, s in enumerate(pack["shorts"]):
        s.update(scene=f"scene-{i + 1}", file=ref(root, f"s{i + 1}.mp4"), cover=ref(root, f"p{i}.png"))
    for i, r in enumerate(pack["reels"]):
        r["cover"] = ref(root, f"p{i + 2}.png")
    for i, t in enumerate(pack["thumbnails"]):
        t.update(file=ref(root, f"p{i + 4}.png"), words="what if it stopped")
    for asset, blocks in pack["metadata"].items():
        for block in blocks.values():
            block.update(title="What would happen if Earth stopped?", description="Why the day would change.",
                         hashtags=["#Earth", "#Science", "#Earnalism"], demand="not researched")
    pack["metadata"]["film"]["youtube"]["demand"] = {"terms": ["earth stops"], "source": "autocomplete",
                                                     "date": "2026-12-23"}
    return pack


def put(root, pack):
    path = releasepack.pack_path(root, "earth")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(pack), encoding="utf-8")


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def check(root):
    return run("release-pack", "check", "--root", root, "--film", "earth")


def test_init_writes_only_the_skeleton_and_never_overwrites(tmp_path, hidden):
    r = tmp_path / "title"
    code, out = run("release-pack", "init", "--root", r, "--film", "earth")
    assert code == 0, out
    assert files(r) == ["make/release-pack/earth/pack.json"]
    code, out = check(r)
    assert code == 1 and "no file listed" in out and "PASS" not in out
    assert run("release-pack", "init", "--root", r, "--film", "earth")[0] == 2
    assert run("release-pack", "init", "--root", r, "--film", "../x")[0] == 2


def test_a_complete_pack_passes_and_says_it_is_completeness_only(root):
    put(root, full(root))
    before = files(root)
    code, out = check(root)
    assert code == 0, out
    assert "Completeness only" in out and "permission to publish" in out
    assert files(root) == before


def test_an_x_draft_with_two_hashtags_passes(root):
    pack = full(root)
    pack["metadata"]["film"]["x"] = dict(pack["metadata"]["film"]["youtube"], hashtags=["#Earth", "#Science"])
    put(root, pack)
    assert check(root)[0] == 0


def yt(p):
    return p["metadata"]["film"]["youtube"]


RULES = {
    "missing file": (lambda p, r: (r / "m/film.mp4").unlink(), "film: file missing"),
    "wrong sha256": (lambda p, r: p["film_file"].update(sha256="0" * 64), "film: sha256 is wrong"),
    "one short": (lambda p, r: p["shorts"].pop(), "exactly two"),
    "three shorts": (lambda p, r: p["shorts"].append(dict(p["shorts"][0], id="short-3", scene="s3")), "exactly two"),
    "not 9:16": (lambda p, r: p["shorts"][0].update(file=ref(r, "wide.mp4")), "short-1: not 9:16 (160x90)"),
    "same scene": (lambda p, r: p["shorts"][1].update(scene="Scene-1"), "both from the same scene"),
    "two thumbnails": (lambda p, r: p["thumbnails"].pop(), "at least three"),
    "one thumbnail thrice": (lambda p, r: p["thumbnails"][1].update(file=p["thumbnails"][0]["file"]), "at least three"),
    "five words": (lambda p, r: p["thumbnails"][2].update(words="what if it all stopped"), "thumbnail 3: 5 words"),
    "short without cover": (lambda p, r: p["shorts"][1].pop("cover"), "short-2 cover: no file listed"),
    "reel without cover": (lambda p, r: p["reels"][0].pop("cover"), "reel-1 cover: no file listed"),
    "one reel": (lambda p, r: p["reels"].pop(), "reel-1 and reel-2 are needed"),
    "asset without metadata": (lambda p, r: p["metadata"].pop("short-2"), "metadata short-2/youtube: missing"),
    "platform without metadata": (lambda p, r: p["metadata"]["reel-1"].pop("instagram"), "reel-1/instagram: missing"),
    "no title": (lambda p, r: yt(p).update(title=" "), "film/youtube: no title"),
    "no description": (lambda p, r: yt(p).pop("description"), "film/youtube: no description"),
    "no hashtags": (lambda p, r: yt(p).update(hashtags=[]), "film/youtube: no hashtags"),
    "two on youtube": (lambda p, r: yt(p).update(hashtags=["#a", "#b"]), "youtube takes 3 to 5"),
    "six on instagram": (lambda p, r: p["metadata"]["reel-2"]["instagram"].update(hashtags=[f"#t{i}" for i in range(6)]),
                         "instagram takes 3 to 5"),
    "three on x": (lambda p, r: p["metadata"]["film"].update(x=dict(yt(p))), "x takes 1 to 2"),
    "repeated hashtag": (lambda p, r: yt(p).update(hashtags=["#a", "#A", "#b"]), "distinct"),
    "hidden tag": (lambda p, r: yt(p).update(hashtags=["#a", "#b", "#theearnalism"]), "hidden"),
    "made for kids": (lambda p, r: yt(p).update(made_for_kids=True), "made_for_kids must be false"),
    "no disclosure": (lambda p, r: yt(p).update(synthetic_disclosure=False), "synthetic_disclosure must be true"),
    "no demand": (lambda p, r: yt(p).update(demand=None), "no demand record"),
    "terms without source": (lambda p, r: yt(p).update(demand={"terms": ["a"], "date": "2026-12-23"}), "no demand record"),
    "terms without date": (lambda p, r: yt(p).update(demand={"terms": ["a"], "source": "s"}), "no demand record"),
    "website address": (lambda p, r: yt(p).update(description="Read more at theearnalism.com"), "names the website"),
}


@pytest.mark.parametrize("rule", RULES)
def test_each_rule_fails(root, rule):
    pack = full(root)
    change, expected = RULES[rule]
    change(pack, root)
    put(root, pack)
    code, out = check(root)
    assert code == 1 and expected in out and "PASS" not in out, out


def test_the_address_is_allowed_once_the_site_is_public(root, hidden):
    hidden.write_text(hidden.read_text().replace('"website_public": false', '"website_public": true'))
    pack = full(root)
    yt(pack)["description"] = "Read more at https://theearnalism.com"
    put(root, pack)
    assert check(root)[0] == 0


def test_an_unreadable_site_switch_stops_the_check(root, hidden):
    put(root, full(root))
    hidden.write_text("{}")
    code, out = check(root)
    assert code == 2 and "STOP" in out and "PASS" not in out
