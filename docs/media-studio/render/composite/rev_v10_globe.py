#!/usr/bin/env python3
"""V10 globe shots (review findings E15, N9-3 and V8-08): shots 36, 42, 43, 45, 46 and 57 on four plates instead of one. Maker's state,
nothing here is accepted.

  rev_v10_globe.py --install PLATE_DIR --data DATA     copy rendered plates into the title's media folder and write their records (a plate
                                                       already installed is left as it is; a new one goes into plates.record-r2.json)
  rev_v10_globe.py --specs [N ...]          write the specs of the shots named (default: those not yet written) from the base specs and the plates
  rev_v10_globe.py N --check | --report | --still DIR --frame F ... | --out DIR                    (run with python -B)

The accepted specs, clips and engines are not edited: this module reads its own specs (shots-v7/v10/), binds timing v7 (the cut's timing;
the accepted clips were built on v5, whose shot rows are the same lengths) and calls pkge.py's own loader, checks and build.

The view plan (docs/media-studio/direction/earth/v10-globe-direction-20261223.md):

  36  PL-16   pole-on from 6 R, Sun at 3 o'clock          the chapter's own view (contract es09: the title over the pole-on stopped globe)
  42  PL-15   5 R over 58 N 96 W, north up                'no answer': one high-latitude view before the chapter changes
  43  PL-6b   PL-6's own pole-on view, mended ice         the Moon and the two bulges are drawn round the pole
  45  PL-17   pole-on from 10 R, Europe on the left       'a coast would meet one only as the Moon moves round the sky': the marker on a coast
  46  PL-17   (joined to 45: it opens on 45's last window)
  57  PL-6b   the recap of the tide block calls back its own view (contract es13: the pole-on Earth)

Every plate is PL-6's scene with a new camera and the mended sea-ice composite (rev_v10_plates.py, derive_sea_ice_v2.py). Credits: the
plate ids are in credits.PLATE_RECORD ({"sea_ice_line": True}, PL-6's own record: the day map is the same kind of file and nothing else was
added). The first builds (shots 36, 42, 43, 57 and the first 45 and 46) were made while that record was declared in this process only; their
manifests say so.

Second round (independent retest docs/media-studio/direction/earth/v10-globe-clip-retest-20261223.md):
  V10-B1  shots 45 and 46 were SENT BACK: on the oblique PL-14 the flat ring put the Moon 33 degrees from the equator (the real limit is about
          28.7) and the coast marker pulsed with the Moon 43 degrees of longitude away. They are rebuilt on the pole-on PL-17, where the ring is
          the Moon's track over the equator and a screen angle is a longitude. geometry_problems() refuses any tide shot whose plate breaks
          either rule (tests/test_rev_v10_globe.py), so the fault cannot come back unnoticed.
  V10-B3  shot 46: the two assumption boxes are widened so the text stands clear of the border. The comma after 'follows the Moon' is KEPT:
          contract v6 (es10 must_show) words the lower third 'assumes the water follows the Moon, ignores the Sun's tides'.
The second-round specs are shots-v7/v10/r2/ and the clips go to media/composite-master-v10-r2/; the first-round files are not overwritten.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import json
import math
import shutil
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pkge as E     # noqa: E402
import credits as CR     # noqa: E402
import rev_v10_plates as PLT     # noqa: E402

B, C = E.B, E.C
ROOT = C.ROOT
SPECS10 = HERE / "shots-v7" / "v10"
PLATE_FILES = SPECS10 / "plates"
MEDIA = ROOT / "production/audiovisual/earth-stops/media"
PLATES_DIR = MEDIA / "plates-4k-v10"
TIMING7 = ROOT / "production/audiovisual/earth-stops/timing/timing-v7.json"
TIMING7_SHA256 = "0eaf4895c05f99fde979d00dae9a10a0752f3e6be2ff549326805ebdf0cc6207"
SPECS10R2 = SPECS10 / "r2"
NEW_PLATES = {"PL-6b": "pl-06b", "PL-14": "pl-14", "PL-15": "pl-15", "PL-16": "pl-16", "PL-17": "pl-17"}
RECORD_FILE = {"PL-17": "plates.record-r2.json"}          # every other plate: plates.record.json (the first round's record, not rewritten)
VIEW = {36: "PL-16", 42: "PL-15", 43: "PL-6b", 45: "PL-17", 46: "PL-17", 57: "PL-6b"}
ROUND2 = (45, 46)                                         # rebuilt after the retest
COAST_FILE = {"PL-14": "coast-marker.json", "PL-17": "coast-marker-pl-17.json"}
TIDE_SHOTS = (43, 45, 46, 57)                             # the shots that draw the Moon's ring round the globe
RETEST = "docs/media-studio/direction/earth/v10-globe-clip-retest-20261223.md"
VARIANT = {57: "tide"}
BASE = {36: HERE / "shots-v7" / "v9" / "shot-36.json", 42: HERE / "shots" / "shot-42.json", 43: HERE / "shots" / "shot-43.json",
        45: HERE / "shots" / "shot-45.json", 46: HERE / "shots" / "shot-46.json", 57: HERE / "shots" / "shot-57-tide.json"}
REPLACES = {36: ("composite-master-v8-fv1/shot-36.mov", "1becde27cecde0833494703d73c58f0ed1f850d3b38fc6d557953fb6e9ab223a"),
            42: ("composite-packageE/shot-42.mov", "703ecb239a2a0a7c287649d3970517cfa2e1a3151d71edd2666bae7586371c9d"),
            43: ("composite-packageE-r2/shot-43.mov", "04e3b24f10e4749408d1dd83f552b9113baca0e98b5cf1a1c6fb833bc317efa8"),
            45: ("composite-packageE-r2/shot-45.mov", "324ce4a8c29d287a1fbcc10e22340174cbc804f8260f274b729f9f9271d374eb"),
            46: ("composite-packageB-rev5/shot-46.mov", "932d31df16abe65a8445a5bcc8c9892832f051bc19bc51033da3ea1ac79ffa08"),
            57: ("composite-packageB-rev4/shot-57-tide.mov", "a11a0349586723eb9336ae59671e7cc73c8d378bef3035d1f4bd29300a555c8b")}
FINDINGS = {36: ["E15", "N9-3", "V8-08"], 42: ["E15", "V8-08"], 43: ["E15", "V8-08"], 45: ["E15", "V8-08", "V10-B1"], 46: ["E15", "V8-08", "V10-B1", "V10-B3"],
            57: ["E15", "V8-08"]}
WHY = {36: "PL-16: the magnetic chapter opens on its own pole-on view (6 R, Sun at 3 o'clock, the night an arc beside the text), with a slow push; no other shot uses it",
       42: "PL-15: 'the pages we read give no answer' closes the chapter on a high-latitude view over northern Canada; the cut to shot 43 is now a change of view at the change of chapter",
       43: "PL-6b: the Moon and the two bulges are drawn round the pole, so the tide block opens pole-on (PL-6's own view, re-rendered with the mended sea ice)",
       45: "PL-17: 'a coast would meet one only as the Moon moves round the sky': pole-on from 10 R (the rim is nearly the equator, the plane of the Moon's ring), turned so that a real coast "
           "(the head of the Gulf of Saint-Malo, not named on screen) lies under the coast marker in daylight; the Moon passes the marker's angle when it is over the marker's meridian",
       46: "PL-17: joined to shot 45 (it opens on 45's last window, the Moon carries on)",
       57: "PL-6b: the answer's recap of the tide block calls back the tide block's opening view (contract es13: the pole-on Earth)"}

for _pid in NEW_PLATES:
    if CR.PLATE_RECORD.get(_pid) != {"sea_ice_line": True}:
        raise RuntimeError(f"credits.PLATE_RECORD has no sea-ice record for {_pid}")



def spec_path(n, variant=None):
    name = f"shot-{n:02d}.json" if not variant else f"shot-{n:02d}-{variant}.json"
    return (SPECS10R2 if n in ROUND2 else SPECS10) / name


def _forget():
    B._CONT.clear()          # the Moon's state carried from shot 45 into 46
    E._PASS.clear()          # the moment a tip passes the marker
    B._PADS.clear()


@contextlib.contextmanager
def v10():
    """pkge.py bound to timing v7 and this revision's specs; everything is put back on exit (the lane's other tests share the process)."""
    if C.sha256(TIMING7) != TIMING7_SHA256:
        raise RuntimeError(f"{TIMING7.name} is not the file this revision was made for (sha256 differs)")
    keep = (C.TIMING, B.spec_path)
    C.TIMING, B.spec_path = TIMING7, spec_path
    _forget()
    try:
        yield E
    finally:
        C.TIMING, B.spec_path = keep
        _forget()


def rel(p: Path) -> str:
    return str(Path(p).resolve().relative_to(ROOT.resolve()))


# ------------------------------------------------------------------ plates
def install(src: Path, data: Path) -> dict:
    """Copy each rendered 4K plate into the media folder (never over an existing file), write a 1080 Lanczos downscale beside it, measure it
    and write plates.record.json. `data` is the folder the renders read their maps from (for the day map's sha256 and the mend report)."""
    import numpy as np
    PLATES_DIR.mkdir(parents=True, exist_ok=True)
    done = {}
    for name in sorted(set(RECORD_FILE.values()) | {"plates.record.json"}):
        if (PLATES_DIR / name).exists():
            done.update({pid: name for pid in json.loads((PLATES_DIR / name).read_text(encoding="utf-8"))["plates"]})
    todo = {pid: stem for pid, stem in NEW_PLATES.items() if pid not in done}
    if not todo:
        return {"plates": {}}
    names = {RECORD_FILE.get(pid, "plates.record.json") for pid in todo}
    if len(names) != 1 or (PLATES_DIR / next(iter(names))).exists():
        raise RuntimeError("a plate record that exists is not rewritten: give the new plates their own record file (RECORD_FILE)")
    day = data / "day_8192_june_ice.png"
    rep = json.loads((data / "sea-ice-mend.json").read_text(encoding="utf-8"))
    rec = {"schema": "earth-stops.plates-v10/1", "state": "maker's state: not accepted; judged by an independent reviewer on the finished shots",
           "renderer": {"path": "docs/media-studio/render/earth_scene.py", "sha256": C.sha256(ROOT / "docs/media-studio/render/earth_scene.py"),
                        "command": "earth_scene.py PLATE.json OUT --data DATA --still 1 --res 3840 2160"},
           "day_map": {"name_in_shot_file": "day_8k_june_ice", "file": "day_8192_june_ice.png", "sha256": C.sha256(day), "bytes": day.stat().st_size,
                       "made_by": {"path": "docs/media-studio/render/derive_sea_ice_v2.py", "sha256": C.sha256(ROOT / "docs/media-studio/render/derive_sea_ice_v2.py")},
                       "mend_report": rep,
                       "note": "a derived file: the ice of one Blue Marble composite laid over water on the June 2004 day map; not a measured ice extent"},
           "plates": {}}
    for pid, stem in todo.items():
        s4 = src / f"{stem}_0001.png"
        d4, d1 = PLATES_DIR / f"{stem}.png", PLATES_DIR / f"{stem}-1080.png"
        if d4.exists() and C.sha256(d4) != C.sha256(s4):
            raise RuntimeError(f"{d4.name} exists with other bytes: not overwritten")
        if not d4.exists():
            shutil.copyfile(s4, d4)
        im = Image.open(d4).convert("RGB")
        if im.size != (3840, 2160):
            raise RuntimeError(f"{d4.name} is not 3840 x 2160")
        if not d1.exists():
            im.resize((1920, 1080), Image.LANCZOS).save(d1)
        a = np.asarray(im)
        edge = {"left": a[:, :64], "right": a[:, -64:], "top": a[:64], "bottom": a[-64:]}
        cov = np.load(src / f"{stem}_0001_coverage.npy") if (src / f"{stem}_0001_coverage.npy").exists() else None
        geom = None
        if cov is not None:
            m = cov > 0.5
            ys, xs = np.nonzero(m)
            geom = {"disc_centre_px": [round(float(xs.mean()), 2), round(float(ys.mean()), 2)], "disc_radius_px_from_area": round(float((m.sum() / np.pi) ** 0.5), 2),
                    "disc_width_px": int(xs.max() - xs.min() + 1), "disc_height_px": int(ys.max() - ys.min() + 1)}
        shot_file = PLATE_FILES / f"{stem}.json"
        rec["plates"][pid] = {"file": d4.name, "sha256": C.sha256(d4), "bytes": d4.stat().st_size, "size": list(im.size),
                              "file_1080": d1.name, "sha1080_sha256": C.sha256(d1), "file_1080_is": "a Lanczos downscale of the 4K plate (no separate 1080 render was made)",
                              "shot_file": {"path": rel(shot_file), "sha256": C.sha256(shot_file)},
                              "sky_exactly_black_on_every_edge": {k: bool((v == 0).all()) for k, v in edge.items()},
                              "geometry_from_the_coverage_pass": geom,
                              "credit_record": {"module": "docs/media-studio/render/composite/credits.py", "record": CR.PLATE_RECORD[pid]},
                              "moon_ring_tilt_deg": round(PLT.ring_tilt_deg(json.loads(shot_file.read_text(encoding="utf-8"))), 4)}
    (PLATES_DIR / next(iter(names))).write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
    return rec


def plate_record(pid: str) -> tuple:
    """(record file's path, the whole record) of one plate."""
    p = PLATES_DIR / RECORD_FILE.get(pid, "plates.record.json")
    return p, json.loads(p.read_text(encoding="utf-8"))


def plate_block(pid: str, old: dict) -> dict:
    rec = plate_record(pid)[1]["plates"][pid]
    p = copy.deepcopy(old)
    p.update(id=pid, path=rel(PLATES_DIR / rec["file"]), sha256=rec["sha256"], size=rec["size"],
             sha1080_file=rel(PLATES_DIR / rec["file_1080"]), sha1080_sha256=rec["sha1080_sha256"])
    p["extend"] = dict(p["extend"], declared="the window runs past the plate's edges: that part of the frame is constant black, as the plate's own sky is exactly constant "
                                             f"along every edge (measured on this plate, every pixel of its outermost 64 columns and rows equal: {RECORD_FILE.get(pid, 'plates.record.json')}); no blending, no invented sky")
    return p


# ------------------------------------------------------------------ the Moon's ring and the coast (retest finding V10-B1)
def plate_shot_file(pid: str) -> dict:
    """The Earth-lane shot file (the camera) of a plate id."""
    p = PLATE_FILES / f"{NEW_PLATES[pid]}.json" if pid in NEW_PLATES else HERE.parent / "shots" / f"pl-{int(pid[3:]):02d}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def _away(a: float, b: float) -> float:
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def geometry_problems(spec: dict, coast: dict | None = None, shot_file: dict | None = None) -> list:
    """Why a shot's flat Moon ring does not fit the globe under it; [] when it does or the shot draws no ring.

    The ring, the Moon marker and the water outline are drawn flat to the screen. Over a globe seen along its axis that plane is the
    equator's, so the drawn Moon stays over the equator and a screen angle is a longitude. Over a tilted globe the drawn Moon reaches a
    latitude equal to the tilt, and a marker's screen angle is no longer its longitude. Refused here:
      (a) a plate whose view axis is more than MOON_LATITUDE_LIMIT from the planet's axis (the Moon's real limit, about 28.7 degrees);
      (b) a coast marker that does not stand on the place it is recorded for (3 plate px);
      (c) a Moon that, at the marker's own screen angle, is not over the marker's meridian (1 degree); the far-side tip, half a turn on;
      (d) a tip pulse whose moment has the Moon (or the far tip) more than one frame's travel plus 1 degree from the marker's meridian."""
    if not any(e.get("type") == "ring" for e in spec.get("elements", [])):
        return []
    pid = spec["plate"]["id"]
    sf = shot_file or plate_shot_file(pid)
    out = []
    tilt = PLT.ring_tilt_deg(sf)
    if tilt > PLT.MOON_LATITUDE_LIMIT:
        out.append(f"shot {spec['shot']}: on {pid} the Moon's flat ring is tilted {tilt:.1f} degrees from the equator, so the drawn Moon reaches "
                   f"{tilt:.1f} degrees of latitude (the real limit is about {PLT.MOON_LATITUDE_LIMIT})")
    markers = [e for e in spec["elements"] if e.get("type") == "marker" and "plate_xy" in e]
    if not markers:
        return out
    if coast is None:
        if pid not in COAST_FILE:
            return out + [f"shot {spec['shot']}: a coast marker on {pid}, which has no recorded coast (COAST_FILE)"]
        coast = json.loads((PLATE_FILES / COAST_FILE[pid]).read_text(encoding="utf-8"))
    cam = PLT.geo.PlateCamera(sf)
    u, v, vis = cam.geo(coast["lat"], coast["lon"])
    for m in markers:
        d = math.hypot(u * 3840 - m["plate_xy"][0], v * 2160 - m["plate_xy"][1])
        if not vis or d > 3.0:
            out.append(f"shot {spec['shot']}: marker {m['id']} is {d:.1f} plate px from {coast['place']} ({coast['lat']}, {coast['lon']})")
    ang, _ = PLT.screen_angle(sf, coast["lat"], coast["lon"])
    for tip, turn in (("near", 0.0), ("far", 180.0)):
        _, lon = PLT.moon_sub_point(sf, ang + turn)
        if _away(lon, coast["lon"] + turn) > 1.0:
            out.append(f"shot {spec['shot']}: with the Moon at the marker's screen angle{' plus half a turn' if turn else ''} it is over "
                       f"{lon:.1f} E, {_away(lon, coast['lon'] + turn):.1f} degrees of longitude from the coast's meridian{' plus half a turn' if turn else ''} ({tip} tip)")
    for e in (x for x in spec["elements"] if x.get("type") == "tippulse"):
        t = E.tip_pass_time(spec, e)
        if t >= 1e8:
            continue                                   # that tip never passes in this shot
        step = abs(B.moon_angle(spec, t + 1.0 / B.FPS) - B.moon_angle(spec, t))
        turn = 180.0 if e["tip"] == "far" else 0.0
        _, lon = PLT.moon_sub_point(sf, B.bulge_axis_deg(spec, t))
        if _away(lon, coast["lon"] - turn) > step + 1.0:
            out.append(f"shot {spec['shot']}: the {e['tip']} tip's pulse comes at {t:.2f} s with the Moon over {lon:.1f} E, "
                       f"{_away(lon, coast['lon'] - turn):.1f} degrees from where it should be")
    return out


# ------------------------------------------------------------------ specs
def make_specs(shots=None) -> list:
    out = []
    for n, pid in VIEW.items():
        p = spec_path(n, VARIANT.get(n))
        if (shots and n not in shots) or (not shots and p.exists()):
            continue
        s = json.loads(BASE[n].read_text(encoding="utf-8"))
        s["plate"] = plate_block(pid, s["plate"])
        notes = [f"Maker's state, not accepted. V10 revision of shot {n} for review findings {', '.join(FINDINGS[n])}; built by rev_v10_globe.py from this file with timing v7. "
                 f"It starts from {rel(BASE[n])} (sha256 {C.sha256(BASE[n])}), which is not edited; the clip it would replace stands by hash until this one is reviewed.",
                 f"View: {WHY[n]}.",
                 "Changed: the plate block (a new plate of PL-6's scene with a new camera and the mended sea-ice composite) and what is listed below; cues, texts, panels, the credit unit and the schematic's rule are the base spec's."]
        if n == 36:
            s["plate"]["move"] = {"keys": [{"t": 0.0, "zoom": 1.0, "centre": [0.5, 0.5]}, {"t": "end", "zoom": 1.09, "centre": [0.5, 0.5]}]}
            s["plan_row"] = s["plan_row"] + " v10 (E15, N9-3): the chapter's own pole-on plate PL-16 (6 R, Sun at 3 o'clock) holds for the whole shot under a slow push of 1.00 to 1.09."
            notes.append("N9-3: the push is 1.00 to 1.09 over the shot (it was 1.00 to 1.04), inside the lane's limit of 1.10 for a 4K plate; no cut and no second plate (V8-01 stays cured).")
        if n in (45, 46):
            coast = json.loads((PLATE_FILES / COAST_FILE[pid]).read_text(encoding="utf-8"))
            for e in s["elements"]:
                if e.get("type") == "marker" and "plate_xy" in e:
                    e["plate_xy"] = coast["plate_xy"]
            notes.append(f"The coast marker is anchored at plate pixel {coast['plate_xy']} of {pid}: {coast['place']} ({coast['lat']} N, {-coast['lon']} W), "
                         f"{coast['screen_angle_deg']} degrees on screen from the globe's centre, the direction it had on PL-6, so the Moon's angles and the moment a bulge tip passes "
                         f"the marker are unchanged; it sits at {coast['radius_R']} of the disc's radius (0.70 on PL-6). No place is named on screen and no tide figure for a place is given.")
            notes.append(f"V10-B1 (independent retest, {RETEST}): the first V10 build of this shot stood on the oblique PL-14 and was sent back. {pid} is pole-on (the ring is "
                         f"{coast['moon_ring_tilt_deg']} degrees from the equator's plane), so the drawn Moon stays over the equator, inside its real limit of about "
                         f"{PLT.MOON_LATITUDE_LIMIT} degrees, and the Moon at the marker's screen angle is over the marker's meridian (difference "
                         f"{abs(coast['moon_longitude_minus_coast_deg'])} degrees); geometry_problems() holds both.")
        if n == 46:
            for e in s["elements"]:
                if e.get("id") in ("pa", "pb"):
                    e["box"] = [e["box"][0], e["box"][1], BOX46_RIGHT, e["box"][3]]
            notes.append(f"V10-B3: the two assumption boxes end at x = {BOX46_RIGHT} (they ended at 560), so 'assumes the water' stands clear of the border. The comma after "
                         "'follows the Moon' is kept: contract v6 (es10 must_show) words the lower third 'assumes the water follows the Moon, ignores the Sun's tides'.")
        if n in TIDE_SHOTS:
            notes.append("Declared: the Moon's ring, the water outline and the Moon marker are a schematic drawn in the plane of the screen ('schematic', 'not to scale', 'exaggerated' on screen as before); "
                         "the plate is pole-on, so that plane is the equator's.")
        s["notes"] = notes
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(s, indent=1) + "\n", encoding="utf-8")
        out.append(rel(p))
    return out


BOX46_RIGHT = 582          # the widest line ends at x = 546 and starts 33 px inside the left border: the same 33 px on the right


# ------------------------------------------------------------------ build
def check(spec: dict) -> list:
    return E.check(spec) + geometry_problems(spec)


def build(n: int, out_dir: Path) -> dict:
    spec = E.load(n, VARIANT.get(n))
    E.band_for(spec)
    errs = geometry_problems(spec)
    if errs:
        raise RuntimeError("; ".join(errs))
    m = E.build(spec, out_dir)
    nm = B.out_name(spec)
    rpath, rec = plate_record(spec["plate"]["id"])
    m["clip"] = Path(m["clip"]).name
    m["revision"] = f"shot-{n:02d}-v10" + ("-r2" if n in ROUND2 else "")
    m["state"] = "maker's state: not accepted; an independent review and retest are owed"
    m["findings"] = FINDINGS[n]
    m["view"] = WHY[n]
    m["would_replace"] = {"clip": REPLACES[n][0], "sha256": REPLACES[n][1], "note": "that clip stands by hash and is not overwritten"}
    m["plate_render"] = {"record": rel(rpath), "plate": rec["plates"][spec["plate"]["id"]], "day_map": rec["day_map"]}
    m["credit_record_note"] = "the plate id's record {'sea_ice_line': True} is in credits.PLATE_RECORD"
    if n in ROUND2:
        m["second_round"] = {"retest": RETEST, "finding": "V10-B1", "first_build_sent_back": f"composite-master-v10/{nm}.mov",
                             "moon_ring_tilt_deg": round(PLT.ring_tilt_deg(plate_shot_file(spec["plate"]["id"])), 4),
                             "moon_latitude_limit_deg": PLT.MOON_LATITUDE_LIMIT, "geometry_problems": []}
        if any(e.get("type") == "tippulse" for e in spec["elements"]):
            m["second_round"]["tip_pulses"] = tip_table(spec)
    (out_dir / f"{nm}.manifest.json").write_text(json.dumps(m, indent=1) + "\n", encoding="utf-8")
    return m


def tip_table(spec: dict) -> list:
    """For each tip pulse: its moment, and where the drawn Moon then is over the plate's globe against the coast's meridian."""
    pid = spec["plate"]["id"]
    sf = plate_shot_file(pid)
    coast = json.loads((PLATE_FILES / COAST_FILE[pid]).read_text(encoding="utf-8"))
    rows = []
    for e in (x for x in spec["elements"] if x.get("type") == "tippulse"):
        t = E.tip_pass_time(spec, e)
        if t >= 1e8:
            rows.append({"tip": e["tip"], "passes": False})
            continue
        lat, lon = PLT.moon_sub_point(sf, B.bulge_axis_deg(spec, t))
        turn = 180.0 if e["tip"] == "far" else 0.0
        rows.append({"tip": e["tip"], "t": round(t, 3), "frame": int(t * B.FPS), "moon_over": {"lat": round(lat, 2), "lon": round(lon, 2)},
                     "coast_lon": coast["lon"], "degrees_from_the_coast_meridian" + ("_plus_half_a_turn" if turn else ""): round(_away(lon, coast["lon"] - turn), 2)})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shot", type=int, nargs="*")
    ap.add_argument("--install", type=Path)
    ap.add_argument("--data", type=Path)
    ap.add_argument("--specs", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--still", type=Path)
    ap.add_argument("--frame", type=int, nargs="+", default=[0])
    a = ap.parse_args(argv)
    if any(n not in VIEW for n in a.shot):
        ap.error(f"shots: {sorted(VIEW)}")
    if a.install:
        rec = install(a.install, a.data)
        print(json.dumps({k: {kk: v[kk] for kk in ("sha256", "sky_exactly_black_on_every_edge", "geometry_from_the_coverage_pass")} for k, v in rec["plates"].items()}, indent=1))
        return 0
    with v10():
        if a.specs:
            print("\n".join(make_specs(a.shot)))
            return 0
        if len(a.shot) != 1:
            ap.error("one shot")
        n = a.shot[0]
        spec = E.load(n, VARIANT.get(n))
        E.band_for(spec)
        if a.check:
            errs = check(spec)
            for e in errs:
                print("check:", e)
            print(f"shot {n}: {'FAILED' if errs else 'ok'}")
            return 1 if errs else 0
        if a.report:
            print(json.dumps({"cues": [(c["action"], c["t"], c.get("word_t")) for c in spec["cues"]], "worst": E.worst_clearances(spec),
                              **({"tide": B.tide_report(spec)} if spec.get("tide") else {}),
                              **({"tip_pulses": tip_table(spec)} if any(e.get("type") == "tippulse" for e in spec["elements"]) else {})}, indent=1))
            return 0
        if a.still:
            a.still.mkdir(parents=True, exist_ok=True)
            for f in a.frame:
                p = a.still / f"{B.out_name(spec)}-v10-f{f:04d}.png"
                Image.fromarray(B.render_frame(spec, f)).save(p)
                print(p)
            return 0
        if a.out:
            m = build(n, a.out)
            print(json.dumps({k: m[k] for k in ("revision", "clip", "clip_sha256", "frames", "wall_seconds")}))
            return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
