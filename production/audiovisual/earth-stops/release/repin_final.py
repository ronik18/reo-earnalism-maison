#!/usr/bin/env python3
"""The pending steps of the version 7 package, run on the built release master. No network, no upload.

    python3 -B production/audiovisual/earth-stops/release/repin_final.py STEP
    STEP: check | sha | chapters | thumbnail | all
    [--master FILE]   default: master-v22/media/private-master-v22.mp4
    [--dry-run DIR]   write under DIR and leave the records alone

Every step first refuses a file that is not the current release master: its sidecar must say release_master, name the
file's own sha256, the end sequence now pinned in master-v22/inputs/build-inputs.json, the current edit list and the
package's caption file. So a master left over from an earlier build is not pinned.
  sha        fills the master's file name and sha256 (upload sheet v4, metadata, web metadata)
  chapters   each chapter must start on its shot's first frame in the master's edit list; writes chapters-v5.json
  thumbnail  re-makes the three thumbnails and the poster from the master's frames (release/media/v7/)
It reviews nothing: look at the thumbnails. A pass here is not a publish verdict."""
import argparse, hashlib, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE = HERE.parent
BUILD = TITLE / "master-v22"
SHEET, FILM, WEB, PIN = "upload-sheet-v4.md", "metadata/youtube-film.json", "web/metadata.json", "final-pin-v7.json"
DESCRIPTION = "description-youtube-v11.md"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def dump(p, doc):
    Path(p).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def guard(master):
    """The sidecar of this exact release master, or exit."""
    side = master.with_suffix(".sidecar.json")
    if not side.is_file():
        raise SystemExit("REFUSED: no sidecar beside the master")
    s = load(side)
    want = load(BUILD / "inputs/build-inputs.json")["files"]["end_sequence"]["sha256"]
    bad = []
    if s.get("release_master") is not True:
        bad.append("the sidecar does not say this is a release master")
    if s["master"]["sha256"] != sha(master):
        bad.append("the file is not the one its sidecar names")
    if s["end_sequence"]["output"]["sha256"] != want:
        bad.append("built with another end sequence than build-inputs.json pins (a left-over master)")
    if s["edl"]["sha256"] != sha(BUILD / "edl" / s["edl"]["file"]):
        bad.append("the edit list on disk is not the one this master was built from")
    if s["captions"]["sha256"] != sha(HERE / "earth-stops.en.srt"):
        bad.append("the package's caption file is not the one muxed into the master")
    if bad:
        raise SystemExit("REFUSED: " + "; ".join(bad))
    return s


def fill(path, old, new):
    t = path.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"REFUSED: {path.name} does not hold {old}")
    path.write_text(t.replace(old, new), encoding="utf-8")


def pinned(out):
    p = out / PIN
    return load(p) if p.is_file() else {k: "PENDING_" + k for k in
                                        ("MASTER_FILE", "MASTER_SHA256", "THUMBNAIL_SHA256", "CHAPTER_CHECK")}


def record(out, **new):
    pin = pinned(out)
    for key, value in new.items():
        fill(out / SHEET, pin[key], value)
        pin[key] = value
    dump(out / PIN, pin)


def step_sha(master, side, out):
    digest = side["master"]["sha256"]
    name = master.relative_to(TITLE).as_posix() if master.is_relative_to(TITLE) else master.name
    record(out, MASTER_FILE=name, MASTER_SHA256=digest)
    film = load(out / FILM)
    film.update(file=name, master_sha256=digest)
    dump(out / FILM, film)
    web = load(out / WEB)
    web.update(master_sha256=digest, duration_seconds=round(side["master"]["frames"] / 24))
    dump(out / WEB, web)
    print("master sha256", digest)


def step_chapters(master, side, out):
    shots = {s["shot"]: s["start_frame"] for s in load(BUILD / "edl" / side["edl"]["file"])["shots"]}
    plan = load(HERE / "chapters-v2.json")["chapters"]
    text = "\n".join(f"{c['label']} {c['title']}" for c in plan)
    off = [c["title"] for c in plan if shots.get(c["first_shot"]) != round(c["start_s"] * 24)]
    if off:
        raise SystemExit(f"REFUSED: chapter(s) not on their shot's first frame: {off}; rebuild the chapter list")
    if text not in (HERE / DESCRIPTION).read_text(encoding="utf-8"):
        raise SystemExit("REFUSED: the description's chapter lines differ from chapters-v2.json")
    dump(out / "chapters-v5.json", {"schema": "earth-stops.chapters/1",
                                    "status": "checked against the master's edit list; not reviewed",
                                    "master_sha256": side["master"]["sha256"], "edl_sha256": side["edl"]["sha256"],
                                    "chapters": [{k: c[k] for k in ("index", "start_s", "label", "title", "first_shot")}
                                                 for c in plan], "youtube_text": text})
    record(out, CHAPTER_CHECK=f"passed on {side['master']['sha256'][:12]} (chapters-v5.json)")
    print(f"{len(plan)} chapters start on their shots")


def step_thumbnail(master, side, out):
    media = out / "media/v7"
    subprocess.run([sys.executable, "-B", str(HERE / "make_thumbnails.py"), "--master", str(master), "--out", str(media)],
                   check=True)
    digest = sha(media / "thumb-1-if-earth-stopped.jpg")
    record(out, THUMBNAIL_SHA256=digest)
    (out / "web").mkdir(exist_ok=True)
    shutil.copyfile(out / "media/web/poster.jpg", out / "web/poster.jpg")
    web = load(out / WEB)
    web["poster"]["sha256"] = sha(out / "web/poster.jpg")
    dump(out / WEB, web)
    print("thumbnail sha256", digest, "- look at release/media/v7/thumb-*.jpg against the film before upload")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("step", choices=("check", "sha", "chapters", "thumbnail", "all"))
    ap.add_argument("--master", type=Path, default=BUILD / "media/private-master-v22.mp4")
    ap.add_argument("--dry-run", type=Path)
    a = ap.parse_args()
    master = a.master.absolute()
    side = guard(master)
    if a.step == "check":
        print("release master accepted for pinning:", side["master"]["sha256"])
        return
    out = HERE
    if a.dry_run:
        out = a.dry_run.resolve()
        for r in (SHEET, FILM, WEB, PIN):
            (out / r).parent.mkdir(parents=True, exist_ok=True)
            if (HERE / r).is_file():
                shutil.copyfile(HERE / r, out / r)
    steps = {"sha": step_sha, "chapters": step_chapters, "thumbnail": step_thumbnail}
    for name in steps if a.step == "all" else [a.step]:
        steps[name](master, side, out)
    if a.step == "all" and not a.dry_run:
        sys.exit(subprocess.run([sys.executable, "-B", str(HERE / "check_package_v10.py")]).returncode)


if __name__ == "__main__":
    main()
