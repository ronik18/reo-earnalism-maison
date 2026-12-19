#!/usr/bin/env python3
"""R-C1 on a rendered master: run a LOCAL recogniser over the audio, then the skill's own word-error-rate check against the reading copy.

  nice -n 10 python3 -B -I asr_wer.py --audio MASTER.wav --recogniser whisper|parakeet --models DIR --script docs/.../script-v7.5-reading.md \
        --contract ../prove/contract-v3.json --out result.json [--transcript-out T.txt] [--threads 2]

No network, no paid call, nothing installed: sherpa-onnx and the two models are already in the scratch environment that the narration verification used.
The audio is cut into pieces of at most 25 s, each cut at the quietest 0.2 s of the last 5 s, because the recogniser takes 30 s at most.
The script is the reading copy reduced to its spoken text (headings and the note before the first heading removed). Two readings are written:
  strict   `eav audio-check` word error rate (R-C1's normalisation: numbers and number words are NOT equated, "5" and "five" differ)
  content  differences that remain after verify_narration's classes form / homophone / name are set aside, exactly as the narration verification counted them.
A recogniser prefers likely words and hears music as speech at times: a result here is a measurement of what the recogniser wrote down, not a hearing.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arrange_mix as am  # noqa: E402


def spoken_text(md):
    """The reading copy's spoken words: the lines that are neither headings nor blank, after the first section heading ("## ..."); the title and the note under it are not spoken."""
    out, seen = [], False
    for ln in Path(md).read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s.startswith("## "):
            seen = True
            continue
        if s.startswith("#"):
            continue
        if seen and s:
            out.append(s)
    return "\n".join(out)


def recogniser(kind, models, threads):
    import sherpa_onnx
    M = str(Path(models)) + "/"
    if kind == "whisper":
        return sherpa_onnx.OfflineRecognizer.from_whisper(encoder=M + "small.en-encoder.int8.onnx", decoder=M + "small.en-decoder.int8.onnx", tokens=M + "small.en-tokens.txt",
                                                          num_threads=threads, language="en")
    return sherpa_onnx.OfflineRecognizer.from_transducer(encoder=M + "encoder.int8.onnx", decoder=M + "decoder.int8.onnx", joiner=M + "joiner.int8.onnx", tokens=M + "tokens.txt",
                                                         num_threads=threads, model_type="nemo_transducer")


def pieces(a, sr, max_s=25.0, tail_s=5.0):
    i, out = 0, []
    while i < len(a):
        j = min(len(a), i + int(max_s * sr))
        if j < len(a):
            seg = a[j - int(tail_s * sr):j]
            w = int(0.2 * sr)
            e = np.convolve(seg ** 2, np.ones(w) / w, mode="valid")
            j = j - int(tail_s * sr) + int(np.argmin(e)) + w // 2
        out.append((i, j))
        i = j
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio", required=True)
    ap.add_argument("--recogniser", choices=("whisper", "parakeet"), required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--script", required=True)
    ap.add_argument("--contract", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--transcript-out", default=None)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--transcript-in", default=None, help="score a transcript an earlier run wrote instead of recognising again")
    a = ap.parse_args(argv)
    t0 = time.time()
    if a.transcript_in:
        heard, cuts = Path(a.transcript_in).read_text(encoding="utf-8").strip(), []
        tpath = Path(a.transcript_in)
        return score(a, heard, cuts, tpath, t0)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.audio, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(raw, np.float32)
    rec = recogniser(a.recogniser, a.models, a.threads)
    texts, cuts = [], pieces(audio, 16000)
    for i, j in cuts:
        s = rec.create_stream()
        s.accept_waveform(16000, audio[i:j])
        rec.decode_stream(s)
        texts.append(s.result.text.strip())
    heard = " ".join(texts)
    tpath = Path(a.transcript_out or (a.out + ".transcript.txt"))
    tpath.write_text(heard + "\n", encoding="utf-8")
    return score(a, heard, cuts, tpath, t0)


def score(a, heard, cuts, tpath, t0):
    spoken = spoken_text(a.script)
    spath = Path(a.out + ".script.txt")
    spath.write_text(spoken + "\n", encoding="utf-8")
    rep = Path(a.out + ".audio-check.json")
    rep.unlink(missing_ok=True)
    r = am.eav("audio-check", "--script", str(spath), "--transcript", str(tpath), "--contract", a.contract, "--out", str(rep), "--allow-missing")
    check = json.loads(rep.read_text())["checks"]["word_error_rate"] if rep.is_file() else None
    sys.path.insert(0, str(HERE.parent / "voice"))
    import verify_narration as vn  # noqa: E402
    diffs, n_words = vn.differences(spoken, heard)
    by = {}
    for d in diffs:
        by[d["class"]] = by.get(d["class"], 0) + 1
    out = {"audio": Path(a.audio).name, "audio_sha256": am.sha(a.audio), "recogniser": a.recogniser, "pieces": len(cuts) or None, "script_words": n_words, "script_sha256": am.sha(spath),
           "script_source": Path(a.script).name, "transcript_sha256": am.sha(tpath), "strict_eav_audio_check": check, "eav_exit_code": r.returncode,
           "differences_by_class": by, "content_differences": [d for d in diffs if d["class"] == "content"], "name_differences": [d for d in diffs if d["class"] == "name"],
           "form_and_homophone_differences": len([d for d in diffs if d["class"] in ("form", "homophone")]), "wall_s": round(time.time() - t0, 1),
           "reading": "what the recogniser wrote down against the spoken text; not a hearing, and music may be heard as speech"}
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("recogniser", "pieces", "script_words", "differences_by_class", "wall_s")}, indent=1))
    if check:
        print({k: check.get(k) for k in ("status", "rate", "threshold_max_wer", "errors", "reference_words")})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
