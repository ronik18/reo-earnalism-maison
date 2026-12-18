"""The credit lines a plate shot must carry, derived from a record of its plates (review R5; plan Basis; amendment 6 readings 1, 4, 10).

The plan's Basis: every plate shot carries the small persistent credit 'rendered from satellite data, not a live view or a
photograph' (amendment 6 reading 1: also where a row gives the shorter form); where invented star points or a lightened night
side appear, the credit adds 'stars invented' or 'night side lightened'; shots 26, 27 and 29 carry the label 'composite built
from satellite data, not a live view' and the caption 'today's lights, for place only'; the first case-three plate with a
cloud layer in each section carries 'today's clouds, for place only' (shots 23 and 56; shot 36 uses PL-6, which has no cloud
layer, so its caption is dropped: ruling of 17 December, amendment 6 reading 11). Amendment 6 reading 4 (revision 2): the
record below decides per plate, not per shot list.

Fix pass 2: the standing credit and disclosure of a shot are ONE unit (an element of type `disclosure`): the Basis credit broken
after 'satellite data,', its additions, the composite label and the place-only captions, set at the credit floor size (26 px cap,
role `floor`), in one place, never split, never two near-identical lines stacked. `credit_problems` checks the unit's content
and construction; `composite.disclosure_problems` measures what lies under it on every plate of the shot.

The record below is the plate's own facts, not the shot's: a shot gets the lines of every plate it uses. The lightened night
side is checked against the Earth lane's shot files in tests/test_rules.py (`atmosphere_pass.night_side_floor` of 0.02 or
more). A plate that is not in the record is refused, so a new plate cannot ship without a decision.
"""
from __future__ import annotations

BASIS_CREDIT = "rendered from satellite data, not a live view or a photograph"
NIGHT = "night side lightened"
STARS = "stars invented"
COMPOSITE = "composite built from satellite data, not a live view"
LIGHTS = "today's lights, for place only"
CLOUDS = "today's clouds, for place only"

# plate -> its facts. night_lightened: the render itself lifts the dark side (shot file night_side_floor >= 0.02, or the plan
# says so); stars_invented: the plan names invented star points on it (Basis 'Lanes' and star-position row 4);
# lights_caption: the plate is the day-and-night composite with today's city lights (plan rows 26, 27, 29).
PLATE_RECORD = {
    "PL-1": {},
    "PL-2": {},
    "PL-3": {},
    "PL-4": {},
    "PL-5": {"night_lightened": True},       # plan PL-5: 'the dark half shows faint land albedo (night side lightened)'
    "PL-6": {},
    "PL-7": {"stars_invented": True},        # fail closed (amendment 6 rev 3/4 reading 4): the starred render stays credited until a starless render's sha256 is in RENDER_RECORD
    "PL-8": {"stars_invented": True},        # as PL-7
    "PL-9": {"night_lightened": True, "lights_caption": True},
    "PL-10": {"night_lightened": True, "lights_caption": True},
    "PL-11": {"stars_invented": True},       # plan PL-11: faint invented star points; the only plate left that carries the credit (shot 34)
    "PL-12": {},
    "PL-13": {},
}
# The record that decides a shot's lines is keyed to the RENDER'S sha256 (amendment 6 revision 3, reading 4; review 4 roll-out item 1), not to
# the plate id: a re-rendered plate under the same id is a different render and needs its own entry. A render with no entry here falls
# back to its plate id's conservative record above (so a starred PL-7 or PL-8 render keeps its 'stars invented' line until a starless
# render is accepted, its sha256 entered here with {}).
RENDER_RECORD = {
    "0668022bbe342934f6e0b9f9e191e834a61cf99966d439dbf926af98e330d0b3": ("PL-1", {}),
    "25e59fad12a6c9b4192b23a1da2f1fdcba2bc6f0ba6c8c07d0e5aab02e5fc502": ("PL-5", {"night_lightened": True}),
    "018ccb25518e63977b5ac5e2202296b8e9fec37e2b288f9fcbf99b4189f47a87": ("PL-9", {"night_lightened": True, "lights_caption": True}),
    "7ea487bc25b31d316d1989b0cbe3397715cc8d62e64c4e59aa5f79ee95dbe7ca": ("PL-10", {"night_lightened": True, "lights_caption": True}),
    "0948b4aaf8165b1c4d9707e6efc42966dff560418e4955c10dc87ce8cd3c6afe": ("PL-2", {}),
}


def record_of(plate: dict) -> dict:
    """The facts of one plate render: by its sha256 where the render is recorded, else the plate id's conservative record."""
    sha = plate.get("sha256")
    if sha in RENDER_RECORD:
        return RENDER_RECORD[sha][1]
    return PLATE_RECORD[plate["id"]]


CLOUDS_CAPTION_SHOTS = {23, 56}        # shot 36 dropped its caption: it uses PL-6, which has no cloud layer (reading 11)

# 29-N4 (root's decision, 18 Dec 2026): where one unit covers a plate with the composite label (26, 27, 29), the Basis credit and the
# composite label merge into one line that keeps every element of both ('rendered' and 'composited', 'satellite data', 'not a live
# view', 'not a photograph'); a unit never repeats a phrase of four or more words.
MERGED_CREDIT = "rendered and composited from satellite data, not a live view or a photograph"
MERGED_LINES = ("rendered and composited from satellite data,", "not a live view or a photograph")

UNIT_ROLE = "floor"                    # the look spec's credit floor: 2.4 per cent of the frame height, 26 px cap
BASIS_LINES = ("rendered from satellite data,", "not a live view or a photograph")   # the one break, after the comma
SIMILAR_RUN = 4                        # two strings sharing this many words in a row are near-identical


def required_lines(spec: dict) -> list:
    """The credit strings the shot must show, in a fixed order, from the plates it uses (and the shot-level cloud caption)."""
    merged = any(record_of(p).get("lights_caption") for p in spec["plates"])
    req = [MERGED_CREDIT if merged else BASIS_CREDIT]
    for p in spec["plates"]:
        rec = record_of(p)
        if rec.get("night_lightened") and NIGHT not in req:
            req.append(NIGHT)
        if rec.get("stars_invented") and STARS not in req:
            req.append(STARS)
        if rec.get("lights_caption") and LIGHTS not in req:
            req.append(LIGHTS)
    if int(spec["shot"]) in CLOUDS_CAPTION_SHOTS:
        req.append(CLOUDS)
    return req


def _words(s: str) -> list:
    return [w for w in "".join(ch if ch.isalnum() or ch == "'" else " " for ch in s.lower()).split()]


def shared_run(a: str, b: str) -> int:
    """Length, in words, of the longest run of words the two strings share."""
    wa, wb = _words(a), _words(b)
    best = 0
    for i in range(len(wa)):
        for j in range(len(wb)):
            k = 0
            while i + k < len(wa) and j + k < len(wb) and wa[i + k] == wb[j + k]:
                k += 1
            best = max(best, k)
    return best


def unit_of(spec: dict):
    us = [e for e in spec["elements"] if e.get("type") == "disclosure"]
    return us[0] if len(us) == 1 else None


def credit_problems(spec: dict) -> list:
    out = []
    unknown = [p["id"] for p in spec["plates"] if p["id"] not in PLATE_RECORD]
    if unknown:
        return [f"plate {u} is not in the credit record (credits.PLATE_RECORD): decide its lines first" for u in unknown]
    for k, s in spec["strings"].items():
        if s.startswith("rendered from satellite data") and s != BASIS_CREDIT:
            out.append(f"string {k!r} is {s!r}: the credit is the Basis form {BASIS_CREDIT!r} (amendment 6 reading 1)")
        if s == COMPOSITE:
            out.append(f"string {k!r} is the separate composite label: it is merged into {MERGED_CREDIT!r} (29-N4)")
    for p in spec["plates"]:
        sha = p.get("sha256")
        if sha in RENDER_RECORD and RENDER_RECORD[sha][0] != p["id"]:
            out.append(f"plate {p['id']} carries the sha256 of the render recorded for {RENDER_RECORD[sha][0]}: the credit record is keyed to the render")
    req = required_lines(spec)
    keys_of = {s: [k for k, v in spec["strings"].items() if v == s] for s in req}
    for need in req:
        if not keys_of[need]:
            out.append(f"credit line {need!r} is required by the plate record and is not a string of the shot")
    units = [e for e in spec["elements"] if e.get("type") == "disclosure"]
    if len(units) != 1:
        return out + [f"a plate shot has exactly one disclosure unit (found {len(units)}): the standing credit and disclosure are one unit"]
    u = units[0]
    if u.get("role") != UNIT_ROLE:
        out.append(f"the disclosure unit is set in role {u.get('role')!r}; it is set at the credit floor (role {UNIT_ROLE!r}, 26 px cap)")
    for bad in ("cue", "out", "dim", "plate", "until"):
        if u.get(bad) is not None:
            out.append(f"the disclosure unit has {bad!r}: it is on screen on every frame of every plate, at full alpha")
    lines = u.get("lines", [])
    for need in req:
        ks = keys_of[need]
        got = " ".join(ln["shown"] for ln in lines if ln["key"] in ks)
        if got != need:
            out.append(f"credit line {need!r} is not whole inside the disclosure unit (it holds {got!r})")
    first = req[0]
    want = list(MERGED_LINES if first == MERGED_CREDIT else BASIS_LINES)
    if [ln["shown"] for ln in lines if ln["key"] in keys_of.get(first, [])] != want:
        out.append(f"the credit is two lines broken after the comma, {want}")
    for ln in lines:
        if ln["key"] not in spec["strings"]:
            out.append(f"unit line {ln['shown']!r}: key {ln['key']!r} is not a string of the shot")
        elif ln["shown"] not in spec["strings"][ln["key"]]:
            out.append(f"unit line {ln['shown']!r} is not part of string {ln['key']!r}")
    # a required credit string is never set anywhere but in the unit (never split across corners)
    unit_keys = {ln["key"] for ln in lines}
    for e in spec["elements"]:
        if e.get("type") == "text" and spec["strings"].get(e.get("key")) in req:
            out.append(f"credit line {spec['strings'][e['key']]!r} is also a separate text element {e['key']!r}: the unit is never split")
    # a unit never repeats a phrase of four or more words (29-N4): not on adjacent lines only, anywhere
    for a in sorted(unit_keys):
        for b in sorted(unit_keys):
            if a < b and shared_run(spec["strings"][a], spec["strings"][b]) >= SIMILAR_RUN:
                out.append(f"{spec['strings'][a]!r} and {spec['strings'][b]!r} share {shared_run(spec['strings'][a], spec['strings'][b])} "
                           "words: a unit never repeats a phrase of four or more words")
    return out
