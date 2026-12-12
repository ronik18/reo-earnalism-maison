"""Move the media already tracked in git to the private R2 media store (owner, 12 Dec 2026: "Also move
the old media in git to R2"), folder by folder, resumably.

    cd skills/earnalism-audiovisual/software
    python3 scripts/migrate_tracked_media.py --scope production/audiovisual/bharat-crossroads \
        --exclude production/audiovisual/thakurda --log <file> [--untrack-list <file>] [--verify etag]

For every git-tracked media file under each --scope (eav.mediastore: MEDIA_EXT, never READ_FROM_GIT,
never an --exclude path), one folder at a time: upload it unless its sha256 key is already listed in R2,
verify the PUT, and record it in the folder's .media.json. A re-run after an interruption hashes the
files again and skips every key R2 already lists (nothing is uploaded twice). Each finished folder
appends one JSON line to --log. Nothing is deleted, untracked or committed: --untrack-list writes the
repository-relative paths whose manifest entry matches the file on disk (sha256), one per line, for
root's `git rm --cached --pathspec-from-file`.
"""
import argparse
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eav import mediastore, modal_requests  # noqa: E402


def tracked_media(repo, scope, exclude) -> list:
    specs = mediastore._rel_specs(repo, [scope])
    ex = [e.rstrip("/") for e in mediastore._rel_specs(repo, exclude)]
    return sorted(r for r in mediastore._git_z(repo, "ls-files", "-z", "--", *specs)
                  if mediastore.is_media(r) and not mediastore.read_from_git(r)
                  and not any(r == e or r.startswith(e + "/") for e in ex) and (repo / r).is_file())


def title_of(rel) -> str:
    parts = rel.split("/")
    return "/".join(parts[:3]) if parts[:2] == ["production", "audiovisual"] else "/".join(parts[:2])


_LOCK = threading.Lock()


def log_line(path, data):
    with _LOCK, open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(data, sort_keys=True) + "\n")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="migrate_tracked_media.py")
    p.add_argument("--repo", default=str(Path(__file__).resolve().parents[4]))
    p.add_argument("--scope", action="append", required=True, help="a folder under production/ (repeatable)")
    p.add_argument("--exclude", action="append", default=[], help="a path to leave out (repeatable)")
    p.add_argument("--log", required=True, help="the JSON-lines progress log (appended)")
    p.add_argument("--untrack-list", help="write the verified tracked paths here (one per line)")
    p.add_argument("--verify", choices=("readback", "etag"), default="readback")
    p.add_argument("--workers", type=int, default=4, help="folders uploaded at once (one manifest each)")
    args = p.parse_args(argv)
    repo = Path(args.repo).resolve()
    scopes = [repo / s for s in args.scope]
    for s in scopes:
        rel = s.relative_to(repo).as_posix()
        if not (rel == "production" or rel.startswith("production/")):
            p.error(f"{rel} is outside production/")
    bucket = mediastore.Bucket()
    t0 = time.time()
    log_line(args.log, {"event": "start", "scopes": args.scope, "exclude": args.exclude,
                        "verify": args.verify, "t": round(t0)})
    totals = {}
    for scope in scopes:
        rels = tracked_media(repo, scope, [repo / e for e in args.exclude])
        by_dir = {}
        for r in rels:
            by_dir.setdefault(str(Path(r).parent), []).append(r)
        failed = []

        def one(folder):
            return folder, mediastore.push(repo, by_dir[folder], bucket, verify=args.verify, log=None)
        with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
            futures = [pool.submit(one, f) for f in sorted(by_dir)]
            for i, fut in enumerate(as_completed(futures), 1):
                try:
                    folder, stats = fut.result()
                except (mediastore.MediaError, modal_requests.R2Error, OSError) as e:
                    failed.append(str(e))
                    log_line(args.log, {"event": "error", "error": str(e), "t": round(time.time())})
                    print(f"ERROR: {e} (rerun to resume)", flush=True)
                    continue
                with _LOCK:
                    t = totals.setdefault(title_of(folder), {"files": 0, "bytes": 0, "uploaded": 0,
                                                             "uploaded_bytes": 0, "present": 0})
                    for k in t:
                        t[k] += stats[k]
                log_line(args.log, {"event": "folder", "folder": folder, "n": i, "of": len(by_dir),
                                    **{k: stats[k] for k in ("files", "bytes", "uploaded", "uploaded_bytes",
                                                             "present")},
                                    "elapsed_s": round(time.time() - t0)})
                print(f"[{i}/{len(by_dir)}] {folder}: {stats['files']} file(s), {stats['uploaded']} uploaded "
                      f"({stats['uploaded_bytes'] / 1e6:.1f} MB), {stats['present']} already in R2", flush=True)
        if failed:
            log_line(args.log, {"event": "stopped", "failed": len(failed), "totals": totals,
                                "elapsed_s": round(time.time() - t0)})
            print(f"STOP: {len(failed)} folder(s) failed; rerun to resume", flush=True)
            return 2
    if args.untrack_list:
        verified = []
        for scope in scopes:
            for r in tracked_media(repo, scope, [repo / e for e in args.exclude]):
                entry = mediastore.read_manifest((repo / r).parent).get(Path(r).name)
                if entry and entry["sha256"] == mediastore.sha256_file(repo / r)[0] \
                        and bucket.has(entry["key"], entry["bytes"]):
                    verified.append(r)
        Path(args.untrack_list).write_text("".join(f"{r}\n" for r in verified), encoding="utf-8")
        print(f"untrack list: {len(verified)} path(s) in {args.untrack_list}")
    log_line(args.log, {"event": "done", "totals": totals, "elapsed_s": round(time.time() - t0)})
    print(json.dumps({"totals": totals, "elapsed_s": round(time.time() - t0)}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
