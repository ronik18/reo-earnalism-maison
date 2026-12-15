#!/usr/bin/env python3
"""Which anchor candidates can the identity gate use? Face found, frontal, ear and torso measures (the gate's own measure()).

usage: python3 anchor_check.py DIR_WITH_anchor-*--cN.png     (run `python3 -m eav.cli fetch-models` once)
An anchor with no detected face makes the whole identity gate `not_run`; list those so the owner's pick avoids them.
"""
import glob, sys, cv2
sys.path.insert(0, __file__.rsplit("/scripts/", 1)[0])
from eav import identitygate as g

b = g.BACKEND_FACTORY()
for f in sorted(glob.glob(sys.argv[1].rstrip("/") + "/anchor-*--c*.png")):
    img = cv2.imread(f)
    faces = b.detect(img)
    name = f.rsplit("/", 1)[1][:-4]
    if not faces:
        print(f"{name:28s} NO FACE (gate would be not_run)")
        continue
    fc = max(faces, key=lambda x: x["box"][2] * x["box"][3])
    m = g.measure(img, fc, b)
    print(f"{name:28s} faces={len(faces)} frontal={m['frontal']} ear={m['ear_gold']} torso_red={m['torso_red']}")
