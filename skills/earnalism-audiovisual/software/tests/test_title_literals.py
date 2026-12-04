"""Guard: no title, slug, voice or language-specific constant in the eav code.

Scans every byte of eav/**/*.py and eav/templates/* (comments and docstrings included). Only tests/ (and its
fixtures) may name a title. The forbidden set is built from data, not from a hand list alone:
production/audiovisual/*/source.json (folder names and unit titles), the voice rosters, and a seed list kept in
tests/fixtures/title_literals_pending.json. The same file holds the PENDING list: every hit still in the code,
count for count. A new hit fails at once; removing a hit without shrinking the list fails too, so Tasks 11-12
take the list to empty. This module holds no literal itself (the seed lives in the fixture)."""
import json
import re
from pathlib import Path

import pytest

SOFTWARE = Path(__file__).resolve().parents[1]
EAV = SOFTWARE / "eav"
SKILL = SOFTWARE.parent
REPO = SKILL.parents[1]
PRODUCTION = REPO / "production" / "audiovisual"
REFERENCES = SKILL / "references"
FIXTURE_MAKE = Path(__file__).resolve().parent / "fixtures" / "make"
CONFIG = json.loads((Path(__file__).resolve().parent / "fixtures" / "title_literals_pending.json").read_text("utf-8"))

SEED = tuple(CONFIG["seed"])
TOKEN_COLLISIONS = {"apad": "the ffmpeg apad filter, not the title"}   # matched only inside `apad=` / `apad,` chains
# Hard-coded language-specific constants (design: they live in references/, read through data). A definition whose
# right-hand side is a literal is a hit; an alias or a call (`X = languages.y("bn")`) is not.
LANGUAGE_CONSTANTS = ("STORY_PROFILE", "CAP_CPS", "CAP_CPS_DEFAULT", "CPS_BN", "CPS", "SPEAKERS", "SCRIPT_RANGES",
                      "_BN_DIGITS", "LIMITS", "ELEVEN_LIMITS", "WORDS_MARGIN", "WORDS_CEILING", "WORDS_MIN_TAKES",
                      "JUMP_FLOOR")
_CONST = re.compile(r"^(?:[A-Za-z_]\w*\s*,\s*)*(" + "|".join(LANGUAGE_CONSTANTS) + r")\b(?:\s*,\s*[A-Za-z_]\w*)*"
                    r"\s*(?::[^=\n]+)?=\s*(?:[\d\-\[\(\{\"']|str\.maketrans|dict\(|frozenset\()", re.M)
CONST_PREFIX = "const:"
TASK = re.compile(r"^(task \d+|R\d+)$")


# ---------------------------------------------------------------- the forbidden set
def _title_dirs(av: Path):
    skip, prefixes = set(CONFIG["non_title_dirs"]), tuple(CONFIG["non_title_dir_prefixes"])
    for d in sorted(av.iterdir()) if av.is_dir() else ():
        if d.is_dir() and d.name not in skip and not d.name.startswith(prefixes):
            yield d


def _speakers(refs: Path):
    for f in sorted(refs.glob("voices*.json")):
        data = json.loads(f.read_text("utf-8"))
        sp = data.get("speakers") if isinstance(data, dict) else None
        for group in (sp or {}).values():
            yield from ((f.name, s) for s in (group if isinstance(group, list) else [group]))


def _voice_names(node, where):
    if isinstance(node, dict):
        if isinstance(node.get("voice_name"), str) and node["voice_name"].split():
            yield where, node["voice_name"].split()[0].strip(",.:;-–")
        for v in node.values():
            yield from _voice_names(v, where)
    elif isinstance(node, list):
        for v in node:
            yield from _voice_names(v, where)


def forbidden(av: Path = PRODUCTION, refs: Path = REFERENCES, fixtures: Path = FIXTURE_MAKE) -> dict:
    """literal (casefolded) -> where it came from."""
    out = {s.casefold(): "seed" for s in SEED}

    def add(lit, src):
        lit = str(lit).strip()
        if lit:
            out.setdefault(lit.casefold(), src)

    for root, label in ((av, "production folder"), (fixtures, "fixture folder")):
        for d in _title_dirs(root):
            src = d / "source.json"
            if label == "fixture folder" and not src.is_file():
                continue                       # a fixture folder is a slug only when it holds an export
            add(d.name, f"{label} {d.name}")
            if src.is_file():
                for u in json.loads(src.read_text("utf-8")).get("units", []):
                    add(u.get("title", ""), f"unit title in {label} {d.name}")
    for name, spk in _speakers(refs):
        add(spk, f"speaker in {name}")
    el = refs / "voices-elevenlabs.json"
    if el.is_file():
        for where, first in _voice_names(json.loads(el.read_text("utf-8")), el.name):
            add(first, f"voice_name in {where}")
    return out


# ---------------------------------------------------------------- the scan
def _is_latin(lit: str) -> bool:
    return lit.isascii()


def _pattern(lit: str):
    if not _is_latin(lit):
        return re.compile(re.escape(lit))
    body = r"\s+".join(re.escape(p) for p in lit.split())
    return re.compile(r"(?<![A-Za-z0-9])" + body + r"(?![A-Za-z0-9])", re.I)


def scan_text(text: str, forb: dict) -> dict:
    """{literal or "const:NAME": count} for one file's text."""
    spans = []
    for lit in forb:
        for m in _pattern(lit).finditer(text):
            if lit in TOKEN_COLLISIONS and text[m.end():m.end() + 1] in ("=", ","):
                continue
            spans.append((m.end() - m.start(), m.start(), m.end(), lit))
    hits, taken = {}, []
    for ln, a, b, lit in sorted(spans, key=lambda s: (-s[0], s[1], s[3])):    # the longest literal owns a span
        if any(a < tb and ta < b for ta, tb in taken):
            continue
        taken.append((a, b))
        hits[lit] = hits.get(lit, 0) + 1
    for m in _CONST.finditer(text):
        line = text[m.start():text.find("\n", m.start()) if "\n" in text[m.start():] else len(text)]
        if " for " in line:
            continue
        key = CONST_PREFIX + m.group(1)
        hits[key] = hits.get(key, 0) + 1
    return hits


def scan_files(root: Path):
    files = [p for p in sorted(root.rglob("*")) if p.is_file() and "__pycache__" not in p.parts
             and (p.suffix == ".py" or p.parent.name == "templates")]
    return files


def scan(root: Path, forb: dict) -> dict:
    """{(relative file, literal): count} over every .py and every templates/* under root."""
    out = {}
    for p in scan_files(root):
        for lit, n in scan_text(p.read_text("utf-8"), forb).items():
            out[(p.relative_to(root).as_posix(), lit)] = n
    return out


PACKS = REFERENCES / "style-packs"


def scan_packs(packs: Path, forb: dict) -> dict:
    """{(pack file name, literal): count} over every style pack file: a pack is data and may not name a title."""
    out = {}
    for p in sorted(Path(packs).glob("*.json")):
        for lit, n in scan_text(p.read_text("utf-8"), forb).items():
            if not lit.startswith(CONST_PREFIX):
                out[(p.name, lit)] = n
    return out


def _pending() -> dict:
    return {(e["file"], e["literal"].casefold() if not e["literal"].startswith(CONST_PREFIX) else e["literal"]):
            (e["task"], e["count"]) for e in CONFIG["pending"]}


# ---------------------------------------------------------------- tests
def test_forbidden_comes_from_data_and_seed():
    f = forbidden()
    assert len(f) > len(SEED), "no production title was read: the guard would only check the seed"
    for lit in SEED:
        assert lit.casefold() in f or any(o in lit.casefold() for o in f)
    sources = set(f.values())
    assert any(s.startswith("production folder") for s in sources)
    assert any(s.startswith("unit title") for s in sources)
    assert any(s.startswith("speaker in") for s in sources)
    assert any(s.startswith("voice_name in") for s in sources)


def test_scan_root_excludes_only_tests():
    files = scan_files(EAV)
    names = {p.relative_to(EAV).as_posix() for p in files}
    assert {"make.py", "cli.py"} <= names
    assert any(n.startswith("templates/") for n in names)
    assert SOFTWARE / "tests" not in EAV.parents and EAV not in (SOFTWARE / "tests").parents


def test_new_modules_in_guard_scope():
    names = {p.relative_to(EAV).as_posix() for p in scan_files(EAV)}
    assert {"narrloop.py", "narrorder.py", "narrbudget.py", "langtext.py", "langedit.py"} <= names
    assert {"rubric.py", "makereview.py", "promo.py", "trailer.py", "filmreel.py", "thumbnail.py"} <= names


def test_p5_json_files_are_title_free():
    """The two P5 data files are scanned for a title, a slug or a voice: they are data, and name none."""
    forb = forbidden()
    for name in ("quality-rubric.json", "promo.json"):
        path = REFERENCES / name
        assert path.is_file(), name
        hits = {k: n for k, n in scan_text(path.read_text("utf-8"), forb).items() if not k.startswith(CONST_PREFIX)}
        assert hits == {}, (name, hits)


def test_no_title_literals_in_eav():
    actual = scan(EAV, forbidden())
    pending = _pending()
    new = {k: n for k, n in actual.items() if k not in pending}
    gone = {k: v for k, v in pending.items() if k not in actual}
    changed = {k: (pending[k][1], n) for k, n in actual.items() if k in pending and pending[k][1] != n}
    msg = []
    if new:
        msg.append("new title/language literals in eav (not in the pending list): " + "; ".join(
            f"{f}: {lit} x{n}" for (f, lit), n in sorted(new.items())))
    if gone:
        msg.append("pending entries no longer hit (remove them from title_literals_pending.json): " + "; ".join(
            f"{f}: {lit}" for (f, lit) in sorted(gone)))
    if changed:
        msg.append("hit counts differ from the pending list (expected, actual): " + "; ".join(
            f"{f}: {lit} {c}" for (f, lit), c in sorted(changed.items())))
    assert not msg, "\n".join(msg)


def test_pending_list_is_well_formed():
    seen = set()
    for e in CONFIG["pending"]:
        assert TASK.match(e["task"]), e
        assert isinstance(e["count"], int) and e["count"] > 0, e
        key = (e["file"], e["literal"])
        assert key not in seen, f"duplicate pending entry {key}"
        seen.add(key)
        assert (EAV / e["file"]).is_file(), e
    assert CONFIG["pending"] == sorted(CONFIG["pending"], key=lambda e: (e["file"], e["literal"]))


def test_pending_is_only_root_requests():
    assert all(e["task"] in ("R1", "R2") for e in CONFIG["pending"]), \
        sorted({(e["file"], e["task"]) for e in CONFIG["pending"] if e["task"] not in ("R1", "R2")})


PROVENANCE = REFERENCES / "calibration" / "provenance.json"
POINTER = re.compile(r'#\s*calibration:\s*references/calibration/provenance\.json\s+"([^"]+)"')


def test_every_pointer_resolves():
    """Each `# calibration: references/calibration/provenance.json "<key>"` names a key of the file, and every
    key is pointed to from exactly one place."""
    doc = json.loads(PROVENANCE.read_text("utf-8"))
    assert doc["schema"] == "eav.provenance/1"
    keys = {k: v for k, v in doc.items() if k != "schema"}
    assert keys and all(isinstance(v, str) and v.strip() for v in keys.values())
    seen = {}
    for p in scan_files(EAV):
        for m in POINTER.finditer(p.read_text("utf-8")):
            seen.setdefault(m.group(1), []).append(p.name)
    assert set(seen) <= set(keys), f"pointers to keys the file does not hold: {sorted(set(seen) - set(keys))}"
    assert set(keys) <= set(seen), f"keys nothing points to: {sorted(set(keys) - set(seen))}"
    assert {k: v for k, v in seen.items() if len(v) != 1} == {}, "a key is pointed to from more than one place"
    assert {k: v[0].split(".")[0] for k, v in seen.items()} == {
        k: (k if "." not in k else k.split(".")[0]) for k in keys}, "a pointer sits outside its own module"


def test_pointer_regex_finds_and_rejects():
    assert POINTER.findall('x = 1  # calibration: references/calibration/provenance.json "mix.A"') == ["mix.A"]
    assert POINTER.findall('# see references/calibration/provenance.json "mix.A"') == []


# ---------------------------------------------------------------- mutation checks
def test_guard_finds_a_planted_literal(tmp_path):
    forb = forbidden()
    make_src = (EAV / "make.py").read_text("utf-8")
    base = scan_text(make_src, forb)
    planted_bn = next(l for l in SEED if not _is_latin(l))
    planted = scan_text(make_src + "\n# " + planted_bn + "\n", forb)
    assert planted.get(planted_bn.casefold(), 0) == base.get(planted_bn.casefold(), 0) + 1
    assert sum(planted.values()) == sum(base.values()) + 1

    slug = next(l for l in SEED if "-" in l)
    hit = scan_text(f'x = "the-{slug}-stills"', forb)
    assert len(hit) == 1 and slug in next(iter(hit)) and sum(hit.values()) == 1
    stills = next(l for l in SEED if l.isascii() and l.isalpha())
    assert scan_text(f"{stills}-stills-f01 en_x", forb).get(stills) == 1       # '-' and '_' are boundaries
    assert scan_text(f"{stills}s and x{stills}", forb) == {}                   # letters are not
    assert scan_text("apad=whole_dur, apad, apad=1", forb) == {}               # the filter, not the title
    assert scan_text("the apad title", forb) == {"apad": 1}


def test_guard_scans_files_but_not_fixtures(tmp_path):
    forb = forbidden()
    lit = next(l for l in SEED if not _is_latin(l))
    eav = tmp_path / "eav"
    (eav / "templates").mkdir(parents=True)
    (eav / "ok.py").write_text("x = 1\n")
    assert scan(eav, forb) == {}
    (eav / "templates" / "cell.py.txt").write_text(f"# {lit}\n")
    assert scan(eav, forb) == {("templates/cell.py.txt", lit): 1}
    (eav / "templates" / "cell.py.txt").write_text("pass\n")
    fx = tmp_path / "tests" / "fixtures"
    fx.mkdir(parents=True)
    (fx / "data.py").write_text(f"x = '{lit}'\n")
    (tmp_path / "tests" / "test_x.py").write_text(f"x = '{lit}'\n")
    assert scan(eav, forb) == {}
    (eav / "ok.py").write_text(f'"""{lit}"""\n')
    assert scan(eav, forb) == {("ok.py", lit): 1}


def test_language_constant_literals_are_hits_and_aliases_are_not():
    forb = {}
    assert scan_text('CAP_CPS = {"bn": 15.0}\nCAP_CPS_DEFAULT = 20.0\n', forb) == {
        CONST_PREFIX + "CAP_CPS": 1, CONST_PREFIX + "CAP_CPS_DEFAULT": 1}
    assert scan_text("MIN_S, MAX_S, CPS = 20.0, 45.0, 10.6\n", forb) == {CONST_PREFIX + "CPS": 1}
    assert scan_text('SCRIPT_RANGES = {"bn": ((1, 2),)}\n', forb) == {CONST_PREFIX + "SCRIPT_RANGES": 1}
    assert scan_text('CPS_BN = languages.passage_cps("bn")\nCPS = narrator_cps("bn")\n', forb) == {}
    assert scan_text("STORY_PROFILE = {c: p(c) for c in codes()}\n", forb) == {}
    assert scan_text("x = CAP_CPS.get(lang)\n", forb) == {}


def test_forbidden_set_is_data_driven(tmp_path):
    av = tmp_path / "audiovisual"
    (av / "zz-newtitle").mkdir(parents=True)
    (av / "zz-newtitle" / "source.json").write_text(json.dumps({"units": [{"title": "নতুন"}]}, ensure_ascii=False))
    (av / "models").mkdir()
    (av / "models" / "source.json").write_text(json.dumps({"units": [{"title": "skipped"}]}))
    (av / "elevenlabs-audition-1").mkdir()
    refs = tmp_path / "refs"
    refs.mkdir()
    (refs / "voices-x.json").write_text(json.dumps({"speakers": {"male": ["Zorbo"], "female": ["Quill"]}}))
    (refs / "voices-elevenlabs.json").write_text(json.dumps({"bn": {"narrator": {"voice_name": "Nexus – Deep"}}}))
    fx = tmp_path / "fx"
    (fx / "fixture-slug").mkdir(parents=True)
    (fx / "fixture-slug" / "source.json").write_text(json.dumps({"units": [{"title": "Fixture Unit"}]}))
    (fx / "not-a-slug").mkdir()
    f = forbidden(av, refs, fx)
    for lit in ("zz-newtitle", "নতুন", "zorbo", "quill", "nexus", "fixture-slug"):
        assert lit in f, lit
    assert "fixture unit" in f and "not-a-slug" not in f      # a fixture folder counts only with an export
    assert "models" not in f and "skipped" not in f and not any("elevenlabs-audition" in k for k in f)
    assert {s.casefold() for s in SEED} <= set(forbidden(tmp_path / "none", refs, fx))   # the seed needs no data


def test_no_pack_names_a_title():
    assert PACKS.is_dir() and list(PACKS.glob("*.json")), "no style packs were scanned"
    assert scan_packs(PACKS, forbidden()) == {}


def test_guard_scans_packs(tmp_path):
    forb = forbidden()
    bengali = sorted(lit for lit in forb if not _is_latin(lit))
    assert bengali, "the forbidden set holds no Bengali title"
    (tmp_path / "planted.json").write_text(json.dumps({"id": "planted", "label": "A tale of " + bengali[0]},
                                                      ensure_ascii=False), "utf-8")
    (tmp_path / "clean.json").write_text(json.dumps({"id": "clean", "label": "A quiet tale"}), "utf-8")
    hits = scan_packs(tmp_path, forb)
    assert hits == {("planted.json", bengali[0]): 1}, hits
