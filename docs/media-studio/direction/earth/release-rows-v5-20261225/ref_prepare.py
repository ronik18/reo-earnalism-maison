#!/usr/bin/env python3
"""Lay out the reference comparisons of contract v14 on a final master. Run with python -B. Judges nothing.

    ref_prepare.py --master <final file> --pack <private references folder> --out <folder outside the repository>

Writes per row the decoded frames, a side-by-side with the reference (private: it stays under --out) and, for the
attribute rows R02 to R04, a record skeleton with no verdict. The reviewer fills verdict and evidence, then runs the
`eav ref-compare check` command printed here. Frame numbers are the shot starts of edl-v19-master.json; check them
against the revision 5 EDL before use."""
import argparse, hashlib, json, subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]
ET = ROOT / "production/audiovisual/earth-stops"
REF = {"R01": ("R01_blue_marble.jpg", "f2a88864c1e5ea6b", [6029, 11618, 12036, 12686]),
       "R02": ("R02_sunrise_atmosphere.jpg", "70c84755d7ffb1d6", [4930, 4967, 5004, 11299, 11379, 11457]),
       "R03": ("R03_sunset_limb.jpg", "b39d04f397514c23", [5005, 5049, 5092]),
       "R04": ("R04_global_clouds.jpg", "54384f0a532ef6e6", [6029, 6544, 7084, 11618, 12036, 12686]),
       "R05": ("R05_earth_at_night.jpg", "80d973b7ae73ca0c", [5356, 5585]),
       "R06": ("R06_day_night_composite.jpg", "36cd8c0c9f8608ef", [5290, 5333, 5535])}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    for n in ("--master", "--pack", "--out"):
        ap.add_argument(n, type=Path, required=True)
    a = ap.parse_args()
    out, master = a.out.resolve(), a.master.resolve(strict=True)
    if out.is_relative_to(ROOT):
        raise SystemExit("REFUSED: --out is inside the repository; reference pictures stay outside it")
    out.mkdir(parents=True, exist_ok=True)
    contract = json.loads((ET / "prove/contract-v14.json").read_text(encoding="utf-8"))
    req = {r["id"]: r for r in contract["requirements"]}
    msha, rel = sha(master), master.relative_to(ET).as_posix()
    for rid, (name, prefix, frames) in REF.items():
        ref = a.pack / name
        rsha = sha(ref)
        if not rsha.startswith(prefix):
            raise SystemExit(f"REFUSED: {rid}: the pack file is not the reference of the contract")
        d = out / rid
        d.mkdir(exist_ok=True)
        r = Image.open(ref).convert("RGB")
        for n in frames:
            f = d / f"frame-{n:05d}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{n / 24:.6f}", "-i", str(master), "-frames:v", "1", str(f)], check=True)
            im = Image.open(f).convert("RGB")
            s = r.resize((round(r.width * im.height / r.height), im.height), Image.LANCZOS)
            sheet = Image.new("RGB", (s.width + im.width + 24, im.height), (90, 90, 90))
            sheet.paste(s, (0, 0))
            sheet.paste(im, (s.width + 24, 0))
            sheet.save(d / f"side-by-side-{n:05d}.png")
        row = req[f"R-ref-{rid}"]
        if row.get("comparison") != "attributes":
            continue
        rec = {"requirement": row["id"], "reference": {"id": rid, "sha256": rsha}, "comparison": "attributes",
               "subject": [{"file": rel, "sha256": msha, "shots": "as named in the framing"}], "framing": row["framing"],
               "reviewer": {"role": "", "independent": None, "maker": None},
               "attributes": [{"name": x["name"], "verdict": "", "evidence": "", "cannot_assess_reason": ""} for x in row["attributes"]],
               "verdict": "", "at": ""}
        (out / f"{rid}.record.json").write_text(json.dumps(rec, indent=1) + "\n", encoding="utf-8")
        print(f"eav ref-compare --root {ET.relative_to(ROOT)} --contract {ET.relative_to(ROOT)}/prove/contract-v14.json check {out / (rid + '.record.json')}")
    print("frames and side-by-sides written; no verdict given")


if __name__ == "__main__":
    main()
