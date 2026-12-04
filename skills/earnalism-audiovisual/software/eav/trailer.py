"""trailer: a draft cut from whole sentences of the finished film, between the film's own cards.

`plan` picks whole narration sentences of the film (blocks of consecutive sentences) whose shots score highest, in film
order, starting with the film's hook (its first sentence) and stopping before the last episode's resolution (its last
scene), every cut inside a narration pause (`shotscore.pause_ok`) and in a silence long enough to hold the short audio
crossfade. It raises when no plan fits the spec's length and never stretches, pads or loops.

`render` joins the title card, the segments (picture and sound from the film, only short crossfades) and the END card
(the credits card; a derived language's carries the label line). Nothing is drawn but the label line, nothing is
generated, and the sound is mastered to the spec's loudness with the true peak under the spec's ceiling. The output is
a local file: this module reaches no service.
"""
import hashlib
import tempfile
from pathlib import Path

from . import film, mix, promo, shotscore

EPS = 1e-6


def _scene_of(key) -> str:
    return str(key).rpartition("-")[0]


def scored_shots(spans, scores) -> list:
    """The film's shots on the film timeline joined to their scores, as `plan` takes them: `spans` are the film record's
    `shot_spans` ({scene_id, n, start, end}), `scores` what `shotscore.read_scores` returns ({"<scene>-<n>": {total}})."""
    out = []
    for sp in spans:
        row = scores.get(f"{sp['scene_id']}-{sp['n']}")
        total = row.get("total") if isinstance(row, dict) else None
        out.append({"scene": sp["scene_id"], "shot": sp["n"], "t0": float(sp["start"]), "t1": float(sp["end"]),
                    "score": float(total) if isinstance(total, (int, float)) else None})
    return out


def _allowed_scenes(episodes_plan) -> list:
    """The scenes a promo may draw from: every scene of the plan except the last scene of the last episode (the
    resolution, which is never given away)."""
    eps = (episodes_plan or {}).get("episodes") or []
    order = [sid for e in eps for sid in e.get("scenes") or []]
    if len(order) < 2:
        raise ValueError("the episodes plan has fewer than two scenes: there is nothing before the resolution to cut")
    return order[:-1]


def _overlap(a0, a1, b0, b1) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def _unit_score(u, shots):
    """The unit's score: its overlapping scored shots, weighted by the time they share with it; None when none is scored."""
    num = den = 0.0
    for s in shots:
        w = _overlap(u["start"], u["end"], s["t0"], s["t1"])
        if w > 0 and s["score"] is not None:
            num += w * s["score"]
            den += w
    return num / den if den else None


def blocks(timing, shot_scores, episodes_plan, seg_range, xf, scenes_allowed=None) -> list:
    """Every candidate block: consecutive sentences of the allowed scenes whose two cuts sit in narration pauses of at least
    twice the crossfade, a length inside `seg_range` and every sentence scored. [{t0, t1, scene, shot, score, first}],
    `first` the index of the block's first sentence in film order."""
    units = sorted(({"key": t["unit_key"], "start": float(t["start"]), "end": float(t["end"]),
                     "scene": _scene_of(t["unit_key"])} for t in timing), key=lambda u: (u["start"], u["end"]))
    allowed = set(scenes_allowed if scenes_allowed is not None else _allowed_scenes(episodes_plan))
    rows = [{"start": u["start"], "end": u["end"]} for u in units]
    inf = float("inf")
    out = []
    for i, u in enumerate(units):
        if u["scene"] not in allowed:
            continue
        gap_b = u["start"] - (units[i - 1]["end"] if i else 0.0)
        for j in range(i, len(units)):
            v = units[j]
            if v["scene"] not in allowed or (j > i and v["start"] < units[j - 1]["end"] - EPS):
                break
            gap_a = (units[j + 1]["start"] - v["end"]) if j + 1 < len(units) else inf
            t0, t1 = round(u["start"] - xf, 3), round(v["end"] + xf, 3)
            if t1 - t0 > seg_range[1] + EPS:
                break
            if gap_b < 2 * xf - EPS or gap_a < 2 * xf - EPS or t1 - t0 < seg_range[0] - EPS or t0 < 0:
                continue
            if not (shotscore.pause_ok(t0, rows) and shotscore.pause_ok(t1, rows)):
                continue
            span = units[i:j + 1]
            scored = [(x, _unit_score(x, shot_scores)) for x in span]
            if any(sc is None for _, sc in scored):
                continue
            weight = sum(x["end"] - x["start"] for x, _ in scored)
            score = sum((x["end"] - x["start"]) * sc for x, sc in scored) / weight
            near = [s for s in shot_scores if s["score"] is not None and _overlap(u["start"], v["end"], s["t0"], s["t1"]) > 0]
            best = max(near, key=lambda s: (s["score"], -s["t0"]))
            out.append({"t0": t0, "t1": t1, "scene": best["scene"], "shot": best["shot"], "score": score, "first": i})
    return out


def _total(segs, cards_s, xf) -> float:
    return cards_s + sum(s["t1"] - s["t0"] for s in segs) - xf * (len(segs) + 1)


def plan(timing, shot_scores, episodes_plan, spec) -> list:
    """[{t0, t1, scene, shot}] in film order: the film's hook, then the best-scoring blocks that fit, within the spec's
    seconds range (title card and END card included). ValueError when no plan fits."""
    tr = spec["trailer"]
    xf = tr["crossfade_s"]
    lo, hi = tr["seconds"]
    cards_s = tr["card_seconds"]["title"] + tr["card_seconds"]["end"]
    cands = blocks(timing, shot_scores, episodes_plan, tr["segment_seconds"], xf)
    first = min((t["start"] for t in timing), default=None)
    if not cands or first is None:
        raise ValueError("no sentence of the film can be cut: none sits between narration pauses long enough for the "
                         "crossfade, inside the segment length, with scored shots")
    hooks = [c for c in cands if c["first"] == min(x["first"] for x in cands)]
    hook = max(hooks, key=lambda c: (c["score"], -c["t0"]))
    if abs(hook["t0"] + xf - first) > EPS:
        raise ValueError("the film's first sentence cannot open the trailer (it is not between pauses, too long or "
                         "unscored): the hook is never skipped")
    chosen = [hook]
    if _total(chosen, cards_s, xf) > hi + EPS:
        raise ValueError(f"the hook alone with the cards is longer than the spec's {hi:g} s")
    for c in sorted(cands, key=lambda c: (-c["score"], c["t0"])):
        if any(c["t0"] < k["t1"] - EPS and k["t0"] < c["t1"] - EPS for k in chosen):
            continue
        if _total(chosen + [c], cards_s, xf) <= hi + EPS:
            chosen.append(c)
    total = _total(chosen, cards_s, xf)
    if total < lo - EPS:
        raise ValueError(f"the film's whole sentences before its resolution make only {total:.1f} s of trailer; the spec "
                         f"needs {lo:g} to {hi:g} s (a trailer is never stretched or padded)")
    return [{"t0": c["t0"], "t1": c["t1"], "scene": c["scene"], "shot": c["shot"]}
            for c in sorted(chosen, key=lambda c: c["t0"])]


# ----------------------------------------------------------------------------------------------- the cut
AUDIO = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"


def _frames(seconds, fps) -> int:
    return max(1, round(seconds * fps))


def cut_graph(film_mp4, items, *, canvas, fps, xf, label, language, letterbox) -> dict:
    """The ffmpeg arguments and the video and audio filter graphs that join `items` with crossfades of `xf` seconds:
    ("card", png, seconds, labelled) and ("seg", {t0, t1}) in order. Segments are trimmed on the film's own frames (never
    stretched); a card is its PNG, scaled to the canvas, with the label line on the one marked labelled."""
    info = promo.probe(film_mp4)
    film_fps = round(info["fps"])
    if film_fps != fps:
        raise ValueError(f"the film runs at {info['fps']:g} fps; the cut is made at {fps}")
    cw, ch = canvas
    nfr = _frames(xf, fps)
    xfs = nfr / fps
    film_frames = int(info["seconds"] * fps + 1e-6)
    segs = [it[1] for it in items if it[0] == "seg"]
    args = ["-i", str(film_mp4)]
    cards = {}
    for k, it in enumerate(items):
        if it[0] == "card":
            n = _frames(it[2], fps)
            args += ["-loop", "1", "-framerate", str(fps), "-t", f"{n / fps:.6f}", "-i", str(it[1]),
                     "-f", "lavfi", "-t", f"{n / fps:.6f}", "-i", "anullsrc=r=48000:cl=stereo"]
            cards[k] = (len(cards) * 2 + 1, n)
    bg = "0x%02x%02x%02x" % film.CARD_BG
    fit = (f"scale={cw}:-2:flags=lanczos,pad={cw}:{ch}:(ow-iw)/2:(oh-ih)/2:color={bg}" if letterbox
           else f"scale={cw}:{ch}:flags=lanczos")
    v, a, lens = [], [], []
    vs = [f"[sv{i}]" for i in range(len(segs))]
    as_ = [f"[sa{i}]" for i in range(len(segs))]
    if segs:
        v.append(f"[0:v]split={len(segs)}{''.join(vs)}")
        a.append(f"[0:a]asplit={len(segs)}{''.join(as_)}")
    si = 0
    for k, it in enumerate(items):
        if it[0] == "seg":
            s = it[1]
            first = int(round(s["t0"] * fps))
            n = _frames(s["t1"] - s["t0"], fps)
            if first < 0 or first + n > film_frames:
                raise ValueError(f"segment {s['t0']}-{s['t1']} is not inside the film ({info['seconds']:.2f} s)")
            v.append(f"{vs[si]}trim=start_frame={first}:end_frame={first + n},setpts=PTS-STARTPTS,fps={fps},{fit},"
                     f"setsar=1,format=yuv420p,settb=1/{fps}[v{k}]")
            a.append(f"{as_[si]}atrim=start={first / fps:.6f}:end={(first + n) / fps:.6f},asetpts=PTS-STARTPTS,{AUDIO}[a{k}]")
            si += 1
        else:
            idx, n = cards[k]
            lab = film._label_filter(label, language, canvas) if it[3] else ""
            v.append(f"[{idx}:v]fps={fps},trim=end_frame={n},setpts=PTS-STARTPTS,{fit},setsar=1{lab},"
                     f"format=yuv420p,settb=1/{fps}[v{k}]")
            a.append(f"[{idx + 1}:a]atrim=duration={n / fps:.6f},asetpts=PTS-STARTPTS,{AUDIO}[a{k}]")
        lens.append(n / fps)
    at, cum = [0.0], lens[0]
    vlast, alast = "[v0]", "[a0]"
    for k in range(1, len(items)):
        at.append(cum - xfs)
        v.append(f"{vlast}[v{k}]xfade=transition=fade:duration={xfs:.6f}:offset={cum - xfs:.6f}[x{k}]")
        a.append(f"{alast}[a{k}]acrossfade=d={xfs:.6f}:c1=tri:c2=tri[y{k}]")
        vlast, alast = f"[x{k}]", f"[y{k}]"
        cum += lens[k] - xfs
    return {"args": args, "video": ";".join(v), "audio": ";".join(a), "video_out": vlast, "audio_out": alast,
            "seconds": cum, "at": at, "crossfade_s": xfs}


def master(audio_wav, out_wav, target, tol, tp_max) -> dict:
    """Two-pass loudnorm of a wav to the spec's loudness, true peak held below the ceiling by the film's margin."""
    ceiling = tp_max - film.TP_MARGIN
    base = f"loudnorm=I={target:g}:TP={ceiling:g}:LRA=11"
    r = promo.ffmpeg(["-i", str(audio_wav), "-af", base + ":print_format=json", "-f", "null", "-"], capture=True, loglevel="info")
    st = mix.loudnorm_stats(r.stderr)
    if any(str(st[k]).strip("-+").lower() in ("inf", "nan") for k in ("input_i", "input_tp")):
        raise ValueError("the sound is silent or unmeasurable; it cannot be mastered")
    f = (f"{base}:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}:"
         f"measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true")
    promo.ffmpeg(["-i", str(audio_wav), "-af", f, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)])
    return st


def check_cards(cards_dir, label) -> dict:
    """The cards of the cut: cards.json beside title.png and credits.png, built without a label (the label line is drawn
    on the END card here, once)."""
    d = Path(cards_dir)
    try:
        meta = promo._json(d / "cards.json")
    except (OSError, ValueError):
        raise ValueError(f"{d / 'cards.json'} cannot be read: make the cards with film.cards first") from None
    if "label" in meta:
        raise ValueError("the cards were made with a label; make them without one, the END card's label line is drawn "
                         "by the cut")
    for k in ("title", "credits"):
        if not Path(meta["cards"][k]).is_file():
            raise ValueError(f"the {k} card {meta['cards'][k]} is missing")
    return meta


def render_items(film_mp4, items, out, *, label, language, canvas, fps, xf, letterbox, spec, subtitle=None) -> dict:
    """Build, master and encode `items` into `out` (ENCODE_ARGS, so the bytes depend only on the inputs and the toolchain);
    returns {sha256, seconds, lufs, true_peak, at, graph}. The output is removed when it misses the loudness gates."""
    g = cut_graph(film_mp4, items, canvas=canvas, fps=fps, xf=xf, label=label, language=language, letterbox=letterbox)
    ld = spec["loudness"]
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        body, mastered = td / "body.wav", td / "master.wav"
        promo.ffmpeg([*g["args"], "-filter_complex", g["audio"], "-map", g["audio_out"], "-ar", "48000", "-ac", "2",
                      "-c:a", "pcm_s16le", str(body)])
        master(body, mastered, ld["target"], ld["tolerance"], ld["true_peak_max"])
        n_in = len([x for x in g["args"] if x == "-i"])
        soft = ["-i", str(subtitle), "-map", f"{n_in + 1}:s", "-c:s", "mov_text"] if subtitle else []
        promo.ffmpeg([*g["args"], "-i", str(mastered), *(soft[:2]), "-filter_complex", g["video"], "-map", g["video_out"],
                      "-map", f"{n_in}:a", *(soft[2:]), "-t", f"{g['seconds']:.6f}", *promo.ENCODE_ARGS,
                      str(out)])
    m = mix.measure(out)
    if abs(m["lufs"] - ld["target"]) > ld["tolerance"] or m["true_peak"] > ld["true_peak_max"]:
        out.unlink()
        raise ValueError(f"the cut measures {m['lufs']:.1f} LUFS and {m['true_peak']:.1f} dBTP; the gates are "
                         f"{ld['target']:g} +-{ld['tolerance']:g} LUFS and at most {ld['true_peak_max']:g} dBTP")
    return {"sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "seconds": promo.probe(out)["seconds"],
            "lufs": m["lufs"], "true_peak": m["true_peak"], "at": g["at"], "graph": g}


def _items(segments, cards_dir, label, spec) -> list:
    meta = check_cards(cards_dir, label)
    tr = spec["trailer"]["card_seconds"]
    return [("card", meta["cards"]["title"], tr["title"], False),
            *(("seg", s) for s in segments),
            ("card", meta["cards"]["credits"], tr["end"], True)]


def graph(film_mp4, segments, cards_dir, *, label=None, language, role=None, spec=None) -> dict:
    """The trailer's ffmpeg arguments and filter graphs (what `render` runs); no file is written."""
    spec = spec or promo.spec()
    promo.require_label(role or promo.role_of(label), label)
    info = promo.probe(film_mp4)
    return cut_graph(film_mp4, _items(segments, cards_dir, label, spec), canvas=(info["width"], info["height"]),
                     fps=round(info["fps"]), xf=spec["trailer"]["crossfade_s"], label=label, language=language, letterbox=False)


def render(film_mp4, segments, cards_dir, out, *, label=None, language, role=None, spec=None) -> dict:
    """Cut the trailer: {sha256, seconds, lufs, true_peak, segments} (each segment with `at`, where it starts in the
    trailer). A derived language passes `role="translation"` and its label: a translation without the label is refused."""
    spec = spec or promo.spec()
    promo.require_label(role or promo.role_of(label), label)
    if not segments:
        raise ValueError("a trailer needs segments (trailer.plan)")
    info = promo.probe(film_mp4)
    items = _items(segments, cards_dir, label, spec)
    got = render_items(film_mp4, items, out, label=label, language=language, canvas=(info["width"], info["height"]),
                       fps=round(info["fps"]), xf=spec["trailer"]["crossfade_s"], letterbox=False, spec=spec)
    lo, hi = spec["trailer"]["seconds"]
    if not lo - 0.5 <= got["seconds"] <= hi + 0.5:
        Path(out).unlink()
        raise ValueError(f"the trailer is {got['seconds']:.1f} s, outside the spec's {lo:g} to {hi:g} s")
    ats = [at for it, at in zip(items, got["at"]) if it[0] == "seg"]
    return {"sha256": got["sha256"], "seconds": got["seconds"], "lufs": got["lufs"], "true_peak": got["true_peak"],
            "segments": [{**s, "at": round(at, 6)} for s, at in zip(segments, ats)]}
