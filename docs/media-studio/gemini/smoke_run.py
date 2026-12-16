"""Gemini smoke tests through the shared provider spend ledger (owner authorisation, 16 Dec 2026).

At most four generateContent requests in total (text, image, audio, video), one attempt each, no retry, 60 s each,
maxOutputTokens 64 (Google's documentation: the cap includes thinking tokens), lowest thinking level, no tools.
All four worst cases are reserved before the first request is sent; the aggregate must stay within US$0.02 or
nothing is sent. The key is added by the network proxy: this script reads no key, header or environment value.

  python3 docs/media-studio/gemini/smoke_run.py FIXTURES_DIR            # plan only: nothing reserved, nothing sent
  python3 docs/media-studio/gemini/smoke_run.py FIXTURES_DIR --go       # reserve, send, settle, write evidence
"""
import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "skills" / "earnalism-audiovisual" / "software"))
from eav import provider_spend as ps  # noqa: E402

MODEL = "gemini-3.1-flash-lite"
MODEL_VERSION = "3.1-flash-lite-05-2026"          # from the recorded models.list
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
CAP = Decimal("0.02")
GEN = {"maxOutputTokens": 64, "thinkingConfig": {"thinkingLevel": "minimal"}}
EVIDENCE = REPO / "docs" / "media-studio" / "gemini" / "smoke-20261216.json"
RECEIPT = ps.DEFAULT_LEDGER.parent / "gemini-readiness.json"
RUN = "gemini-smoke-20261216"

# name, fixture file and MIME type, prompt, worst-case input tokens by modality, expected answer (lower-case regex)
TESTS = [
    ("text", None, None, "What is 17 + 25? Reply with only the number.",
     {"text": 200}, r"^\W*42\W*$", "42"),
    ("image", "image.png", "image/png",
     "This image shows one digit on a coloured card. Reply with exactly two words: the card's colour, then the digit "
     "as a numeral.", {"text": 200, "image": 2500}, r"yellow\W+8\b", "yellow 8"),
    ("audio", "audio.wav", "audio/wav", "Transcribe the spoken words exactly. Reply with the transcript only.",
     {"text": 200, "audio": 500}, r"code\s*word is pineapple", "The code word is pineapple."),
    ("video", "video.mp4", "video/mp4",
     "Two words appear in this video, one after the other. Reply with only the two words in the order they appear, "
     "separated by a space.", {"text": 200, "video": 4000}, r"^\W*cat\W+dog\W*$", "CAT DOG"),
]


def utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def build(fixtures: Path):
    out = []
    for name, fname, mime, prompt, tokens, pattern, expected in TESTS:
        parts, source = [], prompt.encode()
        if fname:
            source = (fixtures / fname).read_bytes()
            parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(source).decode()}})
        parts.append({"text": prompt})
        body = json.dumps({"contents": [{"role": "user", "parts": parts}], "generationConfig": GEN}, sort_keys=True)
        out.append({"name": name, "body": body, "prompt": prompt, "pattern": pattern, "expected": expected,
                    "fixture": fname, "fixture_sha256": sha(source) if fname else None,
                    "request": {"input_tokens": tokens, "max_output_tokens": GEN["maxOutputTokens"]},
                    "candidate_sha256": sha(body.encode()), "source_sha256": sha(source),
                    "request_id": f"{RUN}-{name}"})
    return out


def answer_text(doc) -> str:
    parts = ((doc.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
    return "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()


def main() -> int:
    fixtures, go = Path(sys.argv[1]), "--go" in sys.argv[2:]
    policy, ledger = ps.load_policy(), ps.DEFAULT_LEDGER
    tests = build(fixtures)
    total = Decimal(0)
    for t in tests:
        t["worst"] = ps.worst_case(policy, "gemini", MODEL, t["request"])      # Refusal here stops everything
        total += t["worst"]
        print(f"plan {t['name']}: body {len(t['body'])} bytes, worst case US${t['worst']}")
    print(f"aggregate worst case US${total} (cap US${CAP})")
    if total > CAP:
        print("STOP: the aggregate worst case is above the cap; nothing reserved, nothing sent")
        return 2
    if not go:
        return 0
    reserved = []
    for t in tests:
        r = ps.reserve(ledger, policy, provider="gemini", project="earnalism", request_id=t["request_id"], attempt=1,
                       model=MODEL, model_version=MODEL_VERSION, candidate_sha256=t["candidate_sha256"],
                       source_sha256=t["source_sha256"], request=t["request"], purpose="smoke")
        if r["verdict"] == "refused" or r.get("duplicate"):
            print(f"STOP before dispatch: {t['name']} not reserved: {r['reasons'] or 'already reserved earlier'}")
            for key in reserved:
                ps.release(ledger, key, reason="never sent: a later smoke reservation was refused")
            return 2
        t["key"] = r["key"]
        reserved.append(r["key"])
        print(f"reserved {r['key']} US${r['worst_case_usd']} ({r['verdict']})")
    results, stop = [], None
    for i, t in enumerate(tests):
        rec = {"test": t["name"], "key": t["key"], "model": MODEL, "prompt": t["prompt"], "fixture": t["fixture"],
               "fixture_sha256": t["fixture_sha256"], "expected": t["expected"], "generation_config": GEN,
               "reserved_worst_case_usd": str(t["worst"]), "sent_at": utc()}
        with tempfile.TemporaryDirectory() as tmp:
            body, resp = Path(tmp) / "body.json", Path(tmp) / "resp.json"
            body.write_text(t["body"])
            p = subprocess.run(["curl", "-sS", "-m", "60", "--retry", "0", "-X", "POST", "-H",
                                "Content-Type: application/json", "--data-binary", f"@{body}", "-o", str(resp),
                                "-w", "%{http_code}", URL], capture_output=True, text=True)
            rec["http_status"] = int(p.stdout.strip() or 0) if p.stdout.strip().isdigit() else 0
            rec["finished_at"] = utc()
            try:
                doc = json.loads(resp.read_text())
            except (OSError, ValueError):
                doc = {}
        meta = doc.get("usageMetadata")
        if rec["http_status"] != 200 or not isinstance(meta, dict):
            err = doc.get("error") or {}
            rec.update(verdict="AMBIGUOUS", error_status=str(err.get("status", ""))[:60],
                       error_message=str(err.get("message", ""))[:300], curl_exit=p.returncode)
            s = ps.settle(ledger, policy, t["key"], outcome="unknown")
            rec["settlement"] = {"outcome": "unknown", "counted_usd": s.get("counted_usd"),
                                 "note": "reservation retained at its worst case"}
            results.append(rec)
            stop = f"{t['name']}: HTTP {rec['http_status']} without usage; reservation retained"
            for later in tests[i + 1:]:
                ps.release(ledger, later["key"], reason="never sent: stopped after an ambiguous failure")
            break
        cand = (doc.get("candidates") or [{}])[0]
        text = answer_text(doc)
        s = ps.settle(ledger, policy, t["key"], outcome="ok", usage=ps.gemini_usage(meta))
        correct = cand.get("finishReason") == "STOP" and bool(re.search(t["pattern"], text.lower()))
        rec.update(verdict="PASS" if correct else "FAIL", finish_reason=cand.get("finishReason"), response_text=text[:300],
                   model_version_reported=doc.get("modelVersion"),
                   usage_metadata={k: meta[k] for k in ("promptTokenCount", "candidatesTokenCount", "thoughtsTokenCount",
                                                        "totalTokenCount", "promptTokensDetails",
                                                        "cachedContentTokenCount") if k in meta},
                   settlement={"outcome": "ok", "usage_usd": s.get("usage_usd"), "counted_usd": s.get("counted_usd"),
                               "billed_usd": None, "note": "priced from reported usage; provider bill not yet read"})
        results.append(rec)
        print(f"{t['name']}: HTTP 200 {rec['finish_reason']} {rec['verdict']} usage US${s.get('usage_usd')}")
    doc = {"schema": "earnalism.media-studio.gemini-smoke/1", "run": RUN, "authorised_by": "owner, 16 Dec 2026",
           "endpoint": URL, "requests_sent": len(results), "requests_allowed": 4, "retries": 0, "timeout_s": 60,
           "aggregate_reserved_usd": str(total), "aggregate_cap_usd": str(CAP), "stopped": stop,
           "credential": "added by the network proxy; not read, printed or stored", "results": results,
           "ledger": "docs/media-studio/spend/provider-ledger.jsonl"}
    if ps.has_secret(doc):
        print("STOP: the evidence looks like it holds a secret; not written")
        return 2
    EVIDENCE.write_text(json.dumps(doc, indent=2) + "\n")
    text_ok = next((r for r in results if r["test"] == "text" and r["verdict"] == "PASS"), None)
    if text_ok:
        receipt = json.loads(RECEIPT.read_text())
        receipt["checks"] = [c for c in receipt["checks"] if c.get("check") != "text_smoke"] + [
            {"check": "text_smoke", "ok": True, "http_status": 200, "date": text_ok["finished_at"], "model": MODEL,
             "evidence": "docs/media-studio/gemini/smoke-20261216.json"}]
        RECEIPT.write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"evidence: {EVIDENCE}")
    return 0 if not stop and all(r["verdict"] == "PASS" for r in results) and len(results) == 4 else 1


if __name__ == "__main__":
    sys.exit(main())
