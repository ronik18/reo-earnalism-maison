#!/usr/bin/env python3
"""Join the pickup sentences of 22 December 2026 into passages 8 and 12 in PCM (finding E6R-11), and write what goes with them.

  python3 -B join_pickups_v7.py

Each source mp3 is decoded once to 48 kHz float (the skill's `retime.read`, as the master builder does), spliced in the
silences before and after the old sentence, and written as 24-bit wav: no second lossy encode, no gain. The splice is a 10 ms
crossfade that lies wholly in silence on both sides. The pickup's first sound falls where the old sentence's first sound was, so
the gap before is the take's own; the gap after is the take's own, from its last sound to the next.
Writes takes-20261217/{p08-t07,p12-t04}.wav and .scribe.json, passages-v8.json, takes-20261217/takes-v7.json, joins-v7.json.
"""
import hashlib
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
TAKES = HERE / "takes-20261217"
spec = importlib.util.spec_from_file_location("earth_master_builder", HERE.parent / "sound/build_narration_master.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
SR = B.SR
XF = SR // 100
SOUND_DB = -50.0           # as timing reads a take's edges
OLD8 = "Earth's field comes from its fast spin together with a core of molten iron and nickel."
OLD12 = ("By 2015 the average day was about two milliseconds longer than 86,400 seconds, and scientists estimate it has not been "
         "exactly 86,400 seconds since around 1820.")
# first and last sound of the old sentence in its take (silencedetect at -50 dB), and its words
JOINS = {"p08-t07": dict(base="p08-t05", pickup="p08-s44-t01", sound=(6.6742, 11.9521), old=OLD8),
         "p12-t04": dict(base="p12-t02", pickup="p12-s71-t02", sound=(42.4357, 55.8515), old=OLD12)}
SHORT = "In 2015 the average day was about 1.3 milliseconds longer than 86,400 seconds."


def db(x):
    return float(20 * np.log10(np.sqrt(np.mean(np.asarray(x, np.float64) ** 2)) + 1e-12))


def sounding(x):
    """(first, last) sample over SOUND_DB, in 1 ms windows."""
    w = SR // 1000
    lev = np.sqrt((x[:len(x) // w * w].reshape(-1, w).astype(np.float64) ** 2).mean(1))
    on = np.nonzero(lev > 10 ** (SOUND_DB / 20))[0]
    return int(on[0]) * w, int(on[-1] + 1) * w


def splice(base, pick, sound):
    """(joined, start and end sample of the pickup in it, base sample that follows). Both crossfades lie in silence."""
    on, off = sounding(pick)
    a = round(sound[0] * SR) - on
    b = round(sound[1] * SR) + (len(pick) - off)
    up = np.linspace(0, 1, XF, dtype=np.float32)
    for name, part in (("before", base[a - XF:a + XF]), ("pickup head", pick[:XF]), ("pickup tail", pick[-XF:]), ("after", base[b - XF:b + XF])):
        if db(part) > -65:
            raise SystemExit(f"splice point {name} is not in silence: {db(part):.1f} dB")
    mid = pick.copy()
    mid[:XF] = base[a:a + XF] * (1 - up) + pick[:XF] * up
    mid[-XF:] = pick[-XF:] * (1 - up) + base[b - XF:b] * up
    return np.concatenate([base[:a], mid, base[b:]]), a, a + len(pick), b, on, off


def words(name):
    d = json.loads((TAKES / f"{name}.scribe.json").read_text(encoding="utf-8"))
    return d["text"], [w for w in d["words"] if w.get("type", "word") == "word"]


def main():
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = {}
    for name, j in JOINS.items():
        base, pick = (B.retime.read(TAKES / f"{j[k]}.mp3") for k in ("base", "pickup"))
        y, a, e, b, on, off = splice(base, pick, j["sound"])
        B.write_wav24(TAKES / f"{name}.wav", y)
        text, bw = words(j["base"])
        new, pw = words(j["pickup"])
        old = j["old"].split()
        k = next(i for i in range(len(bw)) if [w["text"] for w in bw[i:i + len(old)]] == old)
        move = lambda w, d: {**w, "start": round(w["start"] + d, 3), "end": round(w["end"] + d, 3)}
        out = [dict(w) for w in bw[:k]] + [move(w, a / SR) for w in pw] + [move(w, (e - b) / SR) for w in bw[k + len(old):]]
        # the generator lets the word before a join run on through the silence; it ends with its last sound (E6R-15, E6R-17)
        gap = sounding(base[:round(j["sound"][0] * SR) - XF])[1] / SR
        out[k - 1]["end"] = round(min(out[k - 1]["end"], gap), 3)
        out[k + len(pw) - 1]["end"] = round(min(out[k + len(pw) - 1]["end"], (a + off) / SR), 3)
        joined = text.replace(j["old"], new)
        assert text.count(j["old"]) == 1 and " ".join(w["text"] for w in out) == joined
        assert all(p["end"] <= q["start"] + 1e-9 for p, q in zip(out, out[1:])), name
        (TAKES / f"{name}.scribe.json").write_text(json.dumps({"text": joined, "words": out, "note":
            f"word times: {j['base']} before and after the pickup (moved by {(e - b) / SR:+.4f} s after it), {j['pickup']} at +{a / SR:.4f} s; the "
            "generator's alignment, not a new one, except that the last word before each join ends with its last sound"}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        rows[name] = {"file": f"voice/takes-20261217/{name}.wav", "sha256": B.sha(TAKES / f"{name}.wav"), "samples": len(y), "seconds": round(len(y) / SR, 6),
                      "base": j["base"], "base_sha256": B.sha(TAKES / f"{j['base']}.mp3"), "pickup": j["pickup"], "pickup_sha256": B.sha(TAKES / f"{j['pickup']}.mp3"),
                      "sample_rate_hz": SR, "crossfade_samples": XF, "gain_db": 0.0,
                      "base_samples_kept": [[0, a + XF], [b - XF, len(base)]], "pickup_samples": len(pick),
                      "join_1_samples": [a, a + XF], "join_2_samples": [e - XF, e], "new_sentence_sound_samples": [a + on, a + off],
                      "samples_against_base": len(y) - len(base), "new_sentence": new, "old_sentence": j["old"]}
    (HERE / "joins-v7.json").write_text(json.dumps({"schema": "earth-stops.narration-joins/1", "written_at": now, "method": __doc__.split("\n\n")[2],
                                                    "joins": rows}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    new12 = rows["p12-t04"]["new_sentence"]
    p7 = json.loads((HERE / "passages-v7.json").read_text(encoding="utf-8"))
    for p in p7["passages"]:
        if p["id"] == "p12":
            assert p["text"].count(SHORT) == 1
            t = p["text"].replace(SHORT, new12)
            p.update(text=t, words=len(t.split()), characters=len(t), sha256=hashlib.sha256(t.encode()).hexdigest())
    p7.update(words=sum(p["words"] for p in p7["passages"]), characters=sum(p["characters"] for p in p7["passages"]),
              source="voice/passages-v7.json with the day-length sentence of owner section AI in passage 12; script v7.7 is the integration owner's to write "
                     "and must give these same passages",
              source_sha256=B.sha(HERE / "passages-v7.json"))
    (HERE / "passages-v8.json").write_text(json.dumps(p7, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    d = json.loads((TAKES / "takes-v6.json").read_text(encoding="utf-8"))
    d.update(supersedes="takes-v6.json (unchanged; timing v6 and master v6 record its hash)", script="script-v7.7-reading.md", passages="passages-v8.json",
             verification="voice/pickups-20261222-v7.json", updated_at=now)
    d["selected"].update(p08="t07", p12="t04")
    A = d["additional_takes"]
    f = TAKES / "p12-s71-t02.mp3"
    A["p12-s71-t02"] = {"file": f.name, "sha256": B.sha(f), "bytes": f.stat().st_size, "duration_s": 12.513, "credits": 77,
                        "session_id": "TzSg9C2Qxn9YjIqx6eXC", "node_id": "3uYjUnH6MTNLXXPHUstm", "generation_id": "YBP505lCBRLoExg4dgRr",
                        "text": "the day-length sentence of owner section AI", "transcript_file": "p12-s71-t02.scribe.json",
                        "why": "the owner chose the longer line on 22 December 2026 (section AI); one generation, usage read first (covers the take)", "status": "USED in p12-t04"}
    A["p12-s71-t01"]["status"] = "USED in p12-t03 only; replaced by p12-s71-t02 (the owner's longer line)"
    A["p08-s44-t01"]["status"] = "USED in p08-t06 and p08-t07"
    for new, prev in (("p08-t07", "p08-t06"), ("p12-t04", "p12-t03")):
        g = TAKES / f"{new}.wav"
        A[new] = {"file": g.name, "sha256": B.sha(g), "bytes": g.stat().st_size, "duration_s": rows[new]["seconds"], "credits": 0, "text": f"passages-v8.json {new[:3]}",
                  "made_from": [rows[new]["base"], rows[new]["pickup"]], "method": "voice/join_pickups_v7.py: joined in PCM, no gain, no second lossy encode (joins-v7.json)",
                  "transcript_file": f"{new}.scribe.json", "status": "PROPOSED (selected here)"}
        A[prev]["status"] = f"REPLACED by {new}: it was a second lossy encode and 0.45 dB lower than its sources (E6R-11)"
    for k in ("speech_credits_additional_takes", "speech_credits", "title_credits_with_audition", "title_credits_with_audition_and_controls"):
        d["totals"][k] += 77
    (TAKES / "takes-v7.json").write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(rows, indent=1, ensure_ascii=False), d["totals"], p7["words"])


if __name__ == "__main__":
    main()
