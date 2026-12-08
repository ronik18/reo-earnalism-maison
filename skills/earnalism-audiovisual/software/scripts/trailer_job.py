#!/usr/bin/env python3
"""Build ONE narration job (Indic Parler-TTS) from a list of custom lines, each line in its own owner-selected voice.

The brand trailer's lines (production/social/trailer/narration.json, schema earnalism.trailer_narration.v1) are a
Bengali line in bn_riya and English lines in en_tisha. `eav job narration` voices a film plan's scenes in one preset
and `eav audition` casts a story's passages; neither takes custom lines in two roster voices. This script builds the
same prepared-rows job `eav audition` builds (spec["units"] + spec["audition"], target `audition`), so the build,
ledger reservation, modal-request, modal-fetch and import run unchanged and import writes
audition/<job_id>/<Speaker>/line-NN.wav (one take per line).

It changes no word: the text of every unit is the line's text byte for byte, and every unit's description is its
voice's `story` preset from the roster byte for byte (references: skills/earnalism-audiobook-go-live/references/
final-voice-roster.json). A voice that is not an active, owner-final roster profile, a generation setting that
differs between the voices, a window the line cannot fit by a wide margin, or a forecast over the caps stops it
before anything is reserved.

  python3 trailer_job.py --root <title root> --lines <narration.json> --rates <rates.json> [--job-id ID] [--dry-run]

--dry-run prints the units, the timing estimate and the forecast and writes nothing (no ledger row, no bundle).
Without it the script reserves the Colab CU forecast on the title root's pinned ledger exactly as `eav job` does;
`eav modal-request` then moves the reservation to Modal and releases the rest of it.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
SOFTWARE = HERE.parents[1]
sys.path.insert(0, str(SOFTWARE))

from eav import budget, colab_jobs, cli, modal_run  # noqa: E402
from eav.record import sha256_file  # noqa: E402

SCHEMA = "earnalism.trailer_narration.v1"
PASSAGE = "line-{:02d}"
PAUSE_AFTER_MS = 400              # as the casting audition's rows
WORDS_PER_S = 2.5                 # Parler speech, the lead's figure (the check below is advisory, never a gate)
CPS = {"en": 13.0, "bn": 13.0}    # references/languages.json passage_cps_estimate (an ESTIMATE)
LEAD_S = 0.3                      # attack and tail of a take


def _lines(path: Path) -> list:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA:
        raise ValueError(f"{path} is not {SCHEMA}")
    lines = doc.get("lines")
    if not isinstance(lines, list) or not lines:
        raise ValueError(f"{path} has no lines")
    out = []
    for n, ln in enumerate(lines, 1):
        text, voice, lang = ln.get("text"), ln.get("voice"), ln.get("language")
        if not isinstance(text, str) or not text.strip() or text != text.strip():
            raise ValueError(f"line {n} has no text (or text with outer whitespace)")
        if not all(isinstance(ln.get(k), (int, float)) for k in ("start_s", "end_s")) or ln["end_s"] <= ln["start_s"]:
            raise ValueError(f"line {n} has no valid start_s/end_s window")
        out.append({"n": n, "text": text, "voice": voice, "language": lang,
                    "window_s": round(ln["end_s"] - ln["start_s"], 3), "start_s": ln["start_s"], "end_s": ln["end_s"]})
    return out


def _voices(lines: list) -> dict:
    """{profile_id: (speaker, description, generation)} for the profiles the lines name, from the roster."""
    roster = json.loads(cli.ROSTER.read_text(encoding="utf-8"))
    final, active = roster.get("owner_profile_selection_final") is True, set(roster.get("active_profiles") or [])
    out = {}
    for pid in sorted({ln["voice"] for ln in lines}):
        prof = (roster.get("profiles") or {}).get(pid)
        if not prof or pid not in active or not final:
            raise ValueError(f"voice {pid!r} is not an active, owner-final profile of {cli.ROSTER.name}; "
                             "ask the owner, never substitute")
        preset = prof["presets"]["story"]
        out[pid] = (prof["speaker"], preset["description"],
                    {k: preset[k] for k in colab_jobs.GENERATION_KEYS if k in preset})
    gens = {json.dumps(g, sort_keys=True) for _, _, g in out.values()}
    if len(gens) != 1:
        raise ValueError("the voices' pinned generation settings differ; one job has one setting. Build one job per voice")
    return out


def _estimate(ln: dict) -> float:
    words = len(ln["text"].split())
    by_words = words / WORDS_PER_S + LEAD_S
    by_chars = len(ln["text"].replace(" ", "")) / CPS.get(ln["language"], 13.0) + LEAD_S
    return round(max(by_words, by_chars), 2)


def build(args) -> int:
    root = Path(args.root)
    lines_path = Path(args.lines)
    lines = _lines(lines_path)
    voices = _voices(lines)
    gen = next(iter(voices.values()))[2]
    rows, passages = [], []
    for ln in lines:
        speaker, description, _ = voices[ln["voice"]]
        passage = PASSAGE.format(ln["n"])
        rows.append({"unit_key": f"{speaker.lower()}-{passage}", "text": ln["text"], "description": description,
                     "pause_after_ms": PAUSE_AFTER_MS, "voice": speaker})
        est = _estimate(ln)
        passages.append({"passage": passage, "unit_key": passage, "voice": ln["voice"], "speaker": speaker,
                         "language": ln["language"], "text": ln["text"], "window_s": ln["window_s"],
                         "start_s": ln["start_s"], "end_s": ln["end_s"], "estimate_s": est})
    print(f"{len(rows)} units, {len(voices)} voices: "
          + ", ".join(f"{pid} ({sp})" for pid, (sp, _, _) in voices.items()))
    over = []
    for p in passages:
        flag = "OVER WINDOW" if p["estimate_s"] > p["window_s"] else "fits"
        if flag != "fits":
            over.append(p["passage"])
        print(f"  {p['passage']}  {p['speaker']:<6} {p['language']}  window {p['window_s']:.1f} s  "
              f"estimate {p['estimate_s']:.1f} s ({flag})  {p['text']}")

    rec = cli._record(root)
    plan = cli._plan(rec)
    digest = hashlib.sha256(json.dumps({"units": rows, "generation": gen}, sort_keys=True,
                                       ensure_ascii=False).encode("utf-8")).hexdigest()
    job_id = args.job_id or f"brand-trailer-narration-{digest[:8]}"
    taken = {j["job_id"] for j in cli._jobs(rec)} | {j["chunk"]["group"] for j in cli._jobs(rec) if j["chunk"]}
    if job_id in taken:
        raise cli.Stop(f"job {job_id} (these lines and voices) is already built",
                       f"{cli.PROG} status --root {rec.root}; or --job-id <new id> for a fresh take")
    spec = {"units": rows, "preset": {"description": "", **gen}, "job_id": job_id,
            "audition": {"from": rec.data["title_slug"], "cast_sha256": sha256_file(lines_path),
                         "source_revision": rec.data["source"]["revision_id"], "passages": passages,
                         "speakers": {"female": [sp for sp, _, _ in voices.values()]}}}
    rates = json.loads(Path(args.rates).read_text(encoding="utf-8"))
    try:
        compute = colab_jobs.derive_compute("narration", spec, rates, colab_jobs.job_items("narration", spec))
    except ValueError as e:
        raise cli.Stop(f"job not built: {e}", "Use the measured rates.json (references/compute-budget.md)")
    if budget.forecast_seconds(compute, rates) > colab_jobs.MAX_CHUNK_SECONDS:
        raise cli.Stop("the job is forecast over one session", "Split the lines into two jobs")
    ledger, month = cli._ledger(rec, args), cli._month()
    units_cu = budget.forecast(compute, rates)
    remaining = cli._remaining(ledger, rec, month)
    print(f"job {job_id}: forecast {units_cu:.2f} CU (Colab accounting), {remaining:.2f} CU left under the caps; "
          f"{budget.forecast_seconds(compute, rates):.0f} s of GPU time forecast")
    if units_cu > remaining:
        raise cli.Stop(f"Budget exceeded: forecast {units_cu:.2f} CU > remaining {remaining:.2f} CU. "
                       "Nothing was reserved or written.", "Hold the job and ask the owner.", code=3)
    if args.dry_run:
        print("dry run: nothing was reserved or written.")
        return 0
    try:
        result = colab_jobs.build_job("narration", rec, spec, ledger, rates, rec.root / "jobs", month=month)
    except budget.BudgetExceeded as e:
        raise cli.Stop(f"Budget exceeded: {e}. Nothing was written.", "Hold the job and ask the owner.", code=3)
    except (ValueError, FileExistsError, KeyError) as e:
        raise cli.Stop(f"job not built: {e}", "Fix the input it names and rerun")
    rec.event("cli", "job_target", {"job_id": result["job_id"], "target": cli.AUDITION_TARGET, "kind": "narration"})
    p = modal_run.plan(result["notebook"], result["inputs_zip"])
    print(f"Built narration job {result['job_id']} (target {cli.AUDITION_TARGET}): {len(rows)} takes, one per line; "
          f"{result['forecast_units']:.2f} CU reserved on the ledger (modal-request releases what Colab never used).")
    print(f"Modal forecast: gpu {p['gpu']}, expected {p['forecast_seconds']} s = US${p['forecast_usd']:.4f}; "
          f"time limit {p['timeout_seconds']} s; WORST CASE US${p['worst_usd']:.4f} (the figure the caps are checked "
          "against and modal-request writes as the pending row).")
    if over:
        print("Windows likely exceeded (estimate): " + ", ".join(over) + "; fit them in the picture edit, never by "
              "changing words.")
    print(f"Next: {cli.PROG} modal-request {result['job_id']} --root {rec.root} --colab-units 0")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True)
    ap.add_argument("--lines", required=True, help="narration.json (earnalism.trailer_narration.v1)")
    ap.add_argument("--rates", required=True)
    ap.add_argument("--ledger", default=None, help="as on eav: must equal the ledger pinned at init")
    ap.add_argument("--job-id", default=None)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    try:
        return build(args)
    except cli.Stop as e:
        print(f"STOP: {e}\nNext: {e.next_action}")
        return e.code
    except (OSError, ValueError, KeyError) as e:
        print(f"STOP: {type(e).__name__}: {e}\nNext: fix the named input and rerun")
        return 2


if __name__ == "__main__":
    sys.exit(main())
