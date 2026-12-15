#!/usr/bin/env python3
"""Re-time a scene's input timing rows and shot beats to a regenerated voice (root's recipe, 10 Dec 2026).

usage: python3 retime_rows.py SCENE [--root TITLE_ROOT] [--film N] [--write] [--by "authority"]
Reads <scene>.input.json (old rows, shots with `beats`) and <scene>.timing.json (measured on the new voice), measures the
pauses of voice/<scene>.wav (ffmpeg silencedetect -30 dB, 0.05 s: the grant_breath.py measurement) and, for every OLD shot
boundary, picks the legal NEW boundary (a clause boundary of timing.json, or a measured pause inside one of its rows) that
is nearest in characters, keeping the shots in order and distinct (monotonic assignment). A pause costs extra the shorter
it is. The new rows are timing.json's rows split at the pauses used; words never change; every cut stays inside a measured
pause. `breath_min` is the shortest unpunctuated pause used (0.05-0.15), or removed when none is under 0.15 s. The shots'
`beats` are renumbered onto the new beats; durations are laid out by plan-shots. Without --write nothing is changed.
Prints the shift of each boundary in characters; a shift is a content decision (words move to the neighbour shot)."""
import argparse, copy, json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from eav import shotplan  # noqa: E402

PAUSE_DB, PAUSE_MIN = -30, 0.05
SNAP = 8   # a pause within this many characters of the old boundary takes the old boundary's words (the position estimate is
           # only good to about a word); further away the boundary moves to the new words
SHORT_PENALTY = 120.0   # characters of shift worth one second of missing pause length under 0.15 s
UNMATCHED = 10_000


def nn(s): return re.sub(r"\W+", "", s)


def pauses(wav):
    out = subprocess.run(["ffmpeg", "-nostats", "-i", str(wav), "-af", f"silencedetect=noise={PAUSE_DB}dB:d={PAUSE_MIN}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    s = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    e = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    return list(zip(s, e))


def word_ends(text):
    """[(char count of alnum before the cut, index in text of the space)] at every word boundary."""
    return [(len(nn(text[:i])), i) for i, c in enumerate(text) if c == " " and nn(text[:i]) and nn(text[i:])]


def legal(new, P):
    """Legal new boundaries: [{off (alnum chars from scene start), row, kind, start, end, pen, split(text idx or None)}]."""
    out, base = [], 0
    for x, r in enumerate(new):
        n = len(nn(r["text"]))
        if x:
            out.append({"off": base, "row": x - 1, "kind": "clause", "start": new[x - 1]["end"], "end": r["start"], "pen": 0, "idx": None})
        inside = [p for p in P if r["start"] < p[0] and p[1] < r["end"]]
        if inside and n:
            segs, t = [], r["start"]
            for p in inside:
                segs.append((t, p[0])); t = p[1]
            segs.append((t, r["end"]))
            voiced = sum(b - a for a, b in segs) or 1.0
            ends = word_ends(r["text"])
            acc = 0.0
            for k, p in enumerate(inside):
                acc += segs[k][1] - segs[k][0]
                est = acc / voiced * n
                if not ends:
                    continue
                c, idx = min(ends, key=lambda w: (abs(w[0] - est), w[0]))
                ln = p[1] - p[0]
                out.append({"off": base + c, "base": base, "row": x, "kind": "pause", "start": p[0], "end": p[1],
                            "pen": SHORT_PENALTY * max(0.0, 0.15 - ln), "idx": idx})
        base += n
    return out


def assign(old_offs, L):
    """Monotonic assignment of old boundary offsets to distinct legal boundaries with strictly increasing offset."""
    m, n = len(old_offs), len(L)
    INF = float("inf")
    best = [[INF] * n for _ in range(m)]
    back = [[None] * n for _ in range(m)]
    for j in range(n):
        best[0][j] = abs(old_offs[0] - L[j]["off"]) + L[j]["pen"]
    for i in range(1, m):
        run, arg = INF, None
        for j in range(n):
            if j and best[i - 1][j - 1] < run and L[j - 1]["off"] < L[j]["off"]:
                run, arg = best[i - 1][j - 1], j - 1
            elif j and L[j - 1]["off"] >= L[j]["off"]:
                pass
            # running minimum over all k<j with L[k].off < L[j].off
            mn, am = INF, None
            for k in range(j):
                if L[k]["off"] < L[j]["off"] and best[i - 1][k] < mn:
                    mn, am = best[i - 1][k], k
            if am is not None:
                best[i][j] = mn + abs(old_offs[i] - L[j]["off"]) + L[j]["pen"]
                back[i][j] = am
    j = min(range(n), key=lambda j: best[m - 1][j])
    if best[m - 1][j] == INF:
        return None
    pick = [j]
    for i in range(m - 1, 0, -1):
        j = back[i][j]; pick.append(j)
    return [L[j] for j in reversed(pick)]


HOLD_S = 5.9985       # target hold of a non-Wan shot (R1 limit GAP_S = 6.0)
MARGIN_S = 0.003      # a cut_at keeps this far from the words, or a quarter of a short pause
SHIFT_COST, OVER_COST = 4.0, 20.0


def _iv(nb, j):
    """The cut interval [lo, hi] and the middle of the pause before beat j."""
    a, b = nb[j - 1]["end"], nb[j]["start"]
    m = min(MARGIN_S, (b - a) / 4)
    return a + m, b - m, round((a + b) / 2, 3)


def fit(nb, first, shots, ks, length, speech_end, fixed, peak_k=None, peak_at=None, relax=()):
    """Choose each shot start (a beat, within 2 of the mapped one unless in `fixed`) and the cut times so that no non-Wan
    shot holds more than HOLD_S and the peak shot (peak_k) is at least PEAK_MIN_S long and holds `peak_at`.
    Returns ({shot k: start beat, None for a tail}, {shot k: cut time}, {shot k: middle of its pause}) or None."""
    L = {k: (99.0 if shots[k]["motion"] == "wan" or k in relax else HOLD_S) for k in ks}
    tailcut = round(speech_end + shotplan.TAIL_CUT_S, 3)
    pmin = shotplan.PEAK_MIN_S + 0.003

    def cands(k):
        if shots[k]["beats"] == "tail":
            return [None]
        rng = [0] if k in fixed else [0, -1, 1, -2, 2]
        return [first[k] + d for d in rng if 0 < first[k] + d < len(nb)]

    def span(c):
        return (tailcut, tailcut, tailcut) if c is None else _iv(nb, c)

    def pair_ok(pk, psp, sp):
        if sp[0] - psp[1] > L[pk] + 1e-9:
            return False
        if pk == peak_k:
            if sp[1] - psp[0] < pmin or psp[0] > peak_at or sp[1] < peak_at:
                return False
        return True

    bs = ks[1:]
    layers = []
    prev = {"s": (0.0, None)}
    prev_span = {"s": (0.0, 0.0, 0.0)}
    prev_beat = {"s": -1}
    for i, k in enumerate(bs):
        pk = ks[i]
        cur, cur_span, cur_beat = {}, {}, {}
        for c in cands(k):
            sp = span(c)
            best = None
            for pc, (pcost, _) in prev.items():
                if c is not None and prev_beat[pc] >= c:
                    continue
                if not pair_ok(pk, prev_span[pc], sp):
                    continue
                tot = pcost + SHIFT_COST * (0 if c is None else abs(c - first[k])) \
                    + OVER_COST * max(0.0, sp[2] - prev_span[pc][2] - L[pk])
                if best is None or tot < best[0]:
                    best = (tot, pc)
            if best:
                key = "tail" if c is None else c
                cur[key], cur_span[key], cur_beat[key] = best, sp, (len(nb) if c is None else c)
        if not cur:
            fit.fail = f"no start beat for shot {k} (after shot {pk}) lets shot {pk} hold within its limits"
            return None
        layers.append((cur, cur_span))
        prev, prev_span, prev_beat = cur, cur_span, cur_beat
    lastk = ks[-1]
    fin = None
    for key, (cost, _) in prev.items():
        end_sp = (length, length, length)
        if not pair_ok(lastk, prev_span[key], end_sp):
            continue
        if fin is None or cost < fin[0]:
            fin = (cost, key)
    if fin is None:
        fit.fail = f"the last shot {lastk} cannot end at the scene end within its limits"
        return None
    chosen, key = [], fin[1]
    for i in range(len(bs) - 1, -1, -1):
        chosen.append(key)
        key = layers[i][0][key][1]
    chosen.reverse()
    beat_of = {bs[i]: (None if chosen[i] == "tail" else chosen[i]) for i in range(len(bs))}
    n = len(bs)
    lo = [layers[i][1][chosen[i]][0] for i in range(n)]
    hi = [layers[i][1][chosen[i]][1] for i in range(n)]
    mid = [layers[i][1][chosen[i]][2] for i in range(n)]
    # project the middles onto the cut windows, the holds and the peak length (alternating projections)
    T = [0.0] + list(mid) + [length]
    LO = [0.0] + lo + [length]
    HI = [0.0] + hi + [length]
    for _ in range(4000):
        for i in range(len(T)):
            T[i] = min(max(T[i], LO[i]), HI[i])
        for i, k in enumerate(ks):
            d = T[i + 1] - T[i]
            if d > L[k]:
                ex = d - L[k]; T[i] += ex / 2; T[i + 1] -= ex / 2
            if k == peak_k and d < pmin:
                ex = pmin - d; T[i] -= ex / 2; T[i + 1] += ex / 2
    T = [round(v, 3) for v in T]
    for i, k in enumerate(ks):
        d = T[i + 1] - T[i]
        if not (LO[i] - 1e-9 <= T[i] <= HI[i] + 1e-9) or d > (6.0 if L[k] < 50 else 99.0) + 1e-9 or (k == peak_k and d < shotplan.PEAK_MIN_S + 1e-9) \
                or (k == peak_k and not T[i] <= peak_at <= T[i + 1]):
            fit.fail = f"shot {k} cannot hold the cut windows, the 6 s limit and the peak together"
            return None
    return beat_of, {bs[i]: T[i + 1] for i in range(n)}, {bs[i]: mid[i] for i in range(n)}


def _head_input(path):
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=path.parent, capture_output=True, text=True, check=True).stdout.strip()
        rel = path.resolve().relative_to(pathlib.Path(top).resolve())
        return json.loads(subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=top, capture_output=True, text=True, check=True).stdout)
    except Exception:
        return None


def remap_peak(at, old, new):
    """The second of the new narration that carries the same words (or the same pause) as `at` did in the old beats."""
    on, cum = [], 0
    for b in old:
        on.append(cum); cum += len(nn(b["text"]))
    nofs, cum = [], 0
    for b in new:
        nofs.append(cum); cum += len(nn(b["text"]))
    j = next((i for i, b in enumerate(old) if at <= b["end"] or (i + 1 < len(old) and at < old[i + 1]["start"])), len(old) - 1)
    b = old[j]
    if at <= b["end"]:
        p = on[j] + max(0.0, (at - b["start"]) / (b["end"] - b["start"])) * len(nn(b["text"]))
        m = max(i for i, o in enumerate(nofs) if o <= p + 1e-9)
        nb_ = new[m]
        frac = (p - nofs[m]) / max(1, len(nn(nb_["text"])))
        return round(nb_["start"] + min(1.0, frac) * (nb_["end"] - nb_["start"]), 2)
    p = on[j + 1] if j + 1 < len(old) else cum
    m = max(i for i, o in enumerate(nofs) if o <= p + 1e-9)
    if abs(nofs[m] - p) < 1e-9:   # the same words begin a new beat: the middle of the pause before it
        return round((new[m - 1]["end"] + new[m]["start"]) / 2, 2) if m else round(new[0]["start"], 2)
    nb_ = new[m]   # no pause there in the new voice: the words' place inside the beat
    frac = (p - nofs[m]) / max(1, len(nn(nb_["text"])))
    return round(nb_["start"] + min(1.0, frac) * (nb_["end"] - nb_["start"]), 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene"); ap.add_argument("--root", default=str(HERE.parents[4] / "production/audiovisual/bharat-crossroads/series-ch01"))
    ap.add_argument("--film", type=int, default=1); ap.add_argument("--write", action="store_true")
    ap.add_argument("--by", default="Standing delegation (owner, 5 Dec 2026, references/autonomy.md)")
    a = ap.parse_args()
    F = pathlib.Path(a.root) / "film" / f"film-{a.film:02d}"
    P_ = F / "shots"
    inp = P_ / f"{a.scene}.input.json"
    d = json.load(open(inp)); t = json.load(open(P_ / f"{a.scene}.timing.json"))
    new = copy.deepcopy(t["timing"])
    text = " ".join(r["text"] for r in new)
    old_rows = d["timing"]
    if nn(" ".join(r["text"] for r in old_rows)) != nn(text):
        print("old rows and timing.json do not spell the same words"); return 2
    old_bm = (d.get("breath_min") or {}).get("seconds", shotplan.BREATH_MIN_S)
    old_beats = shotplan.beats(text, old_rows, old_bm)
    # old shot boundaries as alnum offsets
    off, cum = [], 0
    for b in old_beats:
        off.append(cum); cum += len(nn(b["text"]))
    total = cum
    shots = d["shots"]
    starts = []
    for s in shots:
        b = s["beats"]
        starts.append(None if b == "tail" else b[0])
    cuts_idx = [k for k, st in enumerate(starts) if st not in (None, 0)]
    old_offs = [off[starts[k]] for k in cuts_idx]
    P = pauses(F / "voice" / f"{a.scene}.wav")
    L = legal(new, P)
    pick = assign(old_offs, L) if old_offs else []
    if pick is None:
        print("no monotonic assignment"); return 3
    for n_, pk in enumerate(pick):
        if pk["kind"] == "pause" and abs(pk["off"] - old_offs[n_]) <= SNAP:
            ends = {c: i for c, i in word_ends(new[pk["row"]]["text"])}
            c = old_offs[n_] - pk["base"]
            if c in ends:
                pk["idx"], pk["off"] = ends[c], old_offs[n_]
    # new rows: split at picked pauses
    rows = copy.deepcopy(new)
    pauses_used = []
    for pk in sorted([p for p in pick if p["kind"] == "pause"], key=lambda p: -p["start"]):
        r = next(r for r in rows if r["start"] < pk["start"] and pk["end"] < r["end"])
        i = rows.index(r)
        txt = r["text"]
        left = {**{k: v for k, v in r.items()}, "end": round(pk["start"], 3), "text": txt[:pk["idx"]].strip()}
        right = {"start": round(pk["end"], 3), "end": r["end"], "text": txt[pk["idx"]:].strip(), "split": "position",
                 "unit_key": r.get("unit_key")}
        rows[i:i + 1] = [left, right]
        pauses_used.append(pk)
    short = [p for p in pauses_used if not shotplan._ends_punct(next(r for r in rows if abs(r["end"] - p["start"]) < 1e-3)["text"])]
    bm = None
    if short:
        mn = min(p["end"] - p["start"] for p in short)
        bm = max(shotplan.BREATH_FLOOR_S, min(shotplan.BREATH_MIN_S, int((mn - 0.002) * 100) / 100))
        if bm >= shotplan.BREATH_MIN_S - 1e-9: bm = None
    nb = shotplan.beats(text, rows, bm if bm else shotplan.BREATH_MIN_S)
    noff, cum = [], 0
    for b in nb:
        noff.append(cum); cum += len(nn(b["text"]))
    # new shot beats
    bounds = [0] + [p["off"] for p in pick] + [total]
    newshots = copy.deepcopy(shots)
    ci = 0
    report = []
    seq = []
    for k, s in enumerate(shots):
        lo = 0 if starts[k] in (None, 0) and k == 0 else (bounds[1 + cuts_idx.index(k)] if k in cuts_idx else None)
        seq.append(lo)
    for n_, k in enumerate(cuts_idx):
        p = pick[n_]
        shift = p["off"] - old_offs[n_]
        report.append((k, shift, p["kind"], round(p["end"] - p["start"], 3)))
    # beat index of each shot start
    def beat_of(offv):
        return next((i for i, o in enumerate(noff) if o == offv), None)
    first = {}
    for n_, k in enumerate(cuts_idx):
        bi = beat_of(pick[n_]["off"])
        if bi is None:
            print(f"boundary {k} at {pick[n_]['off']} is not a new beat start"); return 4
        first[k] = bi
    first[0] = 0
    ks = list(range(len(shots)))
    pk_shot = (d.get("peak") or {}).get("shot")
    solid = {k for k, sh in enumerate(shots) if sh["motion"] == "sketch"}   # a sketch clip is drawn to its shot's words
    fixed = {k for k in ks[1:] if k in solid or (k - 1) in solid}
    speech_end = rows[-1]["end"]
    head = _head_input(inp)   # the peak's second is mapped from the voice it was written for (the committed input)
    hd = head or d
    hb = shotplan.beats(text, hd["timing"], (hd.get("breath_min") or {}).get("seconds", shotplan.BREATH_MIN_S)) if head else old_beats
    pk_at = (hd.get("peak") or {}).get("at")
    new_at = remap_peak(pk_at, hb, nb) if pk_at is not None else None
    if new_at is not None:   # R3: the peak sits at 70-85 % of the scene, on a word or in a measured pause
        lo_, hi_ = shotplan.PEAK_LO * float(t["length_s"]) + 0.01, shotplan.PEAK_HI * float(t["length_s"]) - 0.01
        if not lo_ <= new_at <= hi_:
            tgt = min(max(new_at, lo_), hi_)
            near = min(P, key=lambda q: abs((q[0] + q[1]) / 2 - tgt))
            nudged = round((near[0] + near[1]) / 2, 2) if abs((near[0] + near[1]) / 2 - tgt) < 0.6 and lo_ <= (near[0] + near[1]) / 2 <= hi_ else round(tgt, 2)
            print(f"  peak at {new_at} s falls outside 70-85 % of {t['length_s']} s: moved to {nudged} s (the nearest in-window pause)")
            new_at = nudged
    got = fit(nb, first, shots, ks, float(t["length_s"]), speech_end, fixed,
              (pk_shot - 1) if pk_shot else None, new_at)
    widened = False
    if got is None:   # retry with every pause edge widened to the -30 dB pause that encloses it (the grant_breath.py measurement)
        wr = copy.deepcopy(rows)
        for i_ in range(len(wr) - 1):
            e0, s1 = wr[i_]["end"], wr[i_ + 1]["start"]
            q = next((q for q in P if q[0] <= e0 + 1e-6 and q[1] >= s1 - 1e-6), None)
            if q and q[0] > wr[i_]["start"] + 0.2 and q[1] < wr[i_ + 1]["end"] - 0.2:
                wr[i_]["end"], wr[i_ + 1]["start"] = round(q[0], 3), round(q[1], 3)
        nb2 = shotplan.beats(text, wr, bm if bm else shotplan.BREATH_MIN_S)
        if len(nb2) == len(nb):
            got = fit(nb2, first, shots, ks, float(t["length_s"]), speech_end, fixed,
                      (pk_shot - 1) if pk_shot else None, new_at)
            if got is not None:
                rows, nb, widened = wr, nb2, True
                print("  pause edges widened to the -30 dB pauses that enclose them (the 0.04-0.2 s the -38 dB rows leave out)")
    relax, fail = [], ""
    if got is None:   # shots whose words alone run past 6 s cannot be saved by cuts: keep their beats, fit the rest
        fail = getattr(fit, "fail", "")
        for k in ks:
            b = shots[k]["beats"]
            if b != "tail" and shots[k]["motion"] != "wan" and nb[min(b[1], len(nb) - 1)]["end"] - nb[b[0]]["start"] > HOLD_S - 0.005:
                relax.append(k)
        got = fit(nb, first, shots, ks, float(t["length_s"]), speech_end, fixed, (pk_shot - 1) if pk_shot else None, new_at, set(relax)) if relax else None
        if got is not None:
            print(f"  shot(s) {relax} hold over 6 s on their words alone (no pause inside): they need a new shot or a Wan beat; the rest is fitted")
    if got is None:
        print("no choice of cuts keeps every non-Wan shot within 6 s:", getattr(fit, "fail", fail if relax is not None else ""))
        got = ({k: (None if shots[k]["beats"] == "tail" else first[k]) for k in ks[1:]}, {}, {})
        fitted = False
    else:
        fitted = True
    beat_of, cuts, mids = got
    startb = {0: 0, **beat_of}
    for i_, k in enumerate(ks):
        if shots[k]["beats"] == "tail":
            continue
        nxt_ = (startb[ks[i_ + 1]] if i_ + 1 < len(ks) and startb[ks[i_ + 1]] is not None else len(nb)) - 1
        newshots[k]["beats"] = [startb[k], nxt_]
    dropped = []
    for k in ks[1:]:
        newshots[k].pop("cut_at", None)
        if fitted and k in cuts and abs(cuts[k] - mids[k]) > 1e-3 and shots[k]["beats"] != "tail":
            newshots[k]["cut_at"] = cuts[k]
            dropped.append((k, cuts[k]))
    moved = [(k, startb[k] - first[k]) for k in ks[1:] if shots[k]["beats"] != "tail" and startb[k] != first[k]]
    # shots whose start is None are tail shots
    print(f"{a.scene}: old beats {len(old_beats)} -> new {len(nb)}, shots {len(shots)}, boundaries {len(cuts_idx)}, "
          f"breath_min {bm}, voice {t['length_s']} (old input {d.get('length_s')})")
    for k, shift, kind, ln in report:
        mot = shots[k]["motion"][0]
        print(f"  shot {k:>2}{mot}: shift {shift:+4d} chars  via {kind:6} pause {ln:.2f}s" + ("   <-- moved" if abs(shift) > 0 else ""))
    for k, at in dropped:
        print(f"  shot {k}: cut_at {at} (middle {mids[k]}): keeps the shot before it within 6 s")
    for k, dl in moved:
        print(f"  shot {k}: starts {dl:+d} beat(s) from the mapped one: words move to the neighbouring shot")
    if a.write:
        d["timing"], d["length_s"], d["shots"] = rows, t["length_s"], newshots
        if new_at is not None:
            d["peak"] = {**d["peak"], "at": new_at}
        if widened and not bm:
            bm = shotplan.BREATH_MIN_S
            short = []
        if bm:
            d["breath_min"] = {"seconds": bm, "reason": f"{a.by}: re-timed on the regenerated voice of 9 Dec 2026 (software/scripts/retime_rows.py): "
                               "cuts only on measured pauses (ffmpeg silencedetect, -30 dB, 0.05 s)"
                               + (" inside unpunctuated clauses: " + ", ".join(f"{p['start']:g}-{p['end']:g} s" for p in sorted(short, key=lambda p: p['start'])) if short else "")
                               + ("; each pause edge is the enclosing -30 dB pause's, 0.04-0.2 s wider than the -38 dB rows of timing.json, so that no non-Wan shot holds over 6 s" if widened else "")
                               + f"; the standard stays 0.15 s at -38 dBFS for every other scene. Word positions in the split rows are estimated "
                               "from the voiced time, so the pictures may sit up to about 1 s off their words."}
        else:
            d.pop("breath_min", None)
        json.dump(d, open(inp, "w"), ensure_ascii=False, indent=1)
        print("written", inp)
    return 0


if __name__ == "__main__":
    sys.exit(main())
