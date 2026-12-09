"""Narration-timed sound cues: the right sound at the word that calls for it, in English or Bengali.

`propose` reads a scene's word timings (the voice-over's own, as [{"t", "start", "end"}]) and the lexicon
(references/soundcue-lexicon.json) and returns an fx document for `cue --fx`:

  foley     one-shot sounds. Each is placed so the sound's own first strong hit lands on the onset of the word that
            calls for it (the file's transient is measured, not assumed), a few hundredths of a second early so it
            reads as part of the word, never behind it.
  ambience  beds. A bed starts with the sentence that holds its trigger word, holds for the lexicon's hold time and
            fades out; a quiet base bed covers the rest so the scene never goes silent (the house 80 % ambience share).
  peak_at   the end of the first sentence that holds a peak word: the pause where the music should rest.

It spends nothing and writes nothing but the fx document. Every sound must carry a licence record in the library's
licences.json (when that file exists); a sound without one is skipped with a warning, never placed. Dense cues are
thinned (at most `max_foley_per_10s`) and a sound repeats no closer than its `min_gap_s`, so the track supports the
telling and never competes with it. The mix itself (ducking, loudness, the peak rest) stays in `eav.cue.scene_mix`.
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

import numpy as np

from . import cue

REFS = Path(__file__).resolve().parents[2] / "references"
LEXICON_PATH = REFS / "soundcue-lexicon.json"
LEXICON_SCHEMA = "eav.soundcue-lexicon/1"
SENTENCE_END = ("।", ".", "?", "!", "॥")
_STRIP = re.compile(r"[\s,;:।॥.?!\"'“”‘’()\[\]{}—–\-…]+")
_EN_SUFFIX = ("", "s", "es", "ed", "d", "ing")
ONSET_FRACTION = 0.3        # a sound's first strong hit: the first 5 ms window at 30 % of its loudest window
WINDOW_S = 0.005
MIN_STEM = 3                # a stem shorter than this (spaces left out) never matches: too many false hits


class SoundcueError(ValueError):
    pass


def load_lexicon(path=None) -> dict:
    p = Path(path) if path else LEXICON_PATH
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise SoundcueError(f"unreadable lexicon {p}: {e}") from None
    if not isinstance(doc, dict) or doc.get("schema") != LEXICON_SCHEMA:
        raise SoundcueError(f"{p} is not a {LEXICON_SCHEMA} file")
    return doc


def is_bengali(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum("ঀ" <= c <= "৿" for c in letters) / len(letters) > 0.5


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", _STRIP.sub("", str(s))).lower()


def _stem_hits(word: str, stem: str, bengali: bool) -> bool:
    stem = unicodedata.normalize("NFC", stem).lower()
    if bengali:
        return word.startswith(stem)
    return any(word == stem + suf for suf in _EN_SUFFIX)


def _matches(words: list, i: int, stems: list, bengali: bool) -> bool:
    for stem in stems:
        parts = unicodedata.normalize("NFC", stem).split()
        if len("".join(parts)) < MIN_STEM or i + len(parts) > len(words):
            continue
        if all(_stem_hits(words[i + k], p, bengali) for k, p in enumerate(parts)):
            return True
    return False


def transient_s(path, cache: dict = None) -> float:
    """Seconds into the file where its first strong hit begins (5 ms windows, 30 % of the loudest window)."""
    key = str(path)
    if cache is not None and key in cache:
        return cache[key]
    x = cue.read(path, ch=1)[:, 0].astype(np.float64)
    w = max(1, int(cue.SR * WINDOW_S))
    n = len(x) // w
    if n == 0:
        raise SoundcueError(f"{path} is empty")
    rms = np.sqrt(np.mean(x[: n * w].reshape(n, w) ** 2, axis=1))
    top = float(rms.max())
    t = 0.0 if top <= 1e-9 else float(np.argmax(rms >= ONSET_FRACTION * top)) * WINDOW_S
    if cache is not None:
        cache[key] = t
    return t


def _sentences(words: list) -> list:
    """[(first word index, last word index)] split on sentence-final marks; a trailing run without one is a sentence."""
    out, a = [], 0
    for i, w in enumerate(words):
        if str(w["t"]).rstrip().endswith(SENTENCE_END):
            out.append((a, i))
            a = i + 1
    if a < len(words):
        out.append((a, len(words) - 1))
    return out


def _sentence_of(sents: list, i: int):
    return next(s for s in sents if s[0] <= i <= s[1])


def _licensed(lib: Path, name: str):
    """None when usable, else the reason it is not."""
    if not (lib / name).is_file():
        return f"{name} is not in the sound library"
    rec = lib / "licences.json"
    if rec.is_file():
        try:
            doc = json.loads(rec.read_text(encoding="utf-8"))
        except ValueError:
            return "licences.json is unreadable"
        if name not in doc:
            return f"{name} has no licence record in licences.json"
    return None


def propose(words: list, library, seconds: float, lexicon: dict = None, lang: str = None, base_bed: str = None) -> dict:
    """The fx document for one scene. `words`: [{"t", "start", "end"}] in scene seconds; `library`: the sound directory."""
    if not words:
        raise SoundcueError("no word timings: cues are placed against the narration's own words")
    for w in words:
        if not all(k in w for k in ("t", "start", "end")) or w["end"] < w["start"]:
            raise SoundcueError(f"a word timing needs t, start and end with end >= start: {w!r}")
    lex = lexicon or load_lexicon()
    lib = Path(library)
    d = lex["defaults"]
    bengali = (lang == "bn") if lang else is_bengali(" ".join(str(w["t"]) for w in words))
    key = "bn" if bengali else "en"
    norm = [_norm(w["t"]) for w in words]
    sents = _sentences(words)
    warnings, report, foley, ambience, tcache = [], [], [], [], {}
    last_at = {}

    for entry in lex["entries"]:
        stems = entry.get(key) or []
        for i in range(len(words)):
            if not _matches(norm, i, stems, bengali):
                continue
            name, kind = entry["sound"], entry["kind"]
            bad = _licensed(lib, name)
            if bad:
                warnings.append(f"skipped {name} for {words[i]['t']!r}: {bad}")
                continue
            onset = float(words[i]["start"])
            if kind == "foley":
                cfg = {**d["foley"], **entry.get("cfg", {})}
                if onset - last_at.get(name, -1e9) < cfg["min_gap_s"]:
                    continue
                at = onset - transient_s(lib / name, tcache) + cfg["lead_s"]
                if at < 0:
                    warnings.append(f"{name} for {words[i]['t']!r} starts {-at:.2f} s before the scene; its lead-in is clipped")
                    at = 0.0
                last_at[name] = onset
                foley.append({"path": str(lib / name), "at": round(at, 3), "gain_db": cfg["gain_db"], "fin": 0.0, "fout": 0.05,
                              "why": words[i]["t"], "word_at": onset})
            else:
                cfg = {**d["ambience"], **entry.get("cfg", {})}
                s0, s1 = _sentence_of(sents, i)
                at = float(words[s0]["start"])
                end = min(seconds, float(words[s1]["end"]) + cfg["hold_s"])
                if any(b["path"] == str(lib / name) and b["at"] <= at < b["_end"] for b in ambience):
                    continue
                ambience.append({"path": str(lib / name), "at": round(at, 3), "dur": round(end - at, 3),
                                 "gain_db": cfg["gain_db"], "fin": cfg["fin"], "fout": cfg["fout"],
                                 "why": words[i]["t"], "word_at": onset, "_end": end})
    # thin dense one-shots: at most max_foley_per_10s in any 10 s span, keeping the earliest
    foley.sort(key=lambda f: f["at"])
    kept = []
    for f in foley:
        if sum(1 for k in kept if f["at"] - 10.0 < k["at"] <= f["at"]) >= d["max_foley_per_10s"]:
            warnings.append(f"dropped {Path(f['path']).name} at {f['at']:.2f} s for {f['why']!r}: more than "
                            f"{d['max_foley_per_10s']} one-shots in 10 s")
            continue
        kept.append(f)
    foley = kept

    spans = sorted((b["at"], b["_end"]) for b in ambience)
    covered, end = 0.0, 0.0
    for a, b in spans:
        a = max(a, end)
        if b > a:
            covered += b - a
            end = b
    share = covered / seconds if seconds > 0 else 0.0
    if share < d["ambience_min_share"]:
        if base_bed and not _licensed(lib, Path(base_bed).name):
            ambience.insert(0, {"path": str(lib / Path(base_bed).name), "at": 0.0, "dur": round(seconds, 3),
                                "gain_db": d["base_bed_gain_db"], "fin": 1.0, "fout": 1.5, "why": "base bed (no silent scene)",
                                "word_at": 0.0, "_end": seconds})
            share = 1.0
        else:
            warnings.append(f"ambience covers {share:.0%} of the scene, under the {d['ambience_min_share']:.0%} target; "
                            "pass a licensed base bed")

    peak_at = None
    peak_stems = lex["peaks"].get(key, [])
    for i in range(len(words)):
        if _matches(norm, i, peak_stems, bengali):
            peak_at = round(float(words[_sentence_of(sents, i)[1]]["end"]), 3)
            break
    if peak_at is None:
        warnings.append("no peak word found: choose peak_at by hand")
    for b in ambience:
        b.pop("_end", None)
    for e in foley + ambience:
        report.append({"at": e["at"], "sound": Path(e["path"]).name, "word": e["why"]})
    report.sort(key=lambda r: r["at"])
    return {"schema": "eav.soundcues/1", "language": key, "foley": foley, "ambience": ambience, "peak_at": peak_at,
            "ambience_share": round(min(share, 1.0), 3), "warnings": warnings, "report": report}


def words_from_units(units):
    """Estimate word times from spoken units [{start, end, text}]: each unit's words share its span by character
    weight. Good to about +-0.15 s; a forced alignment (transcribe with word timestamps) is exact and preferred."""
    out = []
    for u in units:
        toks = str(u.get("text", "")).split()
        if not toks:
            continue
        a, b = float(u["start"]), float(u["end"])
        if b <= a:
            raise ValueError(f"unit span is empty: {u}")
        weights = [max(len(t), 1) for t in toks]
        total, t0 = float(sum(weights)), a
        for tok, w in zip(toks, weights):
            t1 = t0 + (b - a) * w / total
            out.append({"t": tok, "start": round(t0, 3), "end": round(t1, 3)})
            t0 = t1
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Propose narration-timed foley, ambience and a peak rest for one scene")
    ap.add_argument("--words", required=True, help="JSON list of {t,start,end}, or an object with a 'words' list; "
                    "or a list of spoken units {start,end,text} (word times are then estimated, about +-0.15 s)")
    ap.add_argument("--library", required=True, help="the sound directory (with licences.json)")
    ap.add_argument("--seconds", type=float, required=True, help="the scene's length")
    ap.add_argument("--lang", choices=("en", "bn"))
    ap.add_argument("--lexicon")
    ap.add_argument("--base-bed", help="file name in the library for a quiet bed under the whole scene")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    doc = json.loads(Path(a.words).read_text(encoding="utf-8"))
    words = doc["words"] if isinstance(doc, dict) else doc
    if words and "text" in words[0] and "t" not in words[0]:
        words = words_from_units(words)
    if words and "text" in words[0] and "t" not in words[0]:
        words = words_from_units(words)
    res = propose(words, a.library, a.seconds, load_lexicon(a.lexicon) if a.lexicon else None, a.lang, a.base_bed)
    Path(a.out).write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for r in res["report"]:
        print(f"{r['at']:7.2f} s  {r['sound']:<40} <- {r['word']}")
    print(f"peak_at {res['peak_at']}  ambience {res['ambience_share']:.0%}")
    for w in res["warnings"]:
        print("warning:", w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
