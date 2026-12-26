#!/usr/bin/env python3
"""Batch h3: the four conditions left by the retest of batch h2. Uses the renderer of batch h2 (../repair-assets-20261223h2).

    python3 recut.py <id> [<id> ...] --out <folder> [--frames 0,40]
"""
import argparse, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'repair-assets-20261223h2'))
import living as v2
from living import *


INK = (10, 13, 20)                                             # the still's own line colour, near black and warm


def fill(im, pts, col, feather=.45):
    w = poly(im.shape, pts, feather=feather)[..., None]
    return im * (1 - w) + np.array(col, np.float32) * w


def ink(im, pts, w=1.4, col=INK, strength=1.):
    """a drawn line of width w (still pixels), tapered by nothing, antialiased at 4x"""
    p = np.array(pts, np.float32); x0, y0 = np.floor(p.min(0) - 6).astype(int); x1, y1 = np.ceil(p.max(0) + 6).astype(int)
    t = np.linspace(0, len(p) - 1, 12 * len(p)); c = np.zeros((len(t), 2), np.float32)                       # Catmull-Rom through the points
    for n, u in enumerate(t):
        i = min(int(u), len(p) - 2); f = u - i; a, b, d, e = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]
        c[n] = .5 * (2 * b + (d - a) * f + (2 * a - 5 * b + 4 * d - e) * f * f + (3 * b - a - 3 * d + e) * f ** 3)
    m = np.zeros(((y1 - y0) * 4, (x1 - x0) * 4), np.uint8)
    cv2.polylines(m, [np.round((c - (x0, y0) + .5) * 4 * 8).astype(np.int32)], False, 255, max(1, round(w * 4)), cv2.LINE_AA, 3)
    k = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255 * strength
    o = im.copy(); o[y0:y1, x0:x1] = o[y0:y1, x0:x1] * (1 - k) + np.array(col, np.float32) * k
    return o


def ganesh_still():
    """batch h2's picture of Ganesh, but the places where the spectacles were are redrawn in flat colour and clean line"""
    im = load('stills/retouch/f01s020-10--c1-1.png'); src = im.copy().astype(np.float32)
    w = poly(im.shape, [(982,446),(1030,446),(1030,512),(982,512)], feather=2.5)[..., None]
    im = im * (1 - w) + np.roll(src, 74, 0) * w                                                       # lever handle: the door above it
    q = lambda *p: [(690 + x / 12, 195 + y / 12) for x, y in p]; o8 = lambda *p: [(620 + x / 8, 185 + y / 8) for x, y in p]
    skin, shade = src[226, 757], src[205, 757]
    # near cheek: the lens rim, as a ribbon of the cheek's own colour, from the whisker to the bridge
    rim = o8((372,345),(405,410),(430,450),(500,520),(580,565),(680,580),(780,565),(860,535),(920,490),(970,430),(1020,380),(1080,366),(1140,374),(1166,392))
    im = ink(im, rim, 5.2, src[248, 700])
    # bridge and nose: plain skin, then one contour from the inner corner of the eye to the tip
    im = fill(im, q((700,400),(870,395),(905,470),(930,600),(965,690),(925,700),(840,665),(700,560)), skin)
    im = ink(im, q((640,640),(700,570),(760,522),(812,500)), .9, src[238, 747] * .55)
    # under the far eye: skin down to the cheek light, leaving the eye opening alone
    eye = q((905,415),(950,330),(1030,275),(1110,258),(1200,290),(1275,370),(1298,450),(1262,548),(1175,598),(1090,592),(1010,565),(945,515))
    low = poly(im.shape, q((895,440),(912,560),(960,690),(1020,760),(1110,790),(1230,760),(1318,650),(1338,560),(1330,440),(1300,370),(1100,430)), feather=.45) * (1 - poly(im.shape, eye, feather=.3))
    im = im * (1 - low[..., None]) + skin.astype(np.float32) * low[..., None]
    im = fill(im, q((1392,372),(1440,392),(1378,480),(1345,560),(1330,640),(1300,760),(1262,760),(1290,650),(1318,560)), src[262, 796])      # the light down the edge of the cheek
    im = ink(im, q((912,470),(945,522),(1010,572),(1090,602),(1175,606),(1262,556),(1300,455),(1282,372)), 1.7)       # lower lid
    im = ink(im, q((985,640),(1060,680),(1150,684),(1235,640)), .8, skin * .5)                                         # one soft fold under it
    im = ink(im, q((900,478),(915,560),(945,650),(990,722),(1036,790)), 1.3)                                          # nose
    im = ink(im, q((1470,300),(1420,392),(1366,490),(1338,590),(1325,700),(1300,860)), 1.3)                              # cheek against the ear
    # near ear: the lobe closed again
    im = fill(im, o8((95,440),(200,455),(300,470),(306,545),(250,556),(195,548),(150,520),(108,482)), src[241, 646])
    im = ink(im, o8((20,398),(70,452),(115,492),(160,528),(205,550),(255,558),(318,548)), 1.3)
    im = np.clip(im, 0, 255).astype(np.uint8); eyes = [(715,219,19.5,15.5,.10),(782.5,231,15.5,14.5,.12)]
    im = brown_iris(im, eyes); o3 = lambda *p: [(560 + x / 3, 60 + y / 3) for x, y in p]
    h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32); bw = poly(im.shape, o3((385,405),(385,370),(480,295),(600,310),(600,375),(480,350)), o3((645,345),(740,350),(775,450),(755,465),(720,400),(650,395)), feather=.8)
    dark = (np.clip((95 - h[..., 2]) / 40, 0, 1) * bw)[..., None]
    return np.clip(im * (1 - dark) + (cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)[..., None] * 1.5 + np.array([44, 50, 50])) * dark, 0, 255).astype(np.uint8), eyes, o8


def s10():
    im, eyes, o8 = ganesh_still(); lids = [o8((605,195),(700,150),(800,155),(880,200),(915,280),(912,370),(830,388),(720,355),(650,290)), o8((1175,370),(1215,290),(1300,255),(1370,280),(1425,370),(1390,450),(1310,478),(1220,440))]
    a = cut(im, [(505,720),(480,590),(515,510),(482,495),(545,335),(635,308),(655,290),(650,250),(605,235),(603,185),(630,180),(620,80),(735,42),(845,105),(845,170),(828,200),(828,250),(800,285),(790,320),(755,365),(795,410),(822,560),(800,600),(830,720)],
            [[(520,715),(500,590),(560,350),(700,370),(780,420),(800,560),(790,715)],[(640,100),(740,60),(825,110),(800,250),(770,340),(720,365),(670,300),(650,180)]])
    im[722:] = im[720]; im[:46] = im[47]; a[722:] = a[720]
    sc = Glide(im, a); lid = (im[226, 757] * .97).tolist(); n = 207
    def fr(i):
        e = smoother(i / (n - 1)); b = breath(i, 3.8)
        return sc.comp(cam(lerp(box(278,50,984), box(326,52,914), e)), move(scale=1 + .006 * b, about=(660, 780)), blink(sc.fig, eyes, blink_at(i, (34, 118, 176)), lid, lids))
    return n, fr


def s12a(hear=66):
    """he waits, hears, and from then on pants and trembles; he does not leave the frame"""
    keep = {}; old = v2.Scene.__init__
    def grab(s, *a, **k): old(s, *a, **k); keep['sc'] = s
    v2.Scene.__init__ = grab; v2.s12(); v2.Scene.__init__ = old
    sc = keep['sc']; eyes = [(880,246,10.5,16.5,0),(926.5,243.5,15.5,16.5,0)]; lid = sc.fig[272 * S, 952 * S].tolist(); n = 12 + 138 + 24
    def fr(i):
        t = i / FPS; k = smoother((i - hear) / 20); g = smoother((i - hear) / 110); pant = .5 - .5 * np.cos(6.283 * (.3 * t if i < hear else .3 * hear / FPS + 1.45 * (i - hear) / FPS))
        F = move(dx=k * (.35 + .2 * g) * noise(i, 3, 1.5), dy=.35 * k * noise(i, 5, 1.5) - .8 * k * pant, scale=1 + (.004 + .008 * k) * pant, about=(970, 800))
        return sc.comp(cam(lerp(box(352,14,990), box(420,36,890), smoother(i / (n - 1)))), F, blink(sc.fig, eyes, blink_at(i, (24, hear, hear + 9, 128), 6), lid))
    return n, fr


def s12b():
    """the open doorway without him: the way he runs, seen as he sees it"""
    im = load('clip-sources/f01s020-12.png'); big = enlarge(im); n = 12 + 26 + 12
    def c(i):
        t = min(1.15, max(-.1, (i - 4) / (n - 9))); e = max(0, t) ** 1.5; st = 6.283 * 1.55 * i / FPS
        b = lerp(box(12,36,770), box(14,84,600), e); a = (3 + 4 * e)
        return cam([b[0] + a * .5 * np.sin(st), b[1] - a * abs(np.sin(st)), b[2] + a * .5 * np.sin(st), b[3] - a * abs(np.sin(st))])
    return n, lambda i: sum(warp(big, c(i + d)) for d in (-.24, -.12, 0, .12, .24)) / 5


def s12c():
    """at the door"""
    im = load('stills/adopt-f01s020-stills-4e44e5212e/f01s020-11--c1.png'); n = 12 + 40 + 12
    a = cut(im, [(670,767),(690,620),(705,495),(770,440),(830,420),(790,330),(765,300),(768,230),(765,180),(800,130),(880,115),(970,170),(972,240),(985,260),(965,340),(935,360),(925,390),(1000,440),(1080,480),(1125,700),(1130,767)],
            [[(690,760),(730,500),(850,450),(930,420),(1050,500),(1100,740)],[(790,190),(870,130),(950,190),(935,330),(870,400),(810,360)]])
    im = cloth_white(im, a, (1.30, 1.20, 1.15), sat=60)
    f = im.astype(np.float32); h = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); v = h[..., 2].astype(np.float32) / 255      # the dark wood of the room to the plaster of the shots around it
    bg = 1 - cv2.GaussianBlur(cv2.dilate(a, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)
    w = (bg * np.clip((h[..., 1].astype(np.float32) - 50) / 60, 0, 1))[..., None]
    q = (np.clip(v, .02, 1) ** .42)[..., None] * np.array([128, 174, 222], np.float32); im = np.clip(f * (1 - w) + q * w, 0, 255).astype(np.uint8)
    sc = Glide(im, a, 70)
    def fr(i):
        t = i / FPS; pant = .5 - .5 * np.cos(6.283 * 1.6 * t); k = np.exp(-max(0, i - 10) / 9.)                         # the last of the run settles in the first half second
        return sc.comp(cam(lerp(box(400,40,900), box(412,44,880), i / n)), move(dx=.5 * noise(i, 7, 2.4), dy=7 * k * np.cos(6.283 * 1.6 * t) - 2 * pant, scale=1 + .012 * pant + .02 * (1 - k), about=(880, 800)))
    return n, fr


def guest():
    """the guest from the word that names him, held through the slot he already has"""
    im = load('stills/stills-ed96d9b7-c3of4/f01s020-14--c1.png'); im = inpaint(im, poly(im.shape, [(653,462),(692,462),(692,512),(653,512)]), 5)
    eyes = [(757,196,14,10,-.1),(712,214,9,8,.1)]; im = brown_iris(im, eyes)
    e = poly(im.shape, [(705,208),(718,208),(719,222),(708,222)], feather=.5)[..., None]; e = e * (im[..., 2:3].astype(np.float32) - im[..., :1] < 28); g = im.astype(np.float32).mean(-1, keepdims=True)
    im = np.clip(im * (1 - e) + np.where(g < 150, g * np.array([.45, .75, 1.25]), g * np.array([.95, .98, 1.0])) * e, 0, 255).astype(np.uint8)      # the far eye brown as the near one
    im = inpaint(im, poly(im.shape, [(839,206),(845,205),(850,211),(850,221),(843,221),(839,213)]), 3)                                             # a red fleck under the ear that reads as an earring
    a = cut(im, [(655,767),(650,640),(700,420),(725,390),(700,300),(715,230),(690,205),(630,205),(640,180),(655,150),(620,0),(810,0),(885,95),(890,110),(850,145),(885,165),(870,215),(900,210),(940,280),(1090,350),(1165,650),(1080,700),(910,767)],
            [[(720,740),(720,430),(860,240),(930,300),(1070,370),(1130,640),(900,740)],[(640,10),(790,10),(800,120),(840,140),(840,200),(760,370),(730,300),(720,180),(690,160)]])
    sc = Glide(im, a, 80); lid = im[185, 790].tolist(); n = 12 + 123 + 12
    def fr(i):
        e = smoother(i / (n - 1)); b = breath(i, 4.2)
        return sc.comp(cam(lerp(box(236,0,960), box(290,4,880), e)), move(dx=6 - 12 * e, dy=2.2 * abs(np.sin(6.283 * .55 * i / FPS)) * (1 - e), scale=1 + .006 * b, about=(880, 820)), blink(sc.fig, eyes, blink_at(i, (52, 112)), lid))
    return n, fr


def title():
    """as batch h2, with the dark panel replaced by a soft shade that follows the lettering and has no edge"""
    sys.path.insert(0, str(HERE.parents[4] / 'skills/earnalism-audiovisual/software/scripts')); import bookend_collage as bc
    old = bc.overlay
    def over(out, *a):
        old(out, *a); im = cv2.imread(str(out), -1).astype(np.float32); al = im[..., 3].copy()
        mx = im[..., :3].max(-1); text = np.where((al > 200) & (mx > 60), al, 0); text = np.maximum(text, np.where(mx > 60, al, 0))
        sh = cv2.GaussianBlur(np.pad(cv2.dilate(text, np.ones((25, 25), np.uint8)), 300), (0, 0), 70)[300:-300, 300:-300]; sh = np.clip(sh / 255 * 1.05, 0, .74)
        near = cv2.GaussianBlur(cv2.dilate(text, np.ones((7, 7), np.uint8)), (0, 0), 4) / 255 * .5
        s = 1 - (1 - sh) * (1 - near); t = text[..., None] / 255; A = t + (1 - t) * s[..., None]
        c = (im[..., :3] * t + np.array([12, 10, 28], np.float32) * (1 - t) * s[..., None]) / np.maximum(A, 1e-4)
        cv2.imwrite(str(out), np.dstack([c, A * 255]).clip(0, 255).astype(np.uint8))
    bc.overlay = over
    n, fr = v2.title(); bc.overlay = old
    return n, fr


CLIPS = {'THK-F4-S12a-pant-v3': s12a, 'THK-F4-S12b-doorway-v3': s12b, 'THK-F4-S12c-arrived-v3': s12c, 'THK-F4-S14-guest-v3': guest, 'THK-F4-S10-ganesh-v3': s10, 'THK-F1-title-collage-v3': title}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('ids', nargs='+'); ap.add_argument('--out', required=True); ap.add_argument('--frames'); a = ap.parse_args()
    for c in a.ids:
        n, fr = CLIPS[c]()
        if a.frames:
            fs = [np.clip(fr(min(n - 1, int(x))) + .5, 0, 255).astype(np.uint8) for x in a.frames.split(',')]
            cv2.imwrite(f'{a.out}/{c}.png', np.vstack([np.hstack(fs[j:j + 2]) for j in range(0, len(fs) // 2 * 2, 2)])); continue
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p', '-r', '24', f'{a.out}/{c}.mp4'], stdin=subprocess.PIPE)
        for i in range(n): p.stdin.write(np.clip(fr(i) + .5, 0, 255).astype(np.uint8).tobytes())
        p.stdin.close(); assert p.wait() == 0; print(c, n, flush=True)


if __name__ == '__main__': main()
