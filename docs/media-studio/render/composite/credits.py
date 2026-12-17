"""The credit lines a plate shot must carry, derived from a record of its plates (review R5; plan Basis; amendment 6 readings 1, 4).

The plan's Basis: every plate shot carries the small persistent credit 'rendered from satellite data, not a live view or a
photograph' (amendment 6 reading 1: also where a row gives the shorter form); where invented star points or a lightened night
side appear, the credit adds 'stars invented' or 'night side lightened'; shots 26, 27 and 29 carry the label 'composite built
from satellite data, not a live view' and the caption 'today's lights, for place only'; the first case-three plate with a
cloud layer in each section carries 'today's clouds, for place only' (shots 23, 36, 56). Amendment 6 reading 4 adds 26 and 29
to the 'night side lightened' shots because they use the lightened PL-9 and PL-10.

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
    "PL-7": {"stars_invented": True},        # plan: 'faint points in PL-7, PL-8, PL-11 are invented'
    "PL-8": {"stars_invented": True},
    "PL-9": {"night_lightened": True, "lights_caption": True},
    "PL-10": {"night_lightened": True, "lights_caption": True},
    "PL-11": {"stars_invented": True},
    "PL-12": {},
    "PL-13": {},
}
CLOUDS_CAPTION_SHOTS = {23, 36, 56}


def required_lines(spec: dict) -> list:
    """The credit strings the shot must show, in a fixed order, from the plates it uses (and the shot-level cloud caption)."""
    req = [BASIS_CREDIT]
    for p in spec["plates"]:
        rec = PLATE_RECORD[p["id"]]
        if rec.get("night_lightened") and NIGHT not in req:
            req.append(NIGHT)
        if rec.get("stars_invented") and STARS not in req:
            req.append(STARS)
        if rec.get("lights_caption"):
            for s in (COMPOSITE, LIGHTS):
                if s not in req:
                    req.append(s)
    if int(spec["shot"]) in CLOUDS_CAPTION_SHOTS:
        req.append(CLOUDS)
    return req


def credit_problems(spec: dict) -> list:
    out = []
    unknown = [p["id"] for p in spec["plates"] if p["id"] not in PLATE_RECORD]
    if unknown:
        return [f"plate {u} is not in the credit record (credits.PLATE_RECORD): decide its lines first" for u in unknown]
    for k, s in spec["strings"].items():
        if s.startswith("rendered from satellite data") and s != BASIS_CREDIT:
            out.append(f"string {k!r} is {s!r}: the credit is the Basis form {BASIS_CREDIT!r} (amendment 6 reading 1)")
    for need in required_lines(spec):
        keys = [k for k, s in spec["strings"].items() if s == need]
        els = [e for e in spec["elements"] if e.get("type") == "text" and e.get("key") in keys]
        if not els:
            out.append(f"credit line {need!r} is required by the plate record and is not on screen")
        elif not any(not e.get("cue") and not e.get("out") for e in els):
            out.append(f"credit line {need!r} must be on screen on every frame (no cue, no retire)")
    return out
