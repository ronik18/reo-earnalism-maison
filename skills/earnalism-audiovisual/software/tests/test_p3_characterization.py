"""Characterization of what `eav make` P3 must not change: the scene mix, the stills and music job bundles, the quote's
credits and film figures, and the waits of the four P2 goldens. The expected values are in fixtures/p3/frozen.json,
computed on the code before any P3 change by a one-off helper that is not committed. These tests call the real
functions and pin what they return; they are not red-green. Tasks 6-12 keep them passing."""
import hashlib
import json
from pathlib import Path

import pytest

from eav import colab_jobs, cue, makequote
from eav.budget import Ledger
from eav.record import Record

from tests._makeharness import FIXTURES, Harness
from tests._media import ff, sine_wav
from tests.test_colab_jobs import RATES
from tests.test_make_golden import CASES, KINDS, load_golden

FROZEN = Path(__file__).resolve().parent / "fixtures" / "p3" / "frozen.json"
TOTAL = 12.0
CUTS = [0.0, 2.5, 5.0, 6.0]
PEAK_AT = 7.0
MUSIC_SPEC = {"job_id": "music-frozen", "items": [{"key": "m", "prompt": "soft piano", "seed": 2, "duration_s": 60}]}
STILLS_SPEC = {"job_id": "stills-frozen", "items": [{"key": "a", "prompt": "a lamp", "seed": 1}, {"key": "b", "prompt": "a door", "seed": 2}]}


def frozen() -> dict:
    return json.loads(FROZEN.read_text(encoding="utf-8"))


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------------------------------------------ the computations
def scene_mix_result(d: Path, steer=None) -> dict:
    """cue.scene_mix over the tests/_media fixture stems, cuts and peak: the sha256 of the written mix and its
    measurements (the paths and the bed's name are the temp dir's, so only their content is kept)."""
    stems = d / "stems"
    stems.mkdir()
    sine_wav(stems / "drone.wav", 14.0, freq=146.83, amp=0.3)
    sine_wav(stems / "solo.wav", 14.0, freq=392.0, amp=0.2)
    sine_wav(stems / "phrase.wav", 14.0, freq=293.66, amp=0.25)
    voice = d / "voice.wav"
    ff("-f", "lavfi", "-i", f"aevalsrc=0.3*sin(2*PI*220*t)*lt(mod(t\\,3)\\,1.8):s=48000:d={TOTAL}", "-ac", "1", str(voice))
    out = d / "mix.wav"
    r = cue.scene_mix(voice, list(CUTS), PEAK_AT, {k: stems / f"{k}.wav" for k in ("drone", "solo", "phrase")},
                      [], [], out, TOTAL, steer)
    meta = {k: v for k, v in r.items() if k != "bed"}
    return {"mix_wav_sha256": sha(out.read_bytes()), "bed_wav_sha256": sha(Path(r["bed"]).read_bytes()), "mix": meta}


def bundle_sha(kind: str, spec: dict, tmp: Path) -> dict:
    """colab_jobs.build_job's inert bundle: the sha256 of its job.json and of the whole payload, sorted keys."""
    import zipfile
    tmp.mkdir()
    rec = Record.create(tmp / "rec", "garden-book", {"x": 1})
    ledger = Ledger(tmp / "ledger.json")
    out = tmp / "rec" / "jobs"
    out.mkdir()
    r = colab_jobs.build_job(kind, rec, spec, ledger, RATES, out, month="2026-11")
    with zipfile.ZipFile(r["inputs_zip"]) as z:
        raw = z.read("job.json")
        payload = json.loads(raw)
    return {"job_id": r["job_id"], "job_json_sha256": sha(raw),
            "payload_sha256": sha(json.dumps(payload, sort_keys=True).encode("utf-8"))}


def quote_figures(tmp: Path, slug: str) -> dict:
    h = Harness(tmp, slug, CASES[slug], source_kind=KINDS[slug])
    h.step()
    q = makequote.quote(h.root, h.langs, h.rates, eleven_ledger=h.eleven_ledger)
    return {"credits": q["eleven"]["credits"], "figure_usd": [f["figure_usd"] for f in q["films"]]}


def golden_waits(slug: str) -> list:
    """The golden's waits with the P3 owner input waits (the make-confirm rows, no gate) taken out. The goldens are walked
    with the owner's score arc confirmed on its default vcsl route, so what is left is the P2 transcript with the music
    and cue rows of that route (a local composition), not the P2 music rows."""
    return [[r["stage"], r["gate"], r["waiting_on"]] for r in load_golden(slug)["transcript"]
            if "make\\-confirm" not in r["next_pattern"]]


def no_arc_waits(tmp: Path, slug: str) -> list:
    """The (stage, gate, waiting_on) of a title with no confirmed score arc, walked live to the owner's G6 (see
    Harness.walk_before_p3): a title whose quote the owner decided before any proposal existed, so its waits are P2's."""
    h = Harness(tmp, slug, CASES[slug], source_kind=KINDS[slug])
    return [[r["stage"], r["gate"], r["waiting_on"]] for r in h.walk_before_p3()]


@pytest.mark.parametrize("slug", ["the-selfish-giant", "thakurda"])
def test_quote_credits_frozen(tmp_path, slug):
    got = quote_figures(tmp_path, slug)
    want = frozen()["quote"][slug]
    assert got == want
    assert got["credits"] == load_golden(slug)["quote"]["credits"]   # the P2 golden's quote block
    assert load_golden("thakurda")["quote"]["credits"] == 1414
    assert load_golden("the-selfish-giant")["quote"]["credits"] == frozen()["quote"]["the-selfish-giant"]["credits"]


@pytest.mark.parametrize("slug", sorted(CASES))
def test_p2_waits_frozen(tmp_path, slug):
    """Ruling (lane owner, Task 12): the Task 1 pin of the P2 waits stays exactly as P2 froze it for a title WITHOUT a
    confirmed score arc, walked live to G6. The pre-P3 titles are untouched: every wait, music and cue rows included."""
    got = no_arc_waits(tmp_path, slug)
    assert got == frozen()["p2_waits"][slug]
    assert frozen()["p2_waits"][slug]   # never an empty pin


@pytest.mark.parametrize("slug", sorted(CASES))
def test_confirmed_vcsl_arc_waits_frozen(slug):
    """The same waits for a title whose owner confirmed the score arc on its default vcsl route (the goldens): equal to
    P2's outside the music and cue rows. The local composition gives one operator spec row, no compute row for the
    music and an operator import row per scene in place of the two cue-spec waits, and nothing else moves."""
    got, p2 = golden_waits(slug), frozen()["p2_waits"][slug]
    assert got == frozen()["vcsl_arc_waits"][slug]
    assert got != p2
    first = p2.index(["film", None, "reviewer"]) + 3   # after the stills pick, the clips spec wait and the clips compute row
    assert p2[first - 2:first] == [["film", None, "operator"], ["film", None, "compute"]]
    assert got[:first] == p2[:first]
    assert got[-3:] == p2[-3:] and p2[-3] == ["watch", "G5", "reviewer"]
    assert [r for r in p2[first:-3] if r[2] == "compute"] != [] and [r for r in got[first:-3] if r[2] == "compute"] == []
    assert [r for r in p2[first:-3] if r[2] == "root"] == [r for r in got[first:-3] if r[2] == "root"]   # the clips review


