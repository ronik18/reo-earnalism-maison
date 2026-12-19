"""The reference-v1 check line: detectors, the clean verdict and the fix recipes (spec 2026-12-14, section 3.4).

`run(image, shot, anchors)` runs every detector over one candidate still (local, CPU, deterministic) and returns
{detector: {"verdict": "pass" | "fail" | "review" | "unreviewed", "detail"}}. A detector the environment cannot run (a
missing `<stem>.gate.json`, no pytesseract, no identity weights, no OpenCV, no reference density) is "unreviewed" (the
plan's word for "not run"), never "pass". `shot` None means the still's shot was not found in the plan: every detector that
needs the shot (faces, identity, extra_figure, edges, and blood_red once it finds red) is then unreviewed. "review" is a
flag for the still reviewer: it is never a pass, and only a review record of the still (a person looked) lifts it:

  hands         the hands check of the stills gate (`<stem>.gate.json` beside the image): hands_detached is a fail, a check
                that did not run or a hand that could not be judged is unreviewed
  faces         the same gate.json's face check: a frontal face without two eyes, or more eyes than the shot's cast can
                have (2 per bible character), is a fail; a face check that did not run or an expected face not found is
                unreviewed. Sheet-aware (16 Dec 2026): a location plate fails on any face or hand found, and an anchor
                sheet (one character in several views, or a group) has no eye bound. A reference candidate's gate.json
                is written by `gate-candidates` (eav/sheetgate.py); one that names another picture is unreviewed
  identity      each anchor's face against the still's faces through identitygate's measures (ear jewellery and torso
                colour relative to the face box); no anchor for a shot with a cast, or no weights, is unreviewed; a shot
                without a cast passes
  extra_figure  the faces identitygate's detector finds against the shot's cast: more faces than bible characters fails;
                otherwise "review", because animals and faceless figures are not counted yet: the reviewer counts them, and
                the still's review record lifts the flag (never a pass on its own)
  lettering     OCR with pytesseract: >= LETTER_MIN_CHARS alphabetic characters is a fail; no pytesseract or no tesseract
                binary is unreviewed
  edges         edgegate on the still against the film's own outline density (`shot["reference_density"]`); a still
                without one is unreviewed (edgegate only records it); a clip (.mp4) is judged over its frames
  blood_red     one connected blob of blood-like red (hue <= 10 or >= 170 on OpenCV's 0-180 scale, S >= 0.5, V 0.15-0.7)
                covering >= BLOOD_MIN_AREA of the frame: a fail only when the shot's own words name blood, a wound or a
                stain; otherwise "review" (red clothing in shade looks the same; root's ruling, 14 Dec 2026)
  black_bands   a uniform dark band (mean luma <= BAND_LUMA, spread <= BAND_SPREAD) of >= BAND_MIN of the frame at any edge

A local fix is judged by two more detectors (FIX_DETECTORS; `fix_detectors`, 15 Dec 2026), added for the candidates of a
touch-up or an edit job only:

  heal_ground   a touch-up candidate's recorded ops, replayed on its recorded source: a heal op whose ground the harmonic
                fill cannot reproduce (patchgate.heal_eligibility: an edge, a second surface, a glow or a texture around
                the selection) is a fail, whenever the heal was made; a source that is not on disk, or no longer the
                recorded one, is unreviewed. An edit candidate, and a touch-up without a heal op, pass
  fix_outside   the candidate against its source outside the fix's own mask, exactly (patchgate.outside): for a
                touch-up the recorded <key>--mask.png (weight 0 = untouched), for a masked edit the import check's
                mask_outside row of this very file. Any pixel that differs, a size or mode that differs, or a check
                that could not run is a fail or unreviewed, never a pass; an edit without a mask passes

`clean(detections, review_defects)` is (bool, reasons): False on any detector fail or unreviewed (`fail:<name>`,
`unreviewed:<name>`), on a detector review flag while the still has no review record (`review:<name>`), on any review
defect of severity high or medium or of an unknown severity (`review:<severity>:<kind>`) and when the still has no review
record at all (review_defects None: `unreviewed:review`). An item is clean only with none of these.

`next_fix(kind, round_no)` is the recipe action of references/fix-recipes.json for rounds 1 and 2, the fallback after that
(MAX_FIX_ROUNDS) and for an unknown kind. `log_fix` counts the rounds of a shot across every kind (at most 2 per shot, then
the fallback) and logs each in <root>/decisions.jsonl, locked and fsynced.

`check_job` finds each candidate's shot in the plan: `<key>--cN` is stripped to the still key `<scene>-<n>`, whose shot is
shot n of film/*/shots/<scene>.json, and its cast's anchors are the world bible's `anchor_file`s (sha256-checked). A gate fail
enters learning/defects.jsonl only when its shot was found and the detector truly ran.

A reference sheet candidate (`anchor-<who>-<state>--cN`, `plate-<location>-<tod>--cN`) has no shot: `plan_resolver` gives it
a sheet shot (an anchor's cast is its bible character; a plate's is empty) and `run` judges it by SHEET_DETECTORS (no edges:
the frozen plates are the film's reference density). Its identity detector is the bible's words (detect_canon): a plate
passes, an anchor of a character the bible does not have is unreviewed, any other anchor is "review" until a person looked. A shot's edges detector
reads `reference_density` from the frozen plates (the per-cell median of edgegate's measure), None until plates are frozen.
"""
import hashlib
import json
import math
import re
import time
from pathlib import Path

import numpy as np

from . import defects

DETECTORS = ("hands", "faces", "identity", "extra_figure", "lettering", "edges", "blood_red", "black_bands")
# A reference sheet or plate (anchor-<who>-<state>, plate-<location>-<tod>) has no shot: it is judged by these (Task R,
# 14 Dec 2026). edges is not among them: the frozen plates are what a shot's outline density is measured against.
SHEET_DETECTORS = ("hands", "faces", "identity", "extra_figure", "lettering", "blood_red", "black_bands")
SHEET = re.compile(r"(?P<kind>anchor|plate)-[a-z0-9]+(?:-[a-z0-9]+)+")
DETECTOR_KINDS = {"hands": "hands", "faces": "extra_figure", "identity": "identity", "extra_figure": "extra_figure",
                  "lettering": "lettering", "edges": "edge_tear", "blood_red": "blood_violence", "black_bands": "black_bands"}
FIX_DETECTORS = ("heal_ground", "fix_outside", "fix_patch")   # a touch-up's or an edit's candidates only (fix_detectors)
# a check-line detector that only reads another stage's finding of the same file: that stage's ledger row is the one row
SAME_FINDING = {"fix_outside": "mask_outside"}
DETECTOR_KINDS.update({"heal_ground": "heal_patch", "fix_outside": "mask_leak"})
RECIPES_PATH = Path(__file__).resolve().parents[2] / "references" / "fix-recipes.json"
MAX_FIX_ROUNDS = 2
SEVERE = ("high", "medium")
CHECK_SCHEMA = "eav.check-candidates/1"
CLIP_EXTS = (".mp4", ".mov", ".webm", ".mkv")

LETTER_MIN_CHARS = 3
BLOOD_HUE_LO, BLOOD_HUE_HI = 10.0, 170.0     # OpenCV hue scale 0-180
BLOOD_MIN_S = 0.5
BLOOD_V = (0.15, 0.7)
BLOOD_MIN_AREA = 0.004                        # one connected blob, share of the frame
BAND_MIN = 0.02                               # share of the height (rows) or width (columns)
BAND_LUMA = 16.0
BAND_SPREAD = 4.0                             # std of the line's luma: uniform
BLOOD_WORDS = ("blood", "bloody", "bloodied", "bloodstain", "bloodstained", "blood-stained", "wound", "wounds", "wounded",
               "gash", "bleeding", "stain", "stains", "stained")
SEVERITIES = ("high", "medium", "low")
NO_SHOT = "the still's shot was not found in the plan: this check needs it"
HAND_UNREVIEWED = ("hand check did not run", "a hand could not be judged")
FACE_UNREVIEWED = ("face check did not run", "a character is expected but no face was detected",
                   "profile face with")   # the sheet gate's own "could not be judged" for a face in profile
SHEET_GATE_SCHEMA = "eav.sheet-gate/1"    # sheetgate.SCHEMA: the only gate verdict a reference sheet is read from
FACE_FAIL = ("frontal face with",)
AUTHORITY = "standing delegation, owner, 5 Dec 2026"


def _v(verdict, detail) -> dict:
    return {"verdict": verdict, "detail": str(detail)}


def _read_rgb(path):
    from PIL import Image
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), np.uint8)


def _gate(path: Path):
    """(gate dict | None, why) of `<stem>.gate.json` beside the image."""
    g = path.with_name(path.stem + ".gate.json")
    if not g.is_file():
        return None, f"no {g.name} beside the image: the stills gate never judged it"
    try:
        doc = json.loads(g.read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or not isinstance(doc.get("pass"), bool):
            raise ValueError
    except (OSError, ValueError):
        return None, f"{g.name} is unreadable or not a gate verdict"
    return doc, ""


def _notes(doc, prefixes) -> list:
    return [str(n) for n in doc.get("notes") or [] if str(n).startswith(prefixes)]


def _other_picture(path, doc) -> str:
    """Why a gate verdict that names its picture (`image_sha256`, the sheet gate's) is not this picture's, else ""."""
    want = doc.get("image_sha256")
    if want is None or want == _sha(path):
        return ""
    return f"{Path(path).stem}.gate.json judged another picture (its image_sha256 is not this file's): gate it again"


def _not_the_sheet_gate(path, shot, doc) -> str:
    """Why this verdict is no gate of a reference sheet, else "". A sheet (shot["sheet"]) is read only from the sheet
    gate's own verdict of this very file: its schema, and an image_sha256 that is this picture's. A hand-written
    {"pass": true}, or a verdict that names no picture, is not one (final review, 16 Dec 2026)."""
    if not (shot or {}).get("sheet"):
        return ""
    stem = Path(path).stem
    if doc.get("schema") != SHEET_GATE_SCHEMA:
        return f"{stem}.gate.json is not a sheet gate verdict ({SHEET_GATE_SCHEMA}): gate the sheet (gate-candidates)"
    if doc.get("image_sha256") != _sha(path):
        return f"{stem}.gate.json names no picture or another one (image_sha256 is not this file's): gate it again"
    return ""


def _could_not_judge(doc, mine, others) -> list:
    """The notes that leave this check unjudged in a sheet gate verdict that says it could not judge (needs_review). The
    verdict is one flag for the whole picture, so it stands for this check unless every note it gives is plainly the
    other check's; with no note at all nothing says which check it was, and both are unreviewed."""
    if doc.get("schema") != SHEET_GATE_SCHEMA or doc.get("needs_review") is not True:
        return []
    notes = [str(n) for n in doc.get("notes") or []]
    if not notes:
        return ["the sheet gate could not judge the picture and gave no reason"]
    return [n for n in notes if n.startswith(mine) or not n.startswith(others)]


def detect_hands(path, shot) -> dict:
    doc, why = _gate(path)
    if doc is None:
        return _v("unreviewed", why)
    if _other_picture(path, doc) or _not_the_sheet_gate(path, shot, doc):
        return _v("unreviewed", _other_picture(path, doc) or _not_the_sheet_gate(path, shot, doc))
    if doc.get("hands_detached") is True:
        return _v("fail", "the stills gate found a hand with no body or arm near its wrist")
    n = _notes(doc, HAND_UNREVIEWED) or _could_not_judge(doc, HAND_UNREVIEWED, FACE_UNREVIEWED + FACE_FAIL)
    if n:
        return _v("unreviewed", "; ".join(n))
    return _v("pass", "the stills gate's hand check ran and found no detached hand")


def detect_faces(path, shot) -> dict:
    if shot is None:
        return _v("unreviewed", NO_SHOT)
    doc, why = _gate(path)
    if doc is None:
        return _v("unreviewed", why)
    if _other_picture(path, doc) or _not_the_sheet_gate(path, shot, doc):
        return _v("unreviewed", _other_picture(path, doc) or _not_the_sheet_gate(path, shot, doc))
    bad = _notes(doc, FACE_FAIL)
    if bad:
        return _v("fail", "; ".join(bad))
    cast = len(shot.get("bible_refs") or [])
    eyes = doc.get("eyes")
    if shot.get("sheet") == "plate":   # a location plate shows no person: any face or hand found on it is one
        found = [f"{doc[k]} {k}" for k in ("faces", "hands", "eyes")
                 if isinstance(doc.get(k), int) and not isinstance(doc.get(k), bool) and doc[k] > 0]
        if found:
            return _v("fail", f"a location plate shows a person: the gate found {', '.join(found)}")
    # an anchor sheet shows its one bible character once, in several views or as a group: the cast bounds no eye count
    if shot.get("sheet") != "anchor" and isinstance(eyes, int) and not isinstance(eyes, bool) and eyes > 2 * cast:
        return _v("fail", f"{eyes} eye(s) found where the shot's cast of {cast} has at most {2 * cast}: an extra face")
    n = _notes(doc, FACE_UNREVIEWED) or _could_not_judge(doc, FACE_UNREVIEWED, HAND_UNREVIEWED)
    if n:
        return _v("unreviewed", "; ".join(n))
    return _v("pass", f"the stills gate's face check ran: {eyes} eye(s) for a cast of {cast}")


def _backend():
    """(identitygate backend | None, why)."""
    from . import identitygate
    try:
        return identitygate.BACKEND_FACTORY(), ""
    except Exception as e:   # ModelsMissing, OpenCV absent or broken: not run, never passed
        return None, f"the identity detector cannot run: {e}"


def _bgr(path):
    from . import identitygate
    if identitygate.cv2 is not None:
        return identitygate._read_still(path)
    return _read_rgb(path)[..., ::-1].copy()


def detect_identity(path, shot, anchors) -> dict:
    from . import identitygate
    if shot is None:
        return _v("unreviewed", NO_SHOT)
    if shot.get("anchor_problem"):
        return _v("unreviewed", shot["anchor_problem"])
    anchors = [Path(a) for a in anchors or ()]
    if not anchors:
        if shot.get("bible_refs"):
            return _v("unreviewed", "the shot has a cast but no anchor was given to compare against")
        return _v("pass", "no character in the shot: nothing to compare")
    backend, why = _backend()
    if backend is None:
        return _v("unreviewed", why)
    try:
        img = _bgr(path)
        faces = backend.detect(img)
        if not faces:
            return _v("unreviewed", "no face found in the still: identity not measured")
        mine = [identitygate.measure(img, f, backend) for f in faces]
        out = []
        for a in anchors:
            aimg = _bgr(a)
            af = backend.detect(aimg)
            if not af:
                return _v("unreviewed", f"no face found in the anchor {a.name}")
            big = max(af, key=lambda f: f["box"][2] * f["box"][3])
            am = identitygate.measure(aimg, big, backend)
            comps = [identitygate.compare(m, am, identitygate.THRESHOLDS) for m in mine]
            best = max(comps, key=lambda c: (c.get("identity_cos") is not None, c.get("identity_cos") or -2.0))
            if best["off"]:
                out.append(f"{a.name}: {', '.join(best['off'])} off")
        return _v("fail", "; ".join(out)) if out else _v("pass", f"{len(anchors)} anchor(s) matched")
    except Exception as e:   # an unreadable image or a model error is not a pass
        return _v("unreviewed", f"identity not measured: {type(e).__name__}: {e}")


def detect_extra_figure(path, shot) -> dict:
    if shot is None:
        return _v("unreviewed", NO_SHOT)
    backend, why = _backend()
    if backend is None:
        return _v("unreviewed", why)
    try:
        n = len(backend.detect(_bgr(path)))
    except Exception as e:
        return _v("unreviewed", f"faces not counted: {type(e).__name__}: {e}")
    cast = len(shot.get("bible_refs") or [])
    if n > cast:
        return _v("fail", f"{n} face(s) found for a cast of {cast}")
    return _v("review", f"{n} face(s) for a cast of {cast}; animals and figures without a face are not counted: the still "
                        "reviewer counts them (a flag, never a pass)")


def _tesseract():
    import pytesseract
    return pytesseract


def detect_lettering(path, rgb) -> dict:
    try:
        tess = _tesseract()
    except ImportError:
        return _v("unreviewed", "pytesseract is not installed: lettering not read")
    try:
        from PIL import Image
        text = str(tess.image_to_string(Image.fromarray(rgb)))
    except Exception as e:   # TesseractNotFoundError (no binary) and the like
        return _v("unreviewed", f"OCR did not run: {type(e).__name__}")
    n = sum(ch.isalpha() for ch in text)
    if n >= LETTER_MIN_CHARS:
        return _v("fail", f"OCR read {n} letter(s): {text.strip()[:40]!r}")
    return _v("pass", f"OCR read {n} letter(s)")


def detect_edges(path, shot) -> dict:
    from . import edgegate
    if shot is None:
        return _v("unreviewed", NO_SHOT)
    if not edgegate.available():
        return _v("unreviewed", "OpenCV is not installed: edges not measured")
    if Path(path).suffix.lower() in CLIP_EXTS:
        res = edgegate.check_clip(path)
    else:
        ref = shot.get("reference_density")
        if not ref:
            return _v("unreviewed", "no reference density for the film: edgegate only records a still")
        res = edgegate.check_image(path, reference_density=ref)
    st = edgegate.state(res)
    kinds = ", ".join(str(f.get("kind")) for f in res.get("findings") or [])
    if any(f.get("kind") == "unreadable" for f in res.get("findings") or []):
        return _v("unreviewed", "edgegate could not read it")
    if st == "pass":
        return _v("pass", "outline density holds")
    return _v("fail", f"edgegate {'needs review' if st == 'review' else 'failed'}: {kinds}")


def _hsv(rgb):
    """(H on 0-180, S 0-1, V 0-1) arrays of an RGB uint8 image (OpenCV's convention)."""
    x = rgb.astype(np.float32) / 255.0
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    mx, mn = x.max(axis=2), x.min(axis=2)
    d = mx - mn
    s = np.where(mx > 0, d / np.where(mx > 0, mx, 1), 0.0)
    safe = np.where(d > 0, d, 1)
    h = np.where(mx == r, (g - b) / safe % 6, np.where(mx == g, (b - r) / safe + 2, (r - g) / safe + 4)) * 30.0
    h = np.where(d > 0, h, 0.0)
    return h, s, mx


def _largest_blob(mask) -> int:
    try:
        import cv2
    except ImportError:
        return -1
    n, _, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    return int(stats[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0


def _names_blood(shot) -> bool:
    words = set(re.findall(r"[a-z]+(?:-[a-z]+)*", str((shot or {}).get("subject") or "").lower()))
    return bool(words & set(BLOOD_WORDS))


def detect_blood_red(rgb, shot=None, shot_known=True) -> dict:
    h, s, v = _hsv(rgb)
    mask = ((h <= BLOOD_HUE_LO) | (h >= BLOOD_HUE_HI)) & (s >= BLOOD_MIN_S) & (v >= BLOOD_V[0]) & (v <= BLOOD_V[1])
    big = _largest_blob(mask)
    if big < 0:
        return _v("unreviewed", "OpenCV is not installed: red regions not measured")
    share = big / float(mask.size)
    if share >= BLOOD_MIN_AREA:
        what = f"a blood-like red blob covers {share:.2%} of the frame (>= {BLOOD_MIN_AREA:.1%})"
        if not shot_known:
            return _v("unreviewed", f"{what}; {NO_SHOT}")
        if _names_blood(shot):
            return _v("fail", f"{what}, and the shot names blood, a wound or a stain")
        return _v("review", f"{what}: red clothing or blood? the still reviewer looks (not a pass)")
    return _v("pass", f"largest blood-like red blob {share:.2%} of the frame")


def detect_black_bands(rgb) -> dict:
    y = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    found = []
    for name, lines in (("top", y), ("bottom", y[::-1]), ("left", y.T), ("right", y.T[::-1])):
        dark = (lines.mean(axis=1) <= BAND_LUMA) & (lines.std(axis=1) <= BAND_SPREAD)
        run = int(np.argmin(dark)) if not dark.all() else len(dark)
        need = max(1, math.ceil(BAND_MIN * len(dark)))
        if run >= need:
            found.append(f"{name} {run} line(s)")
    if found:
        return _v("fail", "black band: " + ", ".join(found))
    return _v("pass", "no black band at the edges")


def detect_canon(shot) -> dict:
    """A sheet's identity: an anchor sheet is the picture every later shot is compared with, so nothing can measure it;
    the reviewer compares it with the bible's own words for the character ("review", never a pass on its own). A plate
    has no character."""
    if shot.get("sheet") == "plate":
        return _v("pass", "a location plate: no character to compare")
    if not shot.get("bible_refs"):
        return _v("unreviewed", f"{shot.get('key')}: its character is not in the world bible")
    return _v("review", f"canon: compare {shot['bible_refs'][0]} with the world bible's words"
                        + (f" ({shot['canon'][:200]})" if shot.get("canon") else "") + "; a person looks")


def run_sheet(image: Path, shot: dict) -> dict:
    """{detector: verdict} of SHEET_DETECTORS for one candidate of a sheets job."""
    try:
        rgb = _read_rgb(image)
    except Exception as e:
        return {d: _v("unreviewed", f"the image cannot be read: {type(e).__name__}") for d in SHEET_DETECTORS}
    out = {"hands": detect_hands(image, shot), "faces": detect_faces(image, shot), "identity": detect_canon(shot),
           "extra_figure": detect_extra_figure(image, shot), "lettering": detect_lettering(image, rgb),
           "blood_red": detect_blood_red(rgb, shot, True), "black_bands": detect_black_bands(rgb)}
    return {d: out[d] for d in SHEET_DETECTORS}


def run(image: Path, shot: dict, anchors: list = ()) -> dict:
    """{detector: {"verdict", "detail"}} for every detector of DETECTORS (see the module doc); a sheet (shot["sheet"])
    gets SHEET_DETECTORS (run_sheet)."""
    image = Path(image)
    if shot is not None and shot.get("sheet"):
        return run_sheet(image, shot)
    known = shot is not None
    shot = dict(shot) if known else None
    out = {"hands": detect_hands(image, shot or {}), "faces": detect_faces(image, shot)}
    clip = image.suffix.lower() in CLIP_EXTS
    rgb = None
    if not clip:
        try:
            rgb = _read_rgb(image)
        except Exception as e:
            rgb, why = None, f"the image cannot be read: {type(e).__name__}"
    if rgb is None and not clip:
        return {d: _v("unreviewed", why) for d in DETECTORS}
    out["identity"] = detect_identity(image, shot, anchors) if not clip else _v("unreviewed", "identity of a clip: identitygate's scene gate")
    out["extra_figure"] = detect_extra_figure(image, shot) if not clip else _v("unreviewed", "a clip: the face gate's")
    out["lettering"] = detect_lettering(image, rgb) if rgb is not None else _v("unreviewed", "a clip: OCR reads stills")
    out["edges"] = detect_edges(image, shot)
    out["blood_red"] = detect_blood_red(rgb, shot, known) if rgb is not None else _v("unreviewed", "a clip: frames are sampled by review")
    out["black_bands"] = detect_black_bands(rgb) if rgb is not None else _v("unreviewed", "a clip: frames are sampled by review")
    return {d: out[d] for d in DETECTORS}


def clean(detections: dict, review_defects, detectors=DETECTORS) -> tuple:
    """(clean, reasons): see the module doc. review_defects None means the still has no review record. `detectors` is
    the set judged (SHEET_DETECTORS for a sheet); a missing one is unreviewed."""
    reasons = []
    for d in detectors:
        v = (detections or {}).get(d) or {}
        verdict = v.get("verdict")
        if verdict == "fail":
            reasons.append(f"fail:{d}")
        elif verdict == "review":
            if review_defects is None:   # a flag for the reviewer: only a review record of the still lifts it
                reasons.append(f"review:{d}")
        elif verdict != "pass":
            reasons.append(f"unreviewed:{d}")
    if review_defects is None:
        reasons.append("unreviewed:review")
    else:
        for x in review_defects:
            sev = (x or {}).get("severity")
            if sev in SEVERE or sev not in SEVERITIES:   # an unknown severity fails closed
                reasons.append(f"review:{sev}:{(x or {}).get('kind')}")
    return not reasons, reasons


candidate_clean = clean   # the name the plan's review focus uses


def recipes() -> dict:
    doc = json.loads(RECIPES_PATH.read_text(encoding="utf-8"))
    if doc.get("schema") != "eav.fix-recipes/1" or doc.get("max_rounds") != MAX_FIX_ROUNDS:
        raise ValueError(f"{RECIPES_PATH}: not an eav.fix-recipes/1 file with max_rounds {MAX_FIX_ROUNDS}")
    return doc


def next_fix(kind: str, round_no: int) -> str:
    """The recipe action for this round (1 or 2), else the fallback; an unknown kind gives the fallback."""
    doc = recipes()
    acts = doc["recipes"].get(kind) or []
    if isinstance(round_no, bool) or not isinstance(round_no, int) or not 1 <= round_no <= MAX_FIX_ROUNDS \
            or round_no > len(acts):
        return doc["fallback"]
    return acts[round_no - 1]


def is_fallback(kind: str, round_no: int) -> bool:
    acts = recipes()["recipes"].get(kind) or []
    return not (1 <= round_no <= MAX_FIX_ROUNDS and round_no <= len(acts))


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())


def log_fix(root, key: str, kind: str) -> dict:
    """The next fix round of a shot: round = earlier fix_round rows of this key, of any kind, in decisions.jsonl + 1 (so
    the MAX_FIX_ROUNDS bound holds per shot, not per (shot, kind)); the row is appended to <root>/decisions.jsonl under a
    lock, fsynced, and returned. A damaged decisions line is refused (rounds are never
    miscounted)."""
    import fcntl
    import os
    path = Path(root) / "decisions.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)   # two fix-next runs never both read the same round
        f.seek(0)
        done = 0
        for i, line in enumerate(f.read().splitlines(), 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                raise ValueError(f"{path}: line {i} is not JSON; the fix rounds cannot be counted") from None
            if isinstance(r, dict) and r.get("kind") == "fix_round" and r.get("key") == key:   # per shot, any kind
                done += 1
        rnd = done + 1
        act, fb = next_fix(kind, rnd), is_fallback(kind, rnd)
        row = {"at": _now(), "kind": "fix_round", "what": f"fix round {rnd} of {key} ({kind}): {act}"
               + (" (fallback)" if fb else ""), "evidence": "references/fix-recipes.json; check-candidates",
               "authority": AUTHORITY, "decided_by": "root-autonomous", "key": key, "defect_kind": kind, "round": rnd,
               "action": act, "fallback": fb}
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return row


def _sha(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


_KEY = re.compile(r"(?P<sid>.+)-(?P<n>\d+)")


def still_key(stem: str) -> str:
    """The still key of a candidate file stem: `<key>--cN` -> `<key>`."""
    return re.sub(r"--c\d+$", "", str(stem))


def plan_resolver(root, repo=None):
    """resolve(stem) -> the shot dict of a candidate (subject, bible_refs, ... plus `anchors` and `anchor_problem`), or
    None when the plan has no such shot. Shots come from film/*/shots/<scene>.json (scene_id, shots[n]); anchors from
    specs/world-bible.json characters' anchor_file {path (repo-relative), sha256}."""
    root = Path(root)
    if repo is None:
        from . import cli
        repo = cli.REPO
    index = {}
    for f in sorted(root.glob("film/*/shots/*.json")):
        if f.name.endswith(".input.json"):
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict) or not isinstance(d.get("shots"), list) or not d.get("scene_id"):
            continue
        for sh in d["shots"]:
            if isinstance(sh, dict) and isinstance(sh.get("n"), int):
                index[(str(d["scene_id"]), sh["n"])] = sh
    try:
        chars = json.loads((root / "specs" / "world-bible.json").read_text(encoding="utf-8")).get("characters") or {}
    except (OSError, ValueError):
        chars = None

    density = []   # computed once, on the first shot that needs it

    def reference():
        if not density:
            density.append(reference_density(root))
        return density[0]

    def resolve(stem):
        sheet = SHEET.fullmatch(still_key(stem))
        if sheet:
            return _sheet_shot(still_key(stem), sheet["kind"], chars)
        m = _KEY.fullmatch(still_key(stem))
        sh = index.get((m["sid"], int(m["n"]))) if m else None
        if sh is None:
            return None
        shot = dict(sh)
        anchors, problems = [], []
        for ref in shot.get("bible_refs") or []:
            a = (chars or {}).get(ref, {}).get("anchor_file") if isinstance((chars or {}).get(ref), dict) else None
            if chars is None:
                problems.append("no readable specs/world-bible.json")
                break
            if not isinstance(a, dict) or not a.get("path"):
                problems.append(f"{ref} has no anchor_file in the world bible")
                continue
            p = Path(repo) / a["path"]
            if not p.is_file():
                problems.append(f"{ref}'s anchor {a['path']} is missing")
            elif a.get("sha256") and _sha(p) != a["sha256"]:
                problems.append(f"{ref}'s anchor {a['path']} changed since it was frozen")
            else:
                anchors.append(p)
        shot["anchors"] = anchors
        if problems:
            shot["anchor_problem"] = "; ".join(problems)
        if "reference_density" not in shot:
            ref = reference()
            if ref:
                shot["reference_density"] = ref
        return shot
    return resolve


def _sheet_shot(key: str, kind: str, chars) -> dict:
    """The stand-in shot of a sheet or plate candidate: its one bible character (an anchor sheet) or none (a plate)."""
    from .refsheets import bible_id
    who = bible_id(key[len("anchor-"):].split("-")[0], chars) if kind == "anchor" else None
    c = (chars or {}).get(who) if who else None
    canon = " ".join(str(v) for k, v in sorted(c.items()) if k.startswith("appearance") and isinstance(v, str)) \
        if isinstance(c, dict) else ""
    return {"sheet": kind, "key": key, "subject": f"reference {kind} {key}",
            "bible_refs": [who] if isinstance(c, dict) else [], "anchors": [], "canon": canon}


def reference_density(root):
    """The film's own outline density: the per-cell median of edgegate.measure_frame over the frozen plates of
    refs/refs.json (each re-hashed against its frozen sha256), or None when none is frozen or OpenCV is absent."""
    from . import edgegate, refsheets
    if not edgegate.available():
        return None
    import cv2
    try:
        names = sorted(refsheets.load(root)["plates"])
    except (OSError, ValueError, refsheets.RefStop):
        return None
    cells = []
    for name in names:
        try:
            data = refsheets.resolve(root, name)["data"]
        except (OSError, ValueError, refsheets.RefStop):
            return None   # a changed or missing plate: no density, so the edges check stays unreviewed
        img = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            return None
        cells.append(edgegate.measure_frame(img)["cells"])
    return [round(float(x), 5) for x in np.median(np.array(cells), axis=0)] if cells else None


def _outside_words(res: dict) -> str:
    if res.get("verdict") == "pass":
        return "no pixel outside the mask differs from the source"
    if res.get("pixels"):
        return (f"{res['pixels']} pixel(s) outside the mask differ from the source (largest difference "
                f"{res.get('max_diff')}, bounding box {res.get('bbox')})")
    return str(res.get("detail") or "the comparison outside the mask could not be made")


def _touchup_fix(root, job_id: str):
    """fix_detectors of a touch-up job: {stem: verdicts} from its manifest (jobs/<job>/touchup-manifest.json)."""
    from PIL import Image

    from . import patchgate, touchup
    root = Path(root)
    try:
        man = json.loads((root / "jobs" / job_id / "touchup-manifest.json").read_text(encoding="utf-8"))
        items = {Path(i["candidate"]).stem: i for i in man["items"]}
    except (OSError, ValueError, KeyError, TypeError) as e:
        why = _v("unreviewed", f"the touch-up manifest of {job_id} cannot be read ({type(e).__name__})")
        return lambda stem, path, sha: {d: why for d in FIX_DETECTORS}

    def judge(stem, path, sha):
        item = items.get(stem)
        if item is None or item.get("candidate_sha256") != sha:
            why = _v("unreviewed", "the file is not the candidate its touch-up manifest records")
            return {d: why for d in FIX_DETECTORS}
        src_path = root / str(item.get("source_frame_file") or item.get("source") or "")
        want = item.get("source_frame_sha256") or item.get("source_sha256")
        if not src_path.is_file() or _sha(src_path) != want:
            why = _v("unreviewed", f"the recorded source ({item.get('source')}) is not on disk as recorded: fetch it "
                                   "and run the check again")
            return {d: why for d in FIX_DETECTORS}
        with Image.open(src_path) as im:
            raw, src = im.copy(), np.asarray(im.convert("RGB"))
        ops, out = item.get("ops") or [], {}
        if not any(isinstance(o, dict) and o.get("op") == "heal" for o in ops):
            out["heal_ground"] = _v("pass", "no heal op")
        else:
            reports = []
            try:
                touchup.apply(src, ops, root, crop=item.get("crop"), heal_reports=reports)
                out["heal_ground"] = {**_v("pass", f"{len(reports)} heal op(s) on eligible ground"), "heals": reports}
            except touchup.HealRefused as e:
                out["heal_ground"] = {**_v("fail", f"heal op {e.op_no}: " + "; ".join(e.report["reasons"])),
                                      "op": e.op_no, "box": ops[e.op_no - 1].get("box"),
                                      "measures": e.report["measures"], "thresholds": e.report["thresholds"],
                                      "recovery": patchgate.ROUTE}
            except ValueError as e:
                out["heal_ground"] = _v("unreviewed", f"the recorded ops cannot be replayed ({e})")
        if item.get("crop") is not None:
            out["fix_outside"] = _v("pass", "a crop: the whole frame is redrawn by design, there is no outside")
            out["fix_patch"] = _v("review", "a crop redraws the whole frame: inspect composition and resampling")
            return out
        mask_path = root / str(item.get("mask") or "")
        if not mask_path.is_file() or _sha(mask_path) != item.get("mask_sha256"):
            out["fix_outside"] = _v("unreviewed", "the recorded review mask is not on disk as recorded")
            out["fix_patch"] = _v("unreviewed", "the recorded review mask is not on disk as recorded")
            return out
        with Image.open(mask_path) as m, Image.open(path) as cand:
            allowed = np.asarray(m.convert("L")) > 0
            res = patchgate.outside(raw, cand, allowed)
            out["fix_patch"] = patchgate.inspect_patch(raw, cand, allowed)
        out["fix_outside"] = {**_v(res["verdict"], _outside_words(res)),
                              **{k: res[k] for k in ("pixels", "share", "max_diff", "bbox", "by_side") if res.get(k) is not None}}
        return out
    return judge


def _edit_fix(root, job_id: str, masked):
    """fix_detectors of an edit job: fix_outside is the mask_outside row the import check holds for the very file, and
    only a report of the current check_version counts (an older one may hold no row, or a pass from before the check
    was exact). `masked` is {stem: mask} of the job's masked items, from its inputs.zip or, in a checkout without the
    zip, from the job's own record (cli._masked_stems); None when neither says. "Not a masked edit" is a pass only on
    evidence: a current row of this very file whose item has no mask, or a job with no masked item at all. A masked
    item without a current row, a file the current check never saw in a job with masked items, and any file when
    masked or not is unknown are unreviewed, never passed over (audit of 16 Dec 2026)."""
    from . import importcheck
    doc = importcheck.load(root, job_id)
    rows = importcheck.by_sha(doc) if (doc or {}).get("check_version") == importcheck.CHECK_VERSION else {}
    # an older report never passes a file, but its word that a file was a masked edit still stands: such a file is not
    # "not a masked edit" because the job's record lists no mask (final review, 16 Dec 2026)
    older = importcheck.by_sha(doc) if doc and not rows else {}
    how = (f"run the import check where jobs/{job_id}/inputs.zip is (check-candidates there writes "
           f"review/import-check-{job_id}.json), or put the zip back, and check again")

    def judge(stem, path, sha):
        row = rows.get(sha)
        leak = (row or {}).get("mask_outside")
        if leak is not None:
            verdict = {**_v(leak.get("verdict") if leak.get("verdict") in ("pass", "fail") else "unreviewed",
                            _outside_words(leak)),
                       **{k: leak[k] for k in ("pixels", "share", "max_diff", "bbox", "by_side", "mask")
                          if leak.get(k) is not None}}
        elif (row or {}).get("masked") or (masked and stem in masked) \
                or (older.get(sha) or {}).get("masked") or (older.get(sha) or {}).get("mask_outside") is not None:
            verdict = _v("unreviewed", "a masked edit with no mask_outside row in a current import check of this "
                                       f"file: {how}")
        elif row is not None or (masked is not None and not masked):
            verdict = _v("pass", "not a masked edit")
        elif masked is None:
            verdict = _v("unreviewed", "whether this is a masked edit cannot be known here (no current import check "
                                       "of this file, the job's inputs.zip cannot be read and its record holds no "
                                       f"run manifest): {how}")
        else:
            verdict = _v("unreviewed", "the file is not in a current import check of this job, which has masked "
                                       f"edits: {how}")
        patch = (row or {}).get("patch_inside")
        if leak is not None or (row or {}).get("masked") or (masked and stem in masked):
            patch = patch or _v("unreviewed", "the masked patch has no current inside-patch inspection; rerun import check")
        elif verdict["verdict"] == "pass":
            patch = _v("pass", "not a masked edit")
        else:
            patch = _v("unreviewed", "the patch region cannot be established")
        return {"heal_ground": _v("pass", "an edit: no heal op"), "fix_outside": verdict, "fix_patch": patch}
    return judge


def check_files(root, files: dict, resolve, job_id: str, fix=None) -> dict:
    """Every candidate file ({stem: path}) through `run` and the still review. `resolve(stem)` gives its shot (None when
    the plan has none). Detector fails go into the defect ledger once per (sha256, detector), and only when the shot was
    found (a check that did not truly run writes nothing). `fix(stem, path, sha)`, for a touch-up or an edit job, gives
    the FIX_DETECTORS verdicts, which are then judged with the rest. Returns the eav.check-candidates/1 document."""
    from . import stillreview
    root = Path(root)
    review = stillreview.load(root)["records"]
    seen = {(r.get("sha256"), r.get("detector")) for r in defects.read(root) if r.get("source") == "gate"}
    out = []
    for stem, path in sorted(files.items()):
        key = still_key(stem)
        shot = resolve(stem)
        sha = _sha(path)
        det = run(path, shot, (shot or {}).get("anchors") or [])
        if fix is not None:
            det.update(fix(stem, path, sha))
        rec = review.get(sha)
        ok, why = clean(det, None if rec is None else rec.get("defects") or [],
                        (SHEET_DETECTORS if (shot or {}).get("sheet") else DETECTORS) + (FIX_DETECTORS if fix else ()))
        if shot is not None:
            for name, v in det.items():
                kind = DETECTOR_KINDS.get(name)
                if v["verdict"] == "fail" and kind and (sha, name) not in seen \
                        and (sha, SAME_FINDING.get(name)) not in seen:
                    defects.append(root, {"kind": kind, "key": key, "source": "gate", "at": _now(),
                                          "features": defects.features(shot), "detector": name, "detail": v["detail"],
                                          "sha256": sha, "job": job_id})
                    seen.add((sha, name))
        out.append({"key": key, "file": Path(path).name, "sha256": sha, "shot_found": shot is not None,
                    "detections": det, "flags": [n for n, v in det.items() if v["verdict"] == "review"],
                    "review": None if rec is None else rec.get("verdict"), "clean": ok, "reasons": why})
    return {"schema": CHECK_SCHEMA, "job": job_id, "candidates": out}


def check_job(root, job_id: str) -> dict:
    """check_files over an imported job's candidate stills (its folder under the title root), shots from the plan."""
    from . import cli
    rec = cli._record(root)
    job = next((j for j in cli._jobs(rec) if j["job_id"] == job_id), None)
    if job is None:
        raise cli.Stop(f"{job_id} is not a job of this title", f"{cli.PROG} status --root {root}")
    if not job.get("imported"):
        raise cli.Stop(f"{job_id} is not imported: nothing to check", f"{cli.PROG} status --root {root}")
    kind = job["kind"] if (rec.root / job["kind"] / job_id).is_dir() else "stills"
    files = cli._stills_files(rec, job_id, kind)
    fix = None
    if job["kind"] == "touchup":
        fix = _touchup_fix(rec.root, job_id)
    elif job["kind"] == "edit":
        try:   # the report is written at import; a job that came in without it (or with an older check) gets it here
            cli._import_check(rec, job)
        except cli.Stop:
            pass   # it cannot run here (no inputs.zip in this checkout): _edit_fix then has no current row, takes the
            # masked items from the job's own record, and reads unreviewed (never clean) for whatever neither covers
        fix = _edit_fix(rec.root, job_id, cli._masked_stems(rec, job))
    return check_files(root, files, plan_resolver(rec.root), job_id, fix)
