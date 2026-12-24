"""promo: the draft manifest cut only from an owner-watched film, every stem and still licence re-checked, no route out."""
import ast
import io
import json
import tokenize
from pathlib import Path
from unittest import mock

import pytest

from eav import adopt, colab_jobs, cue, episodes, film, makestate, promo
from eav.record import sha256_file

from tests import _promofix as fx

EAV = Path(promo.__file__).parent
MODULES = ("promo", "trailer", "filmreel", "thumbnail")
OWNER_KEYS = {"by", "quote", "approved", "decision", "waived"}


def _used(tmp_path, *, composed=False, stem_records="cc0", repo=None, still_repo=colab_jobs.STILLS_REPO, with_still=True):
    """Stems and a still the film is made of, on disk under tmp_path."""
    root = Path(tmp_path)
    d = root / "music" / "m1"
    d.mkdir(parents=True, exist_ok=True)
    (d / "a.wav").write_bytes(b"RIFFa")
    (d / "b.wav").write_bytes(b"RIFFb")
    recs = {"a.wav": {"licence": "CC0-1.0", "basis": {"rule": "cc0"}},
            "b.wav": {"licence": "CC0-1.0", "basis": {"rule": "cc0"}}}
    if stem_records == "missing_b":
        del recs["b.wav"]
    if stem_records != "none":
        (d / "licences.json").write_text(json.dumps(recs), encoding="utf-8")
    used = {"stems": [{"job_id": "m1", "dir": d, "composed": composed,
                       "repo": repo if repo is not None else adopt.MUSIC_REPO}], "stills": []}
    if with_still:
        p = root / "stills" / "j1" / "s01-1.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"\x89PNGfake")
        used["stills"].append({"key": "s01-1", "job_id": "j1", "sha256": sha256_file(p), "path": p, "repo": still_repo})
    return used


def _doc(rec, used, role="source", label=None, assets=None):
    return promo.manifest(rec, rec.root, fx.TARGET, "en", role=role, label=label, used=used,
                          assets=assets if assets is not None else {"trailer": {"file": "trailer.mp4", "sha256": "a" * 64}})


@pytest.fixture(scope="module")
def watched(tmp_path_factory):
    return fx.build(tmp_path_factory.mktemp("promo"))


# ------------------------------------------------------------------------------------------------ the spec
def test_spec_resolves_its_references_and_is_valid():
    sp = promo.spec()
    assert sp["loudness"] == {"target": -16.0, "tolerance": 1.0, "true_peak_max": film.SHOT_TP_MAX}
    assert (sp["reel"]["width"], sp["reel"]["height"]) == (1080, 1920)
    assert sp["reel"]["captions"] == "soft" and sp["reel"]["picture"] == "letterbox"
    assert promo.spec_sha256() == sha256_file(promo.SPEC_PATH)
    assert "-threads" in promo.ENCODE_ARGS and promo.ENCODE_ARGS[promo.ENCODE_ARGS.index("-threads") + 1] == "1"
    for need in ("+bitexact",):
        assert promo.ENCODE_ARGS.count(need) == 3
    assert film.disclosure_metadata() == promo.ENCODE_ARGS[promo.ENCODE_ARGS.index("-metadata") - 0:][:4]


def test_spec_refuses_burned_in_or_cropped(tmp_path):
    raw = json.loads(promo.SPEC_PATH.read_text(encoding="utf-8"))
    for key, bad in (("captions", "burned"), ("picture", "crop")):
        doc = json.loads(json.dumps(raw))
        doc["reel"][key] = bad
        p = tmp_path / f"{key}.json"
        p.write_text(json.dumps(doc), encoding="utf-8")
        with pytest.raises(ValueError, match="reel"):
            promo.spec(p)
    with pytest.raises(ValueError, match="names no constant"):
        promo.resolve_ref("film.NO_SUCH_CONSTANT")


# ------------------------------------------------------------------------------------------------ G5
def test_drafts_need_owner_watched_film(tmp_path):
    rec = fx.build(tmp_path, approve=False)
    with pytest.raises(ValueError, match="G5"):
        promo.film_source(rec, rec.root, fx.TARGET)
    ok = fx.build(tmp_path, approve=True, name="watched")
    got = promo.film_source(ok, ok.root, fx.TARGET)
    assert got["mp4_sha256"] == ok.sha and got["mp4"] == ok.mp4 and got["g5_event"].startswith("1@")
    # a superseded approval or another cut is no G5 either
    ok.data["events"].append({"at": "t", "stage": "episodes", "result": "approval_superseded", "detail": {"target": fx.TARGET}})
    with pytest.raises(ValueError, match="G5"):
        promo.film_source(ok, ok.root, fx.TARGET)
    other = fx.build(tmp_path, approve=True, name="changed")
    other.data["events"][-1]["detail"]["mp4_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="G5"):
        promo.film_source(other, other.root, fx.TARGET)


def test_manifest_refuses_an_unwatched_film(tmp_path):
    rec = fx.build(tmp_path, approve=False)
    with pytest.raises(ValueError, match="G5"):
        _doc(rec, _used(tmp_path))


# ------------------------------------------------------------------------------------------------ licences
def test_verified_sources_make_a_draft_with_their_licences(watched, tmp_path):
    used = _used(tmp_path)
    assert promo.sources_problems(watched, watched.root, fx.TARGET, used) == []
    doc = _doc(watched, used)
    assert doc["status"] == "draft" and doc["problems"] == [] and list(doc["assets"]) == ["trailer"]
    kinds = {s["kind"] for s in doc["sources"]}
    assert kinds == {"stem", "still", "font"} and all(len(s["sha256"]) == 64 and s["licence"] for s in doc["sources"])
    assert {s["licence"] for s in doc["sources"] if s["kind"] == "stem"} == {"CC0-1.0"}
    assert {s["licence"] for s in doc["sources"] if s["kind"] == "still"} == {adopt.MODEL_LICENCES[colab_jobs.STILLS_REPO]}


def test_stem_without_licence_record_blocks_draft(watched, tmp_path):
    used = _used(tmp_path, composed=True, stem_records="missing_b")
    problems = promo.sources_problems(watched, watched.root, fx.TARGET, used)
    assert any("b.wav" in p and "no licence record" in p for p in problems)
    doc = _doc(watched, used)
    assert doc["status"] == "blocked" and doc["assets"] == {} and any("b.wav" in p for p in doc["problems"])
    # a composed job with no licences.json at all is refused, never passed
    none = _used(tmp_path / "n", composed=True, stem_records="none")
    assert any("licences.json" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, none))
    # an owned-composition claim on a job that was not composed locally is refused too
    own = _used(tmp_path / "o", composed=False)
    (Path(own["stems"][0]["dir"]) / "licences.json").write_text(json.dumps(
        {"a.wav": {"licence": cue.OWNED_LICENCE, "basis": {"rule": cue.OWNED_RULE}},
         "b.wav": {"licence": "CC0-1.0", "basis": {"rule": "cc0"}}}), encoding="utf-8")
    assert any("a.wav" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, own))


def test_stem_of_an_unlicensed_model_blocks(watched, tmp_path):
    used = _used(tmp_path, repo="somebody/unlicensed-music")
    assert any("somebody/unlicensed-music" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, used))
    unrecorded = _used(tmp_path / "u")
    unrecorded["stems"][0]["repo"] = None
    assert any("not recorded" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, unrecorded))


def test_still_model_not_in_licences_blocks(watched, tmp_path):
    used = _used(tmp_path, still_repo="somebody/non-commercial-model")
    problems = promo.sources_problems(watched, watched.root, fx.TARGET, used)
    assert any("s01-1" in p and "somebody/non-commercial-model" in p for p in problems)
    doc = _doc(watched, used)
    assert doc["status"] == "blocked" and doc["assets"] == {}
    # a still changed since it was picked, or one that is gone, is no pass either
    changed = _used(tmp_path / "c")
    Path(changed["stills"][0]["path"]).write_bytes(b"other")
    assert any("sha256" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, changed))
    gone = _used(tmp_path / "g")
    gone["stills"][0]["path"] = None
    assert any("s01-1" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, gone))


def test_font_sha_is_re_verified(watched, tmp_path):
    src = film._default_fonts_dir()
    fonts = tmp_path / "fonts"
    fonts.mkdir()
    for f in src.iterdir():
        if f.is_file():
            (fonts / f.name).write_bytes(f.read_bytes())
    used = {"stems": [], "stills": [], "fonts_dir": fonts}
    assert promo.sources_problems(watched, watched.root, fx.TARGET, used) == []
    (fonts / film.FONT_FILES["latin_text"]).write_bytes(b"tampered")
    assert any(film.FONT_FILES["latin_text"] in p and "sha256" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, used))
    (fonts / film.FONT_FILES["bengali_text"]).unlink()
    assert any("missing" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, used))
    for f in fonts.glob("*-OFL.txt"):
        f.unlink()
    assert any("OFL" in p for p in promo.sources_problems(watched, watched.root, fx.TARGET, used))


def test_used_of_reads_stems_and_stills_from_the_record(tmp_path):
    rec = fx.build(tmp_path)
    root = rec.root
    audio = root / "film" / fx.TARGET / "audio"
    audio.mkdir(parents=True)
    (audio / "s01.mix.json").write_text(json.dumps({"scene": "s01", "stems_job": "m1"}), encoding="utf-8")
    (root / "music" / "m1").mkdir(parents=True)
    still = root / "stills" / "j1" / "s01-1.png"
    still.parent.mkdir(parents=True)
    still.write_bytes(b"png")
    sha = sha256_file(still)
    rec.data["artifacts"][0]["meta"]["stills"] = {"s01-1": {"job_id": "j1", "candidate": 1, "sha256": sha}}
    rec.data["artifacts"] += [{"kind": "stills", "path": "stills/j1/s01-1.png", "sha256": sha, "bytes": 3,
                               "meta": {"job_id": "j1", "model": {"repo": colab_jobs.STILLS_REPO}}},
                              {"kind": "colab_job", "path": "x", "sha256": "0", "bytes": 0,
                               "meta": {"job_id": "m1", "model": {"repo": adopt.MUSIC_REPO}}}]
    from eav import cli
    with mock.patch.object(cli, "_jobs", return_value=[{"job_id": "m1"}]), mock.patch.object(cli, "_build_route", return_value="local"), \
            mock.patch.object(cli, "_job_json", return_value={}):
        got = promo.used_of(rec, root, fx.TARGET)
    assert got["stems"] == [{"job_id": "m1", "dir": root / "music" / "m1", "composed": True, "repo": adopt.MUSIC_REPO}]
    assert got["stills"] == [{"key": "s01-1", "job_id": "j1", "sha256": sha, "path": still, "repo": colab_jobs.STILLS_REPO}]


# ------------------------------------------------------------------------------------------------ the manifest
def _keys(node):
    if isinstance(node, dict):
        for k, v in node.items():
            yield k
            yield from _keys(v)
    elif isinstance(node, list):
        for v in node:
            yield from _keys(v)


def test_manifest_has_no_owner_keys(watched, tmp_path):
    for doc in (_doc(watched, _used(tmp_path)), _doc(watched, _used(tmp_path / "b", still_repo="x/y"))):
        assert not OWNER_KEYS & set(_keys(doc))
        assert doc["status"] in promo.STATUSES and json.dumps(doc).count('"approved"') == 0
        assert doc["schema"] == promo.SCHEMA and doc["code_version"] == promo.CODE_VERSION
        assert set(doc["toolchain"]) == {"numpy", "ffmpeg", "python"}
        assert doc["spec"]["sha256"] == promo.spec_sha256() and doc["film"]["mp4_sha256"] == watched.sha


def test_translation_manifest_is_labelled(watched, tmp_path):
    used = _used(tmp_path)
    assets = {"trailer": {"file": "trailer.mp4", "sha256": "a" * 64}, "reel": {"file": "reel.mp4", "sha256": "b" * 64},
              "thumbnail": {"file": "thumbnail.png", "sha256": "c" * 64}}
    doc = _doc(watched, used, role="translation", label=makestate.AI_LABEL, assets=assets)
    assert doc["label"] == makestate.AI_LABEL == "AI translation"
    assert set(doc["assets"]) == set(promo.KINDS) and all(a["label"] == makestate.AI_LABEL for a in doc["assets"].values())
    src = _doc(watched, used, assets=assets)
    assert src["label"] is None and not any("label" in a for a in src["assets"].values())
    for role, label in (("translation", None), ("translation", "AI-translation"), ("source", makestate.AI_LABEL), ("other", None)):
        with pytest.raises(ValueError):
            promo.require_label(role, label)
        if role != "other":
            with pytest.raises(ValueError):
                _doc(watched, used, role=role, label=label)
    promo.require_label("translation", makestate.AI_LABEL)
    promo.require_label("source", None)


def test_manifest_refuses_unknown_asset_kinds(watched, tmp_path):
    with pytest.raises(ValueError, match="asset kind"):
        _doc(watched, _used(tmp_path), assets={"poster": {"file": "p.png", "sha256": "a" * 64}})


def test_draft_dirs_never_overwritten(watched, tmp_path):
    root = tmp_path / "root"
    doc = _doc(watched, _used(tmp_path))
    d1 = promo.draft_dir(root, "en")
    (d1 / "trailer.mp4").write_bytes(b"first")
    p1, sha1 = promo.write_manifest(d1, doc)
    before = p1.read_bytes()
    assert d1.name == "draft-001" and sha1 == sha256_file(p1) and (d1 / promo.MANIFEST_SHA).read_text().strip() == sha1
    d2 = promo.draft_dir(root, "en")
    p2, _ = promo.write_manifest(d2, {**doc, "n": 2})
    assert d2.name == "draft-002" and p1.read_bytes() == before and (d1 / "trailer.mp4").read_bytes() == b"first"
    with pytest.raises(ValueError, match="never rewritten"):
        promo.write_manifest(d1, doc)
    assert p1.read_bytes() == before
    got, sha = promo.current(root, "en")
    assert got["n"] == 2 and sha == sha256_file(p2)
    assert promo.current(root, "bn") is None
    with pytest.raises(ValueError, match="language"):
        promo.draft_dir(root, "../x")
    p2.write_text(p2.read_text(encoding="utf-8").replace('"n": 2', '"n": 3'), encoding="utf-8")
    with pytest.raises(ValueError, match="sidecar"):
        promo.current(root, "en")


def test_stale_on_any_input_change(tmp_path):
    rec = fx.build(tmp_path)
    used = _used(tmp_path)
    rubric = rec.root / "make" / "review" / "rubric-film-01.json"
    rubric.parent.mkdir(parents=True)
    rubric.write_text('{"verdict": "ready_for_owner"}\n', encoding="utf-8")
    doc = promo.manifest(rec, rec.root, fx.TARGET, "en", role="source", label=None, used=used, assets={},
                         rubric="make/review/rubric-film-01.json")
    assert doc["rubric"]["path"] == "make/review/rubric-film-01.json"
    promo.write_manifest(promo.draft_dir(rec.root, "en"), doc)
    assert promo.stale(rec.root, "en", rec) == []
    assert promo.stale(rec.root, "bn", rec) == []

    rubric.write_text('{"verdict": "blocked"}\n', encoding="utf-8")
    assert [s for s in promo.stale(rec.root, "en", rec)] == ["rubric: make/review/rubric-film-01.json changed or is missing"]
    rubric.write_text('{"verdict": "ready_for_owner"}\n', encoding="utf-8")
    assert promo.stale(rec.root, "en", rec) == []

    stem = Path(used["stems"][0]["dir"]) / "a.wav"
    stem.write_bytes(b"changed")
    out = promo.stale(rec.root, "en", rec)
    assert len(out) == 1 and out[0].startswith("source stem") and "a.wav" in out[0]
    stem.write_bytes(b"RIFFa")
    assert promo.stale(rec.root, "en", rec) == []

    other = rec.root / "other-spec.json"
    other.write_text("{}", encoding="utf-8")
    with mock.patch.object(promo, "SPEC_PATH", other):
        assert any(s.startswith("spec:") for s in promo.stale(rec.root, "en", rec))

    rec.data["artifacts"][0]["sha256"] = "x"
    rec.mp4.write_bytes(rec.mp4.read_bytes() + b"\0")
    out = promo.stale(rec.root, "en", rec)
    assert any(s.startswith("film:") for s in out)
    rec.data["events"].append({"at": "t", "stage": "episodes", "result": "approval_superseded", "detail": {"target": fx.TARGET}})
    assert any("G5" in s for s in promo.stale(rec.root, "en", rec))


# ------------------------------------------------------------------------------------------------ no route out
FORBIDDEN_IMPORTS = {"urllib", "http", "socket", "requests", "ssl", "ftplib", "smtplib", "job", "colab_jobs", "modal_run",
                     "modal_requests", "eleven", "eleven_import", "exchange", "importer", "social"}
FORBIDDEN_WORDS = ("maison/", "r2", "upload", "publish", "bundle")
FORBIDDEN_NAMES = ("upload", "publish", "urlopen", "bundle", "socket", "smtp")


def _is_subprocess(fn) -> bool:
    return isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "subprocess"


def _modules():
    return [EAV / f"{m}.py" for m in MODULES if (EAV / f"{m}.py").is_file()]


def _docstrings(tree):
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body \
                and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) \
                and isinstance(node.body[0].value.value, str):
            ids.add(id(node.body[0].value))
    return ids


def test_promo_modules_have_no_route_out():
    mods = _modules()
    assert EAV / "promo.py" in mods
    for path in mods:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        docs = _docstrings(tree)
        # Only the final manual-export boundary may delegate to the canonical
        # readiness helper. Draft/render functions retain the no-route-out rule.
        final_imports = {id(n) for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "manual_export"
                         for n in ast.walk(f) if isinstance(n, ast.ImportFrom) and n.level == 1
                         and n.module is None and [a.name for a in n.names] == ["social"]}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""] + [a.name for a in node.names]
            else:
                names = []
            for n in names:
                parts = set(n.replace("eav.", "").split("."))
                blocked = parts & FORBIDDEN_IMPORTS
                if id(node) in final_imports:
                    blocked -= {"social"}
                assert not blocked, f"{path.name} imports {n}"
            if isinstance(node, ast.Call):
                fn = node.func
                full = ast.unparse(fn)
                if _is_subprocess(fn):
                    first = node.args[0] if node.args else None
                    assert isinstance(first, (ast.List, ast.Tuple)) and first.elts \
                        and isinstance(first.elts[0], ast.Constant) and first.elts[0].value in ("ffmpeg", "ffprobe"), \
                        f"{path.name}: subprocess argv must start with ffmpeg or ffprobe: {ast.unparse(node)[:80]}"
                    assert not any(k.arg == "shell" for k in node.keywords)
                assert full not in ("os.system", "os.popen", "os.execv", "eval", "exec"), f"{path.name} calls {full}"
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                low = node.value.lower()
                for w in FORBIDDEN_WORDS:
                    assert w not in low, f"{path.name} has the string {node.value!r} ({w})"
            ident = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else None
            if ident:
                assert not any(w in ident.lower() for w in FORBIDDEN_NAMES), f"{path.name} uses {ident}"


def test_no_route_out_scan_catches_a_violation(tmp_path):
    """The scan's rules, run on a module that breaks each of them (a scan that cannot fail proves nothing)."""
    bad = ["import urllib.request", "from . import colab_jobs", "import subprocess\nsubprocess.run(['curl', 'x'])",
           "x = 'maison/book'", "y = 'r2-bucket'", "def upload_it(): pass", "import subprocess\nsubprocess.run(cmd)"]
    for src in bad:
        tree = ast.parse(src)
        hit = False
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] + [getattr(node, "module", None) or ""]
                hit |= any(set(n.replace("eav.", "").split(".")) & FORBIDDEN_IMPORTS for n in names)
            if isinstance(node, ast.Call) and _is_subprocess(node.func):
                first = node.args[0] if node.args else None
                hit |= not (isinstance(first, (ast.List, ast.Tuple)) and first.elts and isinstance(first.elts[0], ast.Constant)
                            and first.elts[0].value in ("ffmpeg", "ffprobe"))
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                hit |= any(w in node.value.lower() for w in FORBIDDEN_WORDS)
            ident = node.name if isinstance(node, ast.FunctionDef) else None
            hit |= bool(ident and any(w in ident for w in FORBIDDEN_NAMES))
        assert hit, src


def test_drafts_written_only_under_make_promo(watched, tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "record.json").write_text("{}", encoding="utf-8")
    before = {p.relative_to(root).as_posix(): sha256_file(p) for p in root.rglob("*") if p.is_file()}
    d = promo.draft_dir(root, "en")
    (d / "trailer.mp4").write_bytes(b"x")
    promo.write_manifest(d, _doc(watched, _used(tmp_path / "u")))
    promo.current(root, "en")
    promo.stale(root, "en", watched)
    after = {p.relative_to(root).as_posix(): sha256_file(p) for p in root.rglob("*") if p.is_file()}
    new = set(after) - set(before)
    assert new and all(n.startswith(promo.DIR + "/en/draft-001/") for n in new)
    assert all(after[k] == v for k, v in before.items())
    assert not [p for p in root.rglob("*.tmp")]


def test_no_literal_caps_in_promo_modules():
    banned = {42.5, 100.0, 441650.0, 15000.0}   # the Modal month, a title's pick, ElevenLabs and Colab figures
    for path in _modules():
        for tok in tokenize.generate_tokens(io.StringIO(path.read_text(encoding="utf-8")).readline):
            if tok.type == tokenize.NUMBER:
                try:
                    v = float(tok.string)
                except ValueError:
                    continue
                assert v not in banned, f"{path.name}:{tok.start[0]} has the literal {tok.string}"


def test_g5_in_force_uses_the_owners_event_only():
    """promo reads the owner's approval through episodes.approval_in_force; it writes no event."""
    src = (EAV / "promo.py").read_text(encoding="utf-8")
    assert "approval_in_force" in src and ".event(" not in src and "add_artifact" not in src
    assert episodes.approval_in_force.__module__ == "eav.episodes"


# ------------------------------------------------------------------------------------------------ one draft set per film
TODAY_KEYS = ["schema", "n", "lang", "role", "label", "film", "rubric", "spec", "toolchain", "code_version", "assets",
              "sources", "problems", "status"]   # a single-film manifest, key for key, as before the per-film sets
SET_FILES = {"trailer.mp4", "reel.mp4", "reel.vtt", "reel-post.txt", "thumbnail.png", "thumbnail.json", "cards"}
TWO = ["film-01", "film-02"]


def _cut(rec, spec_file, targets, lang=None):
    with fx.title_inputs(rec), mock.patch.object(promo, "SPEC_PATH", spec_file):
        return promo.build(rec, rec.root, lang or rec.lang, targets)


def _title(tmp, films, derived=False, lang="en"):
    rec = fx.build_title(tmp, films=films, lang=lang, derived=derived)
    spec_file = fx.small_spec_file(tmp / "spec")
    return rec, spec_file


def _copy(rec, dest):
    """The built title copied to `dest` with its own record stand-in (a test that changes it leaves the original)."""
    import copy
    import shutil
    from types import SimpleNamespace
    root = Path(dest) / rec.root.name
    shutil.copytree(rec.root, root)
    data = copy.deepcopy(rec.data)
    new = SimpleNamespace(root=root, data=data, lang=rec.lang,
                          stills={t: {**s, "path": root / Path(s["path"]).relative_to(rec.root)} for t, s in rec.stills.items()})
    new.event = lambda stage, result, detail=None: data["events"].append(
        {"at": "2026-12-03T09:00:00+00:00", "stage": stage, "result": result, "detail": detail or {}})
    return new


@pytest.fixture(scope="module")
def two(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("two")
    rec, spec_file = _title(tmp, 2)
    path, sha = _cut(rec, spec_file, promo.targets(rec))
    return rec, spec_file, path, sha


def test_two_film_title_gets_one_draft_set_per_film_named_by_index(two):
    rec, spec_file, path, sha = two
    assert promo.targets(rec) == TWO
    doc, cur = promo.current(rec.root, "en")
    assert cur == sha and path == rec.root / "make" / "promo" / "en" / "draft-001" / promo.MANIFEST
    assert doc["schema"] == promo.SCHEMA == "eav.promo-draft/1" and doc["status"] == "draft" and doc["problems"] == []
    assert not {"film", "rubric", "assets"} & set(doc) and [e["target"] for e in doc["films"]] == TWO
    assert promo.targets_of(doc) == TWO and [sub for sub, _ in promo.entries(doc)] == TWO
    d = path.parent
    assert sorted(p.name for p in d.iterdir()) == [*TWO, promo.MANIFEST, promo.MANIFEST_SHA]   # no set at the top
    seen = {}
    for e in doc["films"]:
        t = e["target"]
        assert e["dir"] == t and set(e["assets"]) == set(promo.KINDS) and e["rubric"] is None
        assert e["film"]["mp4_sha256"] == promo.film_source(rec, rec.root, t)["mp4_sha256"]
        assert e["film"]["target"] == t and e["film"]["g5_event"]
        assert SET_FILES <= {p.name for p in (d / t).iterdir()}
        for a in e["assets"].values():
            assert sha256_file(d / t / a["file"]) == a["sha256"] and "label" not in a
        assert e["assets"]["reel"]["captions"] == "reel.vtt" and (d / t / "reel.vtt").read_text().startswith("WEBVTT")
        assert e["assets"]["thumbnail"]["still"]["sha256"] == rec.stills[t]["sha256"]
        seen[t] = {k: a["sha256"] for k, a in e["assets"].items()}
    assert all(seen["film-01"][k] != seen["film-02"][k] for k in ("trailer", "reel", "thumbnail"))   # each its own film
    assert not OWNER_KEYS & set(_keys(doc)) and doc["role"] == "source" and doc["label"] is None
    with mock.patch.object(promo, "SPEC_PATH", spec_file):
        assert promo.stale(rec.root, "en", rec) == []


def test_single_film_title_is_byte_identical(tmp_path):
    """A title of one film keeps today's draft exactly: the set at the draft's top, the manifest key for key, and the
    same bytes whether the build is given its one film or the list of the title's films."""
    a, spec_file = _title(tmp_path / "a", 1)
    b = fx.build_title(tmp_path / "b", films=1)
    assert promo.targets(a) == ["film-01"]
    from eav import make
    assert make._promo_targets(a) == ["film-01"]
    pa, sa = _cut(a, spec_file, "film-01")
    pb, sb = _cut(b, spec_file, promo.targets(b))
    assert pa.read_bytes() == pb.read_bytes() and sa == sb
    doc = json.loads(pa.read_text(encoding="utf-8"))
    assert list(doc) == TODAY_KEYS and "films" not in doc and doc["film"]["target"] == "film-01"
    assert SET_FILES | {promo.MANIFEST, promo.MANIFEST_SHA} == {p.name for p in pa.parent.iterdir()}
    assert promo.entries(doc) == [("", doc)] and promo.targets_of(doc) == ["film-01"]


def test_one_review_binds_the_whole_set_and_lapses_when_any_film_changes(two, tmp_path):
    from eav import make, makereview
    rec0, spec_file, _, _ = two
    rec = _copy(rec0, tmp_path)
    root = rec.root
    doc, sha = promo.current(root, "en")
    with mock.patch.object(promo, "SPEC_PATH", spec_file):
        v = make._promo_view(root, rec, "en", root, "CMD")
        assert v["on"] == make.REVIEWER and v["block"] == {"promo": {"path": "make/promo/en/draft-001/promo.json",
                                                                    "sha256": sha, "status": "draft"}}
        assert f"--slot promo --lang en --record --sha {sha}" in v["text"]   # one review for both films' drafts
        makereview.record_promo(rec, root, "en", sha, "the owner", "watched both films' drafts")
        assert make._promo_view(root, rec, "en", root, "CMD") is None
        assert [d["manifest_sha256"] for d in (e["detail"] for e in rec.data["events"])
                if d.get("manifest_sha256")] == [sha]
        thumb = root / "make" / "promo" / "en" / "draft-001" / "film-02" / "thumbnail.png"
        thumb.write_bytes(thumb.read_bytes() + b"\0")   # one film's draft changes
        assert promo.stale(root, "en", rec) == ["film-02: asset thumbnail: thumbnail.png changed or is missing"]
        v = make._promo_view(root, rec, "en", root, "CMD")
        assert v["on"] == "nobody" and "film-02: asset thumbnail" in v["text"] and "film-01, film-02" in v["text"]


def test_every_film_needs_its_g5_and_a_film_problem_blocks_the_set(two, tmp_path):
    from eav import make
    rec0, spec_file, _, _ = two
    rec = _copy(rec0, tmp_path / "g5")
    rec.data["events"] = [e for e in rec.data["events"] if e["detail"].get("target") != "film-02"]
    with pytest.raises(ValueError, match="G5 is not passed for film-02"):
        _cut(rec, spec_file, TWO)
    assert [p.name for p in promo.lang_dir(rec.root, "en").iterdir()] == ["draft-001"]   # nothing new is cut
    bad = _copy(rec0, tmp_path / "lic")
    next(a for a in bad.data["artifacts"] if a["meta"].get("job_id") == "j2")["meta"]["model"]["repo"] = "somebody/nc"
    path, sha = _cut(bad, spec_file, TWO)
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["status"] == "blocked" and doc["problems"] and all(p.startswith("film-02: ") for p in doc["problems"])
    assert any("somebody/nc" in p for p in doc["problems"]) and all(e["assets"] == {} for e in doc["films"])
    assert sorted(p.name for p in path.parent.iterdir()) == [promo.MANIFEST, promo.MANIFEST_SHA]   # no media at all
    with fx.title_inputs(bad), mock.patch.object(promo, "SPEC_PATH", spec_file):
        assert promo.recheck(bad, bad.root, TWO, "en") == doc["problems"]
        v = make._promo_view(bad.root, bad, "en", bad.root, "CMD")
        assert v["on"] == make.ROOT and "somebody/nc" in v["text"]   # root fixes it; never cut again for nothing


def test_derived_language_drafts_of_every_film_carry_the_label(tmp_path):
    from eav import filmreel, trailer
    rec, spec_file = _title(tmp_path, 2, derived=True)
    path, _ = _cut(rec, spec_file, promo.targets(rec))
    doc = json.loads(path.read_text(encoding="utf-8"))
    label = makestate.AI_LABEL
    line = film.label_line(label, "en")
    assert (doc["role"], doc["label"], doc["status"]) == ("translation", label, "draft")
    assert [e["target"] for e in doc["films"]] == TWO
    for e in doc["films"]:
        d = path.parent / e["dir"]
        assert [a.get("label") for a in e["assets"].values()] == [label] * len(promo.KINDS)
        mp4 = promo.film_source(rec, rec.root, e["target"])["mp4"]
        for mod, kind in ((trailer, "trailer"), (filmreel, "reel")):   # the END card of each cut
            segs = [{k: s[k] for k in ("t0", "t1")} for s in e["assets"][kind]["segments"]]
            assert line in mod.graph(mp4, segs, d / "cards", label=label, language="en", role="translation")["video"]
        assert (d / "reel.vtt").read_text(encoding="utf-8").split("\n")[2] == f"NOTE {line}"
        assert (d / "reel-post.txt").read_text(encoding="utf-8").rstrip("\n").endswith(line)
        assert json.loads((d / "thumbnail.json").read_text(encoding="utf-8"))["label"] == line


import tempfile
import unittest
from unittest import mock


class ManualExportTests(unittest.TestCase):
    """Boundary orchestration only: mocked PASS is not real title acceptance."""
    def test_exact_payload_account_and_candidate_reach_canonical_verifier(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            decision = root / "release" / "decision.json"
            film = root / "candidate.mp4"
            metadata = {"title": "Reviewed exact text", "selfDeclaredMadeForKids": False}
            result = {"ok": True, "film_sha256": "a" * 64,
                      "publication": {"artifacts": {"title": {"path": "title.txt", "sha256": "b" * 64}}}}
            with mock.patch.object(releasegate, "verify_publication", return_value=result, create=True) as verify:
                got = promo.manual_export(root, film, decision_path=decision, metadata=metadata, account_id="actual-account")
            verify.assert_called_once_with(decision.resolve(), film.resolve(), metadata, channel_id="actual-account", platform="youtube")
            self.assertEqual(got["status"], "READY_FOR_OWNER_RELEASE")
            self.assertEqual(got["publication"], result["publication"])

    def test_missing_review_payload_or_account_refuses_before_verification(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            good = dict(decision_path=root / "release" / "decision.json", metadata={"title": "Reviewed"}, account_id="account")
            with mock.patch.object(releasegate, "verify_publication", create=True) as verify:
                for field in good:
                    with self.subTest(field=field), self.assertRaises(releasegate.Refused):
                        promo.manual_export(root, root / "candidate.mp4", **{**good, field: None})
                verify.assert_not_called()

    def test_changed_or_unreviewed_package_and_other_title_refuse(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            args = dict(decision_path=root / "release" / "decision.json", metadata={"title": "Changed"}, account_id="account")
            with mock.patch.object(releasegate, "verify_publication", return_value={"ok": False, "reasons": ["stale metadata or master"]}, create=True):
                with self.assertRaisesRegex(releasegate.Refused, "stale metadata or master"):
                    promo.manual_export(root, root / "candidate.mp4", **args)
            with mock.patch.object(releasegate, "verify_publication", create=True) as verify:
                with self.assertRaises(releasegate.Refused):
                    promo.manual_export(root, root / "candidate.mp4", **{**args, "decision_path": root / "other-title" / "release" / "decision.json"})
                verify.assert_not_called()

    def test_child_directed_selection_holds_for_owner_disposition(self):
        from eav import releasegate
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with mock.patch.object(releasegate, "verify_publication", return_value={"ok": True}, create=True):
                with self.assertRaisesRegex(releasegate.Refused, "audience-policy disposition"):
                    promo.manual_export(root, root / "candidate.mp4", decision_path=root / "release" / "decision.json",
                                         metadata={"selfDeclaredMadeForKids": True}, account_id="account")
