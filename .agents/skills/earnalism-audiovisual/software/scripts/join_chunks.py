#!/usr/bin/env python3
"""Rejoin files that scripts/drive_chunks.py split into parts, and verify them.

usage: python3 join_chunks.py CHUNK_DIR OUT_DIR
CHUNK_DIR holds, for each big file, `<name>.parts.json` ({name, size, sha256, parts: [{file, size, sha256}]}) and its
`<name>.partNNN` files (fetched from Drive one by one, because the Drive connector refuses a download over 10 MB).
Writes OUT_DIR/<name> only when every part's size and sha256 and the whole file's size and sha256 match. Exit 1 on any mismatch
or missing part (nothing half-written is left behind). Compare the whole-file sha256 with the job's manifest.json as well:
`eav import` does that again.
"""
import hashlib, json, sys
from pathlib import Path


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def join(chunk_dir, out_dir):
    chunk_dir, out_dir = Path(chunk_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    problems, joined = [], []
    for meta_path in sorted(chunk_dir.glob("*.parts.json")):
        meta = json.loads(meta_path.read_text())
        name = meta["name"]
        if "/" in name or name.startswith("."):
            problems.append(f"{name}: unsafe file name")
            continue
        tmp = out_dir / (name + ".joining")
        ok = True
        with open(tmp, "wb") as out:
            for p in meta["parts"]:
                pf = chunk_dir / p["file"]
                if not pf.is_file() or pf.stat().st_size != p["size"] or sha(pf) != p["sha256"]:
                    problems.append(f"{name}: part {p['file']} missing or wrong")
                    ok = False
                    break
                out.write(pf.read_bytes())
        if ok and (tmp.stat().st_size != meta["size"] or sha(tmp) != meta["sha256"]):
            problems.append(f"{name}: joined file does not match the recorded size/sha256")
            ok = False
        if ok:
            tmp.replace(out_dir / name)
            joined.append(name)
        else:
            tmp.unlink(missing_ok=True)
    return joined, problems


if __name__ == "__main__":
    joined, problems = join(sys.argv[1], sys.argv[2])
    print(f"joined {len(joined)}: {', '.join(joined)}")
    for p in problems:
        print("PROBLEM", p)
    sys.exit(1 if problems else 0)
