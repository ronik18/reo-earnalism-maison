"""DRAFT v1, not reviewed, not approved.

Tests of release/check_package.py and release/make_chapters.py on small fixtures: one passing package, and one
failing variant for every check. Run from the repository root:
    python -B -m pytest -p no:cacheprovider --basetemp=<dir> production/audiovisual/earth-stops/release/tests -q
"""
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

RELEASE = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, RELEASE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cp = _load("check_package")
mc = _load("make_chapters")

CAPTION = cp.CAPTION
BMNG = ("Earth imagery rendered by Earnalism from NASA data. NASA Goddard Space Flight Center Image by Reto "
        "St\u00f6ckli (land surface, shallow water, clouds).")
PHOTO = ("Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center. "
         "Photograph ISS071-E-67117, 8 May 2024 (eol.jsc.nasa.gov).")

SCRIPT = """# Script fixture

## HOOK (0:00-0:15)

Stand on the equator and you are moving east. [F-01.3, A2.1, D]
Now imagine the ground stops dead. [meta]

## CASE ONE

Newton's first law says a body keeps moving. [P-01, P]
The textbook picture is simple. [F-17.4, S]

## Count block (fixture)
"""

LEDGER = """## Register

| id | claim | number | scenario | source title | publisher | URL | read | notes |
|---|---|---|---|---|---|---|---|---|
| F-01.3 | c | n | R | Earth Fact Sheet | NASA NSSDCA | https://nssdc.gsfc.nasa.gov/planetary/factsheet/earthfact.html | opened | x |
| P-01 | c | n | R | Basics of Space Flight, Chapter 3: Newton's Principles of Mechanics | NASA Science | https://science.nasa.gov/learn/basics-of-space-flight/chapter3-2/ | opened | x |
| F-17.4 | c | n | R | The Coriolis Effect (Currents tutorial) | NOAA National Ocean Service | https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html | opened | x |
"""

LABELS = {"labels": {
    "F-01.3": ["Earth Fact Sheet"],
    "P-01": ["Basics of Space Flight, Chapter 3", "Newton's Principles of Mechanics"],
    "F-17.4": ["The Coriolis Effect", "https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html"],
}}


def _timing_contract():
    shots, scenes = [], []
    for n in range(1, 16):          # 15 scenes of one shot each, 12 s at 24 fps
        shots.append({"shot": n, "start_frame": (n - 1) * 288, "end_frame": n * 288})
        scenes.append({"scene": f"es{n:02d}", "expectation": f"Scene {n} (shot {n}): x"})
    return ({"fps": 24, "shots": shots},
            {"title": "What Would Happen If Earth Stopped Rotating?", "scenes": scenes})


def _description(chapters_text):
    return f"""What would happen if Earth stopped rotating? Three cases, no forecast.

Chapters
{chapters_text}

How this film was made
The narration is a synthetic voice. The music is AI-generated. The Earth views are computer renders made by Earnalism from NASA satellite maps, not photographs. One shot is a real photograph: "{CAPTION}" It shows today's Earth, not a stopped one. Time-lapse speeds and insets are illustrations, not measurements. The script was developed with AI assistance.

Sources
Case one: Earth Fact Sheet; NASA Science, Basics of Space Flight, Chapter 3: Newton's Principles of Mechanics.
Weather: The Coriolis Effect https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html
Magnetic field: Renaud Deguen and Marine Lasbleis, "Fluid Dynamics of Earth's core" (lecture notes, 2019), arXiv:1905.10416.

Credits
{BMNG}
{PHOTO}
NASA imagery is used under NASA's published conditions; NASA does not endorse this film."""


def _write_package(root: Path):
    rel = root / "release"
    rel.mkdir()
    timing, contract = _timing_contract()
    chapters = mc.build(timing, contract, "2026-12-18T00:00:00Z")
    (rel / "chapters-v1.json").write_text(json.dumps(chapters, indent=1, ensure_ascii=False), encoding="utf-8")
    desc = _description(chapters["youtube_text"])
    (rel / "description-youtube-v1.md").write_text(
        "# d\n\n<!-- PASTE-BEGIN -->\n" + desc + "\n<!-- PASTE-END -->\n", encoding="utf-8")
    (rel / "titles-and-thumbnail-v1.md").write_text(
        "Working title: What Would Happen If Earth Stopped Rotating?\n"
        "Alternative title 1: If Earth Stopped Rotating: Three Cases, No Forecast\n"
        "Alternative title 2: What If Earth Lost Its Spin? Three Cases, With Limits\n"
        "Alternative title 3: A Day That Lasts a Year: What If Earth Had No Spin Left?\n"
        "Alternative title 4: Earth Is Slowing, Gently: What If It Stopped?\n", encoding="utf-8")
    (root / "script.md").write_text(SCRIPT, encoding="utf-8")
    (root / "sources.md").write_text(LEDGER, encoding="utf-8")
    (root / "labels.json").write_text(json.dumps(LABELS), encoding="utf-8")
    (root / "assets.json").write_text(json.dumps({"assets": [
        {"id": "nasa-bmng", "attribution": BMNG},
        {"id": "photo", "attribution": PHOTO},
        {"id": "font", "attribution": None}]}, ensure_ascii=False), encoding="utf-8")
    (root / "timing.json").write_text(json.dumps(timing), encoding="utf-8")
    (root / "contract.json").write_text(json.dumps(contract), encoding="utf-8")
    return rel


@pytest.fixture()
def pkg(tmp_path):
    return _write_package(tmp_path)


def run(rel: Path, forbidden=None):
    root = rel.parent
    return cp.run(rel, root / "script.md", root / "sources.md", [root / "assets.json"], root / "timing.json",
                  root / "contract.json", root / "labels.json", forbidden or [])


def checks(problems):
    return {c for c, _ in problems}


def edit(path: Path, old: str, new: str):
    text = path.read_text(encoding="utf-8")
    assert old in text, old
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


DESC = "description-youtube-v1.md"


# ------------------------------------------------------------------ the passing fixture

def test_passing_fixture(pkg):
    assert run(pkg) == []


def test_cli_exit_codes(pkg, capsys):
    root = pkg.parent
    args = ["--release-dir", str(pkg), "--script", str(root / "script.md"), "--sources", str(root / "sources.md"),
            "--assets", str(root / "assets.json"), "--timing", str(root / "timing.json"),
            "--contract", str(root / "contract.json"), "--labels", str(root / "labels.json")]
    assert cp.main(args) == 0
    edit(pkg / DESC, "synthetic voice", "voice")
    assert cp.main(args) == 1
    assert "FAIL disclosure" in capsys.readouterr().out


# ------------------------------------------------------------------ sources

def test_source_missing_from_description_fails(pkg):
    edit(pkg / DESC, "Earth Fact Sheet; ", "")
    assert "sources" in checks(run(pkg))


def test_cited_row_without_label_fails(pkg):
    edit(pkg.parent / "script.md", "[P-01, P]", "[P-01, F-99, P]")
    assert any("F-99" in m for c, m in run(pkg) if c == "sources")


def test_label_not_in_the_ledger_row_fails(pkg):
    labels = json.loads((pkg.parent / "labels.json").read_text())
    labels["labels"]["F-01.3"] = ["Something Invented"]
    (pkg.parent / "labels.json").write_text(json.dumps(labels))
    edit(pkg / DESC, "Earth Fact Sheet;", "Something Invented; Earth Fact Sheet;")
    assert any("not in that row's own title" in m for c, m in run(pkg) if c == "sources")


def test_row_not_opened_fails(pkg):
    edit(pkg.parent / "sources.md", "| opened | x |\n| P-01", "| search-excerpt | x |\n| P-01")
    assert any("not marked opened" in m for c, m in run(pkg) if c == "sources")


def test_noaa_address_must_be_given(pkg):
    edit(pkg / DESC, "https://oceanservice.noaa.gov/education/tutorial_currents/04currents1.html", "")
    assert "sources" in checks(run(pkg))


# ------------------------------------------------------------------ credits

def test_missing_attribution_line_fails(pkg):
    edit(pkg / DESC, PHOTO + "\n", "")
    assert any("photo" in m for c, m in run(pkg) if c == "credits")


def test_attribution_must_be_word_for_word(pkg):
    edit(pkg / DESC, "Earth imagery rendered by Earnalism", "Earth imagery made by Earnalism")
    assert "credits" in checks(run(pkg))


def test_no_non_endorsement_line_fails(pkg):
    edit(pkg / DESC, "NASA does not endorse this film.", "NASA is thanked.")
    assert "credits" in checks(run(pkg))


# ------------------------------------------------------------------ chapters

def test_first_chapter_not_at_zero_fails(pkg):
    doc = json.loads((pkg / "chapters-v1.json").read_text())
    doc["chapters"][0].update(start_s=1.0, label="0:01")
    doc["youtube_text"] = "\n".join(f"{c['label']} {c['title']}" for c in doc["chapters"])
    (pkg / "chapters-v1.json").write_text(json.dumps(doc))
    assert "chapters" in checks(run(pkg))


def test_short_chapter_fails():
    timing, contract = _timing_contract()
    doc = mc.build(timing, contract, "t")
    doc["chapters"][1]["start_s"] = doc["chapters"][2]["start_s"] - 5
    doc["chapters"][1]["label"] = mc.stamp(doc["chapters"][1]["start_s"])
    doc["youtube_text"] = "\n".join(f"{c['label']} {c['title']}" for c in doc["chapters"])
    assert any("shorter than" in p for p in mc.validate(doc))


def test_fewer_than_three_chapters_fails():
    timing, contract = _timing_contract()
    doc = mc.build(timing, contract, "t")
    doc["chapters"] = doc["chapters"][:2]
    doc["youtube_text"] = "\n".join(f"{c['label']} {c['title']}" for c in doc["chapters"])
    assert mc.validate(doc) == ["fewer than 3 chapters"]


def test_not_monotonic_fails():
    timing, contract = _timing_contract()
    doc = mc.build(timing, contract, "t")
    doc["chapters"][3]["start_s"] = doc["chapters"][2]["start_s"]
    assert any("starts at or before" in p for p in mc.validate(doc))


def test_last_chapter_must_start_before_the_end(pkg):
    doc = json.loads((pkg / "chapters-v1.json").read_text())
    doc["film_end_s"] = doc["chapters"][-1]["start_s"]
    (pkg / "chapters-v1.json").write_text(json.dumps(doc))
    assert "chapters" in checks(run(pkg))


def test_title_over_fifty_characters_fails():
    timing, contract = _timing_contract()
    doc = mc.build(timing, contract, "t")
    doc["chapters"][2]["title"] = "x" * 51
    assert any("over 50 characters" in p for p in mc.validate(doc))


def test_description_chapters_must_equal_the_json(pkg):
    edit(pkg / DESC, "1:00 ", "1:01 ")
    assert any("differ from chapters-v1.json" in m for c, m in run(pkg) if c == "chapters")


def test_chapters_must_equal_what_the_timing_gives(pkg):
    timing = json.loads((pkg.parent / "timing.json").read_text())
    for s in timing["shots"][3:]:
        s["start_frame"] += 24
        s["end_frame"] += 24
    (pkg.parent / "timing.json").write_text(json.dumps(timing))
    assert any("not what make_chapters.py derives" in m for c, m in run(pkg) if c == "chapters")


def test_make_chapters_is_deterministic_and_merges_short_scenes():
    timing, contract = _timing_contract()
    assert mc.build(timing, contract, "t") == mc.build(timing, contract, "t")
    # make scene 5 only 6 s long: it merges forward and keeps its own title
    for s in timing["shots"]:
        if s["shot"] == 5:
            s["end_frame"] = s["start_frame"] + 144
        elif s["shot"] > 5:
            s["start_frame"] -= 144
            s["end_frame"] -= 144
    doc = mc.build(timing, contract, "t")
    assert len(doc["chapters"]) == 14
    merged = [c for c in doc["chapters"] if c["scenes"] == ["es05", "es06"]]
    assert merged and merged[0]["title"] == mc.TITLES["es05"]
    assert all(c["length_s_at_labels"] >= 10 for c in doc["chapters"])


# ------------------------------------------------------------------ disclosure

@pytest.mark.parametrize("old,new", [
    ("The narration is a synthetic voice. ", ""),
    ("The music is AI-generated. ", ""),
    ("computer renders", "pictures"),
    ("The script was developed with AI assistance.", ""),
    ("Time-lapse speeds and insets are illustrations, not measurements.", ""),
])
def test_missing_disclosure_fails(pkg, old, new):
    edit(pkg / DESC, old, new)
    assert "disclosure" in checks(run(pkg))


def test_noaa_initials_in_the_description_fail(pkg):
    edit(pkg / DESC, "Weather:", "Weather (NOAA):")
    assert "noaa" in checks(run(pkg))


CREDIT_LINE = "Satellite composite, 4 January 2012: NASA/NOAA/GSFC/Suomi NPP/VIIRS/A Visualiser."


def _add_credit_row(pkg, line=CREDIT_LINE, origin="third_party_published_conditions"):
    path = pkg.parent / "assets.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["assets"].append({"id": "composite", "attribution": line, "origin": origin})
    path.write_text(json.dumps(doc), encoding="utf-8")


def _add_lines(pkg, text):
    edit(pkg / DESC, "<!-- PASTE-END -->", text + "\n<!-- PASTE-END -->")


def test_noaa_initials_in_a_rights_rows_whole_credit_line_pass(pkg):
    _add_credit_row(pkg)
    _add_lines(pkg, CREDIT_LINE)
    got = checks(run(pkg))
    assert "noaa" not in got and "credits" not in got


def test_noaa_initials_outside_the_credit_line_still_fail(pkg):
    _add_credit_row(pkg)
    _add_lines(pkg, CREDIT_LINE + "\nReviewed with NOAA.")
    assert "noaa" in checks(run(pkg))


@pytest.mark.parametrize("wrapped", [
    "Reviewed and endorsed by " + CREDIT_LINE,
    "The agencies " + CREDIT_LINE[:-1] + " approved this.",
    CREDIT_LINE + " NOAA did not endorse this film.",
])
def test_a_credit_line_inside_another_sentence_gets_no_exemption(pkg, wrapped):
    _add_credit_row(pkg)
    _add_lines(pkg, CREDIT_LINE + "\n" + wrapped)
    assert "noaa" in checks(run(pkg))


def test_a_reworded_credit_line_gets_no_exemption(pkg):
    _add_credit_row(pkg)
    _add_lines(pkg, "Satellite composite: NASA and NOAA, Suomi NPP VIIRS.")
    got = checks(run(pkg))
    assert "noaa" in got and "credits" in got


def test_a_row_without_published_conditions_gets_no_exemption(pkg):
    _add_credit_row(pkg, origin="own_render")
    _add_lines(pkg, CREDIT_LINE)
    assert "noaa" in checks(run(pkg))


def test_a_row_whose_credit_is_only_the_initials_does_not_whitelist_them(pkg):
    _add_credit_row(pkg, line="NOAA")
    _add_lines(pkg, "NOAA\nWeather data from NOAA.")
    assert "noaa" in checks(run(pkg))


def test_lecture_notes_reference_must_be_complete(pkg):
    edit(pkg / DESC, "Marine Lasbleis, ", "")
    assert "lecture_notes" in checks(run(pkg))


# ------------------------------------------------------------------ over-claiming

@pytest.mark.parametrize("phrase", ["NASA confirms", "scientists prove", "this will happen", "guaranteed", "Doomsday"])
def test_overclaim_in_description_fails(pkg, phrase):
    edit(pkg / DESC, "Three cases, no forecast.", f"Three cases, {phrase}.")
    assert "overclaim" in checks(run(pkg))


def test_overclaim_in_a_title_fails(pkg):
    edit(pkg / "titles-and-thumbnail-v1.md", "Earth Is Slowing, Gently", "NASA confirms Earth Is Slowing")
    assert "overclaim" in checks(run(pkg))


def test_title_count_and_length_fail(pkg):
    edit(pkg / "titles-and-thumbnail-v1.md", "Alternative title 4: Earth Is Slowing, Gently: What If It Stopped?\n", "")
    assert "titles" in checks(run(pkg))
    edit(pkg / "titles-and-thumbnail-v1.md", "Alternative title 3: ", "Alternative title 3: " + "x" * 120 + " ")
    assert "format" in checks(run(pkg))


def test_working_title_must_be_the_contracts(pkg):
    edit(pkg / "titles-and-thumbnail-v1.md", "Working title: What Would", "Working title: What Could")
    assert "titles" in checks(run(pkg))


# ------------------------------------------------------------------ shot 24's caption

def test_caption_with_straight_apostrophe_fails(pkg):
    edit(pkg / DESC, "today\u2019s rotating Earth", "today's rotating Earth")
    assert "caption" in checks(run(pkg))


def test_caption_split_by_a_line_break_fails(pkg):
    edit(pkg / DESC, "an orbital sunset", "an\norbital sunset")
    assert "caption" in checks(run(pkg))


def test_caption_quoted_in_another_file_is_checked_too(pkg):
    (pkg / "notes.md").write_text("The caption reads: NASA photograph from the ISS, 8 May 2024 - an orbital sunset.\n",
                                  encoding="utf-8")
    assert any(m.startswith("notes.md") for c, m in run(pkg) if c == "caption")


# ------------------------------------------------------------------ format

def test_description_over_the_limit_fails(pkg):
    edit(pkg / DESC, "Three cases, no forecast.", "Three cases. " + "word " * 1100)
    assert any("limit 5000" in m for c, m in run(pkg) if c == "format")


def test_angle_bracket_fails(pkg):
    edit(pkg / DESC, "Three cases, no forecast.", "Three cases <no forecast>.")
    assert "format" in checks(run(pkg))


def test_more_than_three_hashtags_fail(pkg):
    edit(pkg / DESC, "Three cases, no forecast.", "Three cases. #a #b #c #d")
    assert "format" in checks(run(pkg))


# ------------------------------------------------------------------ leaks, names, missing files

def test_url_with_a_query_signature_fails(pkg):
    (pkg / "extra.md").write_text("see https://example.org/file?X-Amz-Signature=abc123\n", encoding="utf-8")
    assert "leaks" in checks(run(pkg))


def test_url_with_a_long_token_fails(pkg):
    (pkg / "extra.md").write_text("see https://example.org/f?id=" + "a" * 40 + "\n", encoding="utf-8")
    assert "leaks" in checks(run(pkg))


@pytest.mark.parametrize("text", [
    "key sk-" + "a" * 30,
    "api_key = abcdefghij12345",
    "the account balance is high",
    "it cost US$ 5",
    "write to someone@example.org",
    "see /home/user/private/file",
])
def test_secrets_account_figures_and_private_paths_fail(pkg, text):
    (pkg / "extra.md").write_text(text + "\n", encoding="utf-8")
    assert "leaks" in checks(run(pkg))


def test_forbidden_name_fails(pkg):
    (pkg / "extra.md").write_text("Photographed by Jane Q. Example.\n", encoding="utf-8")
    assert run(pkg) == []
    assert "names" in checks(run(pkg, forbidden=["Jane Q. Example"]))


def test_missing_file_fails_closed(pkg):
    (pkg / "chapters-v1.json").unlink()
    assert "files" in checks(run(pkg))


def test_two_paste_blocks_fail(pkg):
    text = (pkg / DESC).read_text()
    (pkg / DESC).write_text(text + text, encoding="utf-8")
    assert "description" in checks(run(pkg))


def test_empty_rights_ledger_does_not_pass(pkg):
    (pkg.parent / "assets.json").write_text(json.dumps({"assets": [{"id": "x", "attribution": None}]}))
    assert any("empty ledger" in m for c, m in run(pkg) if c == "credits")


# ------------------------------------------------------------------ required_credits (placement description)

NASA_LINE = ("NASA Earth Observatory image, using Suomi NPP VIIRS data provided courtesy of the NOAA "
             "National Geophysical Data Center.")


def _add_required_row(pkg, text=NASA_LINE, used_in="night side of the plates (shots 26, 27, 29)", origin="third_party_published_conditions",
                      placement="description", **extra):
    path = pkg.parent / "assets.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    row = {"id": "night", "attribution": None, "origin": origin, "used_in": used_in,
           "required_credits": [{"text": text, "placement": placement}]}
    row.update(extra)
    doc["assets"].append(row)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def test_required_credit_present_whole_line_passes_and_initials_are_allowed(pkg):
    _add_required_row(pkg)
    _add_lines(pkg, NASA_LINE)
    got = checks(run(pkg))
    assert "credits" not in got and "noaa" not in got


def test_required_credit_missing_names_the_row(pkg):
    _add_required_row(pkg)
    msgs = [m for c, m in run(pkg) if c == "credits"]
    assert any("'night'" in m and "required description credit" in m for m in msgs)


def test_required_credit_altered_by_one_word_fails(pkg):
    _add_required_row(pkg)
    _add_lines(pkg, NASA_LINE.replace("provided courtesy", "provided with courtesy"))
    got = run(pkg)
    assert any(c == "credits" and "'night'" in m for c, m in got)
    assert "noaa" in checks(got)      # an altered line gets no exemption either


def test_required_credit_inside_another_sentence_keeps_the_initials_refused(pkg):
    _add_required_row(pkg)
    _add_lines(pkg, "Thanks to NOAA. " + NASA_LINE)
    got = checks(run(pkg))
    assert "noaa" in got and "credits" not in got


def test_required_credit_of_a_row_without_published_conditions_gets_no_exemption(pkg):
    _add_required_row(pkg, origin="own_render")
    _add_lines(pkg, NASA_LINE)
    got = checks(run(pkg))
    assert "credits" not in got and "noaa" in got


@pytest.mark.parametrize("extra,used_in", [
    ({}, "not used in the film (working copy)"),
    ({}, "working copies and registration checks"),
    ({"used": False}, "shots 26, 27"),
    ({}, ""),
])
def test_unused_row_is_not_demanded(pkg, extra, used_in):
    _add_required_row(pkg, used_in=used_in, **extra)
    assert "credits" not in checks(run(pkg))


def test_row_without_used_in_is_demanded_fail_closed(pkg):
    path = pkg.parent / "assets.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["assets"].append({"id": "old", "attribution": None,
                          "required_credits": [{"text": NASA_LINE, "placement": "description"}]})
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert any(c == "credits" and "'old'" in m for c, m in run(pkg))


def test_on_screen_and_end_card_credits_are_not_read_in_the_text(pkg):
    _add_required_row(pkg, placement="on_screen")
    _add_required_row(pkg, placement="end_card")
    assert "credits" not in checks(run(pkg))


@pytest.mark.parametrize("bad", ["not a list", [{"text": "", "placement": "description"}],
                                 [{"text": "x", "placement": "elsewhere"}], ["x"]])
def test_malformed_required_credits_fail(pkg, bad):
    path = pkg.parent / "assets.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["assets"].append({"id": "bad", "attribution": None, "used_in": "x", "required_credits": bad})
    path.write_text(json.dumps(doc), encoding="utf-8")
    assert any(c == "credits" and "'bad'" in m for c, m in run(pkg))


# ------------------------------------------------------------------ the real draft package

def test_the_real_package_passes():
    # The current package, not the v1 draft that check_package.py's defaults name: v1 is kept as history and predates the
    # rights rows added since (night lights from the NASA host, Moon maps, narration takes), so it cannot carry them.
    assert _load("check_package_v10").main([]) == 0


@pytest.mark.parametrize("line", ["Maps: NASA Visible Earth and NASA Earth Observatory.",
                                  "Views rendered by Earnalism. Synthetic narration. No NASA endorsement implied."])
def test_the_current_package_refuses_a_missing_end_card_credit(tmp_path, capsys, line):
    v10 = _load("check_package_v10")
    text = (RELEASE / v10.DESCRIPTION).read_text(encoding="utf-8")
    assert line in text.split("<!-- PASTE-BEGIN -->")[1]
    problems = v10.C.Problems()
    v10.check_end_card(text.split("<!-- PASTE-BEGIN -->")[1].replace(line, ""), v10.CONTRACT, problems)
    assert [c for c, _ in problems] == ["end_card"]


def test_the_real_chapters_equal_what_the_real_inputs_give():
    root = RELEASE.parent
    contract = json.loads((root / "prove" / "contract-v3.json").read_text())
    for name, timing_name in (("chapters-v1.json", "timing-v5.json"), ("chapters-v2.json", "timing-v7.json")):
        timing = json.loads((root / "timing" / timing_name).read_text())
        doc = json.loads((RELEASE / name).read_text())
        again = mc.build(timing, contract, doc["made_at"], inputs=doc["inputs"])
        assert again == doc
        assert timing_name in doc["note"]
    assert cp.chapters_file(RELEASE) == "chapters-v2.json"
