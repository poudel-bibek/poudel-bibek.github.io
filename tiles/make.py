"""Paper tiles: the essence of each paper and project in a few symbols, drawn and pressed into textured paper.

    python3 make.py [name ...]      writes site/img/tiles/<name>.webp
    python3 make.py --captions      prints what each tile shows, used as its description on the page

Everything is drawn in the same few inks. figs/ holds the bits of the papers' own figures that some drawings are traced from.
For a new paper, write a function that draws it and list it in TILES. DESIGN.md has the rules."""
import colorsys
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_dilation, gaussian_filter, label, median_filter, rotate, shift, zoom

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", HERE + "/../site/img/tiles")
N, SIZE = 1000, 450      # working size, finished size (more than three times the 135 px shown on the page)
INK = dict(paper=(243,245,248), sheet=(253,254,255), road=(44,54,68), line=(52,64,80), object=(44,54,68), blue=(30,107,172),
        sky=(158,197,229), pale=(214,227,240), red=(214,36,32), gray=(150,160,172), white=(253,254,255), land=(226,231,237),
        skin=(222,229,236))

# ---------------------------------------------------------------- paper

class Tile:
    """layers of ink on a 1000 x 1000 sheet, each a little raised or sunk"""

    def __init__(self):
        self.ops = []
        self.scale = (1, 0)

    def ink(self, mask, color, h=2.2, bevel=1.6, alpha=1., gloss=0., over=False):
        m = np.clip(mask, 0, 1).astype(np.float32)
        self.ops.append((m, color, h, bevel, alpha, gloss, over))
        return self

    def draw(self, f, color, **k):
        im = Image.new("L", (N * 2, N * 2), 0)
        f(Pen(im, *self.scale))
        return self.ink(np.asarray(im.resize((N, N), Image.LANCZOS)) / 255., color, **k)

    def press(self):
        r = np.random.default_rng(5)
        n = lambda s: (lambda a: a / a.std())(gaussian_filter(r.standard_normal((N, N)), s))
        tooth = (.17 * n(1.3) + .30 * n(3.2) + .30 * n(8))
        c = np.ones((N, N, 3)) * np.array(INK["paper"]) / 255
        z, shine = np.zeros((N, N)), np.zeros((N, N))
        for m, col, h, b, a, g, over in self.ops:
            q = gaussian_filter(m, b)
            z = z * (1 - q * over) + h * q
            p = np.array(INK[col]) / 255
            c = c * (1 - (m * a)[..., None]) + p * (m * a)[..., None]
            shine = shine * (1 - m) + g * m
        s = z + tooth * (1 - .35 * np.clip(shine, 0, 1))
        gx, gy = np.gradient(s, axis=1), np.gradient(s, axis=0)
        L = np.array([-.50, -.62, .92])
        L /= np.linalg.norm(L)
        q = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
        d = (-gx * L[0] - gy * L[1] + L[2]) * q / L[2]
        low = gaussian_filter(z, 7)
        fall = np.clip(shift(low, (11, 8), order=1, mode="nearest") - z, 0, 9) / 9
        near = np.clip(gaussian_filter(z, 3) - z, 0, 4) / 4
        half = L + np.array([0, 0, 1])
        half /= np.linalg.norm(half)
        shade = 1 - .34 * fall - .20 * near
        light = np.clip(1 + .62 * (d - 1), .40, 1.55) * shade
        gleam = np.clip((-gx * half[0] - gy * half[1] + half[2]) * q, 0, 1) ** 26 * shine * .16
        c = c * light[..., None] + gleam[..., None]
        yy, xx = np.mgrid[:N, :N] / N
        c = c * (1.02 - .04 * (xx * .45 + yy * .55))[..., None]
        return Image.fromarray((np.clip(c, 0, 1) * 255 + .5).astype("uint8")).resize((SIZE, SIZE), Image.LANCZOS)

class Pen:
    """drawing in tile units on a double-size sheet"""

    def __init__(self, im, k=1, ox=0):
        self.d = ImageDraw.Draw(im)
        self.k, self.ox = 2 * k, ox

    def p(self, pts):
        return [((x + self.ox) * self.k, y * self.k) for x, y in pts]

    def line(self, pts, w, c=255):
        self.d.line(self.p(pts), fill=c, width=int(w * self.k), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.dot(x, y, w / 2, c)

    def dot(self, x, y, r, c=255):
        self.d.ellipse(self.p([(x - r, y - r), (x + r, y + r)]), fill=c)

    def ring(self, x, y, r, w, c=255):
        self.d.ellipse(self.p([(x - r, y - r), (x + r, y + r)]), outline=c, width=int(w * self.k))

    def box(self, x0, y0, x1, y1, r=0, c=255, w=None):
        self.d.rounded_rectangle(self.p([(x0, y0), (x1, y1)]), r * self.k, fill=None if w else c, outline=c if w else None,
                width=int((w or 1) * self.k))

    def poly(self, pts, c=255):
        self.d.polygon(self.p(pts), fill=c)

    def dash(self, a, b, w, on=16, off=14):
        L = math.dist(a, b)
        q = 0
        while q < L:
            e = min(q + on, L)
            self.line([(a[0] + (b[0] - a[0]) * u / L, a[1] + (b[1] - a[1]) * u / L) for u in (q, e)], w)
            q = e + off

def turn(pts, x, y, a):
    c, s = math.cos(a), math.sin(a)
    return [(x + u * c - v * s, y + u * s + v * c) for u, v in pts]

def rrect(w, h, r, n=8):
    return [(sx * (w / 2 - r) + r * math.cos(t), sy * (h / 2 - r) + r * math.sin(t)) for sx, sy,
            a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))
            for t in (math.radians(a + i * 90 / n) for i in range(n + 1))]

def cars(card, spots, length, h=3.4):
    """spots: (x, y, heading in degrees, color)"""
    for color in dict.fromkeys(s[3] for s in spots):
        card.draw(lambda p: [p.poly(turn(rrect(length * .47, length, length * .15), x, y, math.radians(a))) for x, y, a,
                c in spots if c == color], color, h=h, bevel=1.7, gloss=1)

    def glass(p):
        for x, y, a, _ in spots:
            for q in ([(-.155, -.20), (.155, -.20), (.125, -.075), (-.125, -.075)],
                    [(-.13, .235), (.13, .235), (.155, .325), (-.155, .325)]):
                p.poly(turn([(u * length, v * length) for u, v in q], x, y, math.radians(a)))
    card.draw(glass, "road", h=-1.1, bevel=1.2, alpha=.82)

def fig(name):
    return np.asarray(Image.open(f"{HERE}/figs/{name}.png").convert("RGB")).astype(np.float32) / 255

def place(a, x, y, size=N, ox=0):
    out = np.zeros((size, size) + a.shape[2:], np.float32)
    h, w = a.shape[:2]
    y0, x0 = int(y - h / 2), int(x + ox - w / 2)
    sy, sx = max(0, -y0), max(0, -x0)
    e = out[max(0, y0):y0 + h, max(0, x0):x0 + w]
    e[...] = a[sy:sy + e.shape[0], sx:sx + e.shape[1]]
    return out

def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def spline(P, n=24):
    P = [P[0]] + list(P) + [P[-1]]
    out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for i in range(n):
            t = i / n
            out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3)
                    for j in (0, 1)))
    return out + [P[-1]]

# ---------------------------------------------------------------- parts used by several drawings

def walk(P):
    """follow a line: at(d) is the point d along it and the direction there, in degrees for cars()"""
    P = np.array(P, float)
    seg = np.hypot(*np.diff(P, axis=0).T)
    s = np.r_[0, np.cumsum(seg)]

    def at(d):
        i = int(np.clip(np.searchsorted(s, d) - 1, 0, len(seg) - 1))
        (x, y), (u, v) = P[i], P[i + 1] - P[i]
        k = (d - s[i]) / seg[i]
        return x + u * k, y + v * k, math.degrees(math.atan2(v, u)) + 90
    return at, s[-1]

def beside(q, side, ahead=0):
    """a point to the right of (or behind) a spot on a line"""
    x, y, a = q
    a = math.radians(a)
    return x + side * math.cos(a) + ahead * math.sin(a), y + side * math.sin(a) - ahead * math.cos(a)

def arrow(p, pts, w, head=None):
    head = head or w * 2.7
    at, L = walk(pts)
    x, y, a = at(L)
    n = walk(pts)[0]
    body = [q for q in pts if math.dist(q, (x, y)) > head * .8] + [beside((x, y, a), 0, -head * .8)]
    p.line(body, w)
    p.poly([beside((x, y, a), 0, 0), beside((x, y, a), head * .62, -head), beside((x, y, a), -head * .62, -head)])

def circle(x, y, r, a=0, b=360, n=90):
    return [(x + r * math.cos(math.radians(q)), y + r * math.sin(math.radians(q))) for q in np.linspace(a, b, n)]

def soft(m, r):
    return step(.44, .56, gaussian_filter(m.astype(float), r))      # rounds every corner of a shape

def mask(f):
    im = Image.new("L", (N * 2, N * 2), 0)
    f(Pen(im))
    return np.asarray(im.resize((N, N), Image.LANCZOS)) / 255.

def crosswalk(p, q, width, deep=46, bars=5, thick=.52):
    """stripes across a road at spot q"""
    for i in range(bars):
        s = (i + .5 - bars / 2) * width / bars
        h = width / bars * thick / 2
        p.poly([beside(q, s + a, b) for a, b in ((-h, -deep / 2), (h, -deep / 2), (h, deep / 2), (-h, deep / 2))])

def wheel(t, x, y, r, lean=0, rim=.21):
    """a steering wheel with a red mark at the top of its rim"""
    spoke = lambda a: turn([(-r * .11, 0), (r * .11, 0), (r * .16, -r * .9), (-r * .16, -r * .9)], x, y, math.radians(a + lean))
    t.draw(lambda p: (p.ring(x, y, r, r * rim), p.poly(spoke(-90)), p.poly(spoke(90)), p.poly(spoke(180)),
            p.dot(x, y, r * .30)), "object", h=8, bevel=2.8, gloss=.8, over=True)
    t.draw(lambda p: p.dot(x, y, r * .15), "gray", h=2, bevel=1.5)
    t.draw(lambda p: p.poly(turn([(-r * .055, -r * 1.01), (r * .055, -r * 1.01), (r * .055, -r * (1 - rim * 1.06)),
            (-r * .055, -r * (1 - rim * 1.06))], x, y, math.radians(lean))), "red", h=3, bevel=1.4, gloss=1)

# ---------------------------------------------------------------- the papers

def alphatransit(t):
    """A search tree choosing the next move, and the bus routes it built across Bloomington"""
    a = fig("alphatransit")
    g = a[..., 1] - (a[..., 0] + a[..., 2]) / 2
    ys, xs = np.where(g > .25)
    k = 880 / (xs.max() - xs.min())
    up = lambda m: np.clip(zoom(m, k, order=1), 0, 1)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    at = lambda m: place(up(m), 500 + (a.shape[1] / 2 - (xs.min() + xs.max()) / 2) * k,
            590 + (a.shape[0] / 2 - (ys.min() + ys.max()) / 2) * k)
    pin = step(.16, .34, R - (G + B) / 2)
    lab, n = label(pin > .5)
    full = lab == np.bincount(lab.ravel())[1:].argmax() + 1
    hole = (a.min(2) > .85) & (gaussian_filter(full.astype(float), 14) > .42)
    net = step(.06, .10, 1 - a.mean(2)) * step(.06, .03, a.max(2) - a.min(2))
    t.ink(np.clip(gaussian_filter(at(net), 1.5) * 3, 0, 1), "gray", h=1., bevel=1.2, alpha=.45)
    t.ink(step(.12, .24, gaussian_filter(at(step(.16, .30, g)), 4.4)), "blue", h=5.4, bevel=2.1, gloss=1)
    t.ink(gaussian_filter(at((full | hole).astype(float)), 1.2), "red", h=7, bevel=2.3, gloss=1)
    t.ink(gaussian_filter(at(hole.astype(float)), 1.2), "white", h=-2, bevel=1.4)
    root, kids, leaves = (745, 92), [(615, 216), (745, 216), (875, 216)], [(560, 340), (668, 340), (832, 340), (922, 340)]
    t.draw(lambda p: [p.line([root, q], 9) for q in kids] + [p.line([kids[0], q], 9)
            for q in leaves[:2]] + [p.line([kids[2], q], 9) for q in leaves[2:]], "gray", h=1.8, bevel=1.5)
    t.draw(lambda p: (p.line([root, kids[2]], 15), p.line([kids[2], leaves[2]], 15)), "blue", h=3.2, bevel=1.7, gloss=.8)
    t.draw(lambda p: [p.dot(*q, 30) for q in kids[:2] + leaves[:2] + leaves[3:]], "sky", h=6, bevel=2.1, gloss=.6, over=True)
    t.draw(lambda p: [p.dot(*q, 34) for q in (root, kids[2])], "blue", h=7, bevel=2.2, gloss=.8, over=True)
    t.draw(lambda p: p.dot(*leaves[2], 34), "red", h=7.5, bevel=2.2, gloss=1, over=True)

def decor(t):
    """Peaks showing where people want to cross, a street with crosswalks right below them, and the signal that runs it"""
    x = np.arange(N)[None]
    y = np.arange(N)[:, None]
    hill = lambda s: s * (430 * np.exp(-((x - 300) / (118 * s ** .8)) ** 2) + 285 * np.exp(-((x - 690) / (112 * s ** .8)) ** 2))
    t.draw(lambda p: (p.box(-50, 560, 1050, 640), p.box(-50, 860, 1050, 930)), "land", h=2.4, bevel=1.7)
    t.draw(lambda p: p.box(-50, 626, 1050, 872), "road", h=-3.6, bevel=1.8)
    for s, col in ((1., "pale"), (.80, "sky"), (.58, "blue"), (.34, "line")):
        m = step(1.2, -1.2, 560 - hill(s) - y) * step(1.2, -1.2, y - 560) * (hill(s) > 5)
        t.ink(m, col, h=3.6, bevel=1.6, gloss=.3)
    t.draw(lambda p: [p.box(a, 744, a + 54, 754, 4) for a in (12, 104, 412, 504, 800, 892, 984)], "gray", h=1.1, bevel=1.1)
    t.draw(lambda p: [p.box(a - 54, 641 + i * 39, a + 54, 664 + i * 39, 4) for a in (300, 690) for i in range(6)], "white",
            h=2.8, bevel=1.4)
    for a in (300, 690):
        t.draw(lambda p: p.dash((a, 584 if a == 300 else 584), (a, 632), 7, 10, 14), "gray", h=1.6, bevel=1.2)
    t.draw(lambda p: (p.dot(300, 120, 25), p.dot(690, 266, 25)), "red", h=6, bevel=2., gloss=1)
    cars(t, [(125, 808, 90, "blue"), (505, 808, 90, "sky"), (520, 690, -90, "blue"), (905, 690, -90, "sky")], 148, h=4.6)
    t.draw(lambda p: [p.dot(*q, 19) for q in ((282, 604), (322, 770), (672, 700), (712, 896))], "red", h=6.4, bevel=1.8,
            gloss=1)
    t.draw(lambda p: (p.box(902, 440, 916, 604, 5),), "object", h=3.4, bevel=1.7)
    t.draw(lambda p: p.box(866, 284, 952, 486, 26), "object", h=7.5, bevel=2.3, gloss=.4, over=True)
    t.draw(lambda p: p.dot(909, 326, 24), "red", h=-2, bevel=1.5, gloss=1)
    t.draw(lambda p: [p.dot(909, q, 24) for q in (385, 444)], "gray", h=-2, bevel=1.5)

def sparse(t):
    """A robot explores among walls. Its search tree is pale, and the few branches worth keeping stand out"""
    r = np.random.default_rng(11)
    S = 1000
    walls = [(250, 150, 330, 330), (560, 60, 640, 250), (640, 190, 760, 250), (420, 380, 520, 560), (700, 420, 770, 620),
            (120, 520, 250, 590), (300, 690, 370, 880), (560, 730, 730, 800), (850, 260, 910, 360), (840, 740, 900, 900),
            (70, 260, 130, 380)]
    inside = lambda x, y, m=0: any(a - m < x < c + m and b - m < y < d + m for a, b, c, d in walls)
    clear = lambda p, q, m=14: not any(inside(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, m)
            for u in np.linspace(0, 1, max(3, int(math.dist(p, q) / 9))))
    P, up = [(180, 800)], [-1]
    while len(P) < 620:
        q = r.uniform(40, 960, 2)
        A = np.array(P)
        i = int(((A - q) ** 2).sum(1).argmin())
        d = math.dist(P[i], q)
        k = min(1, 34 / d)
        n = (P[i][0] + (q[0] - P[i][0]) * k, P[i][1] + (q[1] - P[i][1]) * k)
        if clear(P[i], n):
            P.append(n)
            up.append(i)
    seen = soft(mask(lambda p: [p.dot(*q, 58) for q in P]), 9)
    t.ink(seen, "pale", h=-2.6, bevel=2.2)
    t.draw(lambda p: [p.line([P[i], P[up[i]]], 6) for i in range(1, len(P))], "sky", h=1.6, bevel=1.3)
    # keep the far ends of the tree, and join them back to the robot with the fewest straight lines
    A = np.array(P)
    far = [0]
    while len(far) < 9:
        far.append(int(np.min([((A - A[i]) ** 2).sum(1) for i in far], axis=0).argmax()))
    keep = set()
    for i in far[1:]:
        way = [i]
        while way[-1] > 0:
            way.append(up[way[-1]])
        j = 0
        pts = [way[0]]
        while j < len(way) - 1:
            k = max(m for m in range(j + 1, len(way)) if m == j + 1 or clear(P[way[j]], P[way[m]], 16))
            pts.append(way[k])
            j = k
        keep |= set(zip(pts, pts[1:]))
    t.draw(lambda p: [p.box(*q, 9) for q in walls], "object", h=6, bevel=2.2, gloss=.4, over=True)
    t.draw(lambda p: [p.line([P[i], P[j]], 14) for i, j in keep], "blue", h=5, bevel=1.9, gloss=.8)
    t.draw(lambda p: [p.dot(*P[i], 19) for i in {q for e in keep for q in e}], "blue", h=6.4, bevel=1.9, gloss=.8, over=True)
    t.draw(lambda p: p.dot(*P[0], 40), "red", h=8, bevel=2.4, gloss=1, over=True)

def joint_pedestrian(t):
    """One campus street with an intersection and seven crosswalks, all run by a single controller"""
    road = spline([(-80, 905), (120, 872), (300, 812), (430, 705), (560, 585), (740, 470), (1090, 300)])
    at, L = walk(road)
    w = 104
    spots = [at(d) for d in (205, 385, 520, 655, 790, 925, 1060, 1185)]
    first = spots[0]
    hub = (205, 215)
    cross = [beside(first, 0), *[beside(first, s) for s in (-1000, 1000)]]
    street = soft(np.maximum(mask(lambda p: p.line(road, w)), mask(lambda p: p.line(cross[1:], w))), 11)
    # campus buildings, lined up with the street
    block = lambda d, side, a, b: [beside(at(d), side + u * b / 2, v * a / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for d, side, a, b in ((470, 190, 130, 130), (640, 215, 150, 190), (640, 400, 120, 110), (840, 200, 170, 150),
            (870, 395, 210, 150), (1075, 190, 170, 130), (1120, 380, 180, 160), (760, 590, 170, 130), (1010, -200, 130, 120),
            (1150, -200, 90, 130)):
        t.draw(lambda p: p.poly(block(d, side, a, b)), "sheet", h=4.2, bevel=1.9)
        t.draw(lambda p: p.line([beside(at(d), side, v * a * .34) for v in (-1, 1)], 8), "gray", h=1.2, bevel=1.2, alpha=.6)
    t.ink(street, "road", h=-3.4, bevel=1.8)
    for s in spots:
        t.draw(lambda p: p.line([hub, beside(s, -w / 2 - 26)], 7), "blue", h=2, bevel=1.4, alpha=.85)
    t.draw(lambda p: [p.line([at(d)[:2], at(d + 24)[:2]], 6) for d in range(20, int(L), 45)
            if min(abs(d + 12 - c) for c in (205, 385, 520, 655, 790, 925, 1060, 1185)) > 58], "gray", h=1, bevel=1)
    t.draw(lambda p: [crosswalk(p, s, w - 12) for s in spots[1:]] + [crosswalk(p, (*beside(first, a, b), first[2] + r), w - 12,
            34) for a, b, r in ((0, 88, 0), (0, -88, 0), (88, 0, 90), (-88, 0, 90))], "white", h=2.6, bevel=1.3)
    cars(t, [(*beside(at(d), s), at(d)[2] + (180 if s < 0 else 0), c) for d, s,
            c in ((455, 26, "sky"), (590, -26, "blue"), (715, 26, "blue"), (860, -26, "sky"), (990, 26, "sky"),
            (1125, -26, "blue"), (60, 26, "blue"))], 66, h=4)
    t.draw(lambda p: [p.dot(*beside(s, u), 13) for s, u in zip(spots,
            (0, 20, -34, 66, -8, 34, -70, 12))] + [p.dot(*beside(at(d), u), 13) for d,
            u in ((560, 78), (735, 80), (690, 82), (900, 78))], "red", h=5.4, bevel=1.6, gloss=1)
    t.draw(lambda p: [p.dot(*beside(s, -w / 2 - 26), 17) for s in spots], "blue", h=5, bevel=1.7, gloss=1, over=True)
    t.draw(lambda p: p.dot(*hub, 74), "blue", h=8, bevel=2.6, gloss=.8, over=True)
    t.draw(lambda p: p.ring(*hub, 44, 11), "white", h=1.8, bevel=1.3)

def beacon(t):
    """A corner camera records every path through an intersection while its traffic signal is dark"""
    x, y, w = 540, 505, 322
    tip = math.radians(-5)
    go = lambda pts: turn(pts, x, y, tip)
    street = soft(mask(lambda p: (p.poly(go([(-900, -w / 2), (900, -w / 2), (900, w / 2), (-900, w / 2)])),
            p.poly(go([(-w / 2, -900), (w / 2, -900), (w / 2, 900), (-w / 2, 900)])))), 15)
    t.ink(street, "road", h=-3.8, bevel=2)
    t.draw(lambda p: [p.dash(*go([(s * (w / 2 + 34), o), (s * 760, o)]), 7, 26, 24) for s in (-1, 1)
            for o in (-w / 4, w / 4)] + [p.dash(*go([(o, s * (w / 2 + 34)), (o, s * 760)]), 7, 26, 24) for s in (-1, 1)
            for o in (-w / 4, w / 4)] + [p.line(go([(s * (w / 2 + 34), 0), (s * 760, 0)]), 7)
            for s in (-1, 1)] + [p.line(go([(0, s * (w / 2 + 34)), (0, s * 760)]), 7) for s in (-1, 1)], "gray", h=1.1,
            bevel=1.1, alpha=.7)
    a, b = w * .37, w * .13
    bend = lambda x0, y0, x1, y1, cx, cy: [((1 - u) ** 2 * x0 + 2 * u * (1 - u) * cx + u * u * x1,
            (1 - u) ** 2 * y0 + 2 * u * (1 - u) * cy + u * u * y1) for u in np.linspace(0, 1, 40)]
    paths = [([(330, -a), (-340, -a)], "sky"), ([(a, 330), (a, -340)], "white"), ([(-a, -330), (-a, 340)], "white"),
            ([(-330, a), (340, a)], "sky"), ([(-330, b), (-60, b), *bend(-60, b, b, -80, b, b), (b, -300)], "red"),
            ([(330, -b), (60, -b), *bend(60, -b, -b, 80, -b, -b), (-b, 300)], "blue")]
    for pts, col in paths:
        t.draw(lambda p: arrow(p, go(pts), 17, 52), col, h=4.4, bevel=1.8, gloss=.7, over=True)
    cx, cy, look = 158, 150, math.radians(42)
    cam = lambda pts: turn(pts, cx, cy, look)
    t.draw(lambda p: p.poly(cam([(70, -26), (330, -150), (330, 150), (70, 26)])), "sky", h=1.4, bevel=1.6, alpha=.55)
    t.draw(lambda p: (p.poly(cam(rrect(150, 96, 18))), p.poly(cam([(66, -22), (106, -40), (106, 40), (66, 22)]))), "object",
            h=7, bevel=2.4, gloss=.5, over=True)
    t.draw(lambda p: p.dot(*cam([(-38, -16)])[0], 15), "red", h=2.4, bevel=1.4, gloss=1)
    t.draw(lambda p: p.box(806, 634, 944, 966, 40), "object", h=8, bevel=2.6, gloss=.4, over=True)
    t.draw(lambda p: [p.dot(875, q, 39) for q in (702, 800, 898)], "line", h=-3, bevel=2)
    t.draw(lambda p: [p.ring(875, q, 39, 6) for q in (702, 800, 898)], "gray", h=1.6, bevel=1.3)

def runner(t):
    """the runner on the treadmill, traced from the paper"""
    a = fig("vibrun-run")
    k = .93
    a = np.dstack([zoom(gaussian_filter(a[..., i], .8), k, order=1) for i in range(3)])
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    hi, lo, lum = a.max(2), a.min(2), a.mean(2)
    sat = hi - lo
    at = lambda m: place(gaussian_filter(m.astype(float), 1.1), 355, 318)
    lab, n = label(lum > .97)
    big = np.bincount(lab.ravel())
    body = lab != (big[1:].argmax() + 1)
    shirt = (G - R > .10) & (G - B > .12)
    jeans = (B - R > .15) & (B > .35)
    skin = (R - B > .14) & (R > .6)
    light = (sat < .12) & (lum > .62) & body
    grey = (sat < .12) & (lum > .36) & (lum <= .62)
    dark = (lum <= .36) & (sat < .25)
    for m, col, h in ((light, "sheet", 2.4), (grey, "gray", 3), (skin, "skin", 3), (shirt, "sky", 3.8), (jeans, "blue", 3.8),
            (dark, "object", 4.4)):
        t.ink(at(m), col, h=h, bevel=1.4, gloss=.3)

def feet(t, spots, tall):
    """the pressure under each foot, traced from the paper"""
    for name, x, y, flip, tilt in spots:
        q = fig(name)
        m = (q.min(2) < .55) & (q.max(2) - q.min(2) > .22) | (q.mean(2) < .30)
        lab, n = label(binary_dilation(m, iterations=2))
        m = lab == np.bincount(lab.ravel())[1:].argmax() + 1
        ys, xs = np.where(m)
        cut = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        q, m = q[cut], m[cut]
        hue = np.array([[colorsys.rgb_to_hsv(*p)[0] for p in row] for row in q])
        press = np.where(q.max(2) - q.min(2) > .15, np.clip((.70 - hue) / .55, 0, 1), 0) * m + .12 * q.max(2) * m
        k = tall / m.shape[0]
        put = lambda a, s: place(rotate(np.pad(gaussian_filter(zoom((a[:, ::-1] if flip else a).astype(float), k, order=1), s),
                60), tilt, reshape=False, order=1), x, y)
        M = step(.42, .58, put(m, 5))
        F = put(press, 8)
        F /= F.max()
        t.ink(M, "line", h=6, bevel=2.4)
        for c, col in ((.16, "blue"), (.34, "sky"), (.55, "white"), (.76, "red")):
            t.ink(step(c - .012, c + .012, F) * M, col, h=3, bevel=1.5, gloss=.4)

def vibrun(t):
    """A runner on a treadmill, the shaking a sensor in its base picks up, and the pressure under each foot that it reveals"""
    runner(t)
    y = 792
    beat = [(x, y + sum(-118 * a * math.exp(-(x - s) / 34) * math.cos((x - s) / 8.2) for s,
            a in ((70, .8), (215, 1), (360, .85), (505, 1)) if x >= s)) for x in np.arange(-20, 632, 4.)]
    t.draw(lambda p: p.line(beat, 11), "blue", h=4, bevel=1.7, gloss=.8)
    t.draw(lambda p: p.dash((349, 592), (349, 660), 9, 14, 14), "gray", h=1.8, bevel=1.3)
    feet(t, (("vibrun-1", 744, 690, False, 6), ("vibrun-2", 892, 764, True, -6)), 408)

def pulseride(t):
    """The rider, the heartbeat the wheelchair listens to, and the effort it keeps in a healthy range"""
    a = fig("pulseride")
    a = np.dstack([gaussian_filter(a[..., i], .5) for i in range(3)])
    k = 1.04
    a = np.dstack([zoom(a[..., i], k, order=1) for i in range(3)])
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    lum = a.mean(2)
    sat = a.max(2) - a.min(2)
    lab, n = label(lum < .93)
    body = binary_dilation(lab == np.bincount(lab.ravel())[1:].argmax() + 1, iterations=1)
    P = lambda m: place(gaussian_filter(m.astype(float), .9), 352, 452)
    blue = body & (B - R > .12) & (B < .85)
    red = body & (R - B > .35) & (R > .55) & (G < .38)
    skin = body & (R - B > .08) & ~red & (lum > .33)
    grey = body & (sat < .10) & (lum > .40)
    dark = body & (lum <= .40) & ~blue & ~red
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    sign = (abs(xx - 396) < 32) & (abs(yy - 202) < 34)
    blue &= ~sign
    dark &= ~sign
    grey = (grey & ~sign) | (sign & (xx < 392) & body)      # drop the Bluetooth sign
    for m, col, h in ((grey, "gray", 2.8), (skin, "skin", 3.), (blue, "blue", 3.8), (dark, "object", 4.8), (red, "red", 4.6)):
        t.ink(P(m), col, h=h, bevel=1.4, gloss=.3)
    beat = [(-20, 882), (250, 882), (286, 856), (318, 882), (360, 882), (384, 908), (420, 752), (456, 950), (484, 882),
            (548, 882), (592, 842), (638, 882), (1020, 882)]
    t.draw(lambda p: p.line(beat, 15), "red", h=4.4, bevel=1.9, gloss=1)
    t.draw(lambda p: (p.dash((640, 150), (940, 150), 8), p.dash((640, 262), (940, 262), 8)), "gray", h=1.8, bevel=1.3)
    wave_ = [(640, 330), (676, 268), (712, 206), (750, 190), (790, 226), (832, 232), (872, 192), (908, 178), (940, 204)]
    t.draw(lambda p: p.line(spline(wave_), 15), "blue", h=4.2, bevel=1.8, gloss=.8)
    heart = [(16 * math.sin(q) ** 3, -(13 * math.cos(q) - 5 * math.cos(2 * q) - 2 * math.cos(3 * q) - math.cos(4 * q)))
            for q in np.linspace(0, 2 * math.pi, 90)]
    t.draw(lambda p: p.poly([(800 + u * 4.1, 610 + v * 4.1) for u, v in heart]), "red", h=7, bevel=2.6, gloss=1)
    t.draw(lambda p: [p.line([(800 + r * math.cos(q), 604 + r * math.sin(q)) for q in np.linspace(-.62, .62, 24)], 10)
            for r in (108, 146)] + [p.line([(800 - r * math.cos(q), 604 + r * math.sin(q)) for q in np.linspace(-.62, .62, 24)],
            10) for r in (108,)], "sky", h=3, bevel=1.6)

def endurl(t):
    """A ring of traffic where a few robot cars absorb a sudden brake, so the wave inside dies out instead of spreading"""
    x, y, r, w = 500, 500, 402, 122
    on = lambda a: (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), a + 180)
    t.draw(lambda p: p.ring(x, y, r + w / 2, w), "road", h=-4, bevel=2)
    a = np.linspace(0, 360, 23)[:-1]
    robots, seen = range(6, 10), range(10, 15)
    t.draw(lambda p: p.poly(circle(x, y, r + w / 2 - 12, a[10] - 8, a[14] + 8) + circle(x, y, r - w / 2 + 12, a[14] + 8,
            a[10] - 8)), "blue", h=1.2, bevel=1.6, alpha=.62)
    cars(t, [(*on(q), "red" if i in robots else "sky" if i in seen else "white") for i, q in enumerate(a)], 82, h=4.4)
    wave_ = lambda amp: [(232 + 536 * u, 500 + amp * math.exp(-3.1 * u) * math.sin(2 * math.pi * 2.55 * u))
            for u in np.linspace(0, 1, 72)]
    for amp, col, k in ((205, "sky", 15), (122, "blue", 15)):
        t.draw(lambda p: p.line(wave_(amp), k), col, h=3.6, bevel=1.8, gloss=.6)
    t.draw(lambda p: p.line(wave_(34), 19), "red", h=5, bevel=2, gloss=1)

def road_picture(t, y, h, tones, noise=0, x0=60, x1=940, seed=3, blot=None):
    """the same stretch of road from the paper, cut into four papers; noise breaks it up"""
    q = fig("autojoin") @ np.array([.30, .59, .11])
    q = gaussian_filter(q, 1.1)
    q = zoom(q, (h / q.shape[0], (x1 - x0) / q.shape[1]), order=1)
    frame = mask(lambda p: p.box(x0, y - h / 2, x1, y + h / 2, 18))
    P = place(q, (x0 + x1) / 2, y)
    cuts = np.percentile(q, (22, 50, 76))
    if noise:
        r = np.random.default_rng(seed)
        n = zoom(r.standard_normal((84, 84)), N / 84, order=0)[:N, :N]
        P = P + noise * n
    t.ink(frame, tones[0], h=2.4, bevel=1.7)
    for c, col in zip(cuts, tones[1:]):
        t.ink(step(c - .02, c + .02, P) * frame, col, h=1.5, bevel=1.1)
    if blot:
        r = np.random.default_rng(seed + 1)
        k = zoom((r.random((84, 84)) < blot).astype(float), N / 84, order=0)[:N, :N]
        t.ink(k * frame, "red", h=2.2, bevel=1.1, gloss=.6)

def autojoin(t):
    """A corrupted view goes in; the network learns to clean it up and to steer, both at once"""
    tones = ("road", "blue", "sky", "pale")
    neck, half, top, mid, low = 385, 325, 346, 500, 654
    side = lambda a, b, u, v: [(neck - a, u), (neck + a, u), (neck + b, v), (neck - b, v)]
    t.draw(lambda p: p.poly(side(half, 66, top, mid + 1)), "blue", h=4.2, bevel=2, gloss=.4)
    t.draw(lambda p: p.poly(side(66, half, mid - 1, low)), "sky", h=4.2, bevel=2, gloss=.4)
    t.draw(lambda p: arrow(p, [(neck + 40, mid), (662, mid)], 20, 46), "line", h=4.6, bevel=1.8, over=True)
    t.draw(lambda p: p.dot(neck, mid, 40), "white", h=5, bevel=2, over=True)
    road_picture(t, 188, 270, tones, noise=.15, blot=.07)
    road_picture(t, 812, 270, tones)
    wheel(t, 818, 500, 138, lean=-24)

def carl(t):
    """The robot car reads the gaps ahead and knows which stage of a jam it is driving into: forming, congested, leaving, or free"""
    for x, spots in zip((128, 376, 624, 872), ((112, 234, 390, 588), (112, 236, 360, 484, 608, 732), (112, 344, 540, 700),
            (112, 364, 618))):
        t.draw(lambda p: (p.box(x - 86, -40, x - 74, 1040), p.box(x + 74, -40, x + 86, 1040)), "gray", h=2, bevel=1.5)
        t.draw(lambda p: p.poly([(x - 16, 830), *circle(x, 850, 806, -90 - 7.6, -90 + 7.6, 30), (x + 16, 830)]), "sky", h=2.2,
                bevel=1.7, alpha=.62)
        t.draw(lambda p: p.line(circle(x, 850, 806, -90 - 7.6, -90 + 7.6, 30), 9), "blue", h=2, bevel=1.4)
        cars(t, [(x, q, 0, "blue") for q in spots] + [(x, 898, 0, "red")], 112, h=5)

def mtc_pixels(c):
    """The figure-eight road, and the coarse picture the cars learn from"""
    c.scale = (1000 / 1100, 110)
    x, y, r = 432, 372, 158
    arc = lambda cx, cy, a, b: [(cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t)))
            for t in np.linspace(a, b, 90)]
    loop = [(x, y + r)] + arc(x + r, y - r, 180, 450) + [(x - r, y)] + arc(x - r, y + r, -90, -360)
    c.draw(lambda p: p.line(loop, 78), "road", h=-4.4, bevel=1.8)
    on = lambda cx, cy, t, q: (cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t)), t + (180 if q else 0))
    cars(c, [(*on(x + r, y - r, t, 1), "white") for t in (200, 246, 292, 338, 24, 70)] + [(*on(x - r, y + r, t, 0), "white")
            for t in (-112, -204, -250, -296, -342)] + [(*on(x - r, y + r, -158, 0), "red"), (x, y + 92, 180, "white"),
            (x - 92, y, 90, "white")], 62, h=3.8)
    d = 74
    c.draw(lambda p: p.box(x - d, y - d, x + d, y + d, 10, w=11), "red", h=5, bevel=1.5, gloss=1)
    n, s = 9, 44
    x0, y0 = 880 - n * s - 74, 1100 - n * s - 74
    c.draw(lambda p: (p.line([(x + d - 4, y + d), (x0 + n * s - 6, y0)], 6), p.line([(x - d + 4, y + d), (x0 + 6, y0)], 6)),
            "red", h=1.6, bevel=1.2, alpha=.65)
    c.draw(lambda p: p.box(x0 - 20, y0 - 20, x0 + n * s + 20, y0 + n * s + 20, 18), "white", h=6, bevel=2.2)
    a = fig("mtc-pixels").mean(2)
    cy, cx, w = int(a.shape[0] * .470), int(a.shape[1] * .528), 124
    q = a[cy - w:cy + w, cx - w:cx + w]
    b = q.shape[0] // n
    v = np.array([[q[i * b:(i + 1) * b, j * b:(j + 1) * b].mean() for j in range(n)] for i in range(n)])
    v = (v - v.min()) / (v.max() - v.min())
    for lo, hi, col in ((0, .30, "road"), (.30, .58, "blue"), (.58, .86, "sky"), (.86, 1.01, "pale")):
        c.draw(lambda p: [p.box(x0 + j * s + 2, y0 + i * s + 2, x0 + (j + 1) * s - 2, y0 + (i + 1) * s - 2, 5)
                for i in range(n) for j in range(n) if lo <= v[i, j] < hi], col, h=2.8, bevel=1.3)

def chatgpt_its(t):
    """A question in plain words, and an answer that runs traffic on a ring, at an intersection, and through a bottleneck"""
    t.draw(lambda p: (p.box(44, 44, 610, 318, 66), p.poly([(120, 300), (108, 398), (232, 306)])), "sheet", h=7, bevel=2.6)
    t.draw(lambda p: [p.line([(112, q), (e, q)], 22) for q, e in ((122, 540), (182, 500), (242, 372))], "gray", h=2, bevel=1.5)
    t.draw(lambda p: (p.box(92, 392, 956, 916, 76), p.poly([(880, 890), (900, 980), (760, 906)])), "blue", h=7, bevel=2.8,
            gloss=.4)
    x, y, r = 318, 604, 138
    on = lambda a, back=0: (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), a + 180)
    t.draw(lambda p: p.ring(x, y, r + 30, 60), "road", h=-3, bevel=1.8)
    cars(t, [(*on(a), "red" if i == 4 else "white") for i, a in enumerate(np.linspace(0, 360, 11)[:-1])], 54, h=3.6)
    u, v, w = 716, 604, 66
    t.ink(soft(mask(lambda p: (p.box(u - 176, v - w / 2, u + 176, v + w / 2), p.box(u - w / 2, v - 168, u + w / 2, v + 168))),
            7), "road", h=-3, bevel=1.8)
    cars(t, [(u - 128, v + 16, 90, "white"), (u - 72, v + 16, 90, "white"), (u + 124, v - 16, -90, "white"),
            (u + 68, v - 16, -90, "red"), (u + 16, v + 118, 0, "white"), (u - 16, v - 116, 180, "white")], 48, h=3.4)
    t.draw(lambda p: p.poly([(152, 802), (470, 802), (590, 824), (896, 824), (896, 866), (590, 866), (470, 888), (152, 888)]),
            "road", h=-3, bevel=1.8)
    cars(t, [(196, 823, 90, "white"), (268, 866, 90, "white"), (330, 823, 90, "white"), (412, 862, 90, "red"),
            (556, 845, 90, "white"), (660, 845, 90, "white"), (802, 845, 90, "white")], 48, h=3.4)

def dqs(t):
    """One four-legged robot, and the map of the many different ways its species learned to walk"""
    a = fig("dqs")
    k = N / a.shape[1]
    a = np.dstack([zoom(a[..., i], k, order=1) for i in range(3)])
    a = a[-N:] if a.shape[0] >= N else a
    ref = np.array([(238,220,90),(196,212,60),(140,196,76),(240,92,76),(244,160,48),(248,112,160),(180,72,196),(60,176,240),
            (255,255,255)]) / 255
    names = ["sky", "pale", "gray", "blue", "land", "sky", "line", "blue"]
    tall = [3.0, 2.2, 3.6, 5.0, 2.0, 2.6, 4.2, 5.4]
    pick = ((a[:, :, None] - ref[None, None]) ** 2).sum(3).argmin(2)
    t.ink(np.clip(step(.62, .42, a.max(2)) * 1.2, 0, 1), "gray", h=-1.6, bevel=1.2, alpha=.5)
    for i in range(8):
        t.ink(gaussian_filter(median_filter(((pick == i) & (a.max(2) > .60)).astype(np.uint8), 5).astype(float), .9), names[i],
                h=tall[i], bevel=1.5, gloss=.25)
    x, y = 500, 520
    legs = [[(425, 450), (300, 285), (196, 470)], [(575, 450), (700, 285), (804, 470)], [(415, 570), (232, 480), (130, 770)],
            [(585, 570), (768, 480), (870, 770)]]
    t.draw(lambda p: ([p.line(q, 116) for q in legs], [p.dot(*k, 58) for q in legs for k in q], p.dot(x, y, 186)), "sheet", h=5,
            bevel=2.8, over=True)
    for q in legs:
        t.draw(lambda p: p.line(q[1:], 52), "object", h=6.5, bevel=2.4, gloss=.5, over=True)
        t.draw(lambda p: p.line(q[:2], 58), "blue", h=7.5, bevel=2.6, gloss=.6, over=True)
        t.draw(lambda p: p.dot(*q[1], 21), "white", h=2.4, bevel=1.6)
    t.draw(lambda p: p.dot(x, y, 142), "red", h=11, bevel=3.6, gloss=1, over=True)

def dc_motor(t):
    """A motor turns a real steering wheel through a chain, and from any starting angle it learns to settle on the target"""
    x, y, r = 640, 318, 262
    mx, my = 156, 236
    small, big = 62, 118
    r_ = np.random.default_rng(4)
    target = 806
    for i, o in enumerate(np.r_[np.linspace(-150, -22, 6), np.linspace(24, 152, 6)]):
        tau, k = r_.uniform(80, 210), r_.uniform(.0, 5)
        pts = [(q, target + o * math.exp(-max(q - 40, 0) / tau) + k * math.sin(q / 23 + i) * math.exp(-q / 420))
                for q in np.arange(-20, 1021, 13)]
        t.draw(lambda p: p.line(pts, 9), "sky" if i % 2 else "blue", h=2.6, bevel=1.5, gloss=.5)
    t.draw(lambda p: p.dash((0, target), (1000, target), 8, 26, 20), "gray", h=1.2, bevel=1.2, alpha=.0)
    t.draw(lambda p: p.box(mx - 116, my - 96, mx + 104, my + 96, 26), "gray", h=5, bevel=2.4, gloss=.5)
    t.draw(lambda p: [p.box(mx - 116, my + q, mx + 104, my + q + 9, 4) for q in (-60, 52)], "line", h=1.4, bevel=1.2, alpha=.5)
    tooth = lambda cx, cy, R, n: [((cx + (R + (9 if j % 2 else 0)) * math.cos(math.pi * (j + e) / n)),
            cy + (R + (9 if j % 2 else 0)) * math.sin(math.pi * (j + e) / n)) for j in range(2 * n) for e in (.12, .88)]
    t.draw(lambda p: p.poly(tooth(x, y, big, 24)), "gray", h=3.4, bevel=1.9, gloss=.5)
    lean = math.asin((big - small) / math.dist((mx, my), (x, y)))
    base = math.atan2(y - my, x - mx)
    for s in (-1, 1):
        n = base + s * (math.pi / 2 + lean) if s > 0 else base - (math.pi / 2 + lean)
        a, b = (mx + (small + 6) * math.cos(n), my + (small + 6) * math.sin(n)), (x + (big + 6) * math.cos(n),
                y + (big + 6) * math.sin(n))
        t.draw(lambda p: p.dash(a, b, 19, 13, 23), "line", h=4.4, bevel=1.7, gloss=.6)
    t.draw(lambda p: p.poly(tooth(mx, my, small, 14)), "object", h=7, bevel=2.2, gloss=.6, over=True)
    t.draw(lambda p: p.dot(mx, my, 20), "gray", h=2.4, bevel=1.5)
    wheel(t, x, y, r, lean=14, rim=.19)
    t.draw(lambda p: p.dot(930, target, 34), "red", h=8, bevel=2.2, gloss=1, over=True)

def black_box(t):
    """Traffic sensors across the Los Angeles road network, and a forecast thrown off by an attack on a few of them"""
    a = fig("black-box")
    k = N / a.shape[1]
    a = np.dstack([zoom(a[..., i], k, order=1) for i in range(3)])[:N, :N]
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    dot = step(.18, .40, G - (R + B) / 2)
    minor = step(.78, .40, a.mean(2)) * (1 - dot)
    t.ink(gaussian_filter(minor, .9), "sky", h=1.2, bevel=1, alpha=.55)
    freeways = [[(-10, 2), (62, 102), (128, 168), (168, 212)],
            [(18, 214), (50, 230), (110, 232), (150, 232), (188, 216), (218, 203), (274, 180), (321, 158), (346, 134),
            (408, 75), (440, 66), (531, 34), (580, -10)], [(130, 236), (128, 300), (122, 342), (143, 380), (160, 420),
            (157, 500), (150, 586), (170, 660)], [(440, -10), (433, 70), (446, 148), (447, 250), (444, 290), (424, 330),
            (412, 362), (411, 404), (436, 462), (458, 512), (520, 580), (590, 660)],
            [(326, 38), (362, 100), (372, 130), (380, 170), (370, 255), (372, 336), (360, 396), (352, 440), (378, 490),
            (374, 552), (370, 660)], [(188, 216), (245, 258), (306, 300), (331, 332), (372, 336), (424, 330)],
            [(-10, 388), (56, 365), (122, 342), (150, 343), (240, 324), (292, 336), (340, 398), (411, 404), (470, 408)],
            [(574, -10), (572, 70), (601, 132), (606, 300), (590, 332), (598, 416), (612, 480), (606, 560), (640, 660)],
            [(-10, 512), (46, 502), (116, 510), (157, 500), (340, 498), (378, 490), (470, 410)],
            [(54, 228), (55, 344), (48, 502)]]
    t.draw(lambda p: [p.line([(u / .64, v / .64) for u, v in q], 13) for q in freeways], "line", h=4, bevel=1.7, gloss=.5)
    lab, n = label(dot > .4)
    pts = [np.argwhere(lab == i + 1).mean(0) for i in range(n) if (lab == i + 1).sum() > 14]
    hit = [i for i in range(len(pts)) if i % 3 == 0]
    t.draw(lambda p: [p.dot(q[1], q[0], 15) for i, q in enumerate(pts) if i not in hit], "blue", h=5, bevel=1.7, gloss=1,
            over=True)
    t.draw(lambda p: [p.dot(q[1], q[0], 19) for i, q in enumerate(pts) if i in hit], "red", h=6.4, bevel=1.8, gloss=1,
            over=True)
    t.draw(lambda p: p.box(54, 640, 946, 946, 44), "sheet", h=10, bevel=3.2, over=True)
    flow = lambda q: 868 - 150 * math.exp(-((q - 270) / 92) ** 2) - 128 * math.exp(-((q - 690) / 120) ** 2) - 18 * math.sin(q / 60)
            
    wrong = lambda q: flow(q) + (step(540, 640, q) * (92 * math.sin((q - 560) / 62) + 30))
    xs = np.arange(104, 900, 11.)
    t.draw(lambda p: p.dash((545, 676), (545, 912), 7, 18, 18), "gray", h=1.6, bevel=1.3)
    t.draw(lambda p: p.line([(q, flow(q)) for q in xs], 14), "blue", h=4, bevel=1.7, gloss=.8)
    t.draw(lambda p: p.line([(q, float(np.clip(wrong(q), 676, 912))) for q in np.arange(545, 900, 11.)], 14), "red", h=5,
            bevel=1.8, gloss=1)

# ---------------------------------------------------------------- the projects

def documint(t):
    """A Python function, the docstring written for it, and the python that wrote it"""
    fold = 130
    page = [(96, 50), (740 - fold, 50), (740, 50 + fold), (740, 930), (96, 930)]
    t.draw(lambda p: p.poly(page), "sheet", h=6, bevel=2.4)
    t.draw(lambda p: p.poly([(740 - fold, 50), (740 - fold, 50 + fold), (740, 50 + fold)]), "sky", h=3, bevel=1.8)
    row = lambda p, y, x0, x1: p.line([(x0, y), (x1, y)], 22)
    t.draw(lambda p: (row(p, 170, 168, 236), row(p, 700, 226, 300)), "blue", h=2.6, bevel=1.6)
    t.draw(lambda p: row(p, 170, 282, 520), "line", h=2.6, bevel=1.6)
    t.draw(lambda p: (row(p, 560, 226, 470), row(p, 630, 226, 398), row(p, 700, 346, 470)), "gray", h=2, bevel=1.5)
    t.draw(lambda p: p.box(196, 222, 690, 500, 22), "pale", h=1.6, bevel=1.7)
    quote = lambda p, y: [p.box(226 + i * 40 + j * 15, y, 235 + i * 40 + j * 15, y + 30, 4) for i in range(3) for j in range(2)]
    t.draw(lambda p: (quote(p, 246), quote(p, 446)), "red", h=2.8, bevel=1.4, gloss=.6)
    t.draw(lambda p: (row(p, 318, 238, 640), row(p, 366, 238, 590), row(p, 414, 238, 500)), "red", h=2.8, bevel=1.6, gloss=.6)
    body = np.array(spline([(960, 900), (850, 958), (690, 950), (570, 880), (600, 772), (742, 744), (880, 700), (908, 580),
            (812, 508), (690, 520)], 40))
    u = np.linspace(0, 1, len(body))
    fat = 47 * np.clip(u / .30, .12, 1) ** .7
    t.draw(lambda p: [p.dot(*q, k + 13) for q, k in zip(body, fat)] + [p.dot(664, 526, 72)], "sheet", h=4, bevel=2.4, over=True)
    t.draw(lambda p: [p.dot(*q, k) for q, k in zip(body, fat)] + [p.poly(turn(rrect(142, 104, 50), 664, 524, math.radians(8)))],
            "blue", h=9, bevel=3.4, gloss=.8, over=True)
    at, L = walk(body)
    band = lambda d, k: [beside(at(d), s * k * .72, a) for s, a in ((-1, -9), (1, -9), (1, 9), (-1, 9))]
    t.draw(lambda p: [p.poly(band(d, 47)) for d in np.arange(L * .30, L - 70, 47)], "sky", h=1.8, bevel=2.2, alpha=.9)
    t.draw(lambda p: [p.line(q, 8) for q in ([(594, 530), (556, 534)], [(556, 534), (536, 518)], [(556, 534), (538, 552)])],
            "red", h=3, bevel=1.3, gloss=1)
    t.draw(lambda p: p.dot(646, 504, 17), "white", h=2.4, bevel=1.4)
    t.draw(lambda p: p.dot(641, 505, 8), "object", h=1.4, bevel=1.1)

def ai_assignments(t):
    """A notebook to run cell by cell, with a small network inside, made for graduate courses"""
    t.draw(lambda p: p.box(190, 60, 900, 860, 40), "pale", h=4, bevel=2.2)
    t.draw(lambda p: p.box(76, 150, 786, 952, 40), "sheet", h=9, bevel=2.6, over=True)
    for y, rows in ((226, ((248, 560), (248, 470))), (838, ((248, 640), (248, 540)))):
        t.draw(lambda p: p.dot(166, y + 22, 44), "blue", h=4.4, bevel=2, gloss=.7)
        t.draw(lambda p: p.poly([(152, y - 2), (152, y + 46), (192, y + 22)]), "white", h=1.8, bevel=1.3)
        t.draw(lambda p: [p.line([(a, y + i * 46), (b, y + i * 46)], 22) for i, (a, b) in enumerate(rows)], "gray", h=2,
                bevel=1.5)
    col = lambda x, n, gap=116: [(x, 554 + (i - (n - 1) / 2) * gap) for i in range(n)]
    net = [col(180, 3), col(350, 4), col(520, 4), col(690, 2)]
    t.draw(lambda p: [p.line([a, b], 6) for l, m in zip(net, net[1:]) for a in l for b in m], "gray", h=1.4, bevel=1.2,
            alpha=.7)
    way = [net[0][1], net[1][2], net[2][1], net[3][0]]
    t.draw(lambda p: p.line(way, 14), "blue", h=3, bevel=1.7, gloss=.7)
    for l, c in zip(net, ("sky", "blue", "blue", "sky")):
        t.draw(lambda p: [p.dot(*q, 37) for q in l], c, h=6.4, bevel=2.2, gloss=.7, over=True)
    t.draw(lambda p: p.dot(*way[-1], 41), "red", h=7.4, bevel=2.2, gloss=1, over=True)
    x, y = 770, 170
    t.draw(lambda p: p.poly([(x - 108, y + 20), (x + 108, y + 20), (x + 100, y + 128),
            *[(x + 100 * math.cos(q), y + 128 + 34 * math.sin(q)) for q in np.linspace(0, math.pi, 30)], (x - 100, y + 128)]),
            "line", h=8, bevel=2.6, gloss=.4, over=True)
    t.draw(lambda p: p.poly([(x, y - 104), (x + 222, y), (x, y + 104), (x - 222, y)]), "object", h=12, bevel=3, gloss=.5,
            over=True)
    t.draw(lambda p: p.line([(x, y), (x + 158, y + 40), (x + 166, y + 158)], 13), "red", h=4, bevel=1.7, gloss=1)
    t.draw(lambda p: (p.dot(x, y, 17), p.box(x + 146, y + 150, x + 186, y + 226, 14)), "red", h=5, bevel=1.9, gloss=1)

def barterbaron(t):
    """A listing site where a laptop bag is traded for a coffee maker, with no money in between"""
    win = mask(lambda p: p.box(44, 74, 956, 926, 46))
    t.ink(win, "sheet", h=7, bevel=2.6)
    yy = np.arange(N)[:, None]
    t.ink(win * step(.6, -.6, yy - 186.), "object", h=2.4, bevel=1.7)
    for x, c in ((110, "red"), (162, "sky"), (214, "gray")):
        t.draw(lambda p: p.dot(x, 131, 18), c, h=2.6, bevel=1.6, gloss=.7)
    t.draw(lambda p: p.box(292, 102, 900, 160, 29), "white", h=2, bevel=1.6)
    t.draw(lambda p: (p.ring(850, 128, 17, 7), p.line([(862, 140), (874, 152)], 8)), "gray", h=1.8, bevel=1.2)
    t.draw(lambda p: (p.box(96, 350, 448, 742, 34), p.box(552, 350, 904, 742, 34)), "pale", h=2, bevel=1.9)
    # the bag
    t.draw(lambda p: p.line([(206, 494), (206, 446), (226, 422), (318, 422), (338, 446), (338, 494)], 21), "line", h=4.6,
            bevel=1.9)
    t.draw(lambda p: p.box(142, 486, 402, 690, 30), "blue", h=7, bevel=2.6, gloss=.4, over=True)
    t.draw(lambda p: p.poly([(142, 506), (152, 490), (392, 490), (402, 506), (402, 560), (380, 588), (164, 588), (142, 560)]),
            "object", h=3.4, bevel=2, gloss=.4)
    t.draw(lambda p: p.box(248, 566, 296, 616, 10), "white", h=3, bevel=1.6, gloss=.8)
    # the coffee maker
    t.draw(lambda p: (p.box(626, 402, 832, 474, 18), p.box(752, 402, 832, 696, 16), p.box(616, 660, 842, 700, 14)), "object",
            h=7, bevel=2.4, gloss=.4, over=True)
    t.draw(lambda p: p.poly([(650, 474), (728, 474), (714, 502), (664, 502)]), "line", h=5, bevel=1.8)
    jug = mask(lambda p: p.poly([(650, 526), (728, 526), (742, 580), (738, 652), (640, 652), (636, 580)]))
    t.ink(soft(jug, 5), "white", h=5, bevel=2)
    t.ink(soft(jug, 5) * step(-1, 1, yy - 580.), "blue", h=1.6, bevel=1.4, gloss=.8)
    t.draw(lambda p: p.dot(794, 438, 14), "red", h=2.4, bevel=1.4, gloss=1)
    bow = lambda x0, y0, x1, y1, cy: [((1 - u) ** 2 * x0 + 2 * u * (1 - u) * 500 + u * u * x1,
            (1 - u) ** 2 * y0 + 2 * u * (1 - u) * cy + u * u * y1) for u in np.linspace(0, 1, 40)]
    t.draw(lambda p: arrow(p, bow(290, 326, 716, 322, 160), 24, 58), "red", h=6, bevel=2.2, gloss=1, over=True)
    t.draw(lambda p: arrow(p, bow(710, 766, 284, 770, 932), 24, 58), "red", h=6, bevel=2.2, gloss=1, over=True)

def steering_angle(t):
    """The road through a windshield, half lost to snow and blocky pixels, and the wheel still held at the right angle"""
    im = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(im)
    v = (470, 432)
    d.polygon([(-10, 440), (-10, 330), (120, 250), (240, 330), (400, 190), (560, 330), (680, 262), (820, 352), (1010, 236),
            (1010, 440)], fill=1)
    d.rectangle([0, 432, N, N], fill=2)
    d.polygon([(v[0] - 14, 432), (v[0] + 14, 432), (1120, N), (-180, N)], fill=3)
    for a, b in ((.03, .10), (.17, .30), (.42, .62), (.80, 1.0)):
        d.polygon([(v[0] + s * (3 + 15 * q), 432 + 568 * q) for s, q in ((-1, a), (1, a), (1, b), (-1, b))], fill=4)
    C = np.asarray(im).copy()
    k = 63
    r = np.random.default_rng(6)
    for i in range(0, N, k):
        for j in range(567, N, k):
            C[i:i + k, j:j + k] = C[min(i + k // 2, N - 1), min(j + k // 2 + int(r.integers(-20, 20)), N - 1)]
    for i, (c, h) in enumerate((("pale", 0), ("blue", 3.4), ("land", 1.6), ("gray", -1.6), ("white", 1.8))):
        t.ink(gaussian_filter((C == i).astype(float), 1.), c, h=h, bevel=1.5)
    lines = lambda p: [p.line([(q, 0), (q, N)], 4) for q in range(567, N, k)] + [p.line([(567, q), (N, q)], 4)
            for q in range(0, N, k)]
    t.draw(lines, "white", h=-1.4, bevel=1.1, alpha=.35)
    t.draw(lambda p: [p.dot(r.uniform(0, 560), r.uniform(20, 860), r.uniform(8, 19)) for _ in range(52)], "white", h=4.4,
            bevel=1.8, over=True)
    wheel(t, 500, 800, 312, lean=-22, rim=.19)

def latent_representation(t):
    """Pong under attack: the noise stops at the filter in the middle, and the player on the right wins 21 to 0"""
    t.draw(lambda p: p.box(46, 66, 954, 934, 54), "road", h=6, bevel=2.8, gloss=.2)
    r = np.random.default_rng(9)
    s = 30
    font = {"0": "111101101101111", "1": "010110010010111", "2": "111001111100111"}
    digit = lambda p, c, x, y: [p.box(x + (i % 3) * 25, y + (i // 3) * 25, x + (i % 3) * 25 + 23, y + (i // 3) * 25 + 23, 4)
            for i, q in enumerate(font[c]) if q == "1"]
    cells = [(x, y) for x in range(70, 470, s) for y in range(90, 910, s) if r.random() < .62 * (1 - (x - 70) / 520) ** 1.25]
    for c, share in (("gray", .40), ("blue", .30), ("sky", .15), ("red", .15)):
        pick = [q for q in cells if r.random() < share]
        t.draw(lambda p: [p.box(x + 2, y + 2, x + s - 2, y + s - 2, 5) for x, y in pick], c, h=2.4, bevel=1.4, alpha=.92)
    t.draw(lambda p: [p.box(486, y, 514, y + 46, 6) for y in range(104, 900, 74)], "white", h=3.4, bevel=1.7, gloss=.4)
    t.draw(lambda p: (digit(p, "0", 300, 124),), "white", h=4.4, bevel=1.6, over=True)
    t.draw(lambda p: (digit(p, "2", 620, 124), digit(p, "1", 712, 124)), "white", h=3.4, bevel=1.6)
    t.draw(lambda p: p.box(118, 560, 156, 758, 9), "white", h=5.4, bevel=2, gloss=.6, over=True)
    t.draw(lambda p: p.box(844, 356, 882, 554, 9), "blue", h=5.4, bevel=2, gloss=.7)
    for i in range(4):
        t.draw(lambda p: p.box(566 + i * 58 - 18, 634 - i * 44 - 18, 566 + i * 58 + 18, 634 - i * 44 + 18, 6), "red", h=2.2,
                bevel=1.5, alpha=.20 + .16 * i)
    t.draw(lambda p: p.box(772, 430, 824, 482, 8), "red", h=7, bevel=2, gloss=1)

def hyperparameter(t):
    """Computers in a ring share one grid of settings, each trying its own part, until the best one turns up"""
    x, y, R = 500, 500, 376
    at = [(x + R * math.cos(math.radians(q)), y + R * math.sin(math.radians(q))) for q in range(-90, 270, 60)]
    t.draw(lambda p: p.ring(x, y, R + 6, 12), "gray", h=2, bevel=1.6)
    t.draw(lambda p: [p.line([(x + 205 * math.cos(math.radians(q)), y + 205 * math.sin(math.radians(q))), a], 9) for q,
            a in zip(range(-90, 270, 60), at)], "sky", h=1.8, bevel=1.4)
    for a, b in at:
        t.draw(lambda p: (p.box(a - 112, b - 92, a + 112, b + 62, 22), p.box(a - 20, b + 50, a + 20, b + 92, 4),
                p.box(a - 62, b + 82, a + 62, b + 104, 10)), "object", h=8, bevel=2.6, gloss=.4, over=True)
        t.draw(lambda p: p.box(a - 92, b - 72, a + 92, b + 42, 10), "pale", h=-1.6, bevel=1.6)
        n = [[(a - 56, b - 42), (a - 56, b + 12)], [(a, b - 52), (a, b - 15), (a, b + 22)], [(a + 56, b - 15)]]
        t.draw(lambda p: [p.line([u, v], 6) for l, m in zip(n, n[1:]) for u in l for v in m], "blue", h=1.4, bevel=1.1,
                alpha=.7)
        t.draw(lambda p: [p.dot(*q, 12.5) for l in n for q in l], "blue", h=3, bevel=1.5, gloss=.6)
    g = 74
    best = (3, 1)
    cells = [(i, j, math.exp(-((j - best[0]) ** 2 / 3.4 + (i - best[1]) ** 2 / 3.4))) for i in range(5) for j in range(5)
            if abs(i - 2) + abs(j - 2) < 4]
    for lo, hi, c in ((0, .16, "gray"), (.16, .5, "sky"), (.5, .99, "blue"), (.99, 2, "red")):
        t.draw(lambda p: [p.dot(x + (j - 2) * g, y + (i - 2) * g, 15 + 21 * q) for i, j, q in cells if lo <= q < hi], c, h=7
                if c == "red" else 5, bevel=2, gloss=.9)

def printer_3d(t):
    """Three towers, three pairs of arms, and one part growing layer by layer under the nozzle"""
    t.draw(lambda p: p.box(484, 90, 516, 800, 6), "gray", h=3, bevel=1.9, gloss=.4)
    t.draw(lambda p: p.poly([(72, 862), (928, 862), (500, 742)]), "gray", h=4, bevel=2.2, gloss=.3)
    t.draw(lambda p: p.box(72, 856, 928, 926, 12), "object", h=7, bevel=2.4, gloss=.4)
    t.draw(lambda p: p.d.ellipse(p.p([(292, 776), (708, 846)]), fill=255), "pale", h=3, bevel=1.8)
    t.draw(lambda p: [p.line(spline([(585, 110), (668, 236), (628, 408), (506, 548)], 14), 9)], "red", h=2.2, bevel=1.4)
    cx = 500
    for i in range(9):
        y = 812 - i * 24
        w = 74 + 62 * math.sin(math.pi * (i + 1.6) / 11.5)
        t.draw(lambda p: p.box(cx - w, y - 11, cx + w, y + 11, 11), "sky" if i % 2 else "blue", h=4, bevel=1.9, gloss=.5,
                over=True)
    heads = ((150, 322), (850, 430), (500, 236))
    hub = (500, 552)
    for (a, b), e in zip(heads, (-62, 62, 0)):
        for s in (-13, 13):
            t.draw(lambda p: p.line([(a + (s if e == 0 else 0), b + (0 if e == 0 else s)),
                    (hub[0] + e + (s if e == 0 else 0), hub[1] + (0 if e == 0 else s * .8))], 10), "line", h=4.4, bevel=1.7,
                    gloss=.6)
    t.draw(lambda p: (p.box(130, 120, 170, 860, 8), p.box(830, 120, 870, 860, 8)), "object", h=6, bevel=2.2, gloss=.5,
            over=True)
    t.draw(lambda p: p.poly([(72, 144), (928, 144), (500, 66)]), "gray", h=5, bevel=2.2, gloss=.3, over=True)
    t.draw(lambda p: p.box(72, 138, 928, 190, 12), "object", h=9, bevel=2.4, gloss=.4, over=True)
    t.draw(lambda p: [p.box(a - 44, b - 36, a + 44, b + 36, 10) for a, b in heads], "blue", h=9, bevel=2.4, gloss=.8, over=True)
    t.draw(lambda p: p.box(hub[0] - 84, hub[1] - 19, hub[0] + 84, hub[1] + 19, 15), "object", h=7, bevel=2.2, gloss=.5,
            over=True)
    t.draw(lambda p: p.poly([(cx - 27, 568), (cx + 27, 568), (cx + 8, 606), (cx - 8, 606)]), "red", h=6, bevel=1.9, gloss=1,
            over=True)

TILES = {"alphatransit": alphatransit, "decor": decor, "sparse": sparse, "joint-pedestrian": joint_pedestrian, "beacon": beacon,
        "vibrun": vibrun, "pulseride": pulseride, "endurl": endurl, "autojoin": autojoin, "carl": carl,
        "mtc-pixels": mtc_pixels, "chatgpt-its": chatgpt_its, "dqs": dqs, "dc-motor": dc_motor, "black-box": black_box,
        "documint": documint, "ai-assignments": ai_assignments, "barterbaron": barterbaron, "steering-angle": steering_angle,
        "latent-representation": latent_representation, "hyperparameter": hyperparameter, "3d-printer": printer_3d}

def make(name):
    tile = Tile()
    TILES[name](tile)
    tile.press().save(f"{OUT}/{name}.webp", quality=84, method=6)
    return name

if __name__ == "__main__":
    if sys.argv[1:] == ["--captions"]:
        print(json.dumps({name: draw.__doc__ for name, draw in TILES.items()}, indent=1))
        sys.exit()
    with Pool(min(6, os.cpu_count())) as pool:
        for name in pool.imap(make, sys.argv[1:] or TILES):
            print(name, "done")
