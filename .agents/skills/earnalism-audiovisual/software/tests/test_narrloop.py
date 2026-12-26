"""narrloop, the words part: a pure check over supplied transcripts. NOT RUN is never a pass."""
import pytest

from eav import narrloop, voicecheck
from eav import makestate

PLAN = {"takes": [{"take_id": "t1", "text": "the quick brown fox"}, {"take_id": "t2", "text": "jumps over the lazy dog"}],
        "frames": []}
SHA = {"t1": "aa" * 32, "t2": "bb" * 32}


def tr(t1="the quick brown fox", t2="jumps over the lazy dog", sha=SHA):
    return {"t1": {"sha256": sha["t1"], "text": t1}, "t2": {"sha256": sha["t2"], "text": t2}}


def calibrated(median=0.02):
    return voicecheck.with_words({}, {f"x{i}": median for i in range(voicecheck.WORDS_MIN_TAKES)})


def test_words_fail_over_calibrated_threshold():
    prof = calibrated()
    limit, prov = voicecheck.words_threshold(prof)
    assert not prov
    out = narrloop.words_flags(tr(t2="completely different words here"), PLAN, SHA, prof)
    assert out["provisional"] is False
    assert out["run"]["t2"] > limit and "t2" in out["fail"] and out["listen"] == []
    assert out["run"]["t1"] == 0.0 and "t1" not in out["fail"]


def test_words_within_margin_does_not_fail():
    out = narrloop.words_flags(tr(), PLAN, SHA, calibrated())
    assert out["fail"] == {} and out["not_run"] == []


def test_words_provisional_is_listen_not_redo():
    few = voicecheck.with_words({}, {f"x{i}": 0.0 for i in range(voicecheck.WORDS_MIN_TAKES - 1)})
    for prof in ({}, few):
        out = narrloop.words_flags(tr(t2="completely different words here"), PLAN, SHA, prof)
        assert out["provisional"] is True and out["fail"] == {} and out["listen"] == ["t2"]


def test_missing_transcript_is_not_run_never_pass():
    out = narrloop.words_flags({"t1": tr()["t1"]}, PLAN, SHA, calibrated())
    assert out["not_run"] == ["t2"] and "t2" not in out["run"] and "t2" not in out["fail"]
    none = narrloop.words_flags({}, PLAN, SHA, calibrated())
    assert none["run"] == {} and none["not_run"] == ["t1", "t2"]
    nosha = narrloop.words_flags(tr(), PLAN, {}, calibrated())
    assert nosha["run"] == {} and nosha["not_run"] == ["t1", "t2"]


def test_transcript_for_other_bytes_is_not_run():
    other = {"t1": "cc" * 32, "t2": SHA["t2"]}
    out = narrloop.words_flags(tr(sha=other), PLAN, SHA, calibrated())
    assert out["not_run"] == ["t1"] and "t1" not in out["run"] and "t2" in out["run"]


def test_whole_transcripts_document_is_accepted():
    doc = {"schema": voicecheck.TRANSCRIPT_SCHEMA, "takes": tr()}
    assert narrloop.words_flags(doc, PLAN, SHA, calibrated())["run"] == {"t1": 0.0, "t2": 0.0}


def test_words_due_from_rates_only():
    assert narrloop.words_due({}) is False
    assert narrloop.words_due({"eleven_redo_share": 0.1}) is False
    assert narrloop.words_due(None) is False
    assert narrloop.words_due({"asr": 1}) is True


def test_actions_equal_makestate():
    assert tuple(narrloop.ACTIONS) == makestate.NARRATION_ACTIONS


def test_no_asr_or_network_in_module():
    import ast, inspect
    names = {n.id for n in ast.walk(ast.parse(inspect.getsource(narrloop))) if isinstance(n, ast.Name)}
    mods = {a.name.split(".")[0] for n in ast.walk(ast.parse(inspect.getsource(narrloop)))
            if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    assert not ({"subprocess", "urllib", "requests", "socket", "http"} & (names | mods))


# ================================================================ next_action: the loop as one pure decision (Task 6)
import ast
import inspect
import json
import re
from pathlib import Path
from unittest import mock

from eav import cli, eleven, jobunits, narrbudget, narrorder, quality
from eav.makestate import AI_LABEL, WAIT_ON
from eav.record import Record

from tests._makeharness import network_blocked
from tests.test_eleven import _plan, _sentences

SCORED = Path(__file__).resolve().parent / "fixtures" / "p4" / "scored"
JOB = "narration-elevenlabs-0000aaaa"
QSHA = "ab" * 32
TEXT = _sentences(2)
LEN = len(TEXT)
CLOSING = "সমাপ্ত"
TAKES = ["f01s001-t01", "f01s001-t02", "f01s001-t03"]
ALL = TAKES + ["frame-closing"]
FIRST_CHARS = 3 * LEN + len(CLOSING)
# the scored fixtures' units, in the takes that hold them
UNIT_TAKES = {"s01-001": ["f01s001-t01"], "s01-002": ["f01s001-t01"], "s01-003": ["f01s001-t02"],
              "s01-004": ["f01s001-t03"], "s01-005": ["f01s001-t03"]}
UNIT_ROWS = {k: {"unit_key": k, "segments": [{"take_id": t} for t in ts]} for k, ts in UNIT_TAKES.items()}
REDO_TAKES = {"f01s001-t01": {"dropout", "pacing"}, "f01s001-t02": {"abrupt_end"}, "f01s001-t03": {"truncation"}}
BIG = 10 ** 6


def scored(name, score=None):
    d = json.loads((SCORED / f"{name}.json").read_text(encoding="utf-8"))
    if score is not None:
        d["score"] = score
    return d


def st_of(name, rounds=None, score=None, failed=(), accepted=False):
    res = quality.apply_redo_history(scored(name, score), dict(rounds or {}), {}, **cli._redo_cap({"engine": "elevenlabs"}))
    return {"event": {}, "digest": "d" * 64, "fresh": True, "score": res["score"], "result": res, "accepted": accepted,
            "voicecheck": {"takes": 4, "failed": list(failed), "ran": [], "words_not_run": []},
            "passed": quality.passed(res["score"]) and not failed}


class World:
    """One root of a title with a takes plan of three takes and a closing frame, a tmp ElevenLabs ledger, and the
    record's readers stubbed per state (`room`, the decided `reserve`, the latest `job`, its score `st`, `approved`)."""

    def __init__(self, tmp, source=None):
        self.root = tmp / "root"
        self.rec = Record.create(self.root, "t", source or {"edition_id": "ed-t"})
        self.plan_dir = self.root / narrorder.DIR / "takes-film-01"
        self.plan_dir.mkdir(parents=True)
        self.plan_path = self.plan_dir / "takes-plan.json"
        self.plan_path.write_text(json.dumps(_plan([(t, TEXT) for t in TAKES], frames=[("closing", CLOSING)]),
                                             ensure_ascii=False), encoding="utf-8")
        self.ledger = tmp / "elevenlabs-ledger.json"
        self.rows = []
        self.save()
        self.rates = {}
        self.room, self.reserve, self.decided = BIG, 100, True
        self.job, self.st, self.approved, self.manifests = None, None, False, []
        self.calls = []

    def save(self):
        self.ledger.write_text(json.dumps({"schema": eleven.LEDGER_SCHEMA, "rows": self.rows, "batches": []}),
                               encoding="utf-8")

    def generated(self, tid, n, sha=None, credits=None):
        for _ in range(n):
            self.rows.append({"take_id": tid, "voice": "narrator", "title": "t", "edition_id": "ed-t",
                              "job_draft": JOB, "status": "generated", "chars": credits or LEN,
                              "credits": credits or LEN, "order_sha256": sha, "settled_at": "2000-01-01T00:00:00Z",
                              "key": f"k{len(self.rows)}", "script_sha256": "s" * 64, "usage_after": None})
        self.save()

    def with_job(self, st):
        self.job = {"job_id": JOB, "target": "film-01", "engine": "elevenlabs", "chunks": [{"job_id": JOB}]}
        self.st = st
        for t in ALL:
            if not any(r["take_id"] == t for r in self.rows):
                self.generated(t, 1)
        return self

    def install(self, mp):
        def room(rec, root, lang, ledger_path, monthly=None):
            self.calls.append(("room", lang))
            return {"allowance": self.room, "settled": 0, "open": 0, "title_room": self.room,
                    "ledger_available": BIG * 10, "room": self.room}

        def approved(rec, lang):
            return ({"lang": lang, "credits": self.room, "reserve": self.reserve, "allowance": self.room + self.reserve,
                     "quote_sha256": QSHA} if self.decided else None)

        mp.setattr(narrbudget, "room", room)
        mp.setattr(narrbudget, "approved", approved)
        mp.setattr(cli, "_latest_job", lambda rec, kind, target, *a, **k: self.job)
        mp.setattr(cli, "_quality_state", lambda rec, job, actual=False: self.st)
        mp.setattr(cli, "_job_units", lambda rec, job: (UNIT_ROWS, None))
        mp.setattr(cli, "_approved_voice", lambda rec, root, t: {"ok": True, "job_id": JOB} if self.approved else None)
        mp.setattr(cli, "_take_manifests", lambda rec, job: self.manifests)
        return self

    def next(self, lang="bn", rec=None):
        return narrloop.next_action(self.root, lang, rec=rec or self.rec, target="film-01", ledger_path=self.ledger,
                                    rates=self.rates)

    def write_order(self, takes=None, kind="first", redo_of=None):
        takes = takes or [{"take_id": t, "round": 1, "reason": "first"} for t in ALL]
        doc = narrorder.build(self.root, "bn", "source", "film-01", kind, self.plan_path, takes, redo_of,
                              {"allowance": BIG, "settled": 0, "open": 0, "ledger_available": BIG}, QSHA)
        return narrorder.write(self.root, doc)

    def fulfil(self, path, sha, job_id=JOB):
        """Root's stand-in: every take of the order generated under it, then imported (record events)."""
        doc, _ = narrorder.load(path)
        for t in doc["takes"]:
            self.generated(t["take_id"], 1, sha=sha, credits=t["chars_untagged"])
        self.rec.event("cli", "job_target", {"job_id": job_id, "takes_plan_sha256": doc["takes_plan"]["sha256"]})
        self.rec.event("import", "takes_checked", {"job_id": job_id, "takes": {t["take_id"]: {} for t in doc["takes"]}})


@pytest.fixture
def w(tmp_path, monkeypatch):
    return World(tmp_path).install(monkeypatch)


def snapshot(*roots):
    out = {}
    for r in roots:
        for p in sorted(Path(r).rglob("*")):
            out[str(p)] = (p.read_bytes(), p.stat().st_mtime_ns) if p.is_file() else None
    return out


def order_chars(a):
    return sum(t["chars_untagged"] for t in a.order["takes"]) if a and a.order else 0


def check(a, w):
    """The safety properties every next action keeps."""
    if a is None:
        return
    assert a.kind in narrloop.ACTIONS and a.on in WAIT_ON
    assert (a.argv is not None) <= (a.kind in ("split", "score"))
    for x in a.argv or []:
        assert not x.startswith("--accept") and x not in ("bundle-audio", "import-take", "eleven", "--redo", "--approve",
                                                          "approve", "make-quote", "--record", "make-confirm")
    if a.kind in ("listen", "accept", "requote", "await", "words", "held"):
        assert a.order is None and a.argv is None
    if a.order is not None:
        assert a.kind in ("order", "redo")
        narrorder.validate(a.order)
        assert order_chars(a) <= a.order["max_credits"] <= w.room          # never past the room
        assert all(t["round"] <= eleven.MAX_ROUND for t in a.order["takes"])   # never past the take cap
        assert all(t["reason"] == "first" or t["reason"].startswith("auto:") for t in a.order["takes"])
        assert a.order["kind"] == ("first" if a.kind == "order" else "redo")
    if a.kind == "redo":
        assert w.room > 0 and w.reserve > 0
        for t in a.order["takes"]:
            made = sum(r["status"] == "generated" and r["take_id"] == t["take_id"] for r in w.rows)
            assert made + 1 == t["round"] <= eleven.MAX_ROUND
    assert a.kind != "listen" or a.detail.get("gate") == "G3"


def drop_plan(w):
    w.plan_path.unlink()


def cast_needed(w):
    drop_plan(w)
    (w.root / "specs").mkdir()
    (w.root / "specs" / "cast.json").write_text("{}")


def corrupt_order(w):
    p, _ = w.write_order()
    p.write_bytes(p.read_bytes().replace(b'"first"', b'"first" ', 1))


def sidecar_only(w):
    (w.root / narrorder.DIR / "order-001.sha256").write_text("f" * 64 + "\n")


def reserved_not_imported(w):
    p, sha = w.write_order()
    for t in ALL:
        w.generated(t, 1, sha=sha)


def complete_no_job(w):
    w.fulfil(*w.write_order())


def capped_by_ledger(w):
    w.with_job(st_of("redo"))
    for t in TAKES:
        w.generated(t, eleven.MAX_ROUND - 1)


def vc_redo(w):
    w.with_job(st_of("pass", failed=[{"take_id": "f01s001-t02", "failures": ["pitch_median", "tail"]}]))


def vc_capped(w):
    vc_redo(w)
    w.generated("f01s001-t02", eleven.MAX_ROUND - 1)


def words_not_run(w):
    w.with_job(st_of("redo"))
    w.rates = {"asr": 1.0}


def translation(w):
    w.rec.data["source"].update(ai_translation=True, label=AI_LABEL)


def translation_unlabelled(w):
    w.rec.data["source"].update(ai_translation=True, label=None)


def setv(**kw):
    def f(w):
        for k, v in kw.items():
            setattr(w, k, v)
    return f


def seq(*fs):
    def f(w):
        for g in fs:
            g(w)
    return f


# state -> (kind, on): the decision table of next_action
TABLE = {
    "no plan": (drop_plan, "split", "nobody"),
    "no plan, a cast but no confirmed one": (cast_needed, "split", "root"),
    "plan without order": (lambda w: None, "order", "nobody"),
    "first pass over the room": (setv(room=FIRST_CHARS - 1), "requote", "owner"),
    "budget exhausted": (setv(room=0), "requote", "owner"),
    "quote not decided": (setv(decided=False), "requote", "owner"),
    "order open": (lambda w: w.write_order(), "await", "root"),
    "awaiting import": (reserved_not_imported, "await", "root"),
    "every order filed, no live job": (complete_no_job, "await", "root"),
    "unreadable order": (corrupt_order, "await", "root"),
    "recorded sha256 without its order": (sidecar_only, "await", "root"),
    "score not fresh": (lambda w: w.with_job({"fresh": False}), "score", "nobody"),
    "scored pass": (lambda w: w.with_job(st_of("pass")), "listen", "reviewer"),
    "scored with redo lines within room": (lambda w: w.with_job(st_of("redo")), "redo", "nobody"),
    "redo lines over room": (seq(lambda w: w.with_job(st_of("redo")), setv(room=LEN - 1)), "accept", "owner"),
    "redo lines, room 0": (seq(lambda w: w.with_job(st_of("redo")), setv(room=0)), "accept", "owner"),
    "redo lines, no approved redo share": (seq(lambda w: w.with_job(st_of("redo")), setv(reserve=0)), "accept", "owner"),
    "capped lines": (lambda w: w.with_job(st_of("capped", {"s01-003": 2, "s01-004": 2})), "accept", "owner"),
    "capped takes on the ledger": (capped_by_ledger, "accept", "owner"),
    "words not run": (words_not_run, "words", "operator"),
    "words not due": (lambda w: w.with_job(st_of("words")), "accept", "owner"),
    "voicecheck failed within the cap": (vc_redo, "redo", "nobody"),
    "voicecheck failed at the cap": (vc_capped, "accept", "owner"),
    "owner accepted the score": (lambda w: w.with_job(st_of("redo", accepted=True)), "listen", "reviewer"),
    "passing score with redo flags": (lambda w: w.with_job(st_of("redo", score=85.0)), "listen", "reviewer"),
    "approval in force": (seq(lambda w: w.with_job(st_of("redo")), setv(approved=True)), None, None),
    "translation language": (translation, "order", "nobody"),
    "unlabelled translation": (translation_unlabelled, "held", "root"),
}


@pytest.mark.parametrize("state", sorted(TABLE))
def test_next_action_table(w, state):
    setup, kind, on = TABLE[state]
    setup(w)
    before = snapshot(w.root, w.ledger.parent)
    with network_blocked():
        a = w.next()
        again = w.next()
    assert snapshot(w.root, w.ledger.parent) == before                 # pure: reads only
    assert a == again                                                  # deterministic
    check(a, w)
    assert (a.kind if a else None, a.on if a else None) == (kind, on), (state, a)


def test_first_pass_orders_every_take(w):
    a = w.next()
    assert a.kind == "order" and a.on == "nobody" and a.argv is None
    assert [(t["take_id"], t["round"], t["reason"]) for t in a.order["takes"]] == [(t, 1, "first") for t in ALL]
    assert a.order["kind"] == "first" and a.order["redo_of"] is None and a.order["role"] == "source"
    assert a.order["label"] is None and a.order["quote_sha256"] == QSHA and a.order["max_credits"] == w.room
    assert order_chars(a) == FIRST_CHARS
    assert not (w.root / narrorder.DIR / "order-001.json").exists()   # the order is make's to write, not this function's


def test_split_names_make_run_argv(w, monkeypatch):
    drop_plan(w)
    a = w.next()
    out = str(w.root / narrorder.DIR / "takes-film-01")
    assert a.kind == "split" and a.argv == ["split-takes", "film-01", "--root", str(w.root), "--out", out]
    (w.root / "specs").mkdir()
    (w.root / "specs" / "cast.json").write_text("{}")
    a = w.next()
    assert (a.kind, a.on, a.argv) == ("split", "root", None) and "--assign-voices" in a.text
    monkeypatch.setattr(narrloop.makeinputs, "require",
                        lambda rec, root, slot, *x, **k: {"proposed": {"source": "autocast"}} if slot == "cast" else None)
    a = w.next()
    assert (a.kind, a.on, a.argv) == ("split", "nobody", ["split-takes", "--root", str(w.root), "--assign-voices"])
    (w.root / "specs" / "cast-voices.json").write_text("{}")
    assert w.next().argv == ["split-takes", "film-01", "--root", str(w.root), "--out", out]


def test_await_while_order_open(w):
    p, sha = w.write_order()
    a = w.next()
    assert (a.kind, a.on, a.argv, a.order) == ("await", "root", None, None)
    for s in (str(p), "eleven reserve", "--order", "issue", "generate", "settle", "import-take film-01",
              "--manifest", str(w.plan_path)):
        assert s in a.text, s
    assert a.detail["order_sha256"] == sha
    for t in ALL[:2]:   # partly settled: still open
        w.generated(t, 1, sha=sha)
    assert w.next().kind == "await"
    for t in ALL[2:]:   # all settled but not imported: still open
        w.generated(t, 1, sha=sha)
    assert w.next().kind == "await"


def test_await_names_redo_of_for_a_redo_order(w):
    w.with_job(st_of("redo"))
    w.write_order([{"take_id": "f01s001-t02", "round": 2, "reason": "auto:score-abrupt_end"}], "redo", JOB)
    a = w.next()
    assert a.kind == "await" and f"--redo-of {JOB}" in a.text


def test_unreadable_order_is_a_wait_never_none_needed(w):
    corrupt_order(w)
    assert narrorder.read_all(w.root) == [] and narrorder.open_order(w.root, [], w.rec) is None   # read_all skips it
    a = w.next()
    assert a.kind == "await" and a.order is None and "order-001.json" in a.text and a.detail["unreadable"]
    w.with_job(st_of("redo"))   # even with a job to redo, nothing is ordered while it stands
    assert w.next().kind == "await"


def test_score_after_import(w):
    w.fulfil(*w.write_order())
    w.with_job({"fresh": False})
    a = w.next()
    assert (a.kind, a.on, a.argv) == ("score", "nobody", ["score", JOB, "--root", str(w.root)])
    w.st = None   # a job the quality gate does not hold: straight to the owner's listen
    assert w.next().kind == "listen"


def test_redo_orders_only_failing_takes(w):
    w.with_job(st_of("redo"))
    a = w.next()
    assert a.kind == "redo" and a.order["redo_of"] == JOB
    got = {t["take_id"]: t["reason"] for t in a.order["takes"]}
    assert set(got) == set(narrloop.redo_takes(w.rec, w.job, w.st["result"])) == set(REDO_TAKES)
    assert got == {"f01s001-t01": "auto:score-dropout+pacing", "f01s001-t02": "auto:score-abrupt_end",
                   "f01s001-t03": "auto:score-truncation"}
    assert all(t["round"] == 2 for t in a.order["takes"])
    assert "frame-closing" not in got


def test_redo_takes_match_cli_commands(w):
    w.with_job(None)
    for rounds in ({}, {"s01-001": 0, "s01-002": 1, "s01-003": 2, "s01-004": 3}, {"s01-001": 2, "s01-002": 2}):
        res = st_of("redo", rounds)["result"]
        cmds = cli._eleven_redo_commands(w.rec, w.job, res)
        named = set(re.findall(r"--redo (\S+)=owner:score-", " ".join(cmds)))
        got = narrloop.redo_takes(w.rec, w.job, res)
        assert set(got) == named, rounds
        for tid, cats in got.items():
            assert re.search(rf"--redo {re.escape(tid)}=owner:score-{re.escape('+'.join(sorted(cats)))}\b", cmds[0])
    words = {"fail": {"f01s001-t02": 0.5}}
    assert narrloop.redo_takes(w.rec, w.job, st_of("pass")["result"], words) == {"f01s001-t02": {"words"}}


def test_capped_line_is_listen_not_redo(w):
    w.with_job(st_of("capped", {"s01-003": eleven.REDO_ROUNDS, "s01-004": eleven.REDO_ROUNDS}))
    assert all(f["action"] == "listen" for f in w.st["result"]["flagged"])
    a = w.next()
    assert a.kind == "accept" and a.order is None and "--accept-score 70.0" in a.text
    # a line at the take cap is never voiced again, even in a result whose history kept it a redo line (a wider cap)
    wide = quality.apply_redo_history(scored("capped"), {"s01-003": eleven.REDO_ROUNDS, "s01-004": eleven.REDO_ROUNDS},
                                      {}, max_rounds=eleven.MAX_ROUND)
    assert [f["action"] for f in wide["flagged"]] == ["redo", "redo"]
    assert narrloop.redo_takes(w.rec, w.job, wide) == {}
    w.st = dict(w.st, result=wide)
    assert w.next().kind == "accept"
    # the take cap on the ledger holds even when the record's history does not show it
    w.st = st_of("redo")
    for t in TAKES:
        w.generated(t, eleven.MAX_ROUND - 1)
    a = w.next()
    assert a.kind == "accept" and a.detail["capped"] == TAKES
    # one take below the cap is still voiced again, the capped ones are not
    w.rows = [r for r in w.rows if r["take_id"] != "f01s001-t02"]
    w.generated("f01s001-t02", eleven.MAX_ROUND - 1)
    a = w.next()
    assert a.kind == "redo" and [t["take_id"] for t in a.order["takes"]] == ["f01s001-t02"]
    assert a.order["takes"][0]["round"] == eleven.MAX_ROUND
    assert a.detail["capped"] == ["f01s001-t01", "f01s001-t03"]


def test_out_of_credits_stops_at_owner(w):
    w.with_job(st_of("redo"))
    w.room = 0
    a = w.next()
    assert a.kind == "accept" and a.on == "owner" and a.order is None
    assert "approved credits are spent" in a.text and "3 line(s) not voiced again" in a.text
    assert "make-quote --root" in a.text and "--record" in a.text and "--accept-score 62.5" in a.text
    w.room = 2 * LEN   # fits two of three takes
    a = w.next()
    assert a.kind == "redo" and [t["take_id"] for t in a.order["takes"]] == TAKES[:2]
    assert a.detail["unordered"] == [TAKES[2]] and order_chars(a) <= w.room
    w.room, w.reserve = BIG, 0   # room left from the first pass, but no owner-approved redo share
    a = w.next()
    assert a.kind == "accept" and a.order is None and "no owner-approved redo share" in a.text


def test_first_pass_over_allowance_requotes(w):
    for room in (FIRST_CHARS - 1, 0):
        w.room = room
        a = w.next()
        assert a.kind == "requote" and a.on == "owner" and a.order is None and a.argv is None
        assert "make-quote --root" in a.text and "--record" in a.text and f"short by {FIRST_CHARS - room}" in a.text
    w.room = FIRST_CHARS
    assert w.next().kind == "order"


def test_passing_score_still_waits_g3(w):
    w.with_job(st_of("pass"))
    a = w.next()
    assert (a.kind, a.on, a.detail["gate"], a.argv, a.order) == ("listen", "reviewer", "G3", None, None)
    assert JOB in a.text and "narration_takes" in a.text and "no person is asked" in a.text
    w.approved = True
    assert w.next() is None


def test_below_gate_nothing_left_names_owner_accept(w):
    w.with_job(st_of("capped", {"s01-003": 2, "s01-004": 2}, score=76.4))
    a = w.next()
    assert a.kind == "accept" and a.on == "owner" and a.argv is None and a.order is None
    assert f"bundle-audio --root {w.root} --out <dir> --review" in a.text
    assert "--accept-score 76.4" in a.text
    assert a.detail["lines"] == ["s01-003", "s01-004"]


def test_voicecheck_failure_redo_or_owner_accept(w):
    vc_redo(w)
    a = w.next()
    assert a.kind == "redo" and a.order["takes"] == [dict(a.order["takes"][0], take_id="f01s001-t02",
                                                          reason="auto:voicecheck-pitch_median+tail")]
    w.generated("f01s001-t02", eleven.MAX_ROUND - 1)
    a = w.next()
    assert a.kind == "accept" and "import-take film-01" in a.text and "--accept <take_id>=" in a.text
    w.st = st_of("pass", failed=[{"take_id": "f01s001-t01", "failures": ["not checked"]}])
    a = w.next()
    assert a.kind == "accept" and a.order is None   # an unchecked take is the owner's listen, never voiced again


def test_words_wait_only_with_asr_rate(w):
    w.with_job(st_of("pass"))
    w.rates = {"asr": 1.0}
    a = w.next()
    assert (a.kind, a.on, a.argv) == ("words", "operator", None)
    assert f"make/narration/transcripts-{JOB}.json" in a.text
    w.rates = {}
    assert w.next().kind == "listen"
    # with transcripts filed: a word failure over a calibrated limit is voiced again (auto:words)
    w.rates = {"asr": 1.0}
    plan = json.loads(w.plan_path.read_text(encoding="utf-8"))
    shas = {e["take_id"]: f"{i:02d}" * 32 for i, e in enumerate(plan["takes"] + plan["frames"])}
    w.manifests = [{"schema": jobunits.V2, "takes": [{"take_id": t, "audio_sha256": shas[t]} for t in TAKES],
                    "frames": [{"take_id": "frame-closing", "audio_sha256": shas["frame-closing"]}]}]
    tr_ = {t: {"sha256": shas[t], "text": e["text"]} for t, e in ((e["take_id"], e) for e in plan["takes"] + plan["frames"])}
    tr_["f01s001-t02"]["text"] = "completely different words here"
    (w.root / narrloop.WORDS_FILE.replace("<job>", JOB)).write_text(json.dumps(tr_, ensure_ascii=False), encoding="utf-8")
    pd = w.root / "film" / "film-01" / "voice" / "takes"
    pd.mkdir(parents=True)
    (pd / "voicecheck-profile.narrator.json").write_text(json.dumps(calibrated()), encoding="utf-8")
    a = w.next()
    assert a.kind == "redo" and [(t["take_id"], t["reason"]) for t in a.order["takes"]] == [("f01s001-t02", "auto:words")]


def test_translation_order_is_labelled(w):
    translation(w)
    a = w.next("bn")
    assert a.order["role"] == "translation" and a.order["label"] == AI_LABEL
    translation_unlabelled(w)
    a = w.next("bn")
    assert a.kind == "held" and a.order is None
    w.rec.data["source"].pop("ai_translation")
    assert w.next("en").kind == "held"   # the takes plan is another language's


def simulate(w, mp, allowance, track_units):
    """make + a stub provider that always returns the same failing takes: every order is written, voiced, settled and
    imported, and the score never improves. Returns the actions in order and the orders written."""
    rounds = {}
    w.room, w.reserve = allowance, max(1, allowance // 10)

    def room(rec, root, lang, ledger_path, monthly=None):
        settled = sum(r["credits"] for r in eleven._load(ledger_path)["rows"] if r["status"] == "generated")
        left = max(0, allowance - settled)
        w.room = left
        return {"allowance": allowance, "settled": settled, "open": 0, "title_room": left,
                "ledger_available": BIG * 10, "room": left}

    mp.setattr(narrbudget, "room", room)
    seen, orders = [], []
    for _ in range(4 * eleven.MAX_ROUND + 4):
        a = w.next()
        check(a, w)
        seen.append(a.kind)
        if a.kind not in ("order", "redo"):
            return seen, orders
        orders.append(a.order)
        w.fulfil(*narrorder.write(w.root, a.order), job_id=JOB if a.kind == "order" else f"{JOB}-u{len(orders)}")
        if a.kind == "redo" and track_units:
            for unit, ts in UNIT_TAKES.items():
                if set(ts) & {t["take_id"] for t in a.order["takes"]}:
                    rounds[unit] = rounds.get(unit, 0) + 1
        w.job = {"job_id": JOB, "target": "film-01", "engine": "elevenlabs", "chunks": [{"job_id": JOB}]}
        w.st = st_of("redo", rounds)
    raise AssertionError(f"the loop did not stop: {seen}")


@pytest.mark.parametrize("track_units", [True, False])
def test_loop_terminates(w, monkeypatch, track_units):
    allowance = BIG
    seen, orders = simulate(w, monkeypatch, allowance, track_units)
    assert seen[-1] == "accept" and seen[0] == "order"
    per_take = {}
    for o in orders:
        for t in o["takes"]:
            per_take[t["take_id"]] = per_take.get(t["take_id"], 0) + 1
    assert max(per_take.values()) <= eleven.MAX_ROUND
    assert {t: n for t, n in per_take.items() if t in REDO_TAKES} == {t: eleven.MAX_ROUND for t in REDO_TAKES}
    assert sum(order_chars(narrloop.Action("x", "nobody", None, "", o, {})) for o in orders) <= allowance
    ledger = eleven._load(w.ledger)["rows"]
    for t in ALL:
        assert sum(r["take_id"] == t and r["status"] == "generated" for r in ledger) <= eleven.MAX_ROUND


def test_loop_stops_at_the_allowance(w, monkeypatch):
    allowance = FIRST_CHARS + LEN + LEN // 2   # the first pass and one redo take, not two
    seen, orders = simulate(w, monkeypatch, allowance, True)
    assert seen == ["order", "redo", "accept"]
    assert [t["take_id"] for t in orders[1]["takes"]] == [TAKES[0]]
    assert sum(sum(t["chars_untagged"] for t in o["takes"]) for o in orders) <= allowance


def test_next_action_is_pure(w):
    w.with_job(st_of("redo"))
    w.write_order()
    w.fulfil(*w.write_order())
    before = snapshot(w.root, w.ledger.parent)
    events = json.dumps(w.rec.data, sort_keys=True)
    for room in (0, LEN, BIG):
        w.room = room
        w.next()
    assert snapshot(w.root, w.ledger.parent) == before
    assert json.dumps(w.rec.data, sort_keys=True) == events


def test_next_action_never_writes_or_approves():
    """An AST scan of narrloop: no file write, no record event, no order write, no owner file or accept argv."""
    tree = ast.parse(inspect.getsource(narrloop))
    calls = {n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
    assert not calls & {"write_text", "write_bytes", "mkdir", "unlink", "rename", "touch", "event", "add_artifact",
                        "write", "rmtree", "dump", "reserve", "issue", "settle", "release"}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree)
                                                                       if isinstance(n, ast.Attribute)}
    assert not names & {"APPROVAL_FILE", "open"}
    for n in ast.walk(tree):
        if isinstance(n, ast.keyword) and n.arg == "argv" and isinstance(n.value, ast.List):
            for e in n.value.elts:
                assert not (isinstance(e, ast.Constant) and str(e.value).startswith(("--accept", "--redo", "--approve")))


def test_actions_and_wait_on():
    assert set(narrloop.ON) == set(narrloop.ACTIONS) and set(narrloop.ON.values()) <= set(WAIT_ON)
    assert narrloop.Action._fields == ("kind", "on", "argv", "text", "order", "detail")
