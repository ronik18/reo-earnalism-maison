"""Raw MV-3 frames (the film's own render of NASA maps) read from the stored batch tars, each checked against the batch
manifest's PNG sha256 before use."""
import hashlib
import json
import os
import tarfile
from functools import lru_cache

import cv2
import numpy as np

import look_v22c as L

DIR = L.MEDIA / "moving-mv3-second-host-batches"
_OPEN = {}


@lru_cache(maxsize=1)
def _index():
    out = {}
    for p in sorted(DIR.glob("mv-3-frames-*.tar")):
        with tarfile.open(p) as t:
            members = {m.name.split("/")[-1]: m for m in t.getmembers()}
            man = json.load(t.extractfile(members["MANIFEST.json"]))
        shas = {}
        for f in man["frames"]:
            name = next(v for v in f.values() if isinstance(v, str) and v.endswith(".png")).split("/")[-1] \
                if any(isinstance(v, str) and v.endswith(".png") for v in f.values()) else f"mv-3_{f['frame']:04d}.png"
            shas[name] = f["PNG_sha256"]
        for name, m in members.items():
            if name.endswith(".png"):
                out[int(name[5:9])] = (p, m.offset_data, m.size, shas.get(name))
    return out


@lru_cache(maxsize=4)
def raw(n):
    """MV-3 file n as 2560x1440 RGB float."""
    path, off, size, want = _index()[n]
    key = (os.getpid(), path)
    if key not in _OPEN:
        _OPEN[key] = open(path, "rb")
    f = _OPEN[key]
    f.seek(off)
    data = f.read(size)
    if want is None or hashlib.sha256(data).hexdigest() != want:
        raise SystemExit(f"REFUSED: MV-3 frame {n} does not match its batch manifest")
    L.USED.add(path)
    im = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def window(n, zoom, origin):
    """The accepted builds' window: the source padded with black to 3040x1710, the box at `origin` sized 3040/zoom wide
    shown at 1920x1080 (Lanczos)."""
    big = np.zeros((1710, 3040, 3), np.float32)
    big[135:135 + 1440, 240:240 + 2560] = raw(n)
    s = 1920.0 * zoom / 3040.0
    x0, y0 = origin
    bw, bh = 3040.0 / zoom, 1710.0 / zoom
    crop = Image.fromarray((big * 255 + 0.5).astype(np.uint8)).resize((1920, 1080), Image.LANCZOS,
                                                                     box=(x0, y0, x0 + bw, y0 + bh))
    return np.asarray(crop, np.float32) / 255.0


from PIL import Image  # noqa: E402
