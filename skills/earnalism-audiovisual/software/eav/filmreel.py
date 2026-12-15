"""filmreel: a vertical 9:16 cut of the finished film with soft captions of its own words.

This is a separate route from the Squint reel in `reel.py`, which is untouched. The picture is the film's own frame,
whole (scaled to the reel's width and letterboxed on the Maison canvas colour: the film is never cropped), cut from
whole sentences between narration pauses (`trailer.blocks`). Nothing is burned into the picture (owner, 28 Nov 2026):
the captions are a separate WebVTT sidecar and a `mov_text` track of the same cues, the film's own caption words re-timed
to the reel. The only drawn text of a derived language is the label line on the END card. The sidecar's first line after
the header, and the post text, name the label too. No logo, no network, no service.
"""
import re
from pathlib import Path

from . import film, promo, reel, site, trailer
from .record import sha256_file

_TS = re.compile(r"(?:(\d+):)?(\d{2}):(\d{2})\.(\d{3})")
EPS = 1e-6


def plan(timing, shot_scores, episodes_plan, spec) -> list:
    """[{t0, t1, scene, shot}] in film order: the best-scoring whole-sentence blocks before the film's resolution that
    fit `spec["reel"]["max_seconds"]` with the END card (one block, or a few). ValueError when none fits."""
    rl = spec["reel"]
    xf = rl["crossfade_s"]
    cands = trailer.blocks(timing, shot_scores, episodes_plan, rl["segment_seconds"], xf)
    if not cands:
        raise ValueError("no sentence of the film can be cut for a reel: none sits between narration pauses long enough "
                         "for the crossfade, inside the segment length, with scored shots")
    chosen = []

    def total(segs):
        return rl["card_seconds"] + sum(s["t1"] - s["t0"] for s in segs) - xf * len(segs)

    for c in sorted(cands, key=lambda c: (-c["score"], c["t0"])):
        if any(c["t0"] < k["t1"] - EPS and k["t0"] < c["t1"] - EPS for k in chosen):
            continue
        if total(chosen + [c]) <= rl["max_seconds"] + EPS:
            chosen.append(c)
    if not chosen:
        raise ValueError(f"no whole-sentence block fits the reel's {rl['max_seconds']:g} s with its END card")
    return [{"t0": c["t0"], "t1": c["t1"], "scene": c["scene"], "shot": c["shot"]}
            for c in sorted(chosen, key=lambda c: c["t0"])]


def positions(segments, fps, xf) -> list:
    """Where each segment starts in the reel (seconds): the frame-exact arithmetic `render` uses."""
    xfs = trailer._frames(xf, fps) / fps
    at, cum = [], 0.0
    for k, s in enumerate(segments):
        at.append(0.0 if k == 0 else cum - xfs)
        cum = (cum if k == 0 else cum - xfs) + trailer._frames(s["t1"] - s["t0"], fps) / fps
    return at


def _secs(ts) -> float:
    m = _TS.fullmatch(ts.split()[0])
    return int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000


def parse_vtt(text) -> list:
    """[(start, end, [lines])] of a WebVTT text (NOTE blocks and the header skipped)."""
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = block.split("\n")
        k = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if k is None:
            continue
        a, _, b = lines[k].partition("-->")
        out.append((_secs(a), _secs(b), [l for l in lines[k + 1:] if l.strip()]))
    return out


def cues_of(timing, units, lang, segments) -> list:
    """The film's own caption cues (film.captions of the film-timeline `timing`) whose middle lies inside a segment, in
    order: [(segment index, start, end, lines)] on the FILM timeline, each clipped to its segment."""
    film_cues = parse_vtt(film.captions(timing, units, lang))
    out = []
    for k, s in enumerate(segments):
        for a, b, lines in film_cues:
            if s["t0"] - EPS <= (a + b) / 2 <= s["t1"] + EPS:
                out.append((k, max(a, s["t0"]), min(b, s["t1"]), lines))
    return out


def captions(timing, units, lang, segments, *, label=None, spec=None) -> str:
    """WebVTT re-timed to the reel: the film's caption words for the segments' ranges, in order, each cue shifted to where
    its segment lies in the reel. A derived language's sidecar opens (after the header) with a NOTE naming the label."""
    spec = spec or promo.spec()
    rl = spec["reel"]
    if label is not None:
        promo.require_label("translation", label)
    at = positions(segments, rl["fps"], rl["crossfade_s"])
    head = "WEBVTT\n\n" + (f"NOTE {film.label_line(label, lang)}\n\n" if label is not None else "")
    body = []
    for k, a, b, lines in cues_of(timing, units, lang, segments):
        s = segments[k]
        t0, t1 = at[k] + (a - s["t0"]), at[k] + (b - s["t0"])
        body.append(f"{film._vtt_ts(round(t0 * 1000))} --> {film._vtt_ts(round(t1 * 1000))}\n" + "\n".join(lines))
    if not body:
        raise ValueError("no caption cue lies inside the reel's segments")
    return head + "\n\n".join(body) + "\n"


def render(film_mp4, segments, vtt, cards_dir, out, *, label=None, language, role=None, spec=None) -> dict:
    """Cut the reel (1080x1920): the segments, the END card, the sidecar `vtt` (a file written beside the reel) embedded as
    one soft `mov_text` track. {sha256, seconds, lufs, true_peak, width, height, segments (with `at`), captions_sha256}."""
    spec = spec or promo.spec()
    rl = spec["reel"]
    promo.require_label(role or promo.role_of(label), label)
    if not segments:
        raise ValueError("a reel needs segments (filmreel.plan)")
    vtt = Path(vtt)
    if not vtt.is_file():
        raise ValueError(f"the caption sidecar {vtt} is missing: write filmreel.captions beside the reel first")
    if label is not None and f"NOTE {film.label_line(label, language)}" not in vtt.read_text(encoding="utf-8"):
        raise ValueError("a derived language's caption sidecar must name the label (filmreel.captions(label=...))")
    meta = trailer.check_cards(cards_dir, label)
    items = [*(("seg", s) for s in segments), ("card", meta["cards"]["credits"], rl["card_seconds"], True)]
    got = trailer.render_items(film_mp4, items, out, label=label, language=language, canvas=(rl["width"], rl["height"]),
                               fps=rl["fps"], xf=rl["crossfade_s"], letterbox=True, spec=spec, subtitle=vtt)
    if got["seconds"] > rl["max_seconds"] + 0.5:
        Path(out).unlink()
        raise ValueError(f"the reel is {got['seconds']:.1f} s, over the spec's {rl['max_seconds']:g} s")
    ats = [at for it, at in zip(items, got["at"]) if it[0] == "seg"]
    return {"sha256": got["sha256"], "seconds": got["seconds"], "lufs": got["lufs"], "true_peak": got["true_peak"],
            "width": rl["width"], "height": rl["height"],
            "segments": [{**s, "at": round(at, 6)} for s, at in zip(segments, ats)],
            "captions_sha256": sha256_file(vtt)}


def post_text(title, lines, label=None, language=None) -> str:
    """The reel's post text in `reel.caption`'s shape: the title, the reel's own caption lines, the required hashtags and
    the AI disclosure once; a derived language adds one line with the label."""
    title = " ".join(str(title).split())
    if not title:
        raise ValueError("the post text needs the export's title")
    body = [str(l).strip() for l in lines if str(l).strip()]
    if not body:
        raise ValueError("the post text needs the reel's caption lines")
    text = title + "\n\n" + "\n".join(body) + "\n\n" + " ".join(site.tags(reel.REQUIRED_TAGS))
    if reel.CAPTION_DISCLOSURE.lower().rstrip(".") not in text.lower():
        text += "\n\n" + reel.CAPTION_DISCLOSURE
    if label is not None:
        text += "\n" + film.label_line(label, language)
    return text + "\n"


def graph(film_mp4, segments, cards_dir, *, label=None, language, role=None, spec=None) -> dict:
    """The reel's ffmpeg arguments and filter graphs (what `render` runs); no file is written."""
    spec = spec or promo.spec()
    rl = spec["reel"]
    promo.require_label(role or promo.role_of(label), label)
    meta = trailer.check_cards(cards_dir, label)
    items = [*(("seg", s) for s in segments), ("card", meta["cards"]["credits"], rl["card_seconds"], True)]
    return trailer.cut_graph(film_mp4, items, canvas=(rl["width"], rl["height"]), fps=rl["fps"], xf=rl["crossfade_s"],
                             label=label, language=language, letterbox=True)
