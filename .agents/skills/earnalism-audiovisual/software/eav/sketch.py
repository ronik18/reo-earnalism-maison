"""Sketch shots (owner decision 7 Dec 2026, "Sketch has to be a 3D real face sketch"; references/film-recipe.md "Sketch
shots"): a realistic pencil portrait of a real person DRAWN ON SCREEN, made LOCALLY by scripts/sketch_reveal.py --photo
from a rights-clear (CC0 or public-domain) photograph, labelled on screen "<NAME> / pencil illustration". Never an
invented face, never a photograph shown as one.

eav never draws, downloads or spends here: root makes the clip with sketch_reveal.py and writes a spec (`eav import-sketch
--spec sketch.json`, schema eav.sketch-clips/1). This module verifies one spec entry:

  rights  the photo's licence is CC0, CC0 1.0, Public domain or PDM; anything that needs an on-screen credit (CC BY ...)
          is refused (no attribution plumbing exists); every photo is listed in <root>/film/film-NN/sketch-rights.json
  label   "NAME|pencil illustration" (the label sketch_reveal.py draws into the clip; the plan's sketch.label)
  size    1280x720 (the encoder scales to film.CLIP_SCALE_W and crops only that overscan, as for a hosted clip)
  length  one clip covers its shot alone plus shotplan.CHAIN_MARGIN frames at the film rate, by its measured fps; never
          frozen, looped or slowed (the reveal already holds its last frame about 1.2 s): a longer shot is re-planned
  gates   none: the motion gate has no meaning for a drawing and the face and identity gates are for photographic
          faces; the adoption records "gates": "skipped: illustration"
"""
import json
import subprocess
from pathlib import Path

from . import film, hosted, shotplan
from .adopt import Refused
from .record import sha256_file

SPEC_SCHEMA = "eav.sketch-clips/1"
RIGHTS_SCHEMA = "eav.sketch-rights/1"
RIGHTS_FILE = "sketch-rights.json"   # <root>/film/film-NN/sketch-rights.json
SIZE = "1280x720"
MIN_FPS, MAX_FPS = hosted.MIN_FPS, hosted.MAX_FPS
# Licences that need no on-screen credit (owner decision: a CC0/public-domain photo is not credited). Compared casefolded.
LICENCES = ("CC0", "CC0 1.0", "Public domain", "PDM")
DECISION_KIND = "sketch"   # listed in scripts/decide.py
AUTHORITY = "owner decision 7 Dec 2026: 3D real face sketch from a rights-clear photograph"
GATES = "skipped: illustration"
ENTRY_FIELDS = ("shot", "person", "photo", "label", "seed", "file", "sha256")
PHOTO_FIELDS = ("title", "author", "source_url", "licence", "retrieved_at", "sha256")


def _hex64(v) -> bool:
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def licence_ok(text) -> bool:
    return isinstance(text, str) and text.strip().casefold() in {x.casefold() for x in LICENCES}


def vet_photo(photo, n) -> dict:
    """The source photograph's record (title, author, source_url, licence, retrieved_at, sha256), or Refused."""
    if not isinstance(photo, dict):
        raise Refused(f"shot {n}: photo must be an object with {', '.join(PHOTO_FIELDS)}")
    missing = [k for k in PHOTO_FIELDS if not isinstance(photo.get(k), str) or not photo[k].strip()]
    if missing:
        raise Refused(f"shot {n}: the photo record lacks {', '.join(missing)} (needs {', '.join(PHOTO_FIELDS)})")
    if not licence_ok(photo["licence"]):
        raise Refused(f"shot {n}: the photo's licence {photo['licence']!r} is not one of {', '.join(LICENCES)}; a licence "
                      "that needs an on-screen credit (CC BY and the like) is refused: no attribution is drawn")
    if not photo["source_url"].startswith("https://"):
        raise Refused(f"shot {n}: the photo's source_url must be an https:// page of the photograph")
    if not _hex64(photo["sha256"]):
        raise Refused(f"shot {n}: the photo's sha256 must be a lowercase hex sha256 of the source photo file")
    hosted.retrieved_utc(photo["retrieved_at"])
    return {k: photo[k].strip() for k in PHOTO_FIELDS}


def vet_entry(entry, base: Path, n: int, shot: dict, need_frames: int) -> dict:
    """Everything about one sketch clip that can be verified without the record: fields, photo rights, label, hash,
    size, fps and length. Returns {"path", "sha256", "receipt"} or raises Refused (nothing written)."""
    if not isinstance(entry, dict):
        raise Refused(f"clips entry for shot {n} is not an object")
    missing = [k for k in ENTRY_FIELDS if entry.get(k) in (None, "")]
    if missing:
        raise Refused(f"shot {n}: the clip entry lacks {', '.join(missing)} (needs {', '.join(ENTRY_FIELDS)})")
    photo = vet_photo(entry["photo"], n)
    plan = shot.get("sketch") or {}
    if not isinstance(entry["person"], str) or entry["person"].strip() != plan.get("person"):
        raise Refused(f"shot {n}: person {entry['person']!r} is not the approved plan's sketch person "
                      f"{plan.get('person')!r}")
    if not shotplan.sketch_label_ok(entry["label"]):
        raise Refused(f"shot {n}: label {entry['label']!r} must be \"NAME|{shotplan.SKETCH_LABEL_LINE}\": an illustration "
                      "is always labelled as one on screen")
    if entry["label"].strip() != plan.get("label"):
        raise Refused(f"shot {n}: label {entry['label']!r} is not the approved plan's sketch label {plan.get('label')!r}")
    seed = entry["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise Refused(f"shot {n}: seed must be a whole number, 0 or more, not {seed!r}")
    if not isinstance(entry["file"], str) or not entry["file"].strip() or not _hex64(entry["sha256"]):
        raise Refused(f"shot {n}: file must be a path and sha256 a lowercase hex sha256 of it")
    path = hosted.inside(base, entry["file"])
    if not path.is_file():
        raise Refused(f"shot {n}: clip file {path} does not exist")
    got = sha256_file(path)
    if got != entry["sha256"]:
        raise Refused(f"shot {n}: {path.name} has sha256 {got[:12]}... but the spec says {entry['sha256'][:12]}...; it is "
                      "not the clip the spec names")
    try:
        p = film.probe_clip(path)
    except (subprocess.CalledProcessError, OSError, KeyError, ValueError, IndexError) as e:
        raise Refused(f"shot {n}: {path.name} cannot be probed as a video ({e})") from None
    if f"{p['width']}x{p['height']}" != SIZE:
        raise Refused(f"shot {n}: {path.name} is {p['width']}x{p['height']}, not {SIZE} (sketch_reveal.py's size); other "
                      "sizes and aspect ratios are refused")
    if not MIN_FPS <= p["fps"] <= MAX_FPS:
        raise Refused(f"shot {n}: {path.name} runs at {p['fps']:g} fps, outside {MIN_FPS:g}-{MAX_FPS:g}")
    cover = film.frames_at_film_rate(p["frames"], p["fps"])
    if cover < need_frames + shotplan.CHAIN_MARGIN:
        raise Refused(f"shot {n} renders {need_frames} frames plus a {shotplan.CHAIN_MARGIN}-frame margin, but the clip plays "
                      f"{cover} at {film.SHOT_FPS} fps ({p['frames']} frames at {p['fps']:g} fps, {p['seconds']:.2f} s): a "
                      "sketch clip covers its shot alone and is never frozen, looped or slowed; re-plan the shot shorter "
                      "or draw a longer clip (sketch_reveal.py --seconds)")
    receipt = {"person": entry["person"].strip(), "label": entry["label"].strip(), "seed": seed, "photo": photo,
               "file": path.name, "sha256": got, "made_by": "scripts/sketch_reveal.py --photo (local, no network)",
               "source": {"size": SIZE, "frames": p["frames"], "fps": round(p["fps"], 4), "seconds": p["seconds"]},
               "film_frames_covered": cover, "needs_frames": need_frames + shotplan.CHAIN_MARGIN,
               "geometry": hosted.geometry(p["width"], p["height"]), "gates": GATES,
               "cost": {"cu": 0, "credits": 0, "usd": 0}}
    return {"path": path, "sha256": got, "receipt": receipt}


def rights_path(film_dir) -> Path:
    return Path(film_dir) / RIGHTS_FILE


def rights_rows(film_dir) -> list:
    """The photos listed in the film's sketch-rights.json ([] when there is none yet). A file that is not readable as
    eav.sketch-rights/1 is refused, never overwritten."""
    p = rights_path(film_dir)
    if not p.exists():
        return []
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(doc, dict) or doc.get("schema") != RIGHTS_SCHEMA or not isinstance(doc.get("photos"), list):
            raise ValueError(f"not an {RIGHTS_SCHEMA} document with a photos list")
        return doc["photos"]
    except (OSError, ValueError) as e:
        raise Refused(f"the sketch rights file {p} cannot be read ({e}); repair it before importing more sketches") from None


def rights_add(film_dir, rows: list) -> Path:
    """Add each photo row ({scene, shot, key, person, label, clip_sha256, adoption_job, title, author, source_url,
    licence, retrieved_at, sha256}) to sketch-rights.json, replacing an earlier row of the same clip key."""
    keys = {r["key"] for r in rows}
    photos = [r for r in rights_rows(film_dir) if r.get("key") not in keys] + rows
    p = rights_path(film_dir)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps({"schema": RIGHTS_SCHEMA, "note": "the source photographs of the film's sketch shots, "
                               "for the rights sign-off; each needs no on-screen credit (CC0 or public domain)",
                               "photos": photos}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)
    return p


def decision_row(sid, film_target, receipts: list) -> dict:
    """The decisions.jsonl row of one import (scripts/decide.py's shape): facts only and the owner decision's authority."""
    facts = {"clips": [{"key": r["key"], "person": r["person"], "label": r["label"], "clip_sha256": r["sha256"],
                        "photo": {k: r["photo"][k] for k in ("title", "author", "source_url", "licence", "sha256")}}
                       for r in receipts]}
    return {"at": hosted._now().isoformat(timespec="seconds"), "kind": DECISION_KIND, "scene": sid,
            "what": f"Imported {len(receipts)} sketch clip(s) ({', '.join(r['key'] for r in receipts)}) for {film_target}: "
                    "drawn locally by sketch_reveal.py --photo, 0 CU, 0 credits, US$0; gates skipped: illustration",
            "evidence": f"{RIGHTS_FILE}; " + json.dumps(facts, sort_keys=True, ensure_ascii=False),
            "authority": AUTHORITY}
