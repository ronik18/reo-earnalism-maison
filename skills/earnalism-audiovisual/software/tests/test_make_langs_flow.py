"""P4 Task 10: the derived-language lane in `make`. After the owner's G5 of the source language froze its pictures, a
derived language (`--langs bn,en`, en the AI translation) gets its own child root (`lang-root`), its own narration loop
and G3, its own measured timing and reviewer-approved shot plans (G4), the source's picked stills, clips and music adopted
by sha256 at 0 CU after R13, and its own film and G5. Its text is source.json translations[en] and nothing else: with none
the language is held (no wait, no row) and nothing is translated.

The bn+en fixture is the thakurda fixture with a placeholder translations.en whose paragraphs keep the source's anchors
and sentence counts (Latin placeholder words of the same lengths, so the stand-in narrator times it alike). The source
title is walked as the goldens walk it (its narration root's stub import, then G3); the child's narration runs through
the loop with a stand-in for root's ElevenLabs step on the child's own ledger (zero real credits). No network."""
import json
import re
import shutil
import subprocess
from pathlib import Path
from unittest import mock

import numpy as np
import pytest

from eav import (cli, eleven, episodes as episodes_mod, langtext, make, makequote, makestate, narration_bundle,
                 narrorder, orchestrate, quality, shotplan, text as text_mod)
from eav.record import Record, sha256_file

from tests._makeharness import OWNER, Harness, _in_process, network_blocked, no_network  # noqa: F401
from tests.test_eleven_import import CPS, RATE, _floor, _voiced, write_wav
from tests.test_p4_characterization import frozen

EN = "en"
CLEAN = 92.0
REDO_SHARE = 0.15   # as production rates.json (the tests state it; the en first pass fits the quote without it)
WORDS = ("the old man walked along a quiet river bank under evening light while children played near his "
         "house").split()


# ------------------------------------------------------------------------------------------------ the bn+en fixture
def _latin(text, k):
    """A Latin placeholder of `text`: every run of letters replaced by placeholder letters of the same length, every
    space and mark kept (the danda becomes a full stop), so sentences, clauses and breaths fall where the source's do."""
    def word(m):
        out = ""
        while len(out) < len(m.group(0)):
            out += WORDS[k[0] % len(WORDS)]
            k[0] += 1
        return out[:len(m.group(0))]
    return re.sub(r"[^\s।,;:!?\"'’‘—\-.]+", word, text).replace("।", ".")


def bnen(src) -> dict:
    """The source with a placeholder translations.en: the same units and anchors, the same sentence count per
    paragraph, and the spoken frames (data of the fixture, never made by eav)."""
    k = [0]
    tr = {"title": "Placeholder title", "author": "Placeholder author", "closing": "The end.", "units": []}
    for u in src["units"]:
        ps = []
        for p in u["paragraphs"]:
            t = _latin(p["text"], k)
            assert len(text_mod.sentences(t)) == len(text_mod.sentences(p["text"]))
            ps.append({"anchor_id": p["anchor_id"], "kind": p["kind"], "text": t})
        tr["units"].append({"unit_id": u["unit_id"], "paragraphs": ps})
    return {**src, "translations": {EN: tr}}


# ------------------------------------------------------------------------------------------------ root, owner, reviewer
class ChildRoot:
    """Root's ElevenLabs step in the child root, bound to the order make wrote there: the real eleven.reserve(order=),
    issue and settle on the child's own ledger (zero real credits), synthetic takes, the real import-take; and the real
    `score` command with a clean scripted measurement."""

    def __init__(self, h):
        self.h = h
        self.child = langtext.child_root(h.root, EN)
        self.audio = h.d / "eleven-audio-en"
        self.audio.mkdir(exist_ok=True)
        self.used = 0
        self.orders = []
        h.runner.effects["score"] = self.score

    @property
    def ledger(self):
        return make._eleven_ledger(Record.load(self.child))

    def plan(self):
        p = self.child / narrorder.DIR / "takes-film-01" / "takes-plan.json"
        return p, json.loads(p.read_text(encoding="utf-8"))

    def fulfil(self):
        h, child, ledger = self.h, self.child, self.ledger
        op = narrorder.open_order(child, eleven._load(ledger)["rows"], Record.load(child))
        assert op is not None, "root acts only on an open order make wrote"
        self.orders.append(op)
        plan_path, plan = self.plan()
        batch = h.d / f"scripts-en-{op['n']:03d}"
        for t in op["takes"]:
            rel = f"frames/{t['take_id'][6:]}.txt" if t["take_id"].startswith("frame-") else f"{t['take_id']}.txt"
            (batch / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(plan_path.parent / rel, batch / rel)
        with mock.patch.object(eleven, "ROSTER", h.roster):
            r = eleven.reserve(ledger, plan_path, batch, eleven.MONTHLY_CREDITS - self.used, order=Path(op["order_path"]))
        for tid, sha in r["new"]:
            row = next(x for x in eleven._load(ledger)["rows"] if x["take_id"] == tid and x["script_sha256"] == sha
                       and x["status"] == "reserved")
            eleven.issue(ledger, tid, sha=sha)
            self.used += row["chars"]
            eleven.settle(ledger, tid, f"gen-{tid}-{row['round']}", "flow-1", "session-1", row["chars"], self.used, sha=sha)
        entries = {e["take_id"]: e for e in list(plan["takes"]) + list(plan["frames"])}
        for t in op["takes"]:
            self.write(entries[t["take_id"]], seed=7 * op["n"])
        h.actors._cli("import-take", "film-01", "--root", child, "--manifest", plan_path, "--scripts", plan_path.parent,
                      "--audio", self.audio, "--engine", "elevenlabs", "--model", "eleven_v3", "--eleven-ledger", ledger)

    def write(self, entry, seed):
        if entry["take_id"].startswith("frame-"):
            parts = [_voiced(max(len(entry["text"]) / CPS, 0.6), 190.0, seed + 4)]
        else:
            plan = json.loads((self.child / "plan.json").read_text(encoding="utf-8"))
            sc = next(s for s in plan["plan"]["films"][0]["scenes"] if s["scene_id"] == entry["scene"])
            text, ps = eleven._pieces(sc, plan["language"], {})
            at = {(p["unit_key"], p["segment"]): text[p["start"]:p["end"]] for p in ps}
            parts = []
            for i, s in enumerate(entry["spans"]):
                if i:
                    parts.append(_floor(int(0.35 * RATE), seed + 10 + i))
                parts.append(_voiced(len(at[(s["unit_key"], s["segment"])].strip()) / CPS, 190.0, seed + 20 + i))
        x = np.concatenate([_floor(int(0.12 * RATE), seed + 1), *parts, _floor(int(0.12 * RATE), seed + 2)])
        write_wav(self.audio / f"{entry['take_id']}.wav", x)

    def scripted(self, units, wav_dir, voices, expressive, engine="parler", pause_units=()):
        return {"schema": quality.SCHEMA, "score": CLEAN, "categories": {c: float(w) for c, w in quality.WEIGHTS.items()},
                "flagged_per_category": {}, "lines": len(units), "minutes": 1.0, "expressive": bool(expressive),
                "quality_min": quality.QUALITY_MIN, "voice_medians": {}, "flagged": []}

    def score(self, argv):
        assert argv[0] == "score" and [a for a in argv if a.startswith("--")] == ["--root"], argv
        with mock.patch.object(quality, "score_narration", self.scripted), mock.patch.object(eleven, "ROSTER", self.h.roster):
            code, out = _in_process(argv)
        assert code == 0, out


def owner_approves_child(h, child):
    """The owner listens to the en takes and approves exactly them, in the child root (the source's approval is the
    source's: a G3 per language)."""
    h.actors._note("owner", "G3 en")
    rec = Record.load(child)
    job = cli._latest_job(rec, "narration", "film-01")
    rows, _ = cli._job_units(rec, job)
    digest = cli._takes_digest(cli._takes_sha256(rec, job, list(rows)))
    owner_file = h.d / cli.OWNER_RECORD
    owner_file.parent.mkdir(parents=True, exist_ok=True)
    with open(owner_file, "a", encoding="utf-8") as f:
        f.write(f"- {OWNER}: approved narration {job['job_id']} takes {digest[:12]}\n")
    (child / "maison").mkdir(exist_ok=True)
    (child / "maison" / narration_bundle.APPROVAL_FILE).write_text(json.dumps({
        "schema": narration_bundle.APPROVAL_SCHEMA_V2, "edition_slug": h.slug,
        "jobs": [{"job_id": job["job_id"], "takes_set_sha256": digest}],
        "owner_listen": {"listened_in_full": True}}), encoding="utf-8")


def reviewer_approves_child(h, child, scene):
    h.actors._note("reviewer", f"approve en {scene}")
    return h.actors._cli("plan-shots", "--root", child, "--film", 1, "--scene", scene, "--approve", "--by", "claude",
                         "--reviewer", "reviewer")


def operator_plans_child_episodes(h, child):
    """The operator's `episodes --plan` in the child, root's en episode names and root's turn review (as for the
    source film)."""
    h.actors._note("operator", "en episodes")
    h.actors._cli("episodes", "--root", child, "--film", 1, "--plan")
    fdir = child / "film" / "film-01"
    plan = json.loads((fdir / "episodes.plan.json").read_text(encoding="utf-8"))
    (fdir / "episode-names.json").write_text(json.dumps(
        {str(e["n"]): "The first part" if e["n"] == 1 else f"The first part {e['n']}" for e in plan["episodes"]}),
        encoding="utf-8")
    path = episodes_mod.review_path(child, 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "schema": episodes_mod.REVIEW_SCHEMA, "reviewer": episodes_mod.REVIEWER, "film": 1, "stub": True,
        "episodes": {str(e["n"]): {"no_shot_after_peak_resolves_turn": True, "ends_on_last_line": True}
                     for e in plan["episodes"]}}), encoding="utf-8")


# ------------------------------------------------------------------------------------------------ the source's media
def as_imported(h):
    """The stub compute leaves tiny files and no output artifacts. The real import records each output's sha256, its
    model and each Wan take's motion verdict, and a Wan take is CLIP_FRAMES at the shot's wan_res: that is done here
    for the source's imported stills and film_clips jobs, so its picks can be adopted as the real ones would be."""
    from eav.colab_jobs import FILM_REPO, STILLS_REPO
    rec = Record.load(h.root)
    have = {a["path"] for a in rec.data["artifacts"]}
    for j in cli._jobs(rec):
        if not j["imported"] or j["adopted"] or j["kind"] not in ("stills", "film_clips"):
            continue
        meta = {"job_id": j["job_id"], "job_kind": j["kind"], "stub": True,
                "model": {"repo": STILLS_REPO if j["kind"] == "stills" else FILM_REPO}}
        base = h.root / j["kind"] / j["job_id"]
        items = {i["key"]: i for i in cli._job_json(j).get("items") or []}
        for p in sorted(base.rglob("*")):
            rel = p.relative_to(h.root).as_posix()
            if not p.is_file() or rel in have or p.suffix not in (".png", ".json", ".mp4") or p.name.endswith(
                    ".motion.json"):
                continue
            if p.suffix == ".mp4":
                it = items[p.stem]
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                                f"testsrc2=s={it['width']}x{it['height']}:r=24:d={shotplan.CLIP_FRAMES / 24}",
                                "-frames:v", str(shotplan.CLIP_FRAMES), "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                                str(p)], check=True)
                mj = p.with_name(f"{p.stem}.motion.json")
                mj.write_text(json.dumps({"pass": True, "needs_review": False, "notes": [], "stub": True}),
                              encoding="utf-8")
                rec.add_artifact("motion_gate", mj, {**meta, "clip": p.name})
            rec.add_artifact(j["kind"], p, meta)


# ------------------------------------------------------------------------------------------------ the walk
def lang_of(h):
    return (makestate.load(h.root)["waiting"] or {}).get("lang")


def source_to_g5(tmp_path, source=bnen, share=REDO_SHARE):
    """The thakurda title (bn source, en derived) walked to the owner's G5 of the source, as the goldens walk it.
    `share`: the owner's redo share in the tmp rates.json (decided with the quote at G2); None leaves it out."""
    h = Harness(tmp_path, "thakurda", ["bn", EN])
    if source is not None:
        h.source.write_text(json.dumps(source(json.loads(h.source.read_text(encoding="utf-8"))), ensure_ascii=False),
                            encoding="utf-8")
    if share is not None:
        rates = json.loads(h.rates.read_text(encoding="utf-8"))
        h.rates.write_text(json.dumps({**rates, "eleven_redo_share": share}), encoding="utf-8")
    rows = h.drive(until_gate="G5", max_runs=60)
    assert (rows[-1]["stage"], rows[-1]["gate"], rows[-1]["waiting_on"]) == ("watch", "G5", "owner"), rows[-1]
    as_imported(h)
    for r in rows:
        r["lang"] = None
    return h, rows


def lane_walk(h, croot, stop=lambda row: False, max_runs=80) -> list:
    """make runs; each row the derived language waits on is met by its actor; stop at the source's G6, at `stop`, or
    at a wait no script covers."""
    rows = []
    for _ in range(max_runs):
        row = h.step()
        row["lang"] = lang_of(h)
        rows.append(row)
        if stop(row):
            break
        gate, on, nxt = row["gate"], row["waiting_on"], row["next"]
        if row["lang"] != EN:
            break
        if row["stage"] == "narration" and on == "root" and "voices order" in nxt:
            croot.fulfil()
        elif gate == "G3" and on == "owner":
            owner_approves_child(h, croot.child)
        elif gate == "G4" and on == "reviewer":
            reviewer_approves_child(h, croot.child, nxt.split("--scene ")[1].split()[0].rstrip(";"))
        elif on == "operator" and "plans the en film's episodes" in nxt:
            operator_plans_child_episodes(h, croot.child)
        elif on == "operator" and ("This run stopped after" in nxt or "nobody waits on it" in nxt):
            pass
        else:
            break
    return rows


def proj(rows) -> list:
    return [(r["stage"], r["gate"], r["waiting_on"]) for r in rows]


class Spy:
    """make's own commands (make._call) and every film-estimate hold orchestrate scanned, per root."""

    def __init__(self):
        self.make_calls, self.holds = [], []
        real_call, real_hold = make._call, orchestrate._film_estimate_hold

        def call(argv, runner, confirmed_cast=False):
            self.make_calls.append([str(a) for a in argv])
            return real_call(argv, runner, confirmed_cast=confirmed_cast)

        def hold(rec, root, config, i, steps, ledger, rates):
            out = real_hold(rec, root, config, i, steps, ledger, rates)
            self.holds.append((str(Path(root)), [s.state for s in steps if s.state in orchestrate.BUILD and s.argv],
                               [s.state for s in out if s not in steps]))
            return out
        self.patches = [mock.patch.object(make, "_call", call),
                        mock.patch.object(orchestrate, "_film_estimate_hold", hold)]

    def __enter__(self):
        for p in self.patches:
            p.start()
        return self

    def __exit__(self, *a):
        for p in self.patches:
            p.stop()


@pytest.fixture(scope="module")
def walked(tmp_path_factory):
    """bn+en walked once: the source to its G5 (approved by the owner), then the en lane to its own G5."""
    with network_blocked(), Spy() as spy:
        h, rows = source_to_g5(tmp_path_factory.mktemp("bnen"))
        modal_before = sorted(p.name for p in (h.av / "modal-requests").glob("*")) \
            if (h.av / "modal-requests").is_dir() else []
        h.actors.owner("G5")
        croot = ChildRoot(h)
        lane = lane_walk(h, croot, stop=lambda r: r["gate"] == "G5" and r["lang"] == EN)
        h.actors._note("owner", "G5 en")
        h.actors._cli("episodes", "--root", croot.child, "--film", 1, "--approve", "--by", OWNER, "--quote",
                      "watched, approved (scripted)")
        g6 = []
        for act in (h.actors.operator_bundles, None):
            g6.append({**h.step(), "lang": lang_of(h)})
            if act:
                act()
    return {"h": h, "rows": rows, "lane": lane, "croot": croot, "spy": spy, "modal_before": modal_before, "g6": g6}


# ------------------------------------------------------------------------------------------------ the tests
def test_held_language_adds_no_wait(tmp_path, no_network):
    """thakurda with no translations.en: the waits are Task 1's, row for row, and en is held (no row, no wait)."""
    h = Harness(tmp_path, "thakurda", ["bn", EN])
    rows = h.drive(until_gate="G6")
    want = frozen()["waits"]["thakurda"]
    assert proj(rows) == [tuple(w[:3]) for w in want]
    st = makestate.load(h.root)
    en = next(x for x in st["langs"] if x["lang"] == EN)
    assert en["status"] == "held_no_text" and en["label"] == makestate.AI_LABEL and "root" not in en
    assert not (h.root / langtext.CHILD_DIR).exists()
    assert make._lang_lines(st) == [f"en (AI translation): held, no text: source.json has no translations[en]; make "
                                    "never translates, invents or copies it"]


def test_derived_lane_starts_after_source_g5(walked):
    rows, lane = walked["rows"], walked["lane"]
    assert all(r["lang"] is None for r in rows)
    g5 = next(k for k, r in enumerate(rows) if r["gate"] == "G5")
    assert g5 == len(rows) - 1 and rows[g5]["waiting_on"] == "owner"   # the source's G5 outranks every derived row
    assert lane and all(r["lang"] == EN for r in lane)
    # make ran lang-root, split the en takes and wrote the en order in the run after the owner's G5: its first wait is
    # root's ElevenLabs step on that order, then en's own G3, the reviewer's en G4 rows, the operator's en episodes, en G5
    assert proj(lane) == [("narration", None, "root"), ("voice_listen", "G3", "owner"), ("film", "G4", "reviewer"),
                          ("film", "G4", "reviewer"), ("film", None, "operator"), ("watch", "G5", "owner")]
    assert "voices order make/narration/order-001.json" in lane[0]["next"]
    assert all(r["next"].startswith("en (AI translation): ") for r in lane)
    calls = [c[0] for c in walked["spy"].make_calls]
    assert calls.index("lang-root") < calls.index("split-takes") and calls.count("lang-root") == 1
    assert ["lang-root", "--root", str(walked["h"].root), "--lang", EN] in walked["spy"].make_calls


def test_g6_after_every_language_g5(walked):
    """After en's G5 (the owner's, in the child), G6 of each root: the source's first; a root whose G6 waits on the
    owner does not hold the other root's bundle."""
    g6 = walked["g6"]
    assert [(r["stage"], r["gate"], r["waiting_on"], r["lang"]) for r in g6] == [
        ("publish", "G6", "operator", None), ("publish", "G6", "operator", EN)]
    assert "nothing is staged or published by make" in g6[1]["next"]
    st = makestate.load(walked["h"].root)
    assert next(x for x in st["langs"] if x["lang"] == EN)["status"] == "done"


def test_derived_narration_is_its_own_loop(walked):
    h, croot = walked["h"], walked["croot"]
    child = croot.child
    assert child == h.root / "langs" / EN
    orders = [d for d, _ in narrorder.read_all(child)]
    assert orders and all(o["lang"] == EN and o["role"] == "translation" and o["label"] == makestate.AI_LABEL
                          for o in orders)
    assert not (h.root / narrorder.DIR).exists()   # the source's narration is its own (here root's pre-P4 import)
    plan_path, plan = croot.plan()
    assert plan_path.parent.parent == child / narrorder.DIR
    tr = json.loads((h.root / "source.json").read_text(encoding="utf-8"))["translations"][EN]
    words = {w for u in tr["units"] for p in u["paragraphs"] for w in re.findall(r"[a-z]+", p["text"])}
    script = (plan_path.parent / f"{plan['takes'][0]['take_id']}.txt").read_text(encoding="utf-8")
    assert re.findall(r"[a-z]+", script) and set(re.findall(r"[a-z]+", script)) <= words   # the translation's words
    assert not re.search(r"[ঀ-৿]", script)
    q = json.loads((h.root / "make" / "quote.json").read_text(encoding="utf-8"))
    en_row = next(r for r in q["langs"] if r["lang"] == EN)
    assert orders[0]["room"]["allowance"] == en_row["credits"] + en_row.get("reserve", 0)   # the source's decided en row
    child_rows = eleven._load(croot.ledger)["rows"]
    assert croot.ledger != h.eleven_ledger and child_rows
    assert {r["job_draft"] for r in child_rows} == {plan["job_draft"]}
    assert not [r for r in eleven._load(h.eleven_ledger)["rows"] if r.get("job_draft") == plan["job_draft"]]
    ordered = [e for e in Record.load(child).data["events"] if (e["stage"], e["result"]) == make.ORDER_EVENT]
    assert [e["detail"]["n"] for e in ordered] == [o["n"] for o in orders]


def test_derived_g3_is_owner_per_language(walked):
    h, lane, child = walked["h"], walked["lane"], walked["croot"].child
    g3 = [r for r in lane if r["gate"] == "G3"]
    assert len(g3) == 1 and (g3[0]["stage"], g3[0]["waiting_on"], g3[0]["lang"]) == ("voice_listen", "owner", EN)
    assert (h.root / "maison" / narration_bundle.APPROVAL_FILE).is_file()   # the source's G3 stood all along
    job = cli._latest_job(Record.load(child), "narration", "film-01")["job_id"]
    assert job in g3[0]["next"]
    assert [a for a in h.log if a["what"] == "G3 en"] and cli._approved_voice(Record.load(child), child, "film-01")["ok"]
    assert all(r["gate"] != "G3" for r in lane[lane.index(g3[0]) + 1:])


def test_derived_g3_not_passed_by_source_approval(tmp_path, no_network):
    """Before the owner listens to en, the source's approval does not pass en's G3, however often make runs."""
    h, _ = source_to_g5(tmp_path)
    h.actors.owner("G5")
    croot = ChildRoot(h)
    lane = lane_walk(h, croot, stop=lambda r: r["gate"] == "G3")
    assert (lane[-1]["stage"], lane[-1]["gate"], lane[-1]["waiting_on"], lane[-1]["lang"]) == \
        ("voice_listen", "G3", "owner", EN)
    for _ in range(2):
        again = h.step()
        assert (again["gate"], again["waiting_on"], lang_of(h)) == ("G3", "owner", EN)
    st = makestate.load(h.root)
    assert st["gates"]["G3"]["status"] == "passed"   # the source's own gate, unchanged by the en wait
    assert st["waiting"] == {**st["waiting"], "gate": "G3", "on": "owner", "lang": EN}
    assert cli._approved_voice(Record.load(croot.child), croot.child, "film-01") is None


def test_derived_shot_plan_waits_on_reviewer(walked):
    h, lane, child, spy = walked["h"], walked["lane"], walked["croot"].child, walked["spy"]
    scenes = [sc["scene_id"] for sc in cli._plan(Record.load(child))["plan"]["films"][0]["scenes"]]
    g4 = [r for r in lane if r["gate"] == "G4"]
    assert [r["next"].split("--scene ")[1].split()[0].rstrip(";") for r in g4] == scenes
    assert all(r["waiting_on"] == "reviewer" and r["lang"] == EN for r in g4)
    for sid in scenes:
        sp = shotplan.require_approved(child / "film" / "film-01", sid)
        assert (sp["approved"]["by"], sp["approved"]["reviewer"]) == ("claude", "reviewer")   # the actor's, not make's
        inputs = [e["detail"] for e in Record.load(child).data["events"]
                  if (e["stage"], e["result"]) == make.INPUT_EVENT_LANG and e["detail"]["scene"] == sid]
        assert len(inputs) == 1 and "approved" not in json.loads(
            (child / inputs[0]["path"]).read_text(encoding="utf-8"))
    assert not [c for c in spy.make_calls + h.runner.calls if c[0] == "plan-shots" and "--approve" in c]
    assert [a["what"] for a in h.log if a["actor"] == "reviewer" and "en" in a["what"]] == \
        [f"approve en {s}" for s in scenes]


def _picked(h):
    """{sha256} of the source's picked stills, Wan clips and depth maps of film-01."""
    rec = Record.load(h.root)
    out = set()
    for sc in cli._plan(rec)["plan"]["films"][0]["scenes"]:
        from eav import langedit
        for m in langedit.parent_media(rec, 1, sc["scene_id"]).values():
            out |= {m["still"]["sha256"]} if m["still"] else set()
            out |= {t["sha256"] for t in (m["clip"] or {}).get("takes") or []}
            out |= {m["depth"]["sha256"]} if m["depth"] else set()
    return out


def test_adoption_uses_source_picks_by_sha(walked):
    h, child = walked["h"], walked["croot"].child
    crec = Record.load(child)
    adopted = [a for a in crec.data["artifacts"] if a["kind"] == cli.ADOPT_JOB]
    assert adopted
    bound, music, licences = set(), set(), set()
    for a in adopted:
        doc = json.loads((child / a["path"]).read_text(encoding="utf-8"))
        assert doc["spent_cu"] == 0
        for rel, sha in doc["files"].items():
            (licences if rel == "licences.json" else music if doc["kind"] == "music" else bound).add(sha)
    assert bound == _picked(h)
    src = Record.load(h.root)
    assert music == {a["sha256"] for a in src.data["artifacts"] if a["kind"] == "music"
                     and a["path"].endswith(".wav")}
    # the source's owned-composition records travel with the adopted stems (R6): cue re-verifies them in the child
    assert licences and licences == {a["sha256"] for a in src.data["artifacts"] if a["kind"] == "music"
                                     and a["path"].endswith("/licences.json")}
    from eav import cue
    for j in (j for j in cli._jobs(crec) if j["adopted"] and j["kind"] == "music"):
        assert (child / "music" / j["job_id"] / "licences.json").is_file()
        assert cue.stem_licence_problems(child / "music" / j["job_id"], composed=True) == []
    specs = sorted((child / make.ADOPT_DIR).glob("*.json"))
    assert [p.stem for p in specs] == [sc["scene_id"] for sc in cli._plan(crec)["plan"]["films"][0]["scenes"]]
    for p in specs:
        assert "reason" not in json.loads(p.read_text(encoding="utf-8"))


def test_changed_source_pick_reopens_derived_scene(tmp_path, no_network):
    h, _ = source_to_g5(tmp_path)
    h.actors.owner("G5")
    croot = ChildRoot(h)
    lane = lane_walk(h, croot, stop=lambda r: r["gate"] == "G4" and "--scene f01s002" in r["next"])
    assert (lane[-1]["gate"], lane[-1]["lang"]) == ("G4", EN)
    sid = "f01s001"   # approved by the reviewer and adopted by make in the run that printed f01s002's G4
    assert [j for j in make._adopted(Record.load(croot.child), "film-01", sid)]
    # the owner picks again in the source: a second candidate of one still, recorded as the import records a candidate
    rec = Record.load(h.root)
    job = next(j for j in cli._jobs(rec) if j["kind"] == "stills" and not j["adopted"])
    sp = shotplan.require_approved(h.root / "film" / "film-01", sid)
    n = cli._still_shots(sp)[0]["n"]
    from tests._shotflow import noise_png
    new = h.root / "stills" / job["job_id"] / f"{sid}-{n}--c2.png"
    noise_png(new, seed=4242, size=(64, 36))
    shutil.copyfile(new.with_name(f"{sid}-{n}--c1.gate.json"), new.with_name(f"{sid}-{n}--c2.gate.json"))
    for f in (new, new.with_name(f"{sid}-{n}--c2.gate.json")):
        rec.add_artifact("stills", f, {"job_id": job["job_id"], "job_kind": "stills", "stub": True})
    picks = h.d / "repick.json"
    picks.write_text(json.dumps({f"{sid}-{s['n']}": (2 if s["n"] == n else 1) for s in cli._still_shots(sp)}),
                     encoding="utf-8")
    h.actors._note("owner", "re-pick")
    h.actors._cli("pick", "--root", h.root, "--job", job["job_id"], "--choices", picks)
    assert cli._scene_picks(Record.load(h.root), "film-01", sid)[f"{sid}-{n}"]["sha256"] == sha256_file(new)
    rows = lane_walk(h, croot, max_runs=6)
    reopened = [r for r in rows if r["lang"] == EN and r["waiting_on"] == "root" and f"scene {sid}" in r["next"]
                and "stale" in r["next"]]
    assert reopened, rows
    crec = Record.load(croot.child)
    assert not [a for a in crec.data["artifacts"] if a["kind"] == "scene_film" and a["meta"].get("scene") == sid]
    spec = json.loads((croot.child / make.ADOPT_DIR / f"{sid}.json").read_text(encoding="utf-8"))
    assert spec["stills"][f"{sid}-{n}"]["sha256"] != sha256_file(new)   # nothing re-adopted silently
    assert not (croot.child / make.ADOPT_DIR / f"{sid}-2.json").exists()


def test_child_root_builds_no_gpu_job(walked):
    h, child, spy = walked["h"], walked["croot"].child, walked["spy"]
    crec = Record.load(child)
    built = [j for j in cli._jobs(crec) if j["kind"] in ("stills", "film_clips", "music") and not j["adopted"]]
    assert built == []
    assert {j["kind"] for j in cli._jobs(crec) if j["adopted"]} == {"stills", "film_clips", "music"}
    led = cli._estimate_ledger(crec).path   # the child's allowance ledger: its narration import only, 0 units
    rows = json.loads(led.read_text(encoding="utf-8")) if led.is_file() else []
    assert all(r["job_id"].startswith("narration-") and not r.get("units") for r in rows)
    after = sorted(p.name for p in (h.av / "modal-requests").glob("*")) if (h.av / "modal-requests").is_dir() else []
    assert after == walked["modal_before"]
    mine = [x for x in spy.holds if x[0] == str(child)]
    assert mine and all(builds == [] and added == [] for _, builds, added in mine)
    assert any(a["kind"] == "film" for a in crec.data["artifacts"])   # the child film was cut


def test_make_never_runs_lang_steps_it_may_not(walked):
    h, spy = walked["h"], walked["spy"]
    assert spy.make_calls and all(c[0] in make.MAKE_ALLOWED for c in spy.make_calls)
    adopts = [c for c in spy.make_calls if c[0] == "adopt"]
    assert adopts and all("--reason" not in c for c in adopts)
    assert all(not a.startswith("--accept") and a not in make.MAKE_REFUSED for c in spy.make_calls for a in c[1:])
    assert not [c for c in h.runner.calls if c[0] in ("pick", "bundle-audio", "import-take", "eleven", "rebase-source",
                                                       "make-quote", "make-confirm", "film-estimate")]
    child = walked["croot"].child
    events = Record.load(child).data["events"]
    assert not [e for e in events if (e["stage"], e["result"]) == ("quality", "accepted")]
    owner = [e for e in events if (e["stage"], e["result"]) == ("episodes", "owner_approved")]
    assert len(owner) == 1 and owner[0]["detail"]["by"] == OWNER   # the scripted owner's en G5, after make stopped
    assert [a["what"] for a in h.log].count("G5 en") == 1
    assert not [c for c in h.runner.calls if "--approve" in c and c[0] != "episodes"]
    assert not [e for e in events if e["stage"] == "make" and "rebase" in e["result"]]


def test_label_and_child_root_on_the_derived_row(walked):
    st = makestate.load(walked["h"].root)
    bn, en = (next(x for x in st["langs"] if x["lang"] == c) for c in ("bn", EN))
    assert (bn["label"], bn.get("root"), bn.get("status")) == (None, None, None)
    assert (en["label"], en["ai_translation"], en["root"]) == (makestate.AI_LABEL, True, "langs/en")
    assert makestate.validate(st) == []
    src = Record.load(walked["croot"].child).data["source"]
    assert (src["ai_translation"], src["label"]) == (True, makestate.AI_LABEL)


def test_no_adoption_without_r13(walked):
    """A source chain shorter than the en shot it would cover: make adopts nothing and names R13 (root's wait)."""
    from eav import langedit
    h, child = walked["h"], walked["croot"].child
    rec, crec = Record.load(h.root), Record.load(child)
    sid = "f01s001"
    real = langedit.parent_media(rec, 1, sid)
    short = {n: ({**m, "clip": {**m["clip"], "frames": 1}} if m["clip"] else m) for n, m in real.items()}
    assert any(m["clip"] for m in real.values())
    with mock.patch.object(make, "_adopted", return_value=[]), \
            mock.patch.object(langedit, "parent_media", return_value=short):
        step, act = make._scene_prep(h.root, rec, child, crec, EN, 1, sid, "stills_build")
    assert (step.state, step.waiting_on, act) == ("lane_held", "root", None) and "R13" in step.text
    with mock.patch.object(make, "_adopted", return_value=[]):
        step, act = make._scene_prep(h.root, rec, child, crec, EN, 1, sid, "stills_build")
    assert step.state == "adopt" and act[0] == "adopt" and act[3][:2] == ["adopt", "--spec"]


def test_unaligned_text_is_roots_wait_and_never_guessed(tmp_path, no_network):
    def broken(src):
        doc = bnen(src)
        ps = doc["translations"][EN]["units"][0]["paragraphs"]
        ps[2]["text"] = " "   # a paragraph of the source with no text in the translation
        return doc
    h = Harness(tmp_path, "thakurda", ["bn", EN])
    h.source.write_text(json.dumps(broken(json.loads(h.source.read_text(encoding="utf-8"))), ensure_ascii=False),
                        encoding="utf-8")
    h.drive(until_gate="G2")
    rec = Record.load(h.root)
    lw = make._lane(h.root, rec, EN, orchestrate.load_config(h.root), None, h.rates, None, "CMD")
    assert (lw.status, lw.stage, lw.on, lw.act) == ("unaligned", "narration", "root", None)
    anchor = json.loads((h.root / "source.json").read_text(encoding="utf-8"))["units"][0]["paragraphs"][2]["anchor_id"]
    assert anchor in lw.text and "rebase-source" in lw.text and "book production" in lw.text
    assert not (h.root / langtext.CHILD_DIR).exists()
    held = make._lane(h.root, rec, "xx", {}, None, h.rates, None, "CMD")
    assert (held.status, held.stage, held.act) == ("held_no_text", None, None)


def test_quote_credits_equal_first_pass_order_chars_for_derived_language(walked):
    """The en row the owner decided is exactly what the child's first-pass order carries: every take and frame of the
    child's own takes plan, none more (so the first pass always fits the approved allowance)."""
    h, croot = walked["h"], walked["croot"]
    q = json.loads((h.root / "make" / "quote.json").read_text(encoding="utf-8"))
    en_row = next(r for r in q["langs"] if r["lang"] == EN)
    first = [d for d, _ in narrorder.read_all(croot.child) if d["kind"] == "first"]
    assert len(first) == 1
    assert sum(t["chars_untagged"] for t in first[0]["takes"]) == en_row["credits"]
    _, plan = croot.plan()
    assert sum(e["chars"] for e in list(plan["takes"]) + list(plan["frames"])) == en_row["credits"]


def test_derived_first_pass_fits_the_quote_without_a_redo_share(tmp_path, no_network):
    """No eleven_redo_share at all: the en first pass is still ordered (never a requote), within the decided row."""
    h, _ = source_to_g5(tmp_path, share=None)
    assert makequote.REDO_SHARE_KEY not in json.loads(h.rates.read_text(encoding="utf-8"))
    h.actors.owner("G5")
    croot = ChildRoot(h)
    row = lane_walk(h, croot, stop=lambda r: True)[0]
    assert (row["stage"], row["gate"], row["waiting_on"], row["lang"]) == ("narration", None, "root", EN), row["next"]
    assert "voices order make/narration/order-001.json" in row["next"]
    [order] = [d for d, _ in narrorder.read_all(croot.child)]
    assert sum(t["chars_untagged"] for t in order["takes"]) <= order["max_credits"] == order["room"]["allowance"]


def _untitled(src):
    """bnen with translations.en naming no title and no author (its closing kept)."""
    doc = bnen(src)
    for k in ("title", "author"):
        doc["translations"][EN].pop(k)
    return doc


def test_untitled_translation_names_the_missing_field_and_its_source(tmp_path, no_network):
    """translations[en] names no title or author: the en wait names those fields and where they come from (the cleared
    export's translations[en]), never orchestrate.json, whose title and author are the source language's."""
    h, _ = source_to_g5(tmp_path, source=_untitled)
    h.actors.owner("G5")
    croot = ChildRoot(h)
    row = lane_walk(h, croot, stop=lambda r: True)[0]
    assert (row["stage"], row["gate"], row["waiting_on"], row["lang"]) == ("narration", None, "root", EN), row["next"]
    assert 'translations[en] has no spoken "title" or "author"' in row["next"], row["next"]
    assert "orchestrate.json" not in row["next"] and "rebase-source" in row["next"]
    assert not (croot.child / narrorder.DIR).exists()   # nothing split, nothing ordered


def test_child_config_takes_the_frames_as_split_takes_reads_them(tmp_path):
    """The child's title and author come from its source.json, else its first unit's (as split-takes and the quote read
    them), never from the source language's orchestrate.json; a field none names is left out (the wait names it)."""
    child = tmp_path / "child"
    child.mkdir()
    (child / "source.json").write_text(json.dumps({"closing": "The end.", "units": [
        {"unit_id": "u1", "title": "A unit title", "author": "A unit author", "paragraphs": []}]}), encoding="utf-8")
    cfg = make._child_config(child, {"title": "Source title", "author": "Source author", "closing": "x", "logo": "l"})
    assert (cfg["title"], cfg["author"], cfg["closing"], cfg["logo"]) == ("A unit title", "A unit author", "The end.",
                                                                           "l")
    (child / "source.json").write_text(json.dumps({"closing": "The end.", "units": [{"unit_id": "u1"}]}),
                                       encoding="utf-8")
    cfg = make._child_config(child, {"title": "Source title", "author": "Source author", "logo": "l"})
    assert "title" not in cfg and "author" not in cfg
    assert make._frames_missing(cfg) == ["title", "author"]
