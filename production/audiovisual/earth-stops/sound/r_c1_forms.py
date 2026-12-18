#!/usr/bin/env python3
"""R-C1 scoring with a fixed, value-preserving table of written forms (method: r-c1-method-v1.md, written BEFORE mix 3 was built or transcribed).

  python3 -B -I r_c1_forms.py --script-md docs/.../script-v7.5-reading.md --whisper-master T --whisper-narration T --parakeet-master T --parakeet-narration T --out result.json

The contract row R-C1 compares transcript and script "in the script's own written forms". A run of transcript words that is another written form of the SAME
spoken words as the script's words at the aligned place is rewritten to the script's form, and only then counted. The table (nothing else is ever rewritten):
  number    digits and number words of equal value ("24" and "twenty four", "29.5" and "twenty nine and a half", "-178" and "minus 178", "600 million", "29th" and "twenty ninth")
  unit      a unit symbol and its word ("km" and "kilometres", "km/h" and "kilometres an hour", "%" and "percent", the degree sign and "degrees")
  times     "x" and "times" (with the number rule: "x 10" and "times ten")
  spelling  British and American spelling of one word from a listed set ("kilometers" and "kilometres")
  compound  one word and the same letters written as two ("well known", "wellknown")
A difference of value, word or word order is never rewritten: 29.5 against 29, thirty against thirteen, kilometres against miles, "brakes" against "breaks"
all stay errors. Every rewrite is logged (script position, from, to, rule). The strict figures (no table) are always returned beside the mapped ones.
This is root's reading of the row, disclosed for the other agent's review; it does not replace the strict check.
"""
import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "skills" / "earnalism-audiovisual" / "software"))
from eav.audiocheck import normalise, word_error_rate  # noqa: E402

ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: 10 * (i + 2) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
SCALES = {"thousand": 1000, "million": 10 ** 6, "billion": 10 ** 9}
ORD_ONES = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12}
ORD_TENS = {"twentieth": 20, "thirtieth": 30, "fortieth": 40, "fiftieth": 50}
SUFFIX = {"st", "nd", "rd", "th"}
UNITS = {"km": "kilometres", "kilometres": "kilometres", "kilometre": "kilometres", "m": "metres", "metres": "metres", "metre": "metres", "cm": "centimetres", "centimetres": "centimetres",
         "mm": "millimetres", "millimetres": "millimetres", "h": "hour", "hour": "hour", "hours": "hours", "s": "second", "second": "second", "%": "percent", "percent": "percent", "\u00b0": "degrees", "degrees": "degrees",
         "degree": "degrees", "kg": "kilograms", "kilograms": "kilograms"}
LINKS = {"an", "per", "a"}
DENOM = {"hour", "second"}
SPELL = {"kilometers": "kilometres", "kilometer": "kilometre", "meters": "metres", "meter": "metre", "centimeters": "centimetres", "centimeter": "centimetre", "millimeters": "millimetres",
         "organize": "organise", "organized": "organised", "organizes": "organises", "center": "centre", "centers": "centres", "color": "colour", "colors": "colours", "gray": "grey", "liter": "litre",
         "analyze": "analyse", "realize": "realise", "recognize": "recognise", "favor": "favour", "neighbor": "neighbour", "behavior": "behaviour", "defense": "defence", "fiber": "fibre"}


def _num_tok(t):
    """A digit token as (Fraction, sign_given) or None; accepts 12, 3.8, -178, +117."""
    s = t.lstrip("+-")
    if not s or not s.replace(".", "", 1).isdigit() or s.count(".") > 1:
        return None
    return Fraction(s), (-1 if t.startswith("-") else 1)


def _is_numword(t):
    return t in ONES or t in TENS or t in SCALES or t == "hundred" or t in ORD_ONES or t in ORD_TENS


def parse_number(tokens, i):
    """Parse a number starting at tokens[i]. Returns (value, ordinal?, next_index) or None."""
    n = len(tokens)
    t = tokens[i]
    sign = 1
    j = i
    if t in ("minus", "plus") and i + 1 < n and (_num_tok(tokens[i + 1]) or _is_numword(tokens[i + 1])):
        sign = -1 if t == "minus" else 1
        j = i + 1
        t = tokens[j]
    total, cur, seen, ordinal = Fraction(0), Fraction(0), False, False
    k = j
    d = _num_tok(tokens[k]) if k < n else None
    if d is not None:
        cur, sg = d
        sign *= sg
        seen = True
        k += 1
        if k < n and tokens[k] in SUFFIX:
            ordinal = True
            k += 1
    while k < n and not ordinal:
        w = tokens[k]
        if w in ONES and not (seen and d is not None and cur and w != "zero" and False):
            if d is not None and k == j + 1 and w in ONES and False:
                break
            cur += ONES[w]
        elif w in TENS:
            cur += TENS[w]
        elif w in ORD_ONES and (cur % 10 == 0 or not seen or cur == 0 or True):
            cur += ORD_ONES[w]
            ordinal = True
        elif w in ORD_TENS:
            cur += ORD_TENS[w]
            ordinal = True
        elif w == "hundred" and seen:
            cur = (cur if cur else 1) * 100
        elif w == "hundred":
            cur = Fraction(100)
        elif w in SCALES and (seen or cur):
            total += (cur if cur else 1) * SCALES[w]
            cur = Fraction(0)
        elif w == "and" and seen and k + 1 < n and (tokens[k + 1] in ONES or tokens[k + 1] in TENS) and (tokens[k - 1] in ("hundred",) or tokens[k - 1] in SCALES):
            k += 1
            continue
        elif w == "and" and seen and k + 2 < n and tokens[k + 1] == "a" and tokens[k + 2] == "half":
            cur += Fraction(1, 2)
            k += 3
            break
        elif w == "point" and seen and k + 1 < n and (tokens[k + 1] in ONES or tokens[k + 1].isdigit()):
            frac, scale, k2 = Fraction(0), Fraction(1, 10), k + 1
            while k2 < n and (tokens[k2] in ONES and ONES[tokens[k2]] < 10 or tokens[k2].isdigit() and len(tokens[k2]) == 1):
                frac += scale * (ONES[tokens[k2]] if tokens[k2] in ONES else int(tokens[k2]))
                scale /= 10
                k2 += 1
            cur += frac
            k = k2
            continue
        else:
            break
        seen = True
        k += 1
    if not seen:
        return None
    if d is not None and k == j + 1 + (0) and False:
        pass
    return sign * (total + cur), ordinal, k


def canon(tokens):
    """(canonical token list, set of rule names used) for a block of normalised tokens."""
    rules, out, i, n = set(), [], 0, len(tokens)
    while i < n:
        t = tokens[i]
        r = parse_number(tokens, i) if (t in ("minus", "plus") or _num_tok(t) is not None or _is_numword(t)) else None
        if r is not None and not (t in ONES and False):
            v, ordl, k = r
            out.append(f"#{'o' if ordl else ''}{v}")
            if k - i > 1 or _num_tok(t) is not None or t in ("minus", "plus"):
                rules.add("number")
            else:
                rules.add("number")
            i = k
            continue
        if t in ("x", "times", "\u00d7"):
            out.append("times")
            if t != "times":
                rules.add("times")
        elif t in UNITS:
            c = UNITS[t]
            if c != t:
                rules.add("unit")
            out.append(c)
        elif t in SPELL:
            out.append(SPELL[t])
            rules.add("spelling")
        else:
            out.append(t)
        i += 1
    # a link word between two unit words ("kilometres an hour" against "km h") is part of the unit phrase
    res = []
    for idx, t in enumerate(out):
        if t in LINKS and 0 < idx < len(out) - 1 and out[idx - 1] in set(UNITS.values()) and out[idx + 1] in DENOM:
            rules.add("unit")
            continue
        res.append(t)
    return res, rules


def equivalent(S, H):
    """(True, rules) when the hypothesis words H are another written form of the script words S, else (False, set())."""
    if not S or not H:
        return False, set()
    cs, rs = canon(S)
    ch, rh = canon(H)
    if cs == ch and (rs | rh):
        return True, rs | rh
    if "".join(S) == "".join(H) and S != H:
        return True, {"compound"}
    if "".join(cs) == "".join(ch) and cs != ch and not any(x.startswith("#") for x in cs):
        return True, (rs | rh) | {"compound"}
    return False, set()


def _blocks(ops):
    """Group consecutive alignment differences that touch (no matching word between them)."""
    blocks, cur = [], []
    last_r = last_h = None
    for o in ops:
        r, h = o["ref_index"], o["hyp_index"]
        if cur and ((r is not None and last_r is not None and r != last_r + 1) or (h is not None and last_h is not None and h != last_h + 1)
                    or (r is not None and last_r is None and False)):
            blocks.append(cur)
            cur = []
            last_r = last_h = None
        cur.append(o)
        last_r = r if r is not None else last_r
        last_h = h if h is not None else last_h
        # an op without a ref index (insertion) continues at the same ref position; one without hyp index continues at the same hyp position
    if cur:
        blocks.append(cur)
    return blocks


def score(script_text, hyp_text):
    """Strict and mapped word error rates, the log of rewrites and the differences that remain."""
    ref = normalise(script_text)
    hyp = normalise(hyp_text)
    strict = word_error_rate(script_text, hyp_text)
    ops = strict["differences"]
    rewrites, remaining, new_hyp = [], [], list(hyp)
    replace_hyp = {}
    for b in _blocks(ops):
        ri = [o["ref_index"] for o in b if o["ref_index"] is not None]
        hi = [o["hyp_index"] for o in b if o["hyp_index"] is not None]
        S = ref[min(ri):max(ri) + 1] if ri else []
        H = hyp[min(hi):max(hi) + 1] if hi else []
        ok, rules = equivalent(S, H)
        if ok:
            replace_hyp[(min(hi), max(hi))] = S
            rewrites.append({"script_position": min(ri), "from": " ".join(H), "to": " ".join(S), "rules": sorted(rules)})
        else:
            remaining.append({"script_position": min(ri) if ri else None, "script": " ".join(S), "heard": " ".join(H), "context": " ".join(ref[max(0, (min(ri) if ri else 0) - 3):(min(ri) if ri else 0)])})
    out_h, j = [], 0
    starts = {a: (b2, s) for (a, b2), s in replace_hyp.items()}
    while j < len(hyp):
        if j in starts:
            b2, s = starts[j]
            out_h.extend(s)
            j = b2 + 1
        else:
            out_h.append(hyp[j])
            j += 1
    mapped = word_error_rate(script_text, " ".join(out_h))
    return {"strict_wer": strict["rate"], "strict_errors": strict["errors"], "mapped_wer": mapped["rate"], "mapped_errors": mapped["errors"], "reference_words": strict["reference_words"],
            "rewrites": rewrites, "remaining_differences": remaining}


def decide(res, max_wer=0.03):
    """res: {"whisper": {"master": score, "narration": score}, "parakeet": {...}}. R-C1 passes only if every rule holds."""
    reasons, listener = [], []
    seen = {}
    for rec, d in res.items():
        m, nrr = d["master"], d["narration"]
        if m["mapped_wer"] > max_wer:
            reasons.append(f"{rec}: mapped word error rate on the master {m['mapped_wer']:.4f} is over {max_wer}")
        nkeys = {(x["script_position"], x["script"]) for x in nrr["remaining_differences"]}
        for x in m["remaining_differences"]:
            seen.setdefault((x["script_position"], x["script"]), set()).add(rec)
            if (x["script_position"], x["script"]) not in nkeys:
                reasons.append(f"{rec}: difference on the master only, not on the narration alone: '{x['script']}' heard as '{x['heard']}' (script word {x['script_position']})")
    for k, recs in seen.items():
        if len(recs) < len(res):
            listener.append({"script_position": k[0], "script": k[1], "heard_wrong_by_only": sorted(recs)})
    return {"passes": not reasons, "reasons": reasons, "seen_by_only_one_recogniser_for_a_listener": listener}


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--script-md", required=True)
    for k in ("whisper-master", "whisper-narration", "parakeet-master", "parakeet-narration"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(HERE))
    from asr_wer import spoken_text  # noqa: E402
    sp = spoken_text(a.script_md)
    res = {}
    for rec in ("whisper", "parakeet"):
        res[rec] = {w: score(sp, Path(getattr(a, f"{rec}_{w}")).read_text(encoding="utf-8")) for w in ("master", "narration")}
    out = {"method": "r-c1-method-v1.md", "script_words": res["whisper"]["master"]["reference_words"], "results": res, "decision": decide(res)}
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for rec, d in res.items():
        for w, r in d.items():
            print(rec, w, "strict", round(r["strict_wer"], 4), "mapped", round(r["mapped_wer"], 4), "rewrites", len(r["rewrites"]), "remaining", len(r["remaining_differences"]))
    print(json.dumps(out["decision"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
