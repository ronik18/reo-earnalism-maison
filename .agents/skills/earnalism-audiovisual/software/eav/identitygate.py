"""Character-consistency (identity) gate (owner, 29 Nov 2026: scene 14's shot 11 showed the mother with a large disc
earring and a red blouse against shot 7's small studs and ivory blouse with red trim, and nothing caught it).

CPU only, OpenCV only. YuNet (MIT) finds each face's box and five landmarks (right eye, left eye, nose, mouth corners);
SFace (Apache-2.0) gives an embedding used to assign faces to characters and an advisory cosine. The verdict comes
from jewellery and costume colour measured relative to the face box, because SFace did not separate the labelled
scene 14 mismatch on 2-D art (design decision D2 of docs/superpowers/specs/2026-11-29-earnalism-autonomy-upgrade-design.md):

  * ear_gold: the largest gold blob (HSV H 14-32, S >= 110, V >= 140) in the two ear regions
    [x-0.20w, x+0.12w] and [x+0.88w, x+1.20w] x [eye line, mouth line + 0.35h], divided by w^2 (verdict);
  * torso_red: the fraction of red pixels (H <= 8 or >= 170, S >= 110, V >= 70) in [x-0.5w, x+1.5w] x
    [y+1.05h, y+1.7h] (verdict);
  * bindi area and fill, the torso hue histogram (Bhattacharyya distance), the face ratio (eye-to-mouth over the eye
    distance, compared only when both faces are frontal) and the SFace cosine: advisory, measured and printed only.

Comparisons: ear_ratio = max(max(a, b), floor) / max(min(a, b), floor) with floor 0.003, off at >= ear_ratio_fail;
torso_red_delta = |a - b|, off at >= torso_red_fail. A shot FAILS a measure only when it is off against the bible
anchor AND against more than half of the character's other judged shots in the scene (with exactly one other shot,
against that one too; with none, the anchor alone decides). Off against the anchor or any other shot without failing
is REVIEW, as is a shot with no face, or a take with fewer than 2 of its sampled frames (10%, 50%, 90%) judged: a
shot is never `pass` because nothing was measured. Missing or mismatched weights, OpenCV absent, a character without
`anchor_file`, an anchor whose sha256 changed or no anchor face inside `face_box` (IoU >= 0.3) make the whole gate
`not_run`, which fails qc.

`gate()` writes qc/identity/<scene>.json (schema earnalism.audiovisual-identity.v1) and a contact sheet per character,
qc/identity/<scene>-<character>.jpg (a row for the anchor, then one per shot: face, both ears, torso, the numbers, a
red border for fail and amber for review). Per-image measurements are cached by media sha256 + this file's sha256 +
the model sha256s + the measuring thresholds. The gate does not measure moles, eye colour or age: looking at the sheet
remains part of the minute anomaly review. Weights come only from `eav fetch-models` (sha256-verified; never
committed).
"""
import hashlib
import json
import math
import os
import subprocess
import urllib.request
from pathlib import Path
from typing import Protocol

import numpy as np

from . import calibrate

try:  # fail closed: without OpenCV the gate is not run, never passed
    import cv2
    cv2.setNumThreads(1)   # deterministic measurements
    try:   # OpenCV's DNN prints a backend-target warning per network; the gate's own output says what ran
        cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
    except AttributeError:  # pragma: no cover
        pass
except ImportError:  # pragma: no cover
    cv2 = None

VERSION = 1
# What a media read or a model call can raise here: a reason (review) or not_run, never a traceback out of the gate
GATE_ERRORS = (ValueError, OSError) + ((cv2.error,) if cv2 is not None else ())
SCHEMA = "earnalism.audiovisual-identity.v1"
CODE_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
MODELS_FILE = Path(__file__).resolve().parents[1] / "models-identity.txt"
REQUIRED_MODELS = ("yunet", "sface")
OVERRIDE_PREFIX = "identity:"   # picks/gate-overrides.json {"identity:<scene>-<shot>:<character>": "<reason>"}


def _repo() -> Path:
    here = Path(__file__).resolve()
    return next((p for p in here.parents if (p / "AGENTS.md").is_file()), here.parents[4])


REPO = _repo()

THRESHOLDS = {"face_score": 0.6, "nms": 0.3, "top_k": 20, "anchor_min_iou": 0.3, "ear_floor": 0.003,
              "ear_ratio_fail": 4.0, "torso_red_fail": 0.06, "gold_h": [14, 32], "gold_min_s": 110, "gold_min_v": 140,
              "red_h_lo": 8, "red_h_hi": 170, "red_min_s": 110, "red_min_v": 70, "hue_min_s": 60, "hue_bins": 12,
              "frontal_max_yaw": 0.15, "frames": [0.1, 0.5, 0.9], "min_frames": 2, "sheet_tile": 240}
# Thresholds that only judge or draw: a change re-judges from the cached measurements, it does not re-measure.
VERDICT_ONLY = ("ear_floor", "ear_ratio_fail", "torso_red_fail", "min_frames", "sheet_tile")
VERDICT_MEASURES = ("ear_ratio", "torso_red_delta")
SHEET_LABEL_H = 66
SHEET_BORDER = 8
COLOURS = {"fail": (0, 0, 255), "review": (0, 176, 255), "pass": (110, 110, 110), "anchor": (110, 110, 110)}


class ModelsMissing(RuntimeError):
    """The weights (or OpenCV) needed to run the gate are absent or are not the pinned files: the gate is not run."""


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _r(v):
    return None if v is None else round(float(v), 4)


# ------------------------------------------------------------------------------------------------ weights
def load_models(path=None) -> dict:
    """{name: {"url", "sha256", "size", "licence"}} of a models file: one `name url sha256=<hex> size=<bytes>  # licence
    (...); use` line per weight file."""
    path = Path(path or MODELS_FILE)
    out = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        spec, _, comment = line.partition("#")
        tokens = spec.split()
        if len(tokens) < 4:
            raise ValueError(f"{path}: malformed line {raw!r}")
        kv = dict(t.split("=", 1) for t in tokens[2:] if "=" in t)
        if not kv.get("sha256") or not kv.get("size"):
            raise ValueError(f"{path}: {tokens[0]} needs sha256= and size=")
        out[tokens[0]] = {"url": tokens[1], "sha256": kv["sha256"].lower(), "size": int(kv["size"]),
                          "licence": (comment.split() or [None])[0]}
    return out


def pinned_models() -> dict:
    """{name: sha256} as models-identity.txt pins them (the calibration record holds these)."""
    return {k: v["sha256"] for k, v in sorted(load_models().items())}


def weight_name(name, sha) -> str:
    return f"{name}-{sha[:12]}.onnx"


def model_dir() -> Path:
    env = os.environ.get("EAV_MODEL_DIR")
    return Path(env) if env else REPO / "production" / "audiovisual" / "models"


def fetch(dest: Path = None, opener=None, models_file=None) -> list:
    """Download each pinned weight file over HTTPS into `dest` (the only networked step of the gate), check its size
    and sha256 and rename it into place atomically. A mismatch deletes the partial file and raises ValueError. A file
    already present at its pinned sha256 is kept, not downloaded again."""
    opener = opener or urllib.request.urlopen   # resolved at call time (tests patch it; no network in tests)
    dest = Path(dest or model_dir())
    dest.mkdir(parents=True, exist_ok=True)
    out = []
    for name, m in load_models(models_file).items():
        final = dest / weight_name(name, m["sha256"])
        if final.is_file() and sha256_file(final) == m["sha256"]:
            out.append(final)
            continue
        part = final.with_name(final.name + ".part")
        h, n = hashlib.sha256(), 0
        try:
            with opener(m["url"], timeout=120) as r, open(part, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    h.update(chunk)
                    n += len(chunk)
                    f.write(chunk)
            if h.hexdigest() != m["sha256"]:
                raise ValueError(f"{name}: the downloaded sha256 {h.hexdigest()} is not the pinned {m['sha256']} "
                                 f"({n} bytes; pinned {m['size']})")
            if n != m["size"]:
                raise ValueError(f"{name}: {n} bytes downloaded, the pinned size is {m['size']}")
            os.replace(part, final)
        except BaseException:
            part.unlink(missing_ok=True)
            raise
        out.append(final)
    return out


# ------------------------------------------------------------------------------------------------ backend
class Backend(Protocol):
    """What the gate needs of a face model: `detect(img) -> [Face]` and `embed(img, face) -> np.ndarray`, where
    Face = {"box": (x, y, w, h), "landmarks": ((x, y) * 5), "score": float}; `models` {name: sha256}."""
    models: dict = {}

    def detect(self, img) -> list:  # pragma: no cover - protocol
        raise NotImplementedError

    def embed(self, img, face):  # pragma: no cover - protocol
        raise NotImplementedError


class OpenCVBackend:
    """YuNet + SFace through OpenCV's FaceDetectorYN and FaceRecognizerSF, from the pinned, verified weights."""

    def __init__(self, model_dir=None, models_file=None, thresholds=None):
        if cv2 is None or not hasattr(cv2, "FaceDetectorYN"):
            raise ModelsMissing("OpenCV with FaceDetectorYN is not importable: the identity gate cannot run")
        d = Path(model_dir) if model_dir else globals()["model_dir"]()
        pinned = load_models(models_file)
        paths = {}
        for name in REQUIRED_MODELS:
            if name not in pinned:
                raise ModelsMissing(f"{name} is not pinned in {models_file or MODELS_FILE}")
            p = d / weight_name(name, pinned[name]["sha256"])
            if not p.is_file():
                raise ModelsMissing(f"{p} is missing: run python3 -m eav.cli fetch-models")
            got = sha256_file(p)
            if got != pinned[name]["sha256"]:
                raise ModelsMissing(f"{p}: sha256 {got} is not the pinned {pinned[name]['sha256']}; run fetch-models")
            paths[name] = p
        self.models = {n: pinned[n]["sha256"] for n in REQUIRED_MODELS}
        t = {**THRESHOLDS, **(thresholds or {})}
        self.det = cv2.FaceDetectorYN.create(str(paths["yunet"]), "", (320, 320), float(t["face_score"]),
                                             float(t["nms"]), int(t["top_k"]))
        self.rec = cv2.FaceRecognizerSF.create(str(paths["sface"]), "")

    def detect(self, img) -> list:
        h, w = img.shape[:2]
        self.det.setInputSize((w, h))
        _, faces = self.det.detect(img)
        out = []
        for row in ([] if faces is None else faces):
            row = [float(v) for v in row]
            out.append({"box": tuple(row[0:4]), "landmarks": tuple((row[4 + 2 * k], row[5 + 2 * k]) for k in range(5)),
                        "score": row[14]})
        return out

    def embed(self, img, face):
        row = np.array([[*face["box"], *(c for p in face["landmarks"] for c in p), face["score"]]], np.float32)
        return np.asarray(self.rec.feature(self.rec.alignCrop(img, row)), float).reshape(-1)


def _default_backend():
    return OpenCVBackend(model_dir())


BACKEND_FACTORY = _default_backend   # callers use identitygate.BACKEND_FACTORY(); tests inject a fake here


# ------------------------------------------------------------------------------------------------ measures
def _crop(img, x0, x1, y0, y1):
    H, W = img.shape[:2]
    xa, xb = max(0, int(round(x0))), min(W, int(round(x1)))
    ya, yb = max(0, int(round(y0))), min(H, int(round(y1)))
    return img[ya:yb, xa:xb] if xb > xa and yb > ya else img[0:0, 0:0]


def _hsv(crop):
    return cv2.cvtColor(crop, cv2.COLOR_BGR2HSV) if crop.size else np.zeros((0, 0, 3), np.uint8)


def _gold(hsv, t):
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    return ((H >= t["gold_h"][0]) & (H <= t["gold_h"][1]) & (S >= t["gold_min_s"]) & (V >= t["gold_min_v"]))


def _red(hsv, t):
    H, S, V = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    return (((H <= t["red_h_lo"]) | (H >= t["red_h_hi"])) & (S >= t["red_min_s"]) & (V >= t["red_min_v"]))


def _largest(mask):
    """(area, bounding-box area) of the largest 8-connected blob of a boolean mask."""
    if not mask.size or not mask.any():
        return 0, 0
    n, _, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    return int(st[i, cv2.CC_STAT_AREA]), int(st[i, cv2.CC_STAT_WIDTH] * st[i, cv2.CC_STAT_HEIGHT])


def regions(face) -> dict:
    """The measured regions of a face, {name: (x0, x1, y0, y1)} in image pixels."""
    x, y, w, h = face["box"]
    re, le, _, mr, ml = face["landmarks"]
    ey, my = (re[1] + le[1]) / 2, (mr[1] + ml[1]) / 2
    em = math.dist(((re[0] + le[0]) / 2, ey), ((mr[0] + ml[0]) / 2, my))
    return {"ear_r": (x - 0.20 * w, x + 0.12 * w, ey, my + 0.35 * h),
            "ear_l": (x + 0.88 * w, x + 1.20 * w, ey, my + 0.35 * h),
            "torso": (x - 0.5 * w, x + 1.5 * w, y + 1.05 * h, y + 1.7 * h),
            "bindi": (min(re[0], le[0]), max(re[0], le[0]), ey - 0.45 * em, ey - 0.10 * em),
            "face": (x, x + w, y, y + h)}


def measure(img, face, backend, thresholds: dict = None) -> dict:
    """The measures of one face in one BGR image (see the module docstring); floats rounded to 4 decimals."""
    t = {**THRESHOLDS, **(thresholds or {})}
    x, y, w, h = face["box"]
    re, le, nose, mr, ml = face["landmarks"]
    reg = regions(face)
    w2 = max(float(w), 1.0) ** 2
    ear = max(_largest(_gold(_hsv(_crop(img, *reg[k])), t))[0] for k in ("ear_r", "ear_l"))
    torso = _hsv(_crop(img, *reg["torso"]))
    red = _red(torso, t)
    barea, bbox = _largest(_red(_hsv(_crop(img, *reg["bindi"])), t))
    sel = torso[..., 1] >= t["hue_min_s"] if torso.size else np.zeros((0,), bool)
    hist, _ = np.histogram(torso[..., 0][sel] if torso.size else [], bins=int(t["hue_bins"]), range=(0, 180))
    hist = hist / hist.sum() if hist.sum() else hist.astype(float)
    eye_mid = ((re[0] + le[0]) / 2, (re[1] + le[1]) / 2)
    iod = math.dist(re, le)
    em = math.dist(eye_mid, ((mr[0] + ml[0]) / 2, (mr[1] + ml[1]) / 2))
    emb = np.asarray(backend.embed(img, face), float).reshape(-1)
    norm = float(np.linalg.norm(emb))
    return {"ear_gold": _r(ear / w2), "torso_red": _r(red.mean() if red.size else 0.0),
            "bindi_area": _r(barea / w2), "bindi_fill": _r(barea / bbox if bbox else 0.0),
            "torso_hue": [_r(v) for v in hist], "face_ratio": _r(em / iod if iod else 0.0),
            "frontal": bool(iod and abs(nose[0] - eye_mid[0]) / iod < t["frontal_max_yaw"]),
            "embedding": [_r(v) for v in (emb / norm if norm else emb)]}


def _bhattacharyya(p, q):
    p, q = np.asarray(p, float), np.asarray(q, float)
    if not p.sum() or not q.sum() or p.shape != q.shape:
        return None
    bc = float(np.sum(np.sqrt((p / p.sum()) * (q / q.sum()))))
    return math.sqrt(max(0.0, 1.0 - bc))


def _cos(a, b):
    if not a or not b or len(a) != len(b):
        return None
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(a @ b) / d if d else None


def compare(a: dict, b: dict, t: dict) -> dict:
    """The comparison of two measure sets; `off` lists the verdict measures past their thresholds."""
    t = {**THRESHOLDS, **(t or {})}
    floor = t["ear_floor"]
    ea, eb = float(a.get("ear_gold") or 0.0), float(b.get("ear_gold") or 0.0)
    out = {"ear_ratio": _r(max(max(ea, eb), floor) / max(min(ea, eb), floor)),
           "torso_red_delta": _r(abs(float(a.get("torso_red") or 0.0) - float(b.get("torso_red") or 0.0))),
           "identity_cos": _r(_cos(a.get("embedding"), b.get("embedding"))),
           "bindi_fill_delta": (_r(abs(a["bindi_fill"] - b["bindi_fill"]))
                                if a.get("bindi_fill") is not None and b.get("bindi_fill") is not None else None),
           "torso_hue_dist": _r(_bhattacharyya(a.get("torso_hue") or [], b.get("torso_hue") or [])),
           "face_ratio_delta": (_r(abs(a["face_ratio"] - b["face_ratio"])) if a.get("frontal") and b.get("frontal")
                                else None)}
    out["off"] = [m for m, lim in (("ear_ratio", t["ear_ratio_fail"]), ("torso_red_delta", t["torso_red_fail"]))
                  if out[m] >= lim]
    return out


def _aggregate(samples: list) -> dict:
    """A shot's measures: the median over its judged samples (frontal by majority, the embedding averaged)."""
    if len(samples) == 1:
        return dict(samples[0])
    med = lambda k: _r(float(np.median([s[k] for s in samples])))
    emb = np.mean([s["embedding"] for s in samples], axis=0) if all(s.get("embedding") for s in samples) else []
    norm = float(np.linalg.norm(emb)) if len(emb) else 0.0
    return {"ear_gold": med("ear_gold"), "torso_red": med("torso_red"), "bindi_area": med("bindi_area"),
            "bindi_fill": med("bindi_fill"),
            "torso_hue": [_r(v) for v in np.median([s["torso_hue"] for s in samples], axis=0)],
            "face_ratio": med("face_ratio"), "frontal": sum(bool(s["frontal"]) for s in samples) * 2 > len(samples),
            "embedding": [_r(v) for v in (emb / norm if norm else emb)]}


def _public(m):
    return None if m is None else {k: v for k, v in m.items() if k != "embedding"}


# ------------------------------------------------------------------------------------------------ media
def _read_still(path):
    data = np.fromfile(str(path), np.uint8)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
    if img is None:
        raise ValueError(f"{Path(path).name} cannot be read as an image")
    return img


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                        "stream=width,height,nb_read_frames", "-of", "json", str(path)], capture_output=True, text=True)
    s = (json.loads(r.stdout or "{}").get("streams") or [{}])[0] if r.returncode == 0 else {}
    if not s.get("width") or not str(s.get("nb_read_frames") or "").isdigit():
        raise ValueError(f"{Path(path).name} cannot be probed: {r.stderr.strip()[:200]}")
    return int(s["width"]), int(s["height"]), int(s["nb_read_frames"])


def frame_indices(n: int, fractions) -> list:
    return sorted({min(n - 1, max(0, int(round(f * (n - 1))))) for f in fractions}) if n > 0 else []


def _read_frames(path, indices, size):
    w, h = size
    sel = "+".join(f"eq(n\\,{i})" for i in indices)
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"select='{sel}'", "-vsync", "0",
                        "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], capture_output=True)
    buf, k = r.stdout, w * h * 3
    if r.returncode != 0 or len(buf) < k * len(indices):
        raise ValueError(f"{Path(path).name}: ffmpeg could not decode frames {indices}: "
                         f"{r.stderr.decode('utf-8', 'replace').strip()[:200]}")
    return {i: np.frombuffer(buf[j * k:(j + 1) * k], np.uint8).reshape(h, w, 3).copy() for j, i in enumerate(indices)}


def _samples(path, kind, t, frames=None):
    """[(frame index or None, BGR image)] of one media file: a still, or a take's frames at t["frames"]."""
    if kind != "clip":
        return [(None, _read_still(path))]
    w, h, n = _probe(path)
    idx = frame_indices(n, frames or t["frames"])
    got = _read_frames(path, idx, (w, h))
    return [(i, got[i]) for i in idx]


def _measure_key(media_sha, models, t, frames=None) -> str:
    meas = {k: v for k, v in sorted(t.items()) if k not in VERDICT_ONLY}
    return hashlib.sha256(json.dumps([media_sha, CODE_SHA256, models, meas, frames], sort_keys=True)
                          .encode()).hexdigest()


def _faces_of(path, kind, sha, backend, t, cache_dir, reuse, frames=None, used=None):
    """{"frames": [index or None], "faces": {str(index): [{"box", "landmarks", "score", "measures"}]}} of one media
    file, every detected face measured; cached by media sha256 + code + models + measuring thresholds."""
    models = dict(getattr(backend, "models", None) or {})
    key = _measure_key(sha, models, t, frames)
    cpath = Path(cache_dir) / f"{sha[:16]}-{key[:16]}.json" if cache_dir else None
    if cpath is not None and used is not None:
        used.add(cpath.name)
    if cpath and reuse and cpath.is_file():
        try:
            doc = json.loads(cpath.read_text(encoding="utf-8"))
            if doc.get("key") == key:
                return doc
        except (OSError, ValueError):
            pass
    out = {"key": key, "frames": [], "faces": {}}
    for idx, img in _samples(path, kind, t, frames):
        out["frames"].append(idx)
        found = []
        for f in sorted(backend.detect(img), key=lambda f: tuple(f["box"])):
            if float(f.get("score", 1.0)) < t["face_score"]:
                continue
            face = {"box": [_r(v) for v in f["box"]], "landmarks": [[_r(c) for c in p] for p in f["landmarks"]],
                    "score": _r(f.get("score", 1.0))}
            found.append({**face, "measures": measure(img, f, backend, t)})
        out["faces"][str(idx)] = found
    if cpath:
        cpath.parent.mkdir(parents=True, exist_ok=True)
        cpath.write_text(json.dumps(out) + "\n", encoding="utf-8")
    return out


def iou(a, b) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    inter = ix * iy
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


def _resolve(path, base):
    p = Path(path)
    return p if p.is_absolute() or base is None else Path(base) / p


# ------------------------------------------------------------------------------------------------ verdict
def _verdict(own, anchor_m, others, t):
    """(verdict, vs_anchor, vs_shots, reasons) of one judged shot against the anchor and its judged siblings."""
    vs_anchor = compare(own, anchor_m, t)
    vs_shots = {str(n): compare(own, m, t) for n, m in others}
    reasons, failed = [], False
    for m in VERDICT_MEASURES:
        if m not in vs_anchor["off"]:
            continue
        k = sum(m in c["off"] for c in vs_shots.values())
        n = len(vs_shots)
        if n == 0 or (n == 1 and k == 1) or (n > 1 and k * 2 > n):
            failed = True
            reasons.append(f"{m} off vs anchor and vs {k} of {n} other shot(s)" if n else f"{m} off vs anchor "
                           "(no other judged shot)")
        else:
            reasons.append(f"{m} vs anchor")
    for sn, c in vs_shots.items():
        for m in c["off"]:
            if m not in vs_anchor["off"]:
                reasons.append(f"{m} vs shot {sn}")
    return ("fail" if failed else "review" if reasons else "pass"), vs_anchor, vs_shots, reasons


def judge_scene(scene: str, shots: list, anchors: dict, backend, thresholds: dict = None, base=None,
                anchor_base=None, cache_dir=None, reuse=True, used=None) -> dict:
    """The earnalism.audiovisual-identity.v1 document of one scene. `shots`: [{"shot", "refs": [character], "media":
    [{"key", "kind", "path", "sha256", "frames"?}]}]; `anchors`: {character: {"path", "sha256", "face_box"}}. Media
    paths resolve against `base`, anchor paths against `anchor_base` (default `base`). `not_run` names why the gate
    could not run (then no character is judged)."""
    t = {**THRESHOLDS, **(thresholds or {})}
    models = dict(sorted((getattr(backend, "models", None) or {}).items()))
    abase = base if anchor_base is None else anchor_base
    doc = {"schema": SCHEMA, "scene": scene, "version": VERSION, "code_sha256": CODE_SHA256, "models": models,
           "thresholds": json.loads(json.dumps(t)), **calibrate.status("identity", t), "not_run": None,
           "characters": {}}
    chars = sorted({c for s in shots for c in s.get("refs") or []})
    anchor_rec, anchor_m = {}, {}
    for c in chars:   # every referenced character needs a readable, unchanged anchor with its face found
        a = anchors.get(c)
        if not isinstance(a, dict) or not a.get("path") or not a.get("sha256") or not a.get("face_box"):
            doc["not_run"] = f"character {c} has no anchor_file (path, sha256, face_box) in the world bible"
            return doc
        p = _resolve(a["path"], abase)
        if not p.is_file():
            doc["not_run"] = f"the anchor_file of {c} ({a['path']}) is missing"
            return doc
        if sha256_file(p) != a["sha256"]:
            doc["not_run"] = f"the anchor_file of {c} ({a['path']}) is not the recorded file (sha256 differs)"
            return doc
        try:
            fx = _faces_of(p, "still", a["sha256"], backend, t, cache_dir, reuse, used=used)
        except GATE_ERRORS as e:
            doc["not_run"] = f"the anchor of {c} cannot be read: {e}"
            return doc
        faces = fx["faces"]["None"]
        best = max(faces, key=lambda f: iou(f["box"], a["face_box"]), default=None)
        if best is None or iou(best["box"], a["face_box"]) < t["anchor_min_iou"]:
            doc["not_run"] = (f"no face found on the anchor of {c} inside face_box {list(a['face_box'])} (best IoU "
                              f"{iou(best['box'], a['face_box']) if best else 0:.2f} < {t['anchor_min_iou']})")
            return doc
        anchor_m[c] = best["measures"]
        anchor_rec[c] = {"path": a["path"], "sha256": a["sha256"], "face_box": list(a["face_box"]),
                         "face": [int(round(v)) for v in best["box"]], "landmarks": best["landmarks"],
                         "measures": _public(best["measures"])}
    per = {c: [] for c in chars}   # (shot, judged samples, media rows, reasons) per character
    for s in sorted(shots, key=lambda s: s["shot"]):
        refs = [c for c in s.get("refs") or [] if c in anchor_m]
        if not refs:
            continue
        media_rows, by_ref, reasons = [], {c: [] for c in refs}, {c: [] for c in refs}
        for m in s.get("media") or []:
            row = {"key": m.get("key"), "kind": m.get("kind"), "path": m.get("path"), "sha256": m.get("sha256"),
                   "frames": []}
            media_rows.append(row)
            p = _resolve(m["path"], base)
            if not p.is_file() or sha256_file(p) != m.get("sha256"):
                for c in refs:
                    reasons[c].append(f"{m.get('key')}: media {'changed' if p.is_file() else 'missing'}")
                continue
            try:
                fx = _faces_of(p, m.get("kind"), m["sha256"], backend, t, cache_dir, reuse, m.get("frames"), used)
            except GATE_ERRORS as e:
                for c in refs:
                    reasons[c].append(f"{m.get('key')}: {e}")
                continue
            row["frames"] = [i for i in fx["frames"] if i is not None]
            got = {c: [] for c in refs}
            for idx in fx["frames"]:
                faces = fx["faces"][str(idx)]
                pairs = sorted(((-(_cos(f["measures"].get("embedding"), anchor_m[c].get("embedding")) or 0.0), ri, fi)
                                for ri, c in enumerate(refs) for fi, f in enumerate(faces)))
                used_r, used_f = set(), set()
                for _, ri, fi in pairs:
                    if ri in used_r or fi in used_f:
                        continue
                    used_r.add(ri)
                    used_f.add(fi)
                    got[refs[ri]].append({"frame": idx, "media": m.get("key"), "box": faces[fi]["box"],
                                          "landmarks": faces[fi]["landmarks"], "measures": faces[fi]["measures"]})
            for c in refs:   # every medium on screen is measured, or the shot says which one was not
                if not got[c]:
                    reasons[c].append(f"no face found in {m.get('key')}")
                elif m.get("kind") == "clip" and len(got[c]) < t["min_frames"]:
                    reasons[c].append(f"fewer than {t['min_frames']} judged frames")
                else:
                    by_ref[c] += got[c]
        for c in refs:   # the shot as a whole: "no face found" when none of its media showed the character
            if not by_ref[c] and all(r.startswith("no face found in ") for r in reasons[c]):
                reasons[c].append("no face found")
            per[c].append((s["shot"], by_ref[c], media_rows, reasons[c]))
    for c in chars:
        judged = {n: _aggregate([x["measures"] for x in smp]) for n, smp, _, _ in per[c] if smp}
        rows = []
        for n, smp, media_rows, why in per[c]:
            entry = {"shot": n, "media": media_rows, "verdict": "review", "face": None, "landmarks": None, "sample": None,
                     "measures": None, "vs_anchor": None, "vs_shots": {}, "reasons": list(why)}
            if smp:
                mid = smp[len(smp) // 2]
                entry["face"] = [int(round(v)) for v in mid["box"]]
                entry["landmarks"] = mid["landmarks"]
                entry["sample"] = {"media": mid["media"], "frame": mid["frame"]}
                others = [(k, m) for k, m in judged.items() if k != n]
                v, va, vs, rs = _verdict(judged[n], anchor_m[c], others, t)
                entry.update(measures=_public(judged[n]), vs_anchor=va, vs_shots=vs, reasons=list(why) + rs,
                             verdict="review" if why and v == "pass" else v)
            rows.append(entry)
        doc["characters"][c] = {"anchor": anchor_rec[c], "shots": rows}
    return doc


# ------------------------------------------------------------------------------------------------ sheet
def sheet_row_height(tile=None) -> int:
    return int(tile or THRESHOLDS["sheet_tile"]) + SHEET_LABEL_H


def _tile(img, box, tile):
    crop = _crop(img, *box) if img is not None else np.zeros((0, 0, 3), np.uint8)
    out = np.full((tile, tile, 3), 40, np.uint8)
    if crop.size:
        h, w = crop.shape[:2]
        s = min(tile / w, tile / h)
        r = cv2.resize(crop, (max(1, int(w * s)), max(1, int(h * s))), interpolation=cv2.INTER_AREA if s < 1
                       else cv2.INTER_NEAREST)
        y0, x0 = (tile - r.shape[0]) // 2, (tile - r.shape[1]) // 2
        out[y0:y0 + r.shape[0], x0:x0 + r.shape[1]] = r
    return out


def _row(img, face, lines, colour, tile):
    if face is not None and img is not None:
        reg = regions(face)
        tiles = [_tile(img, reg[k], tile) for k in ("face", "ear_r", "ear_l", "torso")]
    else:
        tiles = [_tile(None, None, tile)] * 4
    row = np.full((tile + SHEET_LABEL_H, 4 * tile, 3), 255, np.uint8)
    row[:tile] = np.hstack(tiles)
    for k, text in enumerate(lines[:3]):
        cv2.putText(row, text[:110], (SHEET_BORDER + 4, tile + 17 + 16 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.42,
                    (0, 0, 0), 1, cv2.LINE_AA)
    cv2.rectangle(row, (0, 0), (row.shape[1] - 1, row.shape[0] - 1), colour, SHEET_BORDER * 2)
    return row


def _sample_image(m, frame, base):
    p = _resolve(m["path"], base)
    if m.get("kind") == "clip":
        w, h, _ = _probe(p)
        return _read_frames(p, [frame], (w, h))[frame]
    return _read_still(p)


def _fmt(d, keys):
    return ", ".join(f"{k} {d[k]:g}" for k in keys if isinstance(d.get(k), (int, float)) and not isinstance(d[k], bool))


def write_sheet(doc, char, out_path, base=None, anchor_base=None, tile=None) -> Path:
    """qc/identity/<scene>-<character>.jpg: the anchor's row, then each shot's: face, both ears, torso, numbers."""
    tile = int(tile or doc["thresholds"].get("sheet_tile") or THRESHOLDS["sheet_tile"])
    c = doc["characters"][char]
    a = c["anchor"]
    abase = base if anchor_base is None else anchor_base
    rows = [_row(_read_still(_resolve(a["path"], abase)), {"box": a["face"], "landmarks": a["landmarks"]},
                 [f"ANCHOR {char}: {Path(a['path']).name}",
                  _fmt(a["measures"], ("ear_gold", "torso_red", "bindi_area", "bindi_fill", "face_ratio"))],
                 COLOURS["anchor"], tile)]
    for s in c["shots"]:
        img = face = None
        if s.get("sample"):
            m = next(x for x in s["media"] if x["key"] == s["sample"]["media"])
            try:
                img = _sample_image(m, s["sample"]["frame"], base)
            except ValueError:
                img = None
            face = {"box": s["face"], "landmarks": s["landmarks"]}
        lines = [f"shot {s['shot']} {s['verdict'].upper()}: " + ("; ".join(s["reasons"]) or "consistent"),
                 _fmt(s["measures"] or {}, ("ear_gold", "torso_red", "bindi_area", "bindi_fill", "face_ratio")),
                 "vs anchor: " + _fmt(s["vs_anchor"] or {}, ("ear_ratio", "torso_red_delta", "identity_cos",
                                                             "torso_hue_dist", "face_ratio_delta"))]
        rows.append(_row(img, face, lines, COLOURS.get(s["verdict"], COLOURS["pass"]), tile))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return out_path


# ------------------------------------------------------------------------------------------------ gate
def gate(rec_root, scene, shots, anchors, out_dir, backend=None, reuse=True, thresholds=None,
         anchor_base=None) -> dict:
    """Judge one scene and write <out_dir>/<scene>.json and <out_dir>/<scene>-<character>.jpg. Returns the document
    plus "sheets" {character: path}; "not_run" names why the gate could not run (missing weights included)."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    t = {**THRESHOLDS, **(thresholds or {})}
    if backend is None:
        try:
            backend = BACKEND_FACTORY()
        except ModelsMissing as e:
            return {"schema": SCHEMA, "scene": scene, "not_run": str(e), "characters": {}, "sheets": {}}
    cache, used = out_dir / "cache" / scene, set()
    doc = judge_scene(scene, shots, anchors, backend, t, base=rec_root,
                      anchor_base=REPO if anchor_base is None else anchor_base, cache_dir=cache, reuse=reuse,
                      used=used)
    if not doc["not_run"] and cache.is_dir():   # the scene's cache holds only what this run measured or reused
        for f in cache.glob("*.json"):
            if f.name not in used:
                f.unlink()
    (out_dir / f"{scene}.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    sheets = {}
    if not doc["not_run"]:
        for c in doc["characters"]:
            sheets[c] = str(write_sheet(doc, c, out_dir / f"{scene}-{c}.jpg", base=rec_root,
                                        anchor_base=REPO if anchor_base is None else anchor_base))
    return {**doc, "sheets": sheets}
