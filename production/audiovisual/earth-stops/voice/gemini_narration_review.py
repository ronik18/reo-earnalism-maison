"""Narration listening review by an audio model (owner authorisation of 17 Dec 2026, OWNER_AMENDMENTS section C).

Builds `eav gemini-review` packets (kind media, one take each) for the selected narration takes AND for known-answer
controls, so that the model's ability to hear is measured before any of its verdicts is relied on. The packets are
blind: ids are neutral (`es-narr-<round>-aNN`), the title is the same for all, and nothing sent says which candidate is
a control. Nothing here sends a request: `python3 -m eav.cli gemini-review run` does, through the shared ledger.

  build  --round r1            write packets, controls (ffmpeg, deterministic) and manifest.json
  score  --round r1            read results, score the controls, write capability.json and report.json

A review is reused, never repeated, when the index already holds an ok result for the same candidate sha256, model and
rubric version. Controls and expectations are fixed in the manifest BEFORE any request is sent.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAKES = HERE / "takes-20261217"
RUBRIC_VERSION = "narration-listen/1"
MODEL = "gemini-3.1-flash-lite"
TITLE = "One narration take of an English science documentary, with the text the narrator was given"
CHECKS = [
    ("w1", "Compare the speech with the passage text in SOURCE id=script, word by word. Does the narrator say exactly "
           "those words in that order, with no word added, left out or replaced? Answer no if even one word differs, "
           "and give a finding for each difference with its time and the words heard."),
    ("w2", "Is every word pronounced correctly and clearly, including names, numbers and technical terms, so that no "
           "word could be mistaken for a different word? Give a finding with the time for each word that is not."),
    ("w3", "Is the voice free of synthetic artefacts: metallic or robotic timbre, glitches, clicks, warbling, doubled "
           "or swallowed syllables, abrupt changes of voice or loudness?"),
    ("w4", "Is the pace comfortable for a general listener of a documentary: clearly neither rushed nor dragging?"),
    ("w5", "Are the pauses natural: placed at sentence and clause boundaries, and with no silence longer than about "
           "one and a half seconds inside a sentence?"),
    ("w6", "Is the delivery engaged and fitted to the meaning (emphasis on the right words, a question sounds like a "
           "question), neither flat and monotone nor overacted?"),
    ("w7", "Is the recording clean: no noise, hiss, hum, distortion, clipping or echo?"),
    ("w8", "Is the recording complete: it starts at the first word of the text and ends after the last word, with no "
           "word cut off at the start or the end?"),
]
# Known-answer controls. Real ones: superseded takes that speak an EARLIER wording; the difference from the current
# text is known from their word-level transcripts. Synthetic ones: a selected take with one defect made by ffmpeg.
REAL_CONTROLS = [("p04", "t01", "one extra word ('only')"), ("p03", "t01", "'NASA lists' where the text says 'listed'"),
                 ("p09", "t01", "one extra clause (about Phobos)"), ("p06", "t01", "four differences, among them the "
                  "sentence the owner heard as 'of hours'")]
SYNTH = [("fast", "p11", "w4", "played 1.45 times faster"), ("gap", "p10", "w5", "3 s of silence inside a sentence"),
         ("distort", "p11", "w7", "hard clipping (30 dB of gain into 16-bit)"),
         ("trunc", "p10", "w8", "ends in the middle of the last word"),
         ("robot", "p07", "w3", "phase-zeroed spectrum (robot voice)")]
# Second set (17 Dec 2026, after five models missed the 1.45x and clipping controls): a faster speed-up, a hiss, a
# monotone, a word glitch, and one take recorded on purpose with three wrongly spoken words (controls/, its own row
# in decisions.jsonl). `--controls v2` builds these with the first set's gap, trunc, distort and robot.
SYNTH_V2 = [("fast2", "p11", "w4", "played 2.0 times faster (about 290 words a minute)"),
            ("hiss", "p11", "w7", "white noise 18 dB below the speech level over the whole take"),
            ("mono", "p07", "w6", "pitch flattened to one note for the whole take (monotone)"),
            ("glitch", "p10", "w3", "one word in the middle repeated three times in quick succession (stutter)"),
            ("mispron", "p10", "w2", "satellite, equator and Kepler's spoken wrongly on purpose (a separate recording)")]
PYTHON_PITCH = os.environ.get("PITCH_PYTHON", sys.executable)   # an interpreter that has praat-parselmouth


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def ff(args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)


def words(take):
    d = json.loads((TAKES / f"{take}.scribe.json").read_text())
    return [w for w in d["words"] if w.get("type", "word") == "word"]


def make_control(kind, src: Path, take, out: Path):
    enc = ["-ac", "1", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "128k", "-map_metadata", "-1", "-bitexact"]
    w = words(take)
    if kind == "fast":
        ff(["-i", str(src), "-filter:a", "atempo=1.45", *enc, str(out)])
        return "atempo=1.45"
    if kind == "gap":
        mid = w[len(w) // 2]          # between two words in the middle of the take
        prev = w[len(w) // 2 - 1]
        t = round((prev["end"] + mid["start"]) / 2, 3)
        ff(["-i", str(src), "-filter_complex",
            f"[0:a]atrim=0:{t},asetpts=N/SR/TB[a];anullsrc=r=44100:cl=mono,atrim=0:3[s];"
            f"[0:a]atrim={t},asetpts=N/SR/TB[b];[a][s][b]concat=n=3:v=0:a=1[o]", "-map", "[o]", *enc, str(out)])
        return f"3 s of silence inserted at {t} s, between '{prev['text']}' and '{mid['text']}'"
    if kind == "distort":
        ff(["-i", str(src), "-filter:a", "volume=30dB,aformat=sample_fmts=s16,volume=-22dB", *enc, str(out)])
        return "volume=30dB,aformat=s16,volume=-22dB"
    if kind == "trunc":
        last = w[-1]
        t = round(last["start"] + min(0.15, (last["end"] - last["start"]) / 3), 3)
        ff(["-i", str(src), "-t", str(t), *enc, str(out)])
        return f"cut at {t} s, inside the last word '{last['text']}'"
    if kind == "robot":
        ff(["-i", str(src), "-filter:a",
            "afftfilt=real='hypot(re,im)*sin(0)':imag='hypot(re,im)*cos(0)':win_size=512:overlap=0.75", *enc, str(out)])
        return "afftfilt robot effect"
    if kind == "fast2":
        ff(["-i", str(src), "-filter:a", "atempo=2.0", *enc, str(out)])
        return "atempo=2.0"
    if kind == "hiss":
        mean = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(src), "-af", "volumedetect", "-f", "null", "-"],
                              capture_output=True, text=True).stderr
        level = float(mean.split("mean_volume:")[1].split("dB")[0]) - 18
        ff(["-i", str(src), "-filter_complex",
            f"anoisesrc=r=44100:c=white:a=1[n];[n]volume={level + 3.0:.1f}dB[nv];[0:a][nv]amix=inputs=2:duration=first:"
            "normalize=0[o]", "-map", "[o]", *enc, str(out)])
        return f"white noise at about {level:.1f} dBFS RMS mixed under the take"
    if kind == "mono":
        wav, flat = out.with_suffix(".in.wav"), out.with_suffix(".flat.wav")
        ff(["-i", str(src), "-ac", "1", "-ar", "44100", str(wav)])
        code = ("import sys, parselmouth as pm\nfrom parselmouth.praat import call\n"
                "s = pm.Sound(sys.argv[1]); m = call(s, 'To Manipulation', 0.01, 60, 400)\n"
                "f0 = call(s.to_pitch(), 'Get quantile', 0, 0, 0.5, 'Hertz')\n"
                "t = call('Create PitchTier', 'flat', 0, s.duration); call(t, 'Add point', s.duration / 2, f0)\n"
                "call([t, m], 'Replace pitch tier'); call(m, 'Get resynthesis (overlap-add)').save(sys.argv[2], 'WAV')\n"
                "print(round(f0, 1))")
        f0 = subprocess.run([PYTHON_PITCH, "-I", "-c", code, str(wav), str(flat)], capture_output=True, text=True,
                            check=True).stdout.strip()
        ff(["-i", str(flat), *enc, str(out)])
        wav.unlink(), flat.unlink()
        return f"pitch tier replaced by one point at the take's median pitch ({f0} Hz), overlap-add resynthesis"
    if kind == "glitch":
        third = w[len(w) // 3: 2 * len(w) // 3]
        mid = max(third, key=lambda x: x["end"] - x["start"])     # the longest word of the middle third
        a, b = round(mid["start"], 3), round(mid["end"], 3)
        ff(["-i", str(src), "-filter_complex",
            f"[0:a]atrim=0:{b},asetpts=N/SR/TB[a];[0:a]atrim={a}:{b},asetpts=N/SR/TB[r1];"
            f"[0:a]atrim={a}:{b},asetpts=N/SR/TB[r2];[0:a]atrim={b},asetpts=N/SR/TB[c];"
            "[a][r1][r2][c]concat=n=4:v=0:a=1[o]", "-map", "[o]", *enc, str(out)])
        return f"the word '{mid['text']}' ({a} to {b} s) played three times in a row"
    if kind == "mispron":
        shutil.copyfile(HERE / "gemini-review" / "controls" / "p10-mispron.mp3", out)
        return "a separate recording, gemini-review/controls/p10-mispron.json"
    raise SystemExit(f"unknown control {kind}")


def build(args):
    root = HERE / "gemini-review" / args.round
    passages = {p["id"]: p["text"] for p in json.loads((HERE / "passages-v4.json").read_text())["passages"]}
    takes = json.loads((TAKES / "takes-v3.json").read_text())
    selected = takes["selected"]
    rows = [{"role": "take", "passage": p, "take": f"{p}-{t}", "src": TAKES / f"{p}-{t}.mp3"}
            for p, t in sorted(selected.items())]
    rows += [{"role": "control_real", "passage": p, "take": f"{p}-{t}", "src": TAKES / f"{p}-{t}.mp3",
              "expect": {"w1": "no"}, "defect": why} for p, t, why in REAL_CONTROLS]
    rows += [{"role": "control_synthetic", "passage": p, "take": f"{p}-{selected[p]}", "kind": k,
              "src": TAKES / f"{p}-{selected[p]}.mp3", "expect": {c: "no"}, "defect": why}
             for k, p, c, why in (SYNTH if args.controls == "v1" else
                                  [x for x in SYNTH if x[0] != "fast"] + SYNTH_V2)]
    # a fixed, content-derived order so that controls are spread among the takes and the order says nothing
    if args.subset == "calibration":      # the controls and the selected takes of the passages they are made from
        keep = {p for p, _, _ in REAL_CONTROLS} | {p for _, p, _, _ in SYNTH}
        rows = [r for r in rows if r["role"] != "take" or r["passage"] in keep]
    if args.subset == "rest":             # what the controls round did not hear: the other takes, the real controls
        rows = [r for r in rows if r["role"] == "control_real"
                or (r["role"] == "take" and r["passage"] not in {"p07", "p10", "p11"})]
    if args.subset == "controls":         # the synthetic controls and the three selected takes they are made from
        rows = [r for r in rows if r["role"] == "control_synthetic"
                or (r["role"] == "take" and r["passage"] in {"p07", "p10", "p11"})]
    rows.sort(key=lambda r: hashlib.sha256(f"{args.round}|{r['role']}|{r['take']}|{r.get('kind', '')}".encode()).hexdigest())
    index_path = HERE / "gemini-review" / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    manifest = {"schema": "earth-stops.narration-listening-manifest/1", "round": args.round, "model": args.model,
                "thinking_level": args.thinking, "subset": args.subset,
                "rubric_version": RUBRIC_VERSION, "script": takes.get("script"), "checks": dict(CHECKS),
                "capability_rule": "A check's verdicts are relied on only if the model answered 'no' on that check for "
                                   "EVERY control made for it; w1 further needs 'yes' on at least five in six of the "
                                   "takes the two recognisers found identical to the text. A check with no control (w2, w6) is "
                                   "recorded as not validated: its answers are advisory notes only.",
                "items": []}
    for n, r in enumerate(rows, 1):
        rid = f"es-narr-{args.round}-a{n:02d}"
        d = root / "packets" / rid
        d.mkdir(parents=True, exist_ok=True)
        cand = d / "take.mp3"
        note = None
        if r["role"] == "control_synthetic":
            note = make_control(r["kind"], r["src"], r["take"], cand)
        else:
            shutil.copyfile(r["src"], cand)
        (d / "script.md").write_text(passages[r["passage"]] + "\n", encoding="utf-8")
        csha = sha(cand)
        packet = {"schema": "eav.gemini-review-packet/1", "review_id": rid, "kind": "media", "title": TITLE,
                  "candidate": {"path": "take.mp3", "sha256": csha, "role": "audio", "mime_type": "audio/mpeg"},
                  "sources": [{"id": "script", "tier": "primary", "path": "script.md", "sha256": sha(d / "script.md")}],
                  "checklist": [{"id": i, "ask": a} for i, a in CHECKS]}
        (d / "packet.json").write_text(json.dumps(packet, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        # identity of a review: the audio, the text it is judged against, the model, the rubric and its questions
        key = "|".join([csha, sha(d / "script.md"), args.model, f"thinking={args.thinking}", RUBRIC_VERSION,
                        hashlib.sha256(json.dumps(CHECKS).encode()).hexdigest()[:16]])
        item = {"review_id": rid, "role": r["role"], "passage": r["passage"], "take": r["take"],
                "candidate_sha256": csha, "cache_key": key, "reuse": index.get(key)}
        for k in ("expect", "defect", "kind"):
            if k in r:
                item[k] = r[k]
        if note:
            item["made_by"] = note
        manifest["items"].append(item)
    (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(rows)} packets in {root / 'packets'}; to send: "
          + " ".join(i["review_id"] for i in manifest["items"] if not i["reuse"]))


def score(args):
    root = HERE / "gemini-review" / args.round
    man = json.loads((root / "manifest.json").read_text())
    ver = json.loads((TAKES / "narration-verification-v3.json").read_text())
    index_path = HERE / "gemini-review" / "index.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    per, by_check, takes_out, usd = {}, {c: {"controls": 0, "caught": 0} for c, _ in CHECKS}, [], 0.0
    for it in man["items"]:
        rp = root / "results" / it["review_id"] / "result.json"
        if not rp.exists():
            per[it["review_id"]] = {"status": "not_run"}
            continue
        res = json.loads(rp.read_text())
        answers = {a["id"]: a for a in res.get("items", {}).get("answers", [])} if isinstance(res.get("items"), dict) \
            else {a["id"]: a for a in res.get("answers", [])}
        findings = res.get("items", {}).get("findings", []) if isinstance(res.get("items"), dict) else res.get("findings", [])
        row = {"status": res.get("status"), "answers": {k: v.get("answer") for k, v in answers.items()},
               "findings": findings, "result_sha256": res.get("result_sha256")}
        per[it["review_id"]] = row
        if res.get("status") == "ok":
            index[it["cache_key"]] = {"review_id": it["review_id"], "round": man["round"],
                                      "result_sha256": res.get("result_sha256")}
        for c, want in (it.get("expect") or {}).items():
            by_check[c]["controls"] += 1
            by_check[c]["caught"] += int(row["answers"].get(c) == want)
        if it["role"] == "take":
            takes_out.append({"passage": it["passage"], "take": it["take"], "review_id": it["review_id"], **row})
    clean = [t for t in takes_out if t["status"] == "ok"]
    w1_yes = sum(1 for t in clean if t["answers"].get("w1") == "yes")
    cap = {}
    for c, _ in CHECKS:
        b = by_check[c]
        if b["controls"] == 0:
            cap[c] = {"validated": False, "why": "no known-answer control for this check"}
        else:
            ok = b["caught"] == b["controls"]
            if c == "w1":
                ok = ok and len(clean) > 0 and w1_yes * 6 >= len(clean) * 5
            cap[c] = {"validated": ok, "controls": b["controls"], "caught": b["caught"],
                      **({"takes_answered_yes": w1_yes, "takes_reviewed": len(clean)} if c == "w1" else {})}
    report = {"schema": "earth-stops.narration-listening-report/1", "round": man["round"], "model": man["model"],
              "thinking_level": man.get("thinking_level", "minimal"), "rubric_version": man["rubric_version"], "capability": cap, "controls": [
                  {"review_id": i["review_id"], "role": i["role"], "take": i["take"], "defect": i.get("defect"),
                   "expect": i.get("expect"), **per.get(i["review_id"], {})} for i in man["items"] if i["role"] != "take"],
              "takes": sorted(takes_out, key=lambda t: t["passage"]),
              "recognisers": {"clean": ver.get("summary") or ver.get("counts")},
              "authority": "a model's listening, advisory; not the owner's hearing, not rights clearance, not release"}
    (root / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    index_path.write_text(json.dumps(index, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for c, v in cap.items():
        print(c, v)
    for t in report["takes"]:
        print(t["passage"], t["take"], t["status"], t["answers"], len(t["findings"]), "finding(s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("build", build), ("score", score)):
        s = sub.add_parser(name)
        s.add_argument("--round", required=True, type=lambda v: v if re.match(r"^r[0-9]{1,2}$", v) else ap.error("round"))
        s.add_argument("--subset", choices=("all", "calibration", "controls", "rest"), default="all")
        s.add_argument("--controls", choices=("v1", "v2"), default="v1", help="which set of synthetic controls")
        s.add_argument("--model", default=MODEL)
        s.add_argument("--thinking", default="minimal", help="the policy's review.thinking_level the round is sent under")
        s.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)
