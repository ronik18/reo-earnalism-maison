#!/usr/bin/env python3
"""Pin the release records to the final master. No network, no upload.

    python3 -B production/audiovisual/earth-stops/release/repin_final.py --master <the final file>
        [--no-cloud-estimate]   only if the build's inputs show no estimated cloud map is used
        [--dry-run DIR]         write everything under DIR and leave the records alone

It hashes the master, fills the placeholders of description v9, upload sheet v3, metadata/youtube-film.json and
web/metadata.json, copies the captions, re-makes the thumbnails and poster from the master's frames, and runs
check_package_v9. It reviews nothing: look at the thumbnails, and a PASS here is not a publish verdict.
Run it again after a rebuild: it replaces what it pinned last (release/final-pin.json)."""
import argparse, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = HERE.parent
RECORDS = ["description-youtube-v9.md", "upload-sheet-v3.md", "metadata/youtube-film.json", "web/metadata.json"]
CLOUD = [(", one estimated", ""), (" Modified cloud-cover estimate by Earnalism.", "")]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def dump(path, doc):
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--master", type=Path, required=True)
    ap.add_argument("--captions", type=Path, default=TITLE / "captions/earth-stops-v7.6.en.srt")
    ap.add_argument("--no-cloud-estimate", action="store_true")
    ap.add_argument("--dry-run", type=Path)
    a = ap.parse_args()
    master = a.master.resolve(strict=True)
    out = HERE
    if a.dry_run:
        out = a.dry_run.resolve()
        for r in RECORDS:
            (out / r).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(HERE / r, out / r)
    pin_path = out / "final-pin.json"
    old = json.loads(pin_path.read_text()) if pin_path.is_file() else {
        k: k for k in ("FINAL_MASTER_SHA256", "FINAL_MASTER_FILE", "FINAL_DESCRIPTION_SHA256", "FINAL_THUMBNAIL_SHA256")}
    new = dict(old)
    new["FINAL_MASTER_SHA256"] = sha(master)
    new["FINAL_MASTER_FILE"] = (master.relative_to(TITLE).as_posix() if master.is_relative_to(TITLE) else master.name)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(master)],
                           capture_output=True, text=True, check=True)
    seconds = round(float(probe.stdout))

    def fill(rel, key):
        p = out / rel
        t = p.read_text(encoding="utf-8")
        if old[key] not in t:
            raise SystemExit(f"REFUSED: {rel} does not hold {old[key]}")
        p.write_text(t.replace(old[key], new[key]), encoding="utf-8")

    desc = out / RECORDS[0]
    if a.no_cloud_estimate:
        t = desc.read_text(encoding="utf-8")
        for was, now in CLOUD:
            t = t.replace(was, now)
        desc.write_text(t, encoding="utf-8")
    fill(RECORDS[0], "FINAL_MASTER_SHA256")
    srt = out / "earth-stops.en.srt"
    shutil.copyfile(a.captions, srt)

    thumbs = out / "media"
    subprocess.run([sys.executable, "-B", str(HERE / "make_thumbnails.py"), "--master", str(master), "--out", str(thumbs)], check=True)
    new["FINAL_THUMBNAIL_SHA256"] = sha(thumbs / "thumb-1-if-earth-stopped.jpg")
    new["FINAL_DESCRIPTION_SHA256"] = sha(desc)

    for key in ("FINAL_MASTER_FILE", "FINAL_MASTER_SHA256", "FINAL_DESCRIPTION_SHA256", "FINAL_THUMBNAIL_SHA256"):
        fill(RECORDS[1], key)
    text = desc.read_text(encoding="utf-8")
    paste = re.findall(r"PASTE-BEGIN[^\n]*\n(.*?)\n[^\n]*PASTE-END", text, re.S)[0].strip("\n")
    film = json.loads((out / RECORDS[2]).read_text(encoding="utf-8"))
    film.update(master_sha256=new["FINAL_MASTER_SHA256"], file=new["FINAL_MASTER_FILE"], description=paste)
    film["captions"]["sha256"] = sha(srt)
    dump(out / RECORDS[2], film)
    web = json.loads((out / RECORDS[3]).read_text(encoding="utf-8"))
    web.update(master_sha256=new["FINAL_MASTER_SHA256"], duration_seconds=seconds)
    web["poster"]["sha256"] = sha(out / "web/poster.jpg")
    dump(out / RECORDS[3], web)
    dump(pin_path, new)
    print(json.dumps({"master_sha256": new["FINAL_MASTER_SHA256"], "duration_seconds": seconds,
                      "description_sha256": new["FINAL_DESCRIPTION_SHA256"], "written_under": "dry run" if a.dry_run else "release/"}))
    if not a.dry_run:
        r = subprocess.run([sys.executable, "-B", str(HERE / "check_package_v9.py")])
        sys.exit(r.returncode)


if __name__ == "__main__":
    main()
