"""Reference pipeline lane L3: motion-samples and schedule. cli.py calls register(add, commands)."""
import json
import subprocess
from pathlib import Path

from . import motionsample, schedule


def _motion_samples(args) -> int:
    video, out = Path(args.video), Path(args.out)
    if not video.is_file():
        print(f"STOP: video {video} does not exist")
        return 2
    from . import film
    peaks = [float(x) for x in args.peaks.split(",") if x.strip()] if args.peaks else []
    try:
        probe = film.probe_clip(video)
        samples = motionsample.extract(video, motionsample.times(probe["seconds"], peaks, probe["fps"] or 24.0), out)
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        print(f"STOP: cannot sample {video}: {e}")
        return 2
    camera = json.loads(args.camera) if args.camera else None
    result = {"schema": "eav.motion-samples/1", "video": str(video), "fps": probe["fps"], "samples": samples}
    if args.key:
        source = None
        if args.source_sha256:
            if not args.source_kind:
                print("STOP: --source-sha256 needs --source-kind still|clip (a glide's source is a still)")
                return 2
            source = {"kind": args.source_kind, "sha256": args.source_sha256, "path": args.source_path or str(video)}
        result["rows"] = motionsample.review_rows(samples, args.key, camera, source)
    (out / "samples.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


def _schedule(args) -> int:
    state = schedule.state_of(args.root)
    print(json.dumps({"state": state, "ready": schedule.ready(state, args.max_parallel)}, indent=2))
    return 0


def register(add, commands) -> None:
    for name, fn in (("motion-samples", _motion_samples), ("schedule", _schedule)):
        if commands.get(name, fn) is not fn:   # _parser() runs more than once per process: our own entry is fine
            raise ValueError(f"command {name} is already registered by another module")
    s = add("motion-samples", help="frame samples of a glide or hosted clip for still-review")
    s.add_argument("--video", required=True)
    s.add_argument("--peaks", help="comma-separated motion-gate peak times in seconds")
    s.add_argument("--out", required=True)
    s.add_argument("--key", help="shot key: also writes still-review rows")
    s.add_argument("--camera", help="the glide camera as JSON (binds camera_sha256)")
    s.add_argument("--source-sha256", help="sha256 of the media the cut shows for --key (its still or clip): rows are "
                                           "recorded against it, so a defect reaches the film-score gate")
    s.add_argument("--source-kind", choices=("still", "clip"), help="required with --source-sha256")
    s.add_argument("--source-path", help="the cut's path of that media (default: --video)")
    commands["motion-samples"] = _motion_samples
    s = add("schedule", help="print the ready job actions as JSON")
    s.add_argument("--max-parallel", type=int, default=8)
    commands["schedule"] = _schedule
