"""Preflight: cheap, read-only checks to run before a long film render, a qc run or a pick.

It changes nothing and spends nothing. Three lessons of the Bengali pilot's run (references/lessons.md, "8 Dec 2026
efficiency pass") are guarded here:

* disk: a film re-render needs about 5 GB of scratch (the staged join); the 40-minute encode died or stopped on
  a full disk three times, and a stale scratch copy held 5.3 GB;
* stale picks: a pick or clip pick written after the cut was assembled makes `qc` report `not_run:faces`
  ("changed since the cut was assembled"); `film --shots` rebuilds the cut. The check compares file times,
  so it is a heuristic (a fresh git checkout resets them): it only ever warns;
* ungated stills: an imported stills folder whose images have no `<key>.gate.json` was never gated (every
  Modal stills job so far, see lessons.md), and `shot-score`, `pick` and `identity` then have nothing to read.

    python3 -m eav.preflight --root <title root> [--film N] [--need-gb 5] [--scratch DIR ...] [--strict-gates]

Exit 0: nothing to stop on (warnings may print); 1: a problem to fix first. Proposal (not wired): `cli.py`
could call `preflight.run` at the top of `film`, `qc` and `choose --apply`.
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

NEED_GB = 5.0           # a staged film join (STAGE_INPUTS in film.py) needs about this much scratch
SCRATCH_WARN_GB = 1.0   # a scratch copy over this is worth deleting before a render
_GATE_SKIP_SUFFIXES = ("--mask",)


def free_gb(path, usage=None) -> float:
    """Free space in GB (10^9 bytes) on the volume holding `path`."""
    return (usage or shutil.disk_usage)(str(path)).free / 1e9


def check_disk(path, need_gb: float = NEED_GB, usage=None) -> dict:
    free = free_gb(path, usage)
    ok = free >= need_gb
    msg = (f"disk: {free:.1f} GB free, {need_gb:g} GB needed" if ok else
           f"disk: only {free:.1f} GB free, a film re-render needs about {need_gb:g} GB "
           "(delete finished scratch copies and regenerable caches first; never history or imported media)")
    return {"ok": ok, "free_gb": round(free, 2), "need_gb": need_gb, "message": msg}


def dir_gb(path) -> float:
    """Size in GB of the files under `path` (hard links counted once)."""
    total, seen = 0, set()
    for d, _dirs, files in os.walk(path):
        for f in files:
            try:
                st = os.lstat(os.path.join(d, f))
            except OSError:
                continue
            key = (st.st_dev, st.st_ino)
            if key not in seen:
                seen.add(key)
                total += st.st_size
    return total / 1e9


def ungated_stills(stills_dir) -> dict:
    """{"folders": {job folder: [keys with no <key>.gate.json]}, "total": N, "images": M} over `stills_dir`
    (<title root>/stills). A key is an image `<key>.png` with no dot in its stem; face-gate side files
    (`.faces.png`, `.face.json`) and masks are not stills."""
    out, total, images = {}, 0, 0
    base = Path(stills_dir)
    if not base.is_dir():
        return {"folders": {}, "total": 0, "images": 0}
    for folder in sorted(p for p in base.iterdir() if p.is_dir()):
        keys = []
        for png in sorted(folder.glob("*.png")):
            stem = png.stem
            if "." in stem or stem.endswith(_GATE_SKIP_SUFFIXES):
                continue
            images += 1
            if not (folder / (stem + ".gate.json")).is_file():
                keys.append(stem)
        if keys:
            out[folder.name] = keys
            total += len(keys)
    return {"folders": out, "total": total, "images": images}


def newer_than_cut(root, film_n: int = 1) -> list:
    """Pick files written after the film's cut (`film/film-NN/film-NN.mp4`): [(path relative to root, hours
    after the cut)]. Empty when there is no cut yet. Heuristic on file times; only a warning."""
    root = Path(root)
    fdir = root / "film" / f"film-{film_n:02d}"
    cut = fdir / f"film-{film_n:02d}.mp4"
    if not cut.is_file():
        return []
    t_cut = cut.stat().st_mtime
    cands = list((root / "picks").glob("*.pick-*.json")) + [fdir / "clip-picks.json"]
    late = []
    for p in cands:
        if p.is_file() and p.stat().st_mtime > t_cut + 1:
            late.append((str(p.relative_to(root)), round((p.stat().st_mtime - t_cut) / 3600, 2)))
    return sorted(late)


def run(root, film_n: int = 1, need_gb: float = NEED_GB, scratch=(), strict_gates: bool = False,
        usage=None) -> dict:
    """{"ok": bool, "problems": [..], "warnings": [..], "disk": {..}}; ok is False on a full disk, and on
    ungated stills only with `strict_gates`."""
    root = Path(root)
    problems, warnings = [], []
    disk = check_disk(root, need_gb, usage)
    if not disk["ok"]:
        problems.append(disk["message"])
    for s in scratch:
        if Path(s).is_dir():
            g = dir_gb(s)
            if g > SCRATCH_WARN_GB:
                warnings.append(f"scratch: {s} holds {g:.1f} GB; delete finished scratch copies before a render")
    late = newer_than_cut(root, film_n)
    if late:
        warnings.append(f"stale cut? {len(late)} pick file(s) are newer than film-{film_n:02d}.mp4 (latest "
                        f"{late[-1][0]}, +{late[-1][1]} h): `qc` will report not_run:faces until `film --shots` "
                        "rebuilds the cut (file times: a heuristic)")
    ug = ungated_stills(root / "stills")
    if ug["total"]:
        names = ", ".join(f"{k} ({len(v)})" for k, v in list(ug["folders"].items())[:6])
        msg = (f"gates: {ug['total']} of {ug['images']} stills have no .gate.json ({names}"
               f"{', ...' if len(ug['folders']) > 6 else ''}); run the gates before shot-score, pick or identity")
        (problems if strict_gates else warnings).append(msg)
    return {"ok": not problems, "problems": problems, "warnings": warnings, "disk": disk}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="eav.preflight", description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True, help="title root (production/audiovisual/<slug>)")
    ap.add_argument("--film", type=int, default=1)
    ap.add_argument("--need-gb", type=float, default=NEED_GB)
    ap.add_argument("--scratch", action="append", default=[], help="a scratch directory to size (repeatable)")
    ap.add_argument("--strict-gates", action="store_true", help="ungated stills are a problem, not a warning")
    a = ap.parse_args(argv)
    r = run(a.root, a.film, a.need_gb, a.scratch, a.strict_gates)
    print(r["disk"]["message"])
    for w in r["warnings"]:
        print("warning:", w)
    for p in r["problems"]:
        print("PROBLEM:", p)
    print("preflight:", "ok" if r["ok"] else "stop, fix the problems above first")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
