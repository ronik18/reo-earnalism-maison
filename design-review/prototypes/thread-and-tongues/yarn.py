"""Woollen thread and a tied overhand knot as SVG (no images)."""
import math

BASE, PLY, LIGHT, EDGE = '#B5852F', '#E2C078', '#FFF0C6', '#6E4A1C'

def _d(pts):
    return 'M' + ' L'.join('%.1f,%.1f' % p for p in pts)

def _len(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))

def bez(p0, p1, p2, p3, n=30):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out

def knot_points(cx, cy, r, reach, cut=.5, n=150):
    """An overhand knot: a trefoil opened at its lower lobe, a tail leaving to each side. Left end first."""
    def P(t):
        return (cx - r / 3 * (math.sin(t) + 2 * math.sin(2 * t)), cy - r / 3 * (math.cos(t) - 2 * math.cos(2 * t)))
    a, b = math.pi + cut, 3 * math.pi - cut
    body = [P(a + (b - a) * i / n) for i in range(n + 1)]
    def tail(end, nxt, side):
        dx, dy = end[0] - nxt[0], end[1] - nxt[1]; m = math.hypot(dx, dy); dx, dy = dx / m, dy / m
        far = (cx + side * reach, cy + r * 1.02)
        return bez(end, (end[0] + dx * r * .55, end[1] + dy * r * .55), (far[0] - side * r * .9, far[1]), far, 22)
    s0, s1 = body[0], body[-1]
    side0 = -1 if s0[0] < s1[0] else 1
    pts = tail(s0, body[1], side0)[::-1] + body[1:-1] + tail(s1, body[-2], -side0)
    return pts if side0 < 0 else pts[::-1]

def _crossings(pts):
    hits = []
    for i in range(len(pts) - 1):
        (x1, y1), (x2, y2) = pts[i], pts[i + 1]
        for j in range(i + 6, len(pts) - 1):
            (x3, y3), (x4, y4) = pts[j], pts[j + 1]
            den = (x2 - x1) * (y4 - y3) - (y2 - y1) * (x4 - x3)
            if abs(den) < 1e-9: continue
            t = ((x3 - x1) * (y4 - y3) - (y3 - y1) * (x4 - x3)) / den
            u = ((x3 - x1) * (y2 - y1) - (y3 - y1) * (x2 - x1)) / den
            if 0 <= t < 1 and 0 <= u < 1: hits.append((i, j))
    return hits

def _layers(ref, w, start):
    """The four strokes of one piece of yarn, drawn along the path with id ref."""
    period = w * 1.3
    off = '%.1f' % (start % period)
    use = '<use href="#' + ref + '" fill="none" stroke-linejoin="round" '
    return (use + 'stroke="' + EDGE + '" stroke-width="%.1f"/>' % (w + 1.8)
            + use + 'stroke="' + BASE + '" stroke-width="%.1f"/>' % w
            + use + 'stroke-linecap="round" stroke="' + PLY + '" stroke-width="%.1f" stroke-dasharray="%.1f %.1f" stroke-dashoffset="%s"/>' % (w * .62, w * .62, period - w * .62, off)
            + use + 'stroke-linecap="round" stroke="' + LIGHT + '" stroke-width="%.1f" stroke-dasharray="%.1f %.1f" stroke-dashoffset="%s" opacity=".8"/>' % (w * .18, w * .3, period - w * .3, off))

def thread(uid, w, pts, fuzz=2.1, hair=True):
    """SVG content (defs and drawing) for one thread along pts. Where it crosses itself the strands go over and under in turn."""
    passes = sorted(i for hit in _crossings(pts) for i in hit)
    cuts = [0] + [(a + b) // 2 for a, b in zip(passes, passes[1:])] + [len(pts) - 1]
    defs, under, over, cum = '', '', '', 0.0
    for k in range(len(cuts) - 1):
        seg = pts[cuts[k]:min(cuts[k + 1] + 2, len(pts))]
        ref = uid + str(k)
        defs += '<path id="' + ref + '" d="' + _d(seg) + '"/>'
        if k % 2: over += _layers(ref, w, cum)
        else: under += _layers(ref, w, cum)
        cum += _len(pts[cuts[k]:cuts[k + 1] + 1])
    def f(i, freq, octaves, seed, scale, xs, ys):
        return ('<filter id="' + i + '" x="-5%" y="-60%" width="110%" height="220%"><feTurbulence type="fractalNoise" baseFrequency="' + freq + '" numOctaves="' + octaves + '" seed="' + seed + '" result="n"/>'
                '<feDisplacementMap in="SourceGraphic" in2="n" scale="' + ('%.1f' % scale) + '" xChannelSelector="' + xs + '" yChannelSelector="' + ys + '"/></filter>')
    defs += '<path id="' + uid + 'a" d="' + _d(pts[::2]) + '"/>' + f(uid + 'f', '.8', '2', '7', fuzz, 'R', 'G') + f(uid + 'h', '.45', '3', '3', fuzz * 5, 'G', 'R')
    hairs = ('<use href="#' + uid + 'a" fill="none" stroke="' + PLY + '" stroke-width="' + ('%.1f' % max(.7, w * .11)) + '" stroke-dasharray="' + ('%.1f %.1f' % (w * 1.2, w * .8))
             + '" opacity=".7" filter="url(#' + uid + 'h)"/>') if hair else ''
    return '<defs>' + defs + '</defs>' + hairs + '<g filter="url(#' + uid + 'f)">' + under + over + '</g>'

def wave_knot(width, yk, r, w, uid, amp=1.0, knot_x=None):
    """A thread across width with one knot (at knot_x, default the middle). Returns (svg content, knot centre)."""
    cx = width / 2 if knot_x is None else knot_x
    reach = r * 2.1
    k = knot_points(cx, yk - r * 1.02, r, reach)
    L, R = k[0], k[-1]
    a = 36 * amp
    left = bez((-12, yk + 6 * amp), (cx * .25, yk - a), (cx * .45, yk + a), (cx * .62, yk + 2 * amp), 16)[:-1] + bez((cx * .62, yk + 2 * amp), (cx * .76, yk - a * .55), (L[0] - r * 1.2, L[1]), L, 12)[:-1]
    rw = width - cx
    right = bez(R, (R[0] + r * 1.2, R[1]), (cx + rw * .3, yk + a), (cx + rw * .55, yk), 12)[1:-1] + bez((cx + rw * .55, yk), (cx + rw * .8, yk - a), (cx + rw * .92, yk - a * .4), (width + 12, yk + 4 * amp), 14)
    return thread(uid, w, left + k + right), (cx, yk - r * 1.02)
