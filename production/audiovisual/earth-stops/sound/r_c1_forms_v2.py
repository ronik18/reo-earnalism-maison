#!/usr/bin/env python3
"""R-C1 written-forms table, version 2 (contract v13). Version 1 (r_c1_forms.py) is kept unchanged for its records.

An independent read of 25 December 2026 (docs/media-studio/direction/earth/contract-v13-read-20261225.md) found that
version 1 also counted changed values ("two three" as "five"), reordered and dropped words and different words
("not able" as "notable") as matches. Version 2 only narrows it. A run of transcript words is rewritten to the script's
words only when both are another written form of the same spoken words:
  number    a digit token, or number words said in English number order, of equal value and sign ("24" and "twenty four",
            "29.5" and "twenty nine point five", "-178" and "minus 178", "600 million", "29th" and "twenty ninth")
  unit      a unit symbol and its word ("km" and "kilometres", "%" and "percent"); singular and plural words stay different
  times     "x" and "times"
  spelling  a listed British and American spelling of one word
  compound  a listed pair written as one word ("per cent" and "percent")
Anything else stays an error. Strict figures are always returned beside the mapped ones.
"""
import sys
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r_c1_forms as v1  # noqa: E402  (also puts the skill software on the path)
from eav.audiocheck import normalise, word_error_rate  # noqa: E402

ONES, TENS, SCALES, ORD_ONES, ORD_TENS, SUFFIX, SPELL = v1.ONES, v1.TENS, v1.SCALES, v1.ORD_ONES, v1.ORD_TENS, v1.SUFFIX, v1.SPELL
SYMBOLS = {"km": "kilometre", "m": "metre", "cm": "centimetre", "mm": "millimetre", "h": "hour", "kg": "kilogram", "%": "percent", "\u00b0": "degree"}
FORMS = {u: {u} if u == "percent" else {u, u + "s"} for u in SYMBOLS.values()}
UNIT_WORDS = set().union(*FORMS.values()) | {"second", "seconds"}
LINKS, DENOM = {"an", "per", "a"}, {"hour", "second"}
COMPOUNDS = {("per", "cent"): "percent", ("spin", "down"): "spindown", ("time", "lapse"): "timelapse", ("well", "known"): "wellknown"}


def _at(t, i):
    return t[i] if i < len(t) else None


def _small(t, i):
    """1 to 99 said as words. (value, ordinal, next) or None."""
    w = _at(t, i)
    if w in TENS:
        n = _at(t, i + 1)
        if n in ONES and 1 <= ONES[n] <= 9:
            return TENS[w] + ONES[n], False, i + 2
        if n in ORD_ONES and ORD_ONES[n] <= 9:
            return TENS[w] + ORD_ONES[n], True, i + 2
        return TENS[w], False, i + 1
    if w in ONES and ONES[w] > 0:
        return ONES[w], False, i + 1
    if w in ORD_ONES:
        return ORD_ONES[w], True, i + 1
    if w in ORD_TENS:
        return ORD_TENS[w], True, i + 1
    return None


def _group(t, i):
    """A number below 10000 said as words, with "hundred". (value, ordinal, next) or None."""
    s = _small(t, i)
    if s is None or s[1] or _at(t, s[2]) != "hundred":
        return s
    value, k = s[0] * 100, s[2] + 1
    rest = _small(t, k + 1 if _at(t, k) == "and" else k)
    return (value + rest[0], rest[1], rest[2]) if rest else (value, False, k)


def _words_number(t, i):
    """A number said as words from t[i]: scales only in falling order. (value, ordinal, next) or None."""
    if _at(t, i) == "zero":
        g = (0, False, i + 1)
    else:
        g = _group(t, i)
    total, j, last = Fraction(0), i, None
    while g is not None:
        value, ordinal, k = Fraction(g[0]), g[1], g[2]
        if not ordinal:
            if _at(t, k) == "point" and (_at(t, k + 1) in ONES and ONES[t[k + 1]] < 10 or str(_at(t, k + 1)).isdigit() and len(t[k + 1]) == 1):
                scale, k = Fraction(1, 10), k + 1
                while _at(t, k) in ONES and ONES[t[k]] < 10 or str(_at(t, k)).isdigit() and len(t[k]) == 1:
                    value += scale * (ONES[t[k]] if t[k] in ONES else int(t[k]))
                    scale /= 10
                    k += 1
            elif t[k:k + 3] == ["and", "a", "half"]:
                value += Fraction(1, 2)
                k += 3
        scale = SCALES.get(_at(t, k))
        if scale and not ordinal:
            if last is not None and scale >= last:
                break
            total, j, last = total + value * scale, k + 1, scale
            g = _group(t, j + 1 if _at(t, j) == "and" else j)
            continue
        if last is not None and value >= last:
            break
        return total + value, ordinal, k
    return (total, False, j) if last is not None else None


def parse_number(t, i):
    """(canonical number token, next index) or None."""
    sign, j = "", i
    if t[i] in ("minus", "plus") and i + 1 < len(t):
        sign, j = "-" if t[i] == "minus" else "+", i + 1
    w = t[j]
    digits = v1._num_tok(w)
    if digits is not None:
        if w[0] in "+-":
            if sign:
                return None
            sign = w[0]
        value, ordinal, k = digits[0], False, j + 1
        if _at(t, k) in SUFFIX:
            ordinal, k = True, k + 1
        while not ordinal and _at(t, k) in SCALES:
            value, k = value * SCALES[t[k]], k + 1
    else:
        r = _words_number(t, j)
        if r is None:
            return None
        value, ordinal, k = r
    return f"#{'o' if ordinal else ''}{sign}{value}", k


def canon(tokens):
    """(canonical token list, rule names used) for a block of normalised tokens."""
    words, rules, i = [], set(), 0
    while i < len(tokens):
        pair = tuple(tokens[i:i + 2])
        if pair in COMPOUNDS:
            words.append(COMPOUNDS[pair])
            rules.add("compound")
            i += 2
        else:
            words.append(tokens[i])
            i += 1
    out, i = [], 0
    while i < len(words):
        t = words[i]
        r = parse_number(words, i)
        if r is not None:
            out.append(r[0])
            rules.add("number")
            i = r[1]
            continue
        if t in ("x", "times", "\u00d7"):
            out.append("times")
            if t != "times":
                rules.add("times")
        elif t in SYMBOLS:
            out.append("U:" + SYMBOLS[t])
            rules.add("unit")
        elif t in SPELL:
            out.append(SPELL[t])
            rules.add("spelling")
        else:
            out.append(t)
        i += 1
    res = []
    for k, t in enumerate(out):
        if t in LINKS and 0 < k < len(out) - 1 and _is_unit(out[k - 1]) and (out[k + 1] in DENOM or out[k + 1] == "U:hour"):
            rules.add("unit")
            continue
        res.append(t)
    return res, rules


def _is_unit(t):
    return t.startswith("U:") or t in UNIT_WORDS


def _same(a, b):
    if a == b:
        return True
    for x, y in ((a, b), (b, a)):
        if x.startswith("U:") and y in FORMS[x[2:]]:
            return True
    return False


def equivalent(S, H):
    """(True, rules) when the heard words H are another written form of the script words S, else (False, set())."""
    if not S or not H:
        return False, set()
    cs, rs = canon(S)
    ch, rh = canon(H)
    if (rs | rh) and len(cs) == len(ch) and all(_same(a, b) for a, b in zip(cs, ch)):
        return True, rs | rh
    return False, set()


def score(script_text, hyp_text):
    """Strict and mapped word error rates, the log of rewrites and the differences that remain."""
    ref, hyp = normalise(script_text), normalise(hyp_text)
    strict = word_error_rate(script_text, hyp_text)
    rewrites, remaining, replace = [], [], {}
    for b in v1._blocks(strict["differences"]):
        ri = [o["ref_index"] for o in b if o["ref_index"] is not None]
        hi = [o["hyp_index"] for o in b if o["hyp_index"] is not None]
        S = ref[min(ri):max(ri) + 1] if ri else []
        H = hyp[min(hi):max(hi) + 1] if hi else []
        ok, rules = equivalent(S, H)
        if ok:
            replace[min(hi)] = (max(hi), S)
            rewrites.append({"script_position": min(ri), "from": " ".join(H), "to": " ".join(S), "rules": sorted(rules)})
        else:
            remaining.append({"script_position": min(ri) if ri else None, "script": " ".join(S), "heard": " ".join(H)})
    out, j = [], 0
    while j < len(hyp):
        if j in replace:
            out.extend(replace[j][1])
            j = replace[j][0] + 1
        else:
            out.append(hyp[j])
            j += 1
    mapped = word_error_rate(script_text, " ".join(out))
    return {"strict_wer": strict["rate"], "strict_errors": strict["errors"], "mapped_wer": mapped["rate"], "mapped_errors": mapped["errors"],
            "reference_words": strict["reference_words"], "rewrites": rewrites, "remaining_differences": remaining}
