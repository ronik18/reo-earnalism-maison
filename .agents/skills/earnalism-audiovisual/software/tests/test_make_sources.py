"""eav make takes any source: a Maison export, a text file or folder, a series outline. G1 for text and series is an
owner (or reviewer) wait that passes only on the evidence files they write; make writes none of them. No network."""
import ast
import json
import shutil
from pathlib import Path

import pytest

from eav import cli, make, makestate, orchestrate, series, sourcerights, sources
from eav.record import Record

from tests._makeharness import fixture_roster, no_network  # noqa: F401  (fixture)
from tests.test_make import NOW, InProc, fresh
from tests.test_orchestrate import RATES

FIX = Path(__file__).resolve().parent / "fixtures"
POLICY = FIX / "sources" / "policy.json"
TIDES = FIX / "make" / "series-tides"
SLUG = "the-giant"
EVIDENCE_NAMES = ("rights", "signoff", "factcheck")


@pytest.fixture(autouse=True)
def fixture_policy(monkeypatch):
    monkeypatch.setattr(sourcerights, "POLICY", POLICY)


@pytest.fixture(autouse=True)
def roster():
    """The fixture roster and its narrator rates, as every make walk in tests/_makeharness.py uses: the fixture rates
    carry no film rate tables, and the real roster's English narrator (14.0 cps, owner 7 Dec 2026) would make the
    quote price a film these source and rights tests never reach."""
    with fixture_roster():
        yield


@pytest.fixture
def inproc(monkeypatch):
    r = InProc()
    monkeypatch.setattr(orchestrate, "subprocess_runner", r)
    return r


class Rig:
    """A tmp checkout (production/audiovisual/rates.json) beside the owner's fixture dir `src` (text or series)."""

    def __init__(self, tmp_path, kind="text", slug=SLUG):
        _, self.root, self.rates = fresh(tmp_path, slug)
        self.kind, self.slug = kind, slug
        self.src = tmp_path / "owner"
        if kind == "text":
            shutil.copytree(FIX / "sources", self.src)
            self.path = self.src / "giant.md"
            self.rights = self.src / "rights-pd.json"
        else:
            shutil.copytree(TIDES, self.src)
            self.path = self.src / "outline.md"
            self.rights = self.src / "signoff.json"
        self.runner = InProc()

    @property
    def spec(self):
        return make.source_spec(source=str(self.path), series=self.kind == "series", slug=self.slug,
                                source_lang="en", rights=None)

    def owner_signs(self):
        """What the OWNER does: writes the evidence for the current input (a test stands in for the person)."""
        sha = sources.input_sha256(self.path) if self.kind == "text" else series.scripts_sha256(self.path)
        d = json.loads(self.rights.read_text())
        d["input_sha256"] = sha
        self.rights.write_text(json.dumps(d))

    def go(self, rights=True, **spec_kw):
        spec = {**self.spec, **spec_kw}
        if rights:
            spec["rights"] = str(self.rights)
        return make.run(self.root, spec, ["en"], rates_path=self.rates, runner=self.runner, now=lambda: NOW)


def files_under(root):
    return sorted(str(p.relative_to(root)) for p in Path(root).rglob("*") if p.is_file())


# ------------------------------------------------------------------------------------------------ text
def test_text_source_without_rights_waits_owner_g1(tmp_path, no_network):
    r = Rig(tmp_path)
    out = r.go(rights=False)
    st = out["state"]
    assert st["stage"] == "source" and st["gates"]["G1"]["status"] == "waiting"
    assert st["waiting"]["on"] == "owner" and out["ran"] == []
    nxt = st["waiting"]["next"]
    assert "--rights" in nxt and "references/sources.md" in nxt and "input_sha256" in nxt
    assert "IN, US, GB, SG, PH, TH" in nxt
    assert [f for f in files_under(r.root) if f not in ("make/state.json", "make/journal.jsonl", ".make.lock")] == []


def test_text_source_with_rights_inits_with_slug_and_plans(tmp_path, no_network):
    r = Rig(tmp_path)
    r.owner_signs()
    out = r.go()
    src = str(r.root / "make" / "src.json")
    assert out["ran"] == [["init", src, "--root", str(r.root), "--slug", SLUG], ["plan", "--root", str(r.root)]]
    st = out["state"]
    assert st["stage"] == "quote"
    assert st["source"]["kind"] == "text" and st["source"]["adapter"]["input_sha256"] == sources.input_sha256(r.path)
    assert st["source"]["rights"]["basis"] == "public_domain"
    assert makestate.validate(st) == []
    assert json.loads((r.root / "make" / "src.json").read_text())["adapter"] == st["source"]["adapter"]


def test_adapter_output_is_fed_to_init_unchanged(tmp_path, no_network):
    r = Rig(tmp_path)
    r.owner_signs()
    r.go()
    built = sources.build_text(r.path, slug=SLUG, language="en", rights_path=r.rights, policy_path=POLICY)["doc"]
    on_disk = json.loads((r.root / "make" / "src.json").read_text())
    assert on_disk == built
    assert (r.root / "source.json").read_bytes() == (r.root / "make" / "src.json").read_bytes()


def test_g1_evidence_is_the_source_adapted_event(tmp_path, no_network):
    r = Rig(tmp_path)
    r.owner_signs()
    st = r.go()["state"]
    ev = st["gates"]["G1"]["evidence"]
    assert ev["stage"] == "make" and ev["result"] == "source_adapted" and ev["at"]
    e = [x for x in Record.load(r.root).data["events"] if (x["stage"], x["result"]) == ("make", "source_adapted")]
    assert len(e) == 1 and set(e[0]["detail"]) >= {"adapter", "input_sha256", "src_sha256", "evidence_sha256"}
    assert st["gates"]["G1"]["status"] == "passed"


def test_text_changed_after_init_reopens_g1(tmp_path, no_network):
    r = Rig(tmp_path)
    r.owner_signs()
    r.go()
    r.path.write_text(r.path.read_text() + "\nOne more paragraph.\n", encoding="utf-8")
    r.runner.calls.clear()
    out = r.go(rights=False)
    st = out["state"]
    assert st["stage"] == "source" and st["gates"]["G1"]["status"] == "waiting" and st["waiting"]["on"] == "owner"
    assert "rebase-source" in st["waiting"]["next"] and "owner" in st["waiting"]["next"]
    assert out["ran"] == [] and r.runner.calls == []


def test_rights_file_edited_after_init_reopens_g1(tmp_path, no_network):
    r = Rig(tmp_path)
    r.owner_signs()
    r.go()
    t = r.rights.read_text()
    r.rights.write_text(t.replace("I cleared", "I clearly cleared", 1))
    out = r.go()
    st = out["state"]
    assert st["gates"]["G1"]["status"] == "waiting" and st["waiting"]["on"] == "owner"
    assert "evidence_sha256" in st["waiting"]["next"] and out["ran"] == []


def test_forged_state_never_passes_g1(tmp_path, no_network):
    r = Rig(tmp_path)
    doc = makestate.new(SLUG, "x-text-the-giant", "real", {
        "kind": "text", "path": "source.json", "sha256": "a" * 64, "language": "en",
        "adapter": {"id": "text", "version": "1", "input_path": str(r.path), "input_sha256": "a" * 64,
                    "evidence_path": str(r.rights)},
        "rights": {"basis": "public_domain", "public_domain_evidence": True}},
        [{"lang": "en", "role": "source", "ai_translation": False, "label": None}])
    doc["gates"]["G1"].update(status="passed", evidence={"stage": "make", "result": "source_adapted", "at": "x"})
    makestate.write(r.root, doc)
    st = make.derive(r.root, r.spec, ["en"], {}, NOW)   # the rights file was never signed for this text
    assert st["gates"]["G1"]["status"] == "waiting" and st["waiting"]["on"] == "owner"


def test_wrong_input_sha_rights_never_pass(tmp_path, no_network):
    r = Rig(tmp_path)
    d = json.loads(r.rights.read_text())
    d["input_sha256"] = "0" * 64
    r.rights.write_text(json.dumps(d))
    out = r.go()
    assert out["state"]["stage"] == "source" and out["ran"] == [] and not (r.root / "make" / "src.json").exists()
    assert not (r.root / "record.json").exists()


def test_maison_path_unchanged(tmp_path, inproc, no_network):
    src, root, rates = fresh(tmp_path)
    out = make.run(root, src, ["en"], rates_path=rates, runner=InProc(), now=lambda: NOW)
    assert out["ran"] == [["init", str(src), "--root", str(root)], ["plan", "--root", str(root)]]
    assert out["state"]["source"]["kind"] == "maison_export" and out["state"]["source"]["adapter"] is None
    assert out["state"]["gates"]["G1"]["evidence"]["stage"] == "init"
    same = make.run(root, make.source_spec(source=str(src)), ["en"], rates_path=rates, runner=InProc(), now=lambda: NOW)
    assert same["state"]["stage"] == out["state"]["stage"]


# ------------------------------------------------------------------------------------------------ series
def test_series_without_factcheck_waits_reviewer(tmp_path, no_network):
    r = Rig(tmp_path, "series", "tides")
    (r.src / "factcheck.json").unlink()
    st = r.go()["state"]
    assert st["stage"] == "source" and st["gates"]["G1"]["status"] == "waiting" and st["waiting"]["on"] == "reviewer"
    assert "factcheck.json" in st["waiting"]["next"] and series.scripts_sha256(r.path) in st["waiting"]["next"]
    assert not (r.root / "record.json").exists()


def test_series_without_signoff_waits_owner(tmp_path, no_network):
    r = Rig(tmp_path, "series", "tides")
    st = r.go(rights=False)["state"]
    assert st["stage"] == "source" and st["waiting"]["on"] == "owner" and st["gates"]["G1"]["status"] == "waiting"
    assert "--rights" in st["waiting"]["next"] and "owned_original" in st["waiting"]["next"]


def test_series_cleared_inits(tmp_path, no_network):
    r = Rig(tmp_path, "series", "tides")
    out = r.go()
    assert out["ran"][0][0] == "init" and out["ran"][0][-2:] == ["--slug", "tides"]
    st = out["state"]
    assert st["source"]["kind"] == "series" and st["source"]["rights"]["basis"] == "owned_original"
    assert st["gates"]["G1"]["evidence"]["result"] == "source_adapted"


def test_series_owner_changes_script_reopens_g1(tmp_path, no_network):
    r = Rig(tmp_path, "series", "tides")
    r.go()
    ep = r.src / "episodes" / "01.md"
    ep.write_text(ep.read_text().replace("pulls", "tugs", 1))
    st = r.go()["state"]
    assert st["gates"]["G1"]["status"] == "waiting" and st["waiting"]["on"] == "owner"
    assert "rebase-source" in st["waiting"]["next"]


# ------------------------------------------------------------------------------------------------ the owner's files stay the owner's
def test_nothing_but_the_owner_actor_writes_rights(tmp_path, no_network):
    r = Rig(tmp_path)
    r.owner_signs()
    before = set(files_under(r.src))
    r.go()
    new = [f for f in files_under(r.root) + sorted(set(files_under(r.src)) - before)
           if any(w in Path(f).name for w in EVIDENCE_NAMES)]
    assert new == []
    for mod in (make, sources, series, sourcerights):
        tree = ast.parse(Path(mod.__file__).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = getattr(node.func, "attr", getattr(node.func, "id", ""))
                if name in ("write_text", "write_bytes", "open", "dump"):
                    segs = ast.dump(node).lower()
                    assert not any(f"'{w}" in segs or f"{w}'" in segs for w in EVIDENCE_NAMES), (mod.__name__, name)


def test_make_never_runs_rebase_source():
    with pytest.raises(ValueError):
        make.check_argv(["rebase-source", "x"])
    assert "rebase-source" not in make.MAKE_ALLOWED and make.MAKE_ALLOWED == ("init", "plan", "split-takes", "score", "lang-root", "adopt")   # P4 Task 7
    with pytest.raises(ValueError):
        make.check_argv(["init", "x", "--root", "r", "--slug", "s", "--approve"])
    make.check_argv(["init", "x", "--root", "r", "--slug", "s"])


# ------------------------------------------------------------------------------------------------ the CLI
def _argv(src, root, rates, *extra):
    return ["make", str(src), "--root", str(root), "--langs", "en", "--rates", str(rates), *extra]


def _one_next(out):
    lines = out.rstrip("\n").splitlines()
    assert sum(ln.startswith("Next:") for ln in lines) == 1 and lines[-1].startswith("Next:"), out
    return lines[-1]


def test_cli_source_lang_required_for_text(tmp_path, capsys, no_network):
    r = Rig(tmp_path)
    assert cli.main(_argv(r.path, r.root, r.rates)) == 2
    nxt = _one_next(capsys.readouterr().out)
    assert "--source-lang" in nxt and not (r.root / "make").exists()
    assert cli.main(_argv(r.path, r.root, r.rates, "--source-lang", "en")) == 2
    assert "--slug" in _one_next(capsys.readouterr().out)


def test_cli_text_without_rights_waits_owner(tmp_path, capsys, inproc, no_network):
    r = Rig(tmp_path)
    assert cli.main(_argv(r.path, r.root, r.rates, "--source-lang", "en", "--slug", SLUG)) == 2
    nxt = _one_next(capsys.readouterr().out)
    assert "--rights" in nxt and "references/sources.md" in nxt
    r.owner_signs()
    assert cli.main(_argv(r.path, r.root, r.rates, "--source-lang", "en", "--slug", SLUG, "--rights", str(r.rights))) == 0
    out = capsys.readouterr().out
    _one_next(out)
    assert "Stage: quote" in out and (r.root / "source.json").is_file()
    # a resume needs no flag about the text at all
    assert cli.main(["make", "--root", str(r.root), "--langs", "en", "--rates", str(r.rates)]) == 0
    _one_next(capsys.readouterr().out)


def test_cli_series_flag(tmp_path, capsys, inproc, no_network):
    r = Rig(tmp_path, "series", "tides")
    assert cli.main(_argv(r.path, r.root, r.rates, "--series", "--source-lang", "en", "--slug", "tides",
                          "--rights", str(r.rights))) == 0
    out = capsys.readouterr().out
    _one_next(out)
    assert "Stage: quote" in out


def test_cli_url_source_refused(tmp_path, capsys, no_network):
    r = Rig(tmp_path)
    assert cli.main(_argv("https://example.com/x", r.root, r.rates)) == 2
    out = capsys.readouterr().out
    _one_next(out)
    assert "a URL is never a source" in out + capsys.readouterr().err and not (r.root / "make").exists()
