"""season: a book or series becomes numbered episodes, one playlist per language, a fixed weekly slot per language and two
native vertical Shorts slots per episode (growth engine design, "Format ladder" and "Skill changes" 2 and 5).

PLANS ONLY: `season.json` (schema eav.season/1, at `make/season/season.json`) lists dates and slots; nothing here
schedules, uploads or posts. Cadence is one episode a week per language (the design's capacity-bound start).

Shorts: `reel.py` already makes a native 9:16 cut (1080x1920 from its own Wan clips, never the letterboxed film), so a
Short slot names the `reel` route and only adds the plan and the loop-close rule. Short "a" ends on an open loop (the
reel's `loop_close`, which re-enters the hook moment); short "b" ends on "next episode": the reel recipe keeps calls to
action out of the voice, so the pointer is the script's `next_pointer` line for the post and end screen, and it must name
the next episode. The last episode's two Shorts both end on an open loop. `check_short` is the rule.

Input (`eav.season-input/1`): {"schema", "title", "languages": [..], "episodes": [{"n", "title" or "titles": {lang: ..},
"film": "film-NN"}], "slots": {lang: {"weekday", "time": "HH:MM", "tz", "start": "YYYY-MM-DD"}}, "shorts_after_days":
[a, b]}; or `episodes_from_outline` takes the episodes of a series outline (`series.parse_outline`).

Optional `release_order`: a permutation of 1..N, the order the episodes go out (default: 1..N, so nothing changes without
it). Episode n's weekly slot is the position of n in release_order, so release dates and Shorts dates follow the
release order while `n`, `next` and the chronological playlist `episodes` list stay as numbered. With it, every episode also
carries `release_index` (its 1-based position) and `pointer_unreleased` (true when its `next` episode goes out later than it
does, so a next-episode pointer would name something not yet public). The order is a hypothesis the owner and analytics
revise; the planner only validates it (a repeat, an omission or an invented number is a ValueError).
"""
import datetime as dt
import json
import re
import unicodedata
from pathlib import Path

from . import reel

SCHEMA = "eav.season/1"
INPUT_SCHEMA = "eav.season-input/1"
PATH = Path("make") / "season" / "season.json"
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
SHORTS_AFTER_DAYS = (2, 4)
OPEN_LOOP, NEXT_EPISODE = "open_loop", "next_episode"
_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def episodes_from_outline(outline_path) -> list:
    from . import series
    d = series.parse_outline(outline_path)
    return [{"n": e["n"], "title": e["title"], "film": f"film-{int(e['n']):02d}"} for e in d["episodes"]]


def _titles(ep, langs) -> dict:
    t = ep.get("titles")
    if isinstance(t, dict):
        missing = [lang for lang in langs if not str(t.get(lang) or "").strip()]
        if missing:
            raise ValueError(f"episode {ep.get('n')} has no title in {', '.join(missing)}")
        return {lang: " ".join(t[lang].split()) for lang in langs}
    if not str(ep.get("title") or "").strip():
        raise ValueError(f"episode {ep.get('n')} needs a title")
    return {lang: " ".join(ep["title"].split()) for lang in langs}


def _first_date(slot, lang) -> dt.date:
    wd = str(slot.get("weekday", "")).lower()
    if wd not in WEEKDAYS or not _TIME.fullmatch(str(slot.get("time", ""))) or not slot.get("tz"):
        raise ValueError(f"slots.{lang} needs weekday ({'|'.join(WEEKDAYS)}), time HH:MM and tz")
    try:
        start = dt.date.fromisoformat(str(slot.get("start")))
    except ValueError:
        raise ValueError(f"slots.{lang}.start must be YYYY-MM-DD") from None
    return start + dt.timedelta(days=(WEEKDAYS.index(wd) - start.weekday()) % 7)


def _release_order(order, count) -> list:
    """The validated release order (episode numbers, first released first). ValueError names the problem."""
    if not isinstance(order, list):
        raise ValueError("release_order must be a list of episode numbers")
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in order):
        raise ValueError("release_order must hold whole episode numbers")
    for i, x in enumerate(order):
        if x in order[:i]:
            raise ValueError(f"release_order repeats episode {x}")
    invented = [x for x in order if not 1 <= x <= count]
    if invented:
        raise ValueError(f"release_order names episode {invented[0]}, which is not an episode (1..{count})")
    omitted = [n for n in range(1, count + 1) if n not in order]
    if omitted:
        raise ValueError(f"release_order omits episode {omitted[0]}: it must list every episode 1..{count} once")
    return order


def plan(inp) -> dict:
    """The eav.season/1 document. ValueError for episodes that are not numbered 1..N in order, a missing slot or a
    `release_order` that is not a permutation of 1..N."""
    if not isinstance(inp, dict) or inp.get("schema") != INPUT_SCHEMA:
        raise ValueError(f"the season input must be {INPUT_SCHEMA}")
    langs = inp.get("languages")
    if not isinstance(langs, list) or not langs:
        raise ValueError("languages must be a non-empty list")
    eps = inp.get("episodes") or []
    if [e.get("n") for e in eps] != list(range(1, len(eps) + 1)) or not eps:
        raise ValueError("episodes must be numbered 1..N in order")
    slots = inp.get("slots") or {}
    first = {lang: _first_date(slots.get(lang) or {}, lang) for lang in langs}
    after = list(inp.get("shorts_after_days") or SHORTS_AFTER_DAYS)
    if len(after) != 2 or not all(isinstance(x, int) and 0 < x < 7 for x in after):
        raise ValueError("shorts_after_days must be two whole days inside the week (1-6)")
    order = inp.get("release_order")
    position = None if order is None else {n: i for i, n in enumerate(_release_order(order, len(eps)))}
    out = []
    for e in eps:
        n, titles = e["n"], _titles(e, langs)
        last = n == len(eps)
        nxt = None if last else n + 1
        rel = {}
        for lang in langs:
            d = first[lang] + dt.timedelta(weeks=n - 1 if position is None else position[n])
            rel[lang] = {"date": d.isoformat(), "time": slots[lang]["time"], "tz": slots[lang]["tz"],
                         "shorts": [(d + dt.timedelta(days=k)).isoformat() for k in after]}
        shorts = [{"slot": s, "route": "reel", "native_vertical": True, "size": [reel.W, reel.H],
                   "ends_on": OPEN_LOOP if (s == "a" or last) else NEXT_EPISODE,
                   "links": {"film": n, "next": nxt}} for s in ("a", "b")]
        item = {"n": n, "film": e.get("film") or f"film-{n:02d}", "titles": titles, "next": nxt,
                "releases": rel, "shorts": shorts}
        if position is not None:
            item["release_index"] = position[n] + 1
            item["pointer_unreleased"] = nxt is not None and position[nxt] > position[n]
        out.append(item)
    title = " ".join(str(inp.get("title") or "").split())
    if not title:
        raise ValueError("the season needs the book's title")
    return {"schema": SCHEMA, "title": title, "languages": langs,
            "playlists": [{"language": lang, "title": title, "episodes": [e["n"] for e in out]} for lang in langs],
            "slots": {lang: dict(slots[lang], first=first[lang].isoformat()) for lang in langs},
            "episodes": out, "note": "plans only: nothing is scheduled, uploaded or posted"}


def _names_episode(text, n, title) -> bool:
    t = str(text or "").casefold()
    ascii_digits = "".join(str(unicodedata.digit(ch)) if unicodedata.category(ch) == "Nd" else ch for ch in t)
    return bool(t) and (title.casefold() in t or re.search(rf"(?<!\d){n}(?!\d)", ascii_digits) is not None)


def check_short(script, short, season_doc, lang) -> list:
    """The loop-close rule for one Short's reel script: [] when it holds, else the problems. The reel's own script rules
    (hook first, loop close last) always apply; a next-episode Short's `next_pointer` must name the next episode."""
    errs = []
    try:
        reel.spoken(script)
    except ValueError as e:
        errs.append(str(e))
    if not str(script.get("loop_close") or "").strip():
        errs.append("the Short must end on its loop close")
    if short["ends_on"] == NEXT_EPISODE:
        nxt = next(e for e in season_doc["episodes"] if e["n"] == short["links"]["next"])
        if not _names_episode(script.get("next_pointer"), nxt["n"], nxt["titles"][lang]):
            errs.append(f"next_pointer must name episode {nxt['n']} ({nxt['titles'][lang]}) for the post and end screen")
    return errs


def write(root, doc) -> Path:
    p = Path(root) / PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return p


def cmd_season(args):
    inp = json.loads(Path(args.input).read_text(encoding="utf-8"))
    if args.outline:
        inp["episodes"] = episodes_from_outline(args.outline)
    doc = plan(inp)
    p = write(args.root, doc)
    for e in doc["episodes"]:
        lang = doc["languages"][0]
        print(f"Episode {e['n']} ({e['film']}): {e['titles'][lang]}, {lang} {e['releases'][lang]['date']} "
              f"{e['releases'][lang]['time']}; Shorts a/b end on {e['shorts'][0]['ends_on']}/{e['shorts'][1]['ends_on']}")
    print(f"Wrote {p}: a plan only, nothing is scheduled or posted.")
    print("Next: write each Short's reel script (references/reel-recipe.md) and run `eav reel`")
    return 0
