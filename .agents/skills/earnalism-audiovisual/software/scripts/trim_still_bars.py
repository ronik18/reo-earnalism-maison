#!/usr/bin/env python3
"""DEPRECATED: `film --shots` now trims these bands itself, on a copy (film.trim_still_bands), and a film rebuilds its
stills from the picks on every run, so a folder trimmed by this script is overwritten. Kept only to inspect a still folder.

Trim flat black letterbox bands (top/bottom) baked into generated stills, then cover-fit back to the full frame.

Image models sometimes paint a flat black band along the top and/or bottom edge (15-75 px of 768). A glide cannot
hide it, and the film's `black_bars` QC gate fails on it. This crops the band (plus a 2 px safety margin) and
scales the remainder to cover the original frame, centre-cropping the sides. Originals are copied (never
deleted) to `--backup` first; a still already trimmed is skipped, so reruns are safe.

    python3 trim_still_bars.py --stills <dir> --backup <dir> [--min 15] [--max-total 0.22] [--dry-run]

A still whose bands add up to more than `--max-total` of the height is reported and left alone (regenerate it).
Side bands are never trimmed: a dark painted wall is content, not letterboxing.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

MEAN_BLACK, MAX_BLACK, MARGIN = 6.0, 48, 2   # a band row: near-black on average, no bright speck


def band(gray, from_end: bool) -> int:
    rows = gray[::-1] if from_end else gray
    k = 0
    for r in rows:
        if r.mean() < MEAN_BLACK and r.max() <= MAX_BLACK:
            k += 1
        else:
            break
    return k


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", required=True)
    ap.add_argument("--backup", required=True)
    ap.add_argument("--min", type=int, default=15, help="smallest band (px) worth trimming")
    ap.add_argument("--max-total", type=float, default=0.22, help="skip a still whose bands exceed this height fraction")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    src, bak = Path(a.stills), Path(a.backup)
    done, skipped = [], []
    for p in sorted(src.glob("*.png")):
        img = Image.open(p).convert("RGB")
        g = np.asarray(img.convert("L"))
        h, w = g.shape
        t, b = band(g, False), band(g, True)
        if max(t, b) < a.min:
            continue
        if (t + b) / h > a.max_total:
            skipped.append({"still": p.name, "top": t, "bottom": b, "why": "bands too large; regenerate"})
            continue
        t2, b2 = (t + MARGIN if t else 0), (b + MARGIN if b else 0)
        done.append({"still": p.name, "top": t, "bottom": b})
        if a.dry_run:
            continue
        bak.mkdir(parents=True, exist_ok=True)
        if not (bak / p.name).exists():
            shutil.copy2(p, bak / p.name)
        crop = img.crop((0, t2, w, h - b2))
        s = h / crop.height
        big = crop.resize((round(w * s), h), Image.LANCZOS)
        x = (big.width - w) // 2
        tmp = p.with_name(p.name + ".tmp")
        big.crop((x, 0, x + w, h)).save(tmp, format="PNG")
        os.replace(tmp, p)   # a new file: a still may be a hard link to an imported candidate that must stay as imported
    print(json.dumps({"trimmed": done, "skipped": skipped}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
