"""Frame samples of a rendered glide or hosted clip for the still review (spec 3.4, On the cut): the first, middle
and last frame plus the motion-gate peaks, extracted as PNGs and turned into still-review rows bound to the camera."""
import hashlib
import subprocess
from pathlib import Path

from . import stillreview


def times(duration: float, peaks=(), fps: float = 24.0) -> list:
    """[0, duration/2, duration - 1/fps] + peaks, clamped to [0, duration - 1/fps], sorted, one per 1/fps."""
    step = 1.0 / fps
    top = max(0.0, float(duration) - step)
    raw = [0.0, float(duration) / 2, top] + [float(p) for p in peaks]
    out = []
    for t in sorted(min(max(t, 0.0), top) for t in raw):
        if not out or t - out[-1] >= step - 1e-9:
            out.append(t)
    return out


def extract(video, times: list, out_dir) -> list:
    """One PNG per time (`ffmpeg -ss t -i video -frames:v 1`): [{"t", "file", "sha256"}]. Raises RuntimeError when
    ffmpeg makes no frame."""
    video, out_dir = Path(video), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, t in enumerate(times):
        f = out_dir / f"{video.stem}-{i:02d}-{int(round(t * 1000)):06d}ms.png"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.4f}", "-i", str(video), "-frames:v", "1", str(f)],
                           capture_output=True, text=True)
        if r.returncode or not f.is_file():
            raise RuntimeError(f"no frame at {t:.3f}s of {video}: {r.stderr.strip()[:200]}")
        rows.append({"t": t, "file": str(f), "sha256": hashlib.sha256(f.read_bytes()).hexdigest()})
    return rows


def review_rows(samples, key, camera, source=None) -> list:
    """Rows for still-review (key, kind still|clip, path, sha256), each bound to the glide camera it was rendered with
    (camera_sha256).
    `source` = {"kind": "still"|"clip", "path", "sha256"} is the media the cut shows for shot `key` (the glide's still
    or the hosted clip: its face_media entry). With it there is ONE row for the source, recorded against its sha256 (so
    a defect is the one film-score reads for the cut), and `views` lists the sample PNGs the reviewer looks at
    ({t, file, sha256}). Without it, one row per sample, bound to the sample's own sha256 (it reaches no cut).
    A source has one review record, so record verdicts with `record`, never a bare stillreview.put per sample."""
    sha = stillreview.camera_sha(camera)
    views = [{"t": s["t"], "file": s["file"], "sha256": s["sha256"]} for s in samples]
    if not source:
        return [{"key": key, "kind": "clip", "path": v["file"], "sha256": v["sha256"], "views": [v],
                 "camera_sha256": sha} for v in views]
    kind = source.get("kind", "clip")
    if kind not in ("still", "clip"):
        raise ValueError(f"source kind {kind!r}: still or clip")
    return [{"key": key, "kind": kind, "path": source["path"], "sha256": source["sha256"], "views": views,
             "camera_sha256": sha}]


def record(review, row, verdict, defects, reviewer) -> dict:
    """Record one reviewer verdict on a row, merging with what the source already has: the worst verdict wins. A
    defect recorded on any sample stays on the source; a later clean verdict on another sample never erases it
    (stillreview.put replaces a record, so a bare put per sample would). Like stillreview.put, a "defect" verdict
    needs at least one defect and a "clean" verdict none. A render defect (kind in stillreview.RENDER_KINDS, i.e.
    motion) is bound to the row's camera and clears when the camera changes; any other kind (hands, identity ...) is a
    defect of the still's pixels and stays open."""
    if verdict not in stillreview.VERDICTS:
        raise ValueError(f"verdict {verdict!r}: clean or defect")
    if verdict == "defect" and not defects:
        raise ValueError(f"{row['key']}: a defect verdict names at least one defect")
    if verdict == "clean" and defects:
        raise ValueError(f"{row['key']}: a clean verdict has no defects")
    old = (review["records"].get(row["sha256"]) or {}).get("defects", [])
    new = [({"camera_sha256": row["camera_sha256"], **d} if d.get("kind") in stillreview.RENDER_KINDS else dict(d))
           for d in defects or []]
    checked = [stillreview.check_defect(d) for d in new]
    merged = list(old) + [d for d in checked if d not in old]
    return stillreview.put(review, row["sha256"], row["key"], row["kind"], "defect" if merged else "clean", merged,
                           reviewer)
