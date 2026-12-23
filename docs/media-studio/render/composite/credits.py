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
    "PL-6": {"sea_ice_line": True},      # confirmed 18 Dec 2026: shots/pl-06.json maps day = day_8k_june_ice (derive_sea_ice.py: the 2002 composite's ice over water on the June 2004 map)
    "PL-7": {"stars_invented": True},        # fail closed (amendment 6 rev 3/4 reading 4): the starred render stays credited until a starless render's sha256 is in RENDER_RECORD
    "PL-8": {"stars_invented": True},        # as PL-7
    "PL-9": {"night_lightened": True, "lights_caption": True},
    "PL-10": {"night_lightened": True, "lights_caption": True},
    "PL-11": {"stars_invented": True},       # plan PL-11: faint invented star points; the only plate left that carries the credit (shot 34)
    "PL-12": {},
    "PL-13": {},
    # V10 globe plates (23 Dec 2026; independent retest finding V10-B2): PL-6's scene with a new camera, the day map being the MENDED sea-ice
    # composite (derive_sea_ice_v2.py: the same 2002 composite's ice over water on the June 2004 map, its edge smoothed and the stretch near the
    # 180 degree seam interpolated). No clouds, lights, stars or night-side floor, so the only line beyond the basis credit is the sea-ice line.
    # Their Earth-lane shot files are in composite/shots-v7/v10/plates/ (PLATE_SHOT_FILE), not render/shots/.
    "PL-6b": {"sea_ice_line": True},     # PL-6's own camera
    "PL-14": {"sea_ice_line": True},     # North Atlantic side; no accepted shot uses it (its shots 45 and 46 were sent back, V10-B1)
    "PL-15": {"sea_ice_line": True},     # over northern Canada
    "PL-16": {"sea_ice_line": True},     # pole-on from 6 R
    "PL-17": {"sea_ice_line": True},     # pole-on from 10 R, for the tide shots 45 and 46
}
# plate id -> its Earth-lane shot file, relative to docs/media-studio/render/, where that is not shots/pl-NN.json
PLATE_SHOT_FILE = {
    "PL-6b": "composite/shots-v7/v10/plates/pl-06b.json",
    "PL-14": "composite/shots-v7/v10/plates/pl-14.json",
    "PL-15": "composite/shots-v7/v10/plates/pl-15.json",
    "PL-16": "composite/shots-v7/v10/plates/pl-16.json",
    "PL-17": "composite/shots-v7/v10/plates/pl-17.json",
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
    # PL-7 at 3840 x 2160 (limb-round12-4k): amendment 7 item 1 (no star points) and item 4 (the credit is withdrawn while the picture has no generated stars);
    # the independent review found it COMPARABLE on all seven attributes at 1080 and at 4K. Shots 23 and 56 use this file.
    "6e94edf45c8e071c1712315d2ce88ee262f43e8f778ba5eecdaf7b00008e5316": ("PL-7", {}),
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

# Root's ruling of 18 December 2026 (shot 59, contract v4 es14 must_show 0): the full-disc moving shot carries the contract's literal credit, not the
# Basis credit. A per-shot record, so nobody repairs it back to the Basis form; moving.spec_problems refuses the Basis credit on these shots.
LITERAL_CREDIT = {59: "rendered from satellite data, not a photograph"}

# Root's ruling of 18 December 2026 (independent review of package B, finding on es06): shots 26 and 27 carry the frozen es06 label word for word,
# COMPOSITE, and the Basis credit's remaining elements once as REMAINDER; the merged 29-N4 line is not used on them. Shot 29 keeps the merge.
# This is the rule (required_lines), not a per-shot string: a plate whose record has lights_caption takes the literal label on these shots.
LITERAL_LABEL_SHOTS = {26, 27}
REMAINDER = "rendered, not a photograph"
# Root's ruling of 18 December 2026 (R46-02, R57-03): every PL-6 shot carries the sea-ice line, word for word, in the unit.
ICE = "sea ice added from a separate composite"
# Root's ruling of 18 December 2026 (R46-r2-02): the plate's day map is a derived file (the ice of one Blue Marble composite laid over water on a
# different base map; not a measured ice extent). R-A2 allows a number on screen only with a verified source row and the years could not be
# verified from publisher records in the repository, so the line says what is true without a number, a year or an agency name.

UNIT_ROLE = "floor"                    # the look spec's credit floor: 2.4 per cent of the frame height, 26 px cap
BASIS_LINES = ("rendered from satellite data,", "not a live view or a photograph")   # the one break, after the comma
SIMILAR_RUN = 4                        # two strings sharing this many words in a row are near-identical


def required_lines(spec: dict) -> list:
    """The credit strings the shot must show, in a fixed order, from the plates it uses (and the shot-level cloud caption)."""
    merged = any(record_of(p).get("lights_caption") for p in spec["plates"])
    if merged and int(spec["shot"]) in LITERAL_LABEL_SHOTS:
        req = [COMPOSITE, REMAINDER]
    else:
        req = [MERGED_CREDIT if merged else BASIS_CREDIT]
    for p in spec["plates"]:
        rec = record_of(p)
        if rec.get("night_lightened") and NIGHT not in req:
            req.append(NIGHT)
        if rec.get("stars_invented") and STARS not in req:
            req.append(STARS)
        if rec.get("lights_caption") and LIGHTS not in req:
            req.append(LIGHTS)
        if rec.get("sea_ice_line") and ICE not in req:
            req.append(ICE)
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


# ------------------------------------------------------------------ the photograph of shot 24 (owner approval 18 December 2026)
# The record is keyed to the SOURCE file's sha256 and to the crop boxes cut from it (as the plates' record is keyed to the render's
# sha256). A photograph with no entry, or a crop box that differs from the recorded ones, is refused by photo.py --check.
PHOTO_CAPTION = "NASA photograph from the ISS, 8 May 2024 \u2014 an orbital sunset on today\u2019s rotating Earth."
PHOTO_RECORD = {
    "cd0151a9bc2e1184edf993e7f7913b74068b927ec8570626a2fd0ba2fef2a9dd": {
        "id": "ISS071-E-067117", "archive_id": "ISS071-E-67117", "size": [8256, 5504], "taken": "2024-05-08",
        "on_screen_caption": PHOTO_CAPTION,
        # the archive's own credit line, required in the film's credits and in the description (not on screen)
        "credits_and_description": "Image courtesy of the Earth Science and Remote Sensing Unit, NASA Johnson Space Center",
        # revision 4: the window runs right to left (the picture moves right on screen, as on shot 23 before the cut)
        "boxes": {"first": [1952, 1524, 7072, 4404], "last": [1568, 1524, 6688, 4404]},
        "forbidden_on_shot": ["view from a point 400 km above 5 N, held still", BASIS_CREDIT, CLOUDS, STARS, COMPOSITE, LIGHTS, NIGHT],
    },
}


# The composite of shot 34 (owner approval 18 December 2026, section N; contract v4 R-E8). Its two credit lines are read by code from
# the rights row (production/audiovisual/earth-stops/rights/assets.json, nasa-bm2012-west-8000), never typed here: the on-screen
# caption and the description credit. A missing row leaves both None, so photo.py --check refuses the shot (fail closed).
RIGHTS_ASSETS = __import__("pathlib").Path(__file__).resolve().parents[4] / "production/audiovisual/earth-stops/rights/assets.json"


def rights_credit(row_id: str, placement: str):
    import json
    try:
        rows = json.loads(RIGHTS_ASSETS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    rows = rows if isinstance(rows, list) else rows.get("assets", rows.get("rows", []))
    row = next((r for r in rows if isinstance(r, dict) and r.get("id") == row_id), None)
    texts = [c["text"] for c in (row or {}).get("required_credits", []) if c.get("placement") == placement]
    return texts[0] if len(texts) == 1 else None


PHOTO_RECORD["a2d98cb05cb99433027d24290ef4742aeff58ebb1b7b51ec3c51bdb581cdedd2"] = {
    "id": "nasa-bm2012-west-8000", "rights_row": "nasa-bm2012-west-8000", "size": [8000, 8000], "observed": "2012-01-04",
    "on_screen_caption": rights_credit("nasa-bm2012-west-8000", "on_screen"),
    "credits_and_description": rights_credit("nasa-bm2012-west-8000", "description"),
    # shot 34 revision 2: the 3328 x 1872 window at y 840, moved right 128 source px over the shot
    "boxes": {"first": [0, 840, 3328, 2712], "last": [128, 840, 3456, 2712]},
    "forbidden_on_shot": [BASIS_CREDIT, CLOUDS, STARS, COMPOSITE, LIGHTS, NIGHT],
}


def photo_credit_problems(src_sha: str, boxes: dict, caption: str) -> list:
    rec = PHOTO_RECORD.get(src_sha)
    if rec is None:
        return [f"photograph {src_sha[:12]}... is not in the credit record (credits.PHOTO_RECORD): decide its credit first"]
    out = []
    if caption != rec["on_screen_caption"]:
        out.append(f"the caption is {caption!r}, not the owner's wording {rec['on_screen_caption']!r}")
    for k, b in rec["boxes"].items():
        if [round(float(v), 3) for v in boxes.get(k, [])] != [float(v) for v in b]:
            out.append(f"crop box {k!r} is {boxes.get(k)}, the record for this source has {b}: the credit record is keyed to the crop")
    return out
