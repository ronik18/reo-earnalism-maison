#!/usr/bin/env python3
"""Pack reference-sheet candidates for an independent FV-1 review, and open the answers afterwards.

  pack:    pack_fv1.py FOLDER OUT (--inputs-zip JOB_INPUTS.zip | --briefs SHEETS_IN.json [--style TEXT])
                       [--seed N] [--notes FILE ...] [--packet NAME]
  unseal:  pack_fv1.py --unseal OUT --answers ANSWERS.json --results RESULTS.json

FOLDER holds candidates named <subject>--c<N>.png. OUT must be absent or empty and outside any git work tree (the
pictures are private media).

pack writes two folders that must travel apart:

  OUT/to-reviewer/   everything the reviewer gets, and nothing else:
      pictures/<letter><n>.png   byte-identical copies under neutral names (subject letter and candidate order are
                                 shuffled with the seed; the brief a letter answers is stated, the candidate number,
                                 the generation seed and the maker's preference are not)
      manifest.json              neutral name, sha256, bytes, pixel size; the sha256 of the sealed mapping and of
                                 the sealed notes (a commitment: what was sealed cannot be changed after the verdict)
      INSTRUCTIONS.md            the briefs' requirements, word for word, and how to answer
      answers-template.json      the answer form
  OUT/sealed/        stays with the maker until the verdict is recorded:
      mapping.json               neutral name -> original file, subject, candidate, sha256; the seed; a nonce
      makers-notes/              the files given with --notes (measurements, rulings, earlier reviews, preferences)
      SEALED.txt                 what this folder is and when it may be opened

unseal checks the answers against the manifest and the sealed mapping (every picture answered, hashes equal, the
commitment holds, the reviewer's two attestations) and writes RESULTS.json in the form `still-review record --results`
reads (key = original file stem, sha256, verdict clean|defect, defects [{severity, kind, detail}]), plus
RESULTS.findings.json with one numbered finding per defect, each classed OPEN on a first review (FIXED, OPEN,
REGRESSED or UNTESTED on a retest, by the reviewer's own word). It records nothing in any title: recording the review
and freezing a sheet are the skill's commands, run by the integration owner.

Needs Python 3.10+ and Pillow.
"""
import argparse
import hashlib
import json
import random
import re
import secrets
import shutil
import string
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

SCHEMA = "sg.fv1-sheet-packet/1"
CAND = re.compile(r"^(?P<subject>.+)--c(?P<n>\d+)$")
SEVERITIES = ("high", "medium", "low")
VERDICTS = ("clean", "defect")
CLASSES = ("FIXED", "OPEN", "REGRESSED", "UNTESTED")
KINDS = ("identity", "costume", "hands", "fingers", "limbs", "legs", "gesture", "extra_figure", "floating_part",
         "hair_edge", "face_in_object", "lettering", "off_canon", "prop_object", "composition", "style", "ghosting",
         "blood_violence", "black_bands", "resemblance", "other")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def in_git_tree(path):
    p = Path(path).resolve()
    return any((q / ".git").exists() for q in (p, *p.parents))


def dump(obj):
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def briefs_from_zip(path):
    """{subject: {prompt, negative}} from a built job's inputs.zip (job.json): the words the model was given."""
    with zipfile.ZipFile(path) as z:
        job = json.loads(z.read("job.json"))
    out = {}
    for it in job.get("items") or []:
        base = it.get("base") or re.sub(r"--c\d+$", "", it.get("key", ""))
        if base and base not in out:
            out[base] = {"prompt": it.get("prompt") or it.get("subject") or "", "negative": it.get("negative") or ""}
    return out, {"source": "the built job's inputs (job.json)", "sha256": sha256(path)}


def briefs_from_spec(path, style):
    """{subject: {prompt, negative}} from a sheets-in file (anchors: name, state; plates: location, tod)."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for a in d.get("anchors") or []:
        out[f"anchor-{a['name']}-{a['state']}"] = {"prompt": a["prompt"] + (" " + style if style else ""),
                                                   "negative": a.get("negative", "")}
    for p in d.get("plates") or []:
        out[f"plate-{p['location']}-{p['tod']}"] = {"prompt": p["prompt"] + (" " + style if style else ""),
                                                    "negative": p.get("negative", "")}
    return out, {"source": "the sheets brief file", "sha256": sha256(path)}


INSTRUCTIONS_HEAD = """# Independent review of reference-sheet candidates ({packet})

You are asked to judge {n} pictures against the written briefs below. Each picture is a candidate for a reference
sheet: a drawing that later pictures of a film will be held to. The film is an animated telling of Oscar Wilde's
story "The Selfish Giant".

## Who may answer

Answer only if both are true, and say so in the answer form:

1. You did not make, prompt, pick or direct any of these pictures or their briefs.
2. You have not read the maker's notes, measurements, preferences, rulings or any earlier review of these pictures.

If either is not true, stop and say so. Say truthfully what you are (a person, or a named model) in the form.

## What you have

- `pictures/`: the candidates. A file name is a letter and a number. The letter is the brief the picture answers
  (below). The number means nothing: the order is shuffled.
- `manifest.json`: every picture's sha256, bytes and pixel size. Your answers quote the sha256, so they are bound
  to these exact bytes.
- `answers-template.json`: the form. Fill it and return it as `answers.json`.

You have not been given the maker's notes, any measurement table, or anyone's preference. Do not ask for them
before you answer.

## How to look

- Open every picture at full size ({size}). A contact sheet or a thumbnail is not enough for hands and faces.
- Judge each picture against its brief, line by line: what the brief asks to be shown, and what it says must not
  appear.
- Count. For every hand in a picture: one thumb and four fingers, each with its joints, none fused, none floating.
  Write the count you saw in `measurements`, per hand.
- Where a brief states a size relation, measure it on the picture in pixels and write the two lengths and their
  ratio in `measurements`.
- Then look across briefs: is it the same person from one sheet to the next (face, hair, skin, costume, colours)?
  Is the drawing style the same in every sheet? Write this in `across_briefs`.
- Say what you could not judge and why (`untested`). Something you could not see is never a pass.
- Resemblance: say if a figure looks copied from a known film, a known illustrator's character or a real person,
  and name what it resembles. If you cannot tell, write that in `untested`.

## How to answer

For each picture: `verdict` is `clean` (you found no defect) or `defect`. Each defect has:

- `severity`: `high` (the picture cannot serve as this brief's reference: a wrong or missing thing the brief
  states, an anatomy fault, a forbidden element, a wrong size relation), `medium` (usable as a reference only with
  the fault recorded and corrected downstream), `low` (cosmetic);
- `kind`: one of {kinds};
- `detail`: what and where in the picture, in a sentence;
- `requirement`: the words of the brief it breaks, quoted.

For each brief, `ranking` lists its pictures from best to worst as a reference, with one line of reason. Ranking is
separate from the verdict: a best picture can still carry a high defect.

The rule that follows your answers is fixed and is not yours to apply: a sheet may be frozen only if you find no
open high defect in it. You are not asked to approve anything, and your review is one step of several.

## The briefs

"""


def cmd_pack(a):
    folder, out = Path(a.folder).resolve(), Path(a.out).resolve()
    if not folder.is_dir():
        sys.exit(f"not a folder: {folder}")
    if out == folder or folder in out.parents:
        sys.exit("OUT must not be inside the candidates folder")
    if in_git_tree(out if out.exists() else out.parent):
        sys.exit("OUT is inside a git work tree: a review packet holds private media and stays outside the repository")
    if out.exists() and any(out.iterdir()):
        sys.exit(f"OUT exists and is not empty: {out}")
    if a.inputs_zip:
        briefs, brief_src = briefs_from_zip(a.inputs_zip)
    elif a.briefs:
        briefs, brief_src = briefs_from_spec(a.briefs, a.style)
    else:
        sys.exit("pass --inputs-zip <the job's inputs.zip> or --briefs <sheets-in.json>")
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() == ".png" and CAND.match(p.stem))
    if not files:
        sys.exit(f"no <subject>--c<N>.png in {folder}")
    groups = {}
    for p in files:
        m = CAND.match(p.stem)
        groups.setdefault(m["subject"], []).append((int(m["n"]), p))
    missing = sorted(s for s in groups if s not in briefs)
    if missing:
        sys.exit("no brief for: " + ", ".join(missing) + " (a picture without its brief cannot be reviewed)")
    unpictured = sorted(s for s in briefs if s not in groups)
    sizes = set()
    for p in files:
        with Image.open(p) as im:
            sizes.add(f"{im.width}x{im.height}")
            if getattr(im, "text", None):
                sys.exit(f"{p.name} carries PNG text chunks ({', '.join(sorted(im.text))}): they may name the prompt or "
                         "the seed. The copy must stay byte-identical, so this packet is not written; decide first.")
    seed = a.seed if a.seed is not None else secrets.randbelow(2 ** 31)
    rng = random.Random(seed)
    subjects = sorted(groups)
    rng.shuffle(subjects)
    letters = list(string.ascii_uppercase)
    if len(subjects) > len(letters):
        sys.exit("more than 26 subjects: split the packet")
    rev, sealed = out / "to-reviewer", out / "sealed"
    (rev / "pictures").mkdir(parents=True)
    (sealed / "makers-notes").mkdir(parents=True)
    mapping, manifest_items, brief_rows = [], [], []
    for letter, subject in zip(letters, subjects):
        cands = sorted(groups[subject])
        rng.shuffle(cands)
        names = []
        for i, (n, p) in enumerate(cands, 1):
            neutral = f"{letter}{i}"
            dst = rev / "pictures" / f"{neutral}.png"
            shutil.copyfile(p, dst)                       # bytes only: no times, no names
            h = sha256(dst)
            if h != sha256(p):
                sys.exit(f"copy of {p.name} differs from its source")
            with Image.open(dst) as im:
                size = [im.width, im.height]
            manifest_items.append({"name": neutral, "file": f"pictures/{neutral}.png", "brief": letter, "sha256": h,
                                   "bytes": dst.stat().st_size, "size": size})
            mapping.append({"name": neutral, "brief": letter, "subject": subject, "candidate": n, "key": p.stem,
                            "source_file": p.name, "sha256": h})
            names.append(neutral)
        brief_rows.append((letter, subject, names))
    notes = []
    for f in a.notes or []:
        src = Path(f)
        if not src.is_file():
            sys.exit(f"--notes {f}: not a file")
        dst = sealed / "makers-notes" / src.name
        if dst.exists():
            sys.exit(f"--notes: two files named {src.name}")
        shutil.copyfile(src, dst)
        notes.append({"file": src.name, "sha256": sha256(dst), "bytes": dst.stat().st_size})
    at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    packet = a.packet or f"sheets-{at[:10].replace('-', '')}"
    mapping_doc = {"schema": SCHEMA, "part": "sealed mapping", "packet": packet, "at_utc": at, "seed": seed,
                   "nonce": secrets.token_hex(16), "source_folder_name": folder.name, "items": mapping}
    mapping_text = dump(mapping_doc)
    (sealed / "mapping.json").write_text(mapping_text, encoding="utf-8")
    notes_text = dump({"schema": SCHEMA, "part": "sealed notes list", "packet": packet,
                       "nonce": secrets.token_hex(16), "files": notes})
    (sealed / "notes.json").write_text(notes_text, encoding="utf-8")
    (sealed / "SEALED.txt").write_text(
        f"Packet {packet}. This folder is the maker's side. It holds the mapping from the neutral picture names to the\n"
        "original files, and the maker's notes. It is not given to the reviewer, in whole or in part, before the\n"
        "reviewer's answers are returned and unsealed (pack_fv1.py --unseal). The reviewer's manifest carries the\n"
        "sha256 of mapping.json and notes.json, so a change made here after the packet left shows at unsealing.\n",
        encoding="utf-8")
    kinds = ", ".join(f"`{k}`" for k in KINDS)
    md = [INSTRUCTIONS_HEAD.format(packet=packet, n=len(manifest_items), size=" or ".join(sorted(sizes)) + " pixels",
                                   kinds=kinds)]
    for letter, subject, names in brief_rows:
        b = briefs[subject]
        kind = "a place with no figure in it" if subject.startswith("plate-") else "a character or a part of one"
        md += [f"### Brief {letter} ({kind}): pictures {', '.join(names)}", "",
               "The picture must show, in the brief's own words:", "", "> " + b["prompt"].strip(), ""]
        if b["negative"].strip():
            md += ["It must not show any of:", "", "> " + b["negative"].strip(), ""]
    (rev / "INSTRUCTIONS.md").write_text("\n".join(md), encoding="utf-8")
    template = {"schema": SCHEMA, "part": "answers", "packet": packet,
                "reviewer": {"who_or_what": "", "kind": "person | model", "made_or_directed_any_of_these": None,
                             "read_makers_notes_or_earlier_reviews": None, "date_utc": "",
                             "how_viewed": "full size on what screen, or which model with which inputs"},
                "pictures": [{"name": m["name"], "sha256": m["sha256"], "verdict": "",
                              "defects": [], "untested": [], "measurements": {}} for m in manifest_items],
                "briefs": [{"brief": letter, "ranking": [], "reasons": ""} for letter, _, _ in brief_rows],
                "across_briefs": {"same_person_from_sheet_to_sheet": "", "same_drawing_style": "", "defects": []},
                "defect_form": {"severity": "high | medium | low", "kind": "one of the kinds in INSTRUCTIONS.md",
                                "detail": "", "requirement": ""}}
    (rev / "answers-template.json").write_text(dump(template), encoding="utf-8")
    manifest = {"schema": SCHEMA, "part": "reviewer manifest", "packet": packet, "at_utc": at,
                "pictures": manifest_items, "briefs": [{"brief": l, "pictures": n} for l, _, n in brief_rows],
                "brief_text": brief_src,
                "instructions_sha256": sha256(rev / "INSTRUCTIONS.md"),
                "answers_template_sha256": sha256(rev / "answers-template.json"),
                "sealed": {"mapping_sha256": sha256_text(mapping_text), "notes_sha256": sha256_text(notes_text),
                           "what": "held by the maker; opened only after the answers are returned"}}
    (rev / "manifest.json").write_text(dump(manifest), encoding="utf-8")
    leak = [s for s in subjects if s in (rev / "INSTRUCTIONS.md").read_text(encoding="utf-8")]
    print(f"pack_fv1: packet {packet}: {len(manifest_items)} picture(s) of {len(subjects)} brief(s).")
    print(f"  to the reviewer (all of it, nothing else): {rev}")
    print("    pictures/*.png, manifest.json, INSTRUCTIONS.md, answers-template.json")
    print(f"  sealed, stays with the maker until the answers are unsealed: {sealed}")
    print(f"    mapping.json, notes.json, makers-notes/ ({len(notes)} file(s)), SEALED.txt")
    print(f"  reviewer manifest sha256 {sha256(rev / 'manifest.json')}")
    if unpictured:
        print("  briefs with no picture in the folder (not in the packet): " + ", ".join(unpictured))
    if leak:
        print("  NOTE: a subject's own name occurs in the instruction text (inside a brief's words): " + ", ".join(leak))
    return 0


def cmd_unseal(a):
    out = Path(a.unseal).resolve()
    rev, sealed = out / "to-reviewer", out / "sealed"
    manifest = json.loads((rev / "manifest.json").read_text(encoding="utf-8"))
    mapping_text = (sealed / "mapping.json").read_text(encoding="utf-8")
    notes_text = (sealed / "notes.json").read_text(encoding="utf-8")
    stops = []
    if sha256_text(mapping_text) != manifest["sealed"]["mapping_sha256"]:
        stops.append("sealed/mapping.json is not the file the reviewer's manifest committed to")
    if sha256_text(notes_text) != manifest["sealed"]["notes_sha256"]:
        stops.append("sealed/notes.json is not the file the reviewer's manifest committed to")
    mapping = {m["name"]: m for m in json.loads(mapping_text)["items"]}
    by_name = {m["name"]: m for m in manifest["pictures"]}
    for name, m in by_name.items():
        p = rev / m["file"]
        if not p.is_file() or sha256(p) != m["sha256"]:
            stops.append(f"picture {name} is missing or changed since the packet was written")
    answers = json.loads(Path(a.answers).read_text(encoding="utf-8"))
    if answers.get("packet") != manifest["packet"]:
        stops.append(f"the answers are for packet {answers.get('packet')!r}, this is {manifest['packet']!r}")
    who = answers.get("reviewer") or {}
    if not str(who.get("who_or_what") or "").strip() or who.get("kind") not in ("person", "model"):
        stops.append("the reviewer is not named, or `kind` is not person or model")
    if who.get("made_or_directed_any_of_these") is not False:
        stops.append("the reviewer did not state that they made or directed none of these (must be false)")
    if who.get("read_makers_notes_or_earlier_reviews") is not False:
        stops.append("the reviewer did not state that they read no maker's notes or earlier reviews (must be false)")
    seen, results, findings = set(), [], []
    for row in answers.get("pictures") or []:
        name = row.get("name")
        if name not in by_name:
            stops.append(f"answer for {name!r}: no such picture in the packet")
            continue
        if name in seen:
            stops.append(f"two answers for {name}")
        seen.add(name)
        if row.get("sha256") != by_name[name]["sha256"]:
            stops.append(f"answer for {name}: sha256 is not the picture's")
        verdict, defects = row.get("verdict"), row.get("defects") or []
        if verdict not in VERDICTS:
            stops.append(f"answer for {name}: verdict {verdict!r} is not clean or defect")
        if verdict == "clean" and defects:
            stops.append(f"answer for {name}: clean, but {len(defects)} defect(s) listed")
        if verdict == "defect" and not defects:
            stops.append(f"answer for {name}: defect, but none described")
        m, clean_defects = mapping.get(name, {}), []
        for i, d in enumerate(defects, 1):
            if d.get("severity") not in SEVERITIES or not str(d.get("detail") or "").strip():
                stops.append(f"answer for {name}, defect {i}: needs severity high|medium|low and a detail")
                continue
            cls = d.get("class", "OPEN")
            if cls not in CLASSES:
                stops.append(f"answer for {name}, defect {i}: class {cls!r} is not one of {', '.join(CLASSES)}")
            kind = d.get("kind") or "other"
            clean_defects.append({"severity": d["severity"], "kind": kind, "detail": d["detail"]})
            findings.append({"id": f"{manifest['packet']}-{name}-{i:02d}", "class": cls, "severity": d["severity"],
                             "kind": kind, "detail": d["detail"], "requirement": d.get("requirement"),
                             "picture": name, "key": m.get("key"), "sha256": by_name[name]["sha256"]})
        for i, u in enumerate(row.get("untested") or [], 1):
            findings.append({"id": f"{manifest['packet']}-{name}-U{i:02d}", "class": "UNTESTED", "severity": None,
                             "kind": "untested", "detail": u if isinstance(u, str) else json.dumps(u),
                             "requirement": None, "picture": name, "key": m.get("key"),
                             "sha256": by_name[name]["sha256"]})
        results.append({"key": m.get("key"), "sha256": by_name[name]["sha256"], "verdict": verdict,
                        "defects": clean_defects})
    for name in sorted(set(by_name) - seen):
        stops.append(f"no answer for picture {name}")
    if stops:
        print("pack_fv1 --unseal: NOT opened. Nothing was written.")
        for s in stops:
            print("  - " + s)
        return 2
    res_path = Path(a.results).resolve()
    if in_git_tree(res_path.parent):
        print("pack_fv1 --unseal: note: the results file is inside a git work tree; it names files and hashes only.")
    res_path.write_text(dump(results), encoding="utf-8")
    per = {}
    for r in results:
        high = sum(1 for d in r["defects"] if d["severity"] == "high")
        untested = sum(1 for f in findings if f["key"] == r["key"] and f["class"] == "UNTESTED")
        per[r["key"]] = {"sha256": r["sha256"], "verdict": r["verdict"], "open_high": high,
                         "open_medium": sum(1 for d in r["defects"] if d["severity"] == "medium"),
                         "open_low": sum(1 for d in r["defects"] if d["severity"] == "low"), "untested": untested,
                         "no_open_high_defect": high == 0}
    doc = {"schema": SCHEMA, "part": "unsealed findings", "packet": manifest["packet"],
           "at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "reviewer": who, "answers_sha256": sha256(a.answers),
           "reviewer_manifest_sha256": sha256(rev / "manifest.json"),
           "instructions_sha256": manifest["instructions_sha256"],
           "per_candidate": per, "findings": findings,
           "briefs": [{"brief": b.get("brief"),
                       "ranking_keys": [mapping[n]["key"] for n in b.get("ranking") or [] if n in mapping],
                       "reasons": b.get("reasons")} for b in answers.get("briefs") or []],
           "across_briefs": answers.get("across_briefs"),
           "standing": "an independent reviewer's findings on these exact bytes. Not a freeze, not an acceptance of "
                       "any film, not a rights or likeness clearance. UNTESTED is not a pass."}
    fpath = res_path.with_suffix(".findings.json")
    fpath.write_text(dump(doc), encoding="utf-8")
    ok = sum(1 for v in per.values() if v["no_open_high_defect"])
    print(f"pack_fv1 --unseal: {len(results)} answer(s) by {who['who_or_what']} ({who['kind']}); "
          f"{ok} candidate(s) with no open high defect; {len(findings)} finding(s). Wrote {res_path.name} and {fpath.name}.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("folder", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--inputs-zip", help="the built job's inputs.zip: the exact words each picture was made from")
    ap.add_argument("--briefs", help="a sheets-in JSON, when the job's inputs.zip is not at hand")
    ap.add_argument("--style", default="", help="with --briefs: the style sentence the builder appends to every brief")
    ap.add_argument("--seed", type=int, help="shuffle seed (default: drawn at random; recorded in the sealed mapping)")
    ap.add_argument("--notes", nargs="*", help="maker's notes to seal beside the mapping")
    ap.add_argument("--packet", help="packet name used in finding ids")
    ap.add_argument("--unseal", metavar="OUT", help="open a returned packet")
    ap.add_argument("--answers")
    ap.add_argument("--results")
    a = ap.parse_args(argv)
    if a.unseal:
        if not (a.answers and a.results):
            sys.exit("--unseal needs --answers <answers.json> and --results <results.json>")
        return cmd_unseal(a)
    if not (a.folder and a.out):
        sys.exit("pack needs FOLDER and OUT")
    return cmd_pack(a)


if __name__ == "__main__":
    sys.exit(main())
