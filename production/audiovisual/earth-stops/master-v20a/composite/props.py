"""V20a (review v4, W03 / D03, shots 6 and 9): the bus, car, boulder, block and figure read as toys beside the globes.  The same
lit models (shapes, canvases, positions, motion unchanged) are graded at the render source into one restrained dusk style that
matches the landscape: cool desaturated body colour from the model's own light and shade, a gentle key from the left, a warm rim on
the sunward edges, and a longer soft cast shadow to the right.  Maker's state: nothing here accepts a picture."""
import numpy as np
from PIL import Image, ImageFilter

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _c(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255.0


def _shift(a, dx, dy):
    out = np.zeros_like(a)
    h, w = a.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = a[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def _blur(a, r):
    return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),
                      np.float32) / 255.0


def grade(layer, keep=0.16):
    rgb, al = layer[..., :3], layer[..., 3]
    lum = rgb @ LUMA
    rows = np.where(al.max(axis=1) > 0.5)[0]
    cols = np.where(al.max(axis=0) > 0.5)[0]
    if not len(rows):
        return layer
    y0, y1, x0, x1 = rows[0], rows[-1], cols[0], cols[-1]
    yy, xx = np.mgrid[0:al.shape[0], 0:al.shape[1]].astype(np.float32)
    v = np.clip((yy - y0) / max(y1 - y0, 1), 0, 1)
    u = np.clip((xx - x0) / max(x1 - x0, 1), 0, 1)
    t = np.clip((lum - 0.08) / 0.78, 0, 1) ** 1.12                     # the model's own shading, slightly deepened
    lo, mid, hi = _c("#131A26"), _c("#4C5A70"), _c("#B9C4D4")
    body = np.where(t[..., None] < 0.55, lo + (mid - lo) * (t / 0.55)[..., None], mid + (hi - mid) * ((t - 0.55) / 0.45)[..., None])
    body = body * (1 - keep) + rgb * keep                              # a trace of the model's colour
    key = (1.10 - 0.34 * u) * (1.06 - 0.30 * v ** 2)                   # light from upper left, ground occlusion at the foot
    body = body * key[..., None]
    hard = np.clip((al - 0.5) * 4 + 0.5, 0, 1)
    rim_l = np.clip(hard - _shift(hard, 4, 1), 0, 1)                   # edges that face the low sun
    rim_t = np.clip(hard - _shift(hard, 0, 3), 0, 1)
    warm = _blur(np.maximum(rim_l, rim_t * 0.6), 1.1) * al
    glow = _blur(rim_l, 5.0) * al
    body = body + warm[..., None] * _c("#FFC389") * 0.66 + glow[..., None] * _c("#C98A5A") * 0.30
    out = layer.copy()
    out[..., :3] = np.clip(body, 0, 1)
    return out.astype(np.float32)


KEEP = {"boulder_layer": 0.55, "person_layer": 0.50, "cube_layer": 0.20}     # how much of the model's own colour stays


def install(RO):
    stage = RO.stage_base

    def dusk(pic, y_floor, *a, **kw):
        stage(pic, y_floor, *a, **kw)
        h = pic.shape[0]
        yy = np.arange(h, dtype=np.float32)
        k = np.clip((yy - (y_floor - 185.0)) / 30.0, 0, 1)[:, None, None]          # the ground only, not the sky
        lum = (pic @ LUMA)[..., None]
        graded = (pic * 0.52 + lum * 0.48) * np.array([0.80, 0.86, 1.00], np.float32)
        pic[:] = pic * (1 - k) + graded * k
    RO.stage_base = dusk
    for name in ("cube_layer", "car_layer", "boulder_layer", "person_layer", "bus_layer"):
        under = getattr(RO, name)
        setattr(RO, name, (lambda f, k: lambda *a, **kw: grade(f(*a, **kw), k))(under, KEEP.get(name, 0.18)))
    shadow = RO.contact_shadow

    def cast(pic, cx, y_floor, w, alpha=0.55):
        shadow(pic, cx, y_floor, w, alpha)
        h, wd = pic.shape[:2]
        yy, xx = np.mgrid[0:h, 0:wd].astype(np.float32)
        s = np.clip((xx - cx) / (1.25 * w), 0, 1)
        long_ = np.exp(-(((yy - (y_floor + 10 + 14 * s)) / (7.0 + 9.0 * s)) ** 2)) * np.clip((xx - (cx - 0.2 * w)) / (0.3 * w), 0, 1) \
            * np.clip(1.0 - s, 0, 1) ** 0.7
        pic[:] = pic * (1 - min(1.0, alpha / 0.55) * 0.48 * long_)[..., None]
    RO.contact_shadow = cast
