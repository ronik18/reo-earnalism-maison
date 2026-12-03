"""The narration quality loop. This part is the words check: a pure function over transcripts an operator may later
supply (`WORDS_FILE`). It never runs ASR, never calls the network or a model. A take with no transcript, or with one made
for other bytes, is `not_run` and is never counted as a pass. The limit is `voicecheck.words_threshold(profile)`: the
calibrated median plus margin, or, with fewer than `WORDS_MIN_TAKES` accepted takes, a provisional limit under which an
over-limit CER is a listen flag and never a fail. No number is typed here.
"""
from . import voicecheck
from .makestate import NARRATION_ACTIONS

ACTIONS = NARRATION_ACTIONS
WORDS_FILE = "make/narration/transcripts-<job>.json"


def words_due(rates) -> bool:
    """True only when `rates.json` names an `asr` rate (root's R9). No default: without it the loop never waits on words."""
    return "asr" in (rates or {})


def _rows(transcripts) -> dict:
    t = transcripts if isinstance(transcripts, dict) else {}
    if t.get("schema") == voicecheck.TRANSCRIPT_SCHEMA and isinstance(t.get("takes"), dict):
        return t["takes"]
    return t


def words_flags(transcripts, takes_plan, takes_sha, prof) -> dict:
    """{"run": {take_id: cer}, "fail": {take_id: cer}, "listen": [take_id], "not_run": [take_id], "provisional": bool}.

    `transcripts`: `{stem: {"sha256", "text"}}` (or the whole transcripts.json); `takes_plan`: the takes plan (`takes`,
    `frames`, each with `take_id` and `text`); `takes_sha`: `{take_id: sha256 of the imported take file}`; `prof`: the
    voicecheck profile. Only a take whose transcript was made for exactly its imported bytes is run."""
    limit, provisional = voicecheck.words_threshold(prof or {})
    rows = _rows(transcripts)
    run, fail, listen, not_run = {}, {}, [], []
    for t in list(takes_plan.get("takes") or []) + list(takes_plan.get("frames") or []):
        tid = t["take_id"]
        row = rows.get(tid)
        sha = (takes_sha or {}).get(tid)
        if not sha or not isinstance(row, dict) or row.get("sha256") != sha or not isinstance(row.get("text"), str):
            not_run.append(tid)
            continue
        c = voicecheck.cer(t["text"], row["text"])
        run[tid] = c
        if c > limit:
            if provisional:
                listen.append(tid)
            else:
                fail[tid] = c
    return {"run": run, "fail": fail, "listen": listen, "not_run": not_run, "provisional": provisional}
