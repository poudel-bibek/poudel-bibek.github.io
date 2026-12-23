"""Morning and night pictures for the end of each page.

    python3 build.py                          once, to prepare the 3D terrain
    python3 scenes.py <page> <light|dark>     writes site/img/mountains/<page>-<light|dark>.webp

Every page is one of Bibek's photos. At night home, publications, projects and blog are the same photos relit, and
teaching is the 3D model of the same view. Each pair lines up exactly, so the site can
fade from one to the other like a sunrise."""
import os, subprocess, sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_opening, find_objects, gaussian_filter, gaussian_filter1d, grey_closing, label, map_coordinates, median_filter

HERE = os.path.dirname(os.path.abspath(__file__)); WORK = HERE + "/build"; OUT = os.environ.get("OUT", HERE + "/../site/img/mountains")
PHOTOS = HERE + "/photos"; PAD = 220      # open sky added above each photo
def lin(s): return np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
def srgb(x): return np.where(x <= .0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - .055)
def film(x): x = np.maximum(x, 0); return np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1)
def ease(t): t = np.clip(t, 0, 1); return t * t * t * (t * (6 * t - 15) + 10)
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
LUM = np.array([.2126, .7152, .0722]); PAGE = {"light": np.ones(3), "dark": lin(np.array([0x1e, 0x1f, 0x21]) / 255)}; MOON = np.array([.93, .975, 1.06])

# ---------------------------------------------------------------- photos
def photo(n, W):
    im = Image.open(f"{PHOTOS}/banner-{n}.jpg").convert("RGB")
    if n == 5: s = np.asarray(im).astype(np.float32); m = np.zeros((500, 1600)); m[488:, 236:308] = 1; m = gaussian_filter(m, 3)[..., None]; im = Image.fromarray((s * (1 - m) + np.roll(s, -90, 1) * m).astype("uint8"))      # a leaf at the lens
    return np.asarray(im.resize((W, W * 500 // 1600), Image.LANCZOS)).astype(np.float32) / 255
def snap(rgb, ridge, k, reach):
    """pull a rough ridgeline onto the strongest edge near it"""
    g = gaussian_filter(rgb.mean(2), .8 * k); e = np.abs(np.gradient(g, axis=0)); H, W = e.shape; r = int(reach * k); o = np.arange(-r, r + 1); y = np.clip((ridge[None] + o[:, None]).astype(int), 0, H - 1)
    w = np.take_along_axis(e, y, 0) * np.exp(-(o / (r * .7)) ** 2)[:, None]; return gaussian_filter1d(median_filter(ridge + o[w.argmax(0)], int(7 * k) | 1), .8 * k)
HOME = [(0,280),(20,283),(60,256),(110,228),(150,203),(190,204),(230,235),(265,236),(300,256),(350,262),(385,248),(440,226),(520,210),(580,206),(640,160),(690,132),(730,140),(760,137),(800,150),(830,160),(870,182),(900,160),(930,130),(965,102),(1000,122),(1030,142),(1060,165),(1078,178),(1088,184),(1092,215),(1100,228),(1123,225),(1150,237),(1173,253),(1187,257),(1203,255),(1227,267),(1240,262),(1273,248),(1323,235),(1353,225),(1410,217),(1433,220),(1467,212),(1507,200),(1540,193),(1557,189),(1570,196),(1600,185)]
def ridge(n, rgb):
    W = rgb.shape[1]; k = W / 1600; X = np.arange(W) / k
    if n == 1: r = np.interp(X, *zip(*HOME)) * k; return np.where((X < 1076) | (X > 1125), snap(rgb, r, k, 6), r)
    if n == 5: r = np.load(f"{PHOTOS}/ridge5.npy"); return np.interp(X, np.arange(1600), r) * k      # traced once; its skyline is too soft to find reliably
    if n in (2, 4, 5):
        top, thr = {2: (190, .03), 4: (100, .022), 5: (45, .026)}[n]; g = gaussian_filter(rgb.mean(2), 1.2 * k); e = np.abs(np.gradient(g, axis=0)) + np.abs(np.gradient(g, axis=1)); e[:int(top * k)] = 0
        return snap(rgb, gaussian_filter1d(median_filter(np.argmax(e > thr / k, axis=0).astype(float), int(11 * k) | 1), 2 * k), k, 7)
    m = gaussian_filter(rgb, (1.5 * k, 1.5 * k, 0)); rock = ~((m[..., 2] - m[..., 0] > .035) | (m.mean(2) > .72)); h, y0 = int(40 * k), int(60 * k)
    c = np.cumsum(rock[::-1], 0)[::-1]; share = (c - np.vstack([c[h:], np.zeros((h, W))]))[y0:] / h; r = y0 + np.where((share > .8).any(0), (share > .8).argmax(0), 300 * k); return snap(rgb, gaussian_filter1d(median_filter(r.astype(float), int(31 * k) | 1), 3 * k), k, 8)
def line(X, pts, k): return np.interp(X, *zip(*pts))[None] * k

def photo_morning(n, W):
    """the photo itself, its sky thinning out into the white page"""
    k = W / 1600; P = int(PAD * k); s = photo(n, W); r = (np.interp(np.arange(W) / k, *zip(*[p for p in HOME if p[0] < 1070 or p[0] > 1230])) * k if n == 1 else ridge(n, s)); level, below, above = {1: (.55, 120, 42), 2: (.50, 7, 0), 3: (.55, 24, 2), 4: (.42, 18, 3), 5: (.60, 18, 3)}[n]
    top = np.repeat(gaussian_filter1d(s[:int(12 * k)].mean(0, keepdims=True), 60 * k, axis=1), P, 0); im = np.concatenate([top, s]); y = np.arange(len(im))[:, None]
    t = np.clip((y - P) / (60 * k), 0, 1)[..., None]; im = gaussian_filter(im, (14 * k, 30 * k, 0)) * (1 - t) + im * t
    rp = gaussian_filter1d(r, (45 if n == 1 else 3) * k)[None] + P; deep = np.clip(1.25 - gaussian_filter(im.mean(2), 12 * k) * 1.6, 0, 1) * (1 - ease((y - 60 * k) / (rp - 60 * k))) * .85      # deep blue turns gray when it thins out
    im = im * (1 - deep[..., None]) + np.array([.42, .66, .88]) * deep[..., None]
    if n == 2: rim = step(-.02, .07, im[..., 2] - im[..., 0]) * step(6 * k, 2 * k, np.abs(y - rp)); clear = np.maximum(1 - step(-1 * k, 1.5 * k, y - rp), rim)[..., None] * .94; im = im * (1 - clear) + (np.array([.47, .665, .88]) * (1 - ease(y / rp.mean()))[..., None] + np.array([.585, .735, .90]) * ease(y / rp.mean())[..., None]) * clear      # a clean morning blue instead of thinned-out navy
    if n in (2, 4, 5):                                                                                     # keep the sunrise gold, lose the orange
        g = (im @ LUM)[..., None]; w = step(.10, .45, im[..., :1] - im[..., 2:]); im = im * (1 - w * .42) + (g * np.array([1.06, 1.0, .86])) * w * .42
    sky = ease(y / rp.mean()) * level; return im, sky + (1 - sky) * ease((y - rp + above * k) / (below * k))

def photo_night(n, W, seed):
    k = W / 1600; P = int(PAD * k); X = np.arange(W) / k; s = photo(n, W); Y = lin(s) @ LUM; h = len(s); H = h + P; r = ridge(n, s); yy = np.arange(h)[:, None]; down = yy - r[None]
    warm = gaussian_filter(s[..., 0] - s[..., 2], .8 * k); sky = 1 - step(-1 * k, 1 * k, down - {1: 1.0, 2: .6, 3: 3.0}[n] * k); cloud = np.zeros((h, W))
    amount, radius = {1: (.30, 26), 2: (.42, 22), 3: (.10, 26)}[n]; Y = gaussian_filter(Y, .8 * k) if n == 3 else Y; wide = gaussian_filter(Y, radius * k); Yc = np.clip(Y * (1 + amount * np.clip((Y - wide) / (wide + .10), -.8, 1)), 0, 1.1)
    if n == 1:
        seam = np.exp(-((X - 1094) / 16) ** 4)[None]; sky = sky * (1 - seam) + gaussian_filter(sky, (5 * k, 8 * k)) * seam                  # where the last ridge disappears into cloud
        snowline = line(X, [(0,292),(100,288),(200,280),(300,288),(420,276),(560,280),(620,248),(700,216),(860,214),(1000,208),(1090,200),(1100,100),(1600,100)], k); snow = step(16 * k, -16 * k, yy - snowline)
        ground = .30 * np.power(Yc, 1.5) * (1 - snow) + .335 * np.power(np.clip(Yc / .93, 0, 1.1), .86) * snow
        near = step(0, 6 * k, yy - line(X, [(0,378),(95,376),(330,336),(560,330),(850,345),(1080,345),(1190,350),(1600,222)], k)); ground = ground * (1 - .35 * near)
        band = step(.015, .075, warm) * step(.20, .44, Y) * step(-7 * k, 5 * k, yy - line(X, [(0,262),(330,262),(560,262),(600,205),(700,200),(800,201),(870,192),(940,197),(1000,191),(1060,182),(1090,170),(1100,0),(1600,0)], k)) * step(9 * k, -9 * k, yy - line(X, [(0,312),(330,312),(560,312),(620,290),(1100,292),(1225,268),(1600,200)], k))
        above = np.clip(np.minimum(yy, r[None] - 6 * k), 0, h - 1).astype(int); clamp = lambda a: np.take_along_axis(a, above, 0)                     # read the cloud from just above the ridge, so its edge stays clean
        cloud = np.maximum(gaussian_filter(band, .7 * k), step(-.24, -.10, clamp(warm)) * sky); Yl = gaussian_filter(Y, .6 * k); light = .012 + .105 * np.power(np.clip(clamp(Yl) * sky + Yl * (1 - sky), 0, 1), 1.35)
    elif n == 2: ground = .262 * np.power(Yc, 1.12); light = 0 * Y
    else:
        ground = .150 * np.power(Yc, 1.10) * (1 - .30 * step(.02, .12, s[..., 1] - s[..., 2])) * (.45 + .55 * step(2 * k, 16 * k, down)); cloud = gaussian_filter(step(.08, .42, Y - np.percentile(Y[sky > .9], 35)) * (sky > .5), 2 * k) * .6; light = .010 + .045 * np.power(np.clip(Y, 0, 1), 1.35)
    ground = ground[..., None] * MOON + .0041 * np.array([.95, 1, 1.12]) + np.exp(-np.clip(down, 0, None) / (150 * k))[..., None] * np.array([.0022, .0028, .0040]) * {1: .8, 2: .6, 3: .35}[n]
    cloud = cloud * step(4 * k, {1: 85, 3: 120}.get(n, 90) * k, yy); up = lambda a, v=0.: np.concatenate([np.full((P,) + a.shape[1:], v, a.dtype), a]); sky, cloud, light, ground = up(sky, 1.), up(cloud)[..., None], up(light)[..., None] * MOON, up(ground)
    return night_sky(W, H, r.mean() + P, seed, {1: 1., 2: .85, 3: .8}[n], cloud, light, ground, sky)

# ---------------------------------------------------------------- night sky
def stars(W, H, seed, n=1000, top=.10, full=.42):
    """a natural spread of brightness, thinning out towards the text"""
    r = np.random.default_rng(seed); im = np.zeros((H, W, 3), np.float32); k = W / 1600
    for _ in range(n):
        x, y = r.uniform(3, W - 4), r.uniform(0, H - 4); m = min(1., .045 * r.pareto(1.25) + .05) * (.85 * step(top, full, y / H) + .15 * step(top * .4, full, y / H)); tint = np.array([1, 1, 1]) + np.array([.10, 0, -.12]) * r.normal(0, .6)
        if m < .02: continue
        s = (.50 + .42 * m) * k; a = int(4 * s + 2); u = np.arange(max(0, int(x) - a), min(W, int(x) + a + 1)); v = np.arange(max(0, int(y) - a), min(H, int(y) + a + 1)); g = np.exp(-((u - x) ** 2) / (2 * s * s))[None] * np.exp(-((v - y) ** 2) / (2 * s * s))[:, None]
        if m > .45: g = g + .05 * np.exp(-np.hypot(u[None] - x, v[:, None] - y) / (2.2 * s))
        im[np.ix_(v, u)] += (g * m * .62)[..., None] * tint
    return im
def night_sky(W, H, horizon, seed, glow, cloud, light, ground, sky, early=False):
    y = np.arange(H)[:, None]; t = ease(np.clip(y / horizon, 0, 1.15) / 1.15)[..., None]; base = PAGE["dark"] + np.array([.0085, .0105, .0150]) * glow * t; st = stars(W, H, seed, 1500, .03, .22) if early else stars(W, H, seed); m = sky[..., None]
    c = (base + st * (1 - np.clip(cloud * 1.7, 0, 1))) * m + ground * (1 - m); c = c * (1 - cloud * .93) + np.maximum(light, base * m * 1.02) * cloud * .93
    a = np.maximum(ease(y / (horizon * .72)) * np.ones((1, W)), np.clip(st.max(2) * 14, 0, 1) * step(.05, .3, y / H)); return srgb(np.maximum(c, 0)) + np.random.default_rng(1).normal(0, .0035, (H, W, 1)), np.maximum(a, 1 - sky)

# ---------------------------------------------------------------- 3D model
VIEWS = {"teaching": dict(cam="0 3363.5 1191.3 -3.823 1493.57 1458.39 366.57 -0.0072", y=(35, 500))}
def model(page, W, sun, haze, fog, spp):
    v = VIEWS[page]; f = f"{WORK}/_{page}_{sun[0]}_{W}.lay"; y0, y1 = v["y"]; subprocess.run([WORK + "/render", WORK + "/pokhara.f32", "6400", "5200", "10", "-28000", "-1000", *v["cam"].split(), str(W), str(y0), str(y1), str(spp), str(sun[0]), str(sun[1]), str(haze[0]), str(haze[1]), "4600", f, "0", str(fog)], check=True, capture_output=True)
    L = np.fromfile(f, np.float32).reshape(int((y1 - y0) * W / 1600), W, 10); os.remove(f); return L
def shade(L, sun, sky, haze, mist, snow, rock, veg): return sum(L[..., i:i + 1] * np.array(a) * np.array(b) for i, a, b in ((1, snow, sun), (2, rock, sun), (3, veg, sun), (4, snow, sky), (5, rock, sky), (6, veg, sky))) + L[..., 7:8] * np.array(haze) + L[..., 8:9] * np.array(mist)
def match_photo(L, y0, k):
    """nudge the model so its skyline sits exactly on the photo's"""
    want = ridge(5, photo(5, L.shape[1])) - y0 * k; have = (L[..., 0] > .5).argmax(0).astype(float); d = gaussian_filter1d(median_filter(want - have, int(15 * k) | 1), 5 * k); y = np.arange(L.shape[0])[:, None]; w = 1 - step(20 * k, 190 * k, y - want[None]); yy = y - d[None] * w; xx = np.broadcast_to(np.arange(L.shape[1])[None], yy.shape)
    return np.dstack([map_coordinates(L[..., i], [yy, xx], order=1, mode="nearest") for i in range(10)])
def frame(L, y0, W): k = W / 1600; H = int((500 + PAD) * k); F = np.zeros((H, W, L.shape[2]), np.float32); a = int((y0 + PAD) * k); F[a:a + len(L)] = L[:H - a]; return F
def model_night(page, W, seed, spp):
    k = W / 1600; y0 = VIEWS[page]["y"][0]; L = model(page, W, (104, 20), (260, 15), -1, spp); L = match_photo(L, y0, k); F = frame(L, y0, W); H = len(F)
    c = shade(F, (.44, .475, .54), (.034, .039, .050), (.026, .0295, .037), (.0205, .0230, .0285), (.90, .92, .95), (.155, .15, .145), (.022, .025, .023)); a = F[..., 0]; c = c * (1 - .55 * step(9, 2.5, F[..., 9:10]) * (F[..., 8:9] < .5)); c = c / np.maximum(a, 1e-3)[..., None] + .0026 * np.array([.95, 1, 1.12]); top = (a > .5).argmax(0); return night_sky(W, H, top.mean(), seed, 1., np.zeros((H, W, 1)), np.zeros((H, W, 3)), c, 1 - a)
# ---------------------------------------------------------------- Bhujung village
HILL = [(250,121),(330,101),(430,81),(465,68),(490,43),(516,26),(560,19),(620,12),(700,5),(780,-3),(880,-13),(1000,-25),(1120,-38),(1240,-50),(1360,-60),(1480,-68),(1600,-74)]      # the far ridge, carried on above the frame
EDGE = [(0,60),(40,82),(100,104),(160,112),(185,124),(290,130),(312,150),(326,176),(352,178),(366,160),(410,150),(455,166),(475,192),(530,188),(570,206),(620,214),(660,236),(690,240),(760,238),(830,254),(900,284),(950,272),(985,262),(1020,274),(1060,302),(1090,288),(1110,328),(1150,330),(1200,360),(1260,382),(1330,406),(1390,432),(1440,462),(1500,482),(1600,496)]      # roughly where the village ends
def village(W):
    k = W / 1600; P = int(PAD * k); s = photo(6, W); X = np.arange(W) / k; yy = np.arange(len(s))[:, None]; return k, P, s, X, yy
def village_morning(W):
    """first sun over the roofs, the valley still full of mist"""
    k, P, s, X, yy = village(W); top = np.repeat(gaussian_filter1d(s[:int(12 * k)].mean(0, keepdims=True), 60 * k, axis=1), P, 0); im = np.concatenate([top, s]); y = np.arange(len(im))[:, None]; t = np.clip((y - P) / (60 * k), 0, 1)[..., None]; im = gaussian_filter(im, (14 * k, 30 * k, 0)) * (1 - t) + im * t
    im = np.clip(im, 0, 1) ** .86; g = (im @ LUM)[..., None]; w = step(.10, .45, im[..., :1] - im[..., 2:]); im = im * (1 - w * .30) + (g * np.array([1.05, 1., .88])) * w * .30; a = ease(y / (P + 150 * k)); x = (X / 1600)[None, :, None]; mist = np.array([.80, .87, .94]) * (1 - x) + np.array([.985, .945, .87]) * x
    far = step(330 * k, 40 * k, y - P)[..., None] * step(.30, .46, gaussian_filter(im.mean(2), 3 * k))[..., None]; im = im * (1 - far * .62) + mist * far * .62; return im, a * np.ones((1, W))
def village_night(W, seed):
    """moonlight on the slate, and people home for the evening"""
    k, P, s, X, yy = village(W); h = len(s); H = h + P; Y = lin(s) @ LUM; x = np.arange(W)[None]; rng = np.random.default_rng(seed); edge = np.interp(X, *zip(*EDGE)) * k
    # the village is whatever differs from the misty hill just above it
    rows = np.clip((edge[None] - np.linspace(26, 64, 12)[:, None] * k), 0, h - 1).astype(int); back = np.median(gaussian_filter(s, (2 * k, 2 * k, 0))[rows, x], 0); back = gaussian_filter1d(back, 16 * k, axis=0); differ = np.sqrt(((gaussian_filter(s, (.5 * k, .5 * k, 0)) - back[None]) ** 2).sum(2))
    reach = np.interp(X, [0, 244, 256, 338, 350], [34, 34, 5, 5, 34])[None] * k; near = step(.085, .17, differ) * step(-reach, -.6 * reach, yy - edge[None]); near = np.maximum(near, step(40 * k, 62 * k, yy - edge[None])); near = np.maximum(near, gaussian_filter(grey_closing(near, (int(5 * k), int(5 * k))), .5 * k) * step(-8 * k, 10 * k, yy - edge[None]))
    wide = gaussian_filter(Y, 18 * k); Yc = np.clip(Y * (1 + .40 * np.clip((Y - wide) / (wide + .06), -.8, 1.2)), 0, 1); tint = lin(s) / np.maximum(Y, 1e-3)[..., None]; rim = step(30 * k, 0, yy - edge[None]); moonlit = (.285 * Yc ** 1.04 * (1 - .45 * rim))[..., None] * MOON * (.86 + .14 * np.clip(tint, 0, 2.2)) + .0042 * np.array([.95, 1, 1.12])
    # windows: small dark openings in lit walls, switched on house by house
    g = s.mean(2); around = gaussian_filter(g, 5 * k); wall = (gaussian_filter(s[..., 0] - s[..., 2], 4 * k) > .055) & (around > .235) & (yy > edge[None] + 10 * k); hat = grey_closing(g, (int(13 * k), int(9 * k))) - g; l, n = label(binary_opening((hat > .15) & (g < around * .78) & wall, np.ones((int(2 * k), int(2 * k))))); home = rng.random((h // int(46 * k) + 2, W // int(70 * k) + 2)); glow = np.zeros((h, W)); lit = 0
    for i, o in enumerate(find_objects(l)):
        q = l[o] == i + 1; hh, ww = q.shape[0] / k, q.shape[1] / k; ring = g[max(0, o[0].start - int(3 * k)):o[0].stop + int(3 * k), max(0, o[1].start - int(4 * k)):o[1].stop + int(4 * k)]
        if not (4.5 <= hh <= 13 and 2.5 <= ww <= 9 and q.mean() > .55 and ww < hh * 1.15 and np.percentile(ring, 80) > .34) or home[o[0].start // int(46 * k), o[1].start // int(70 * k)] < .16 or rng.random() < .12: continue
        glow[o] = np.maximum(glow[o], q * rng.uniform(.6, 1.)); lit += 1
    glow = np.clip(gaussian_filter(glow, .75 * k) * 1.5, 0, 1)
    for a, b, m in ((1010, 214, 5), (1235, 262, 7), (1480, 236, 6), (1390, 342, 6)):
        for _ in range(m): u, v = a + rng.normal(0, 26), b + rng.normal(0, 9); glow = glow + rng.uniform(.10, .30) * np.exp(-((x - u * k) ** 2 + (yy - v * k) ** 2) / (.85 * k) ** 2)      # hamlets across the valley
    glow = np.clip(glow, 0, 1); spill = 1.3 * gaussian_filter(glow, 5 * k) + 2.6 * gaussian_filter(glow, 17 * k) + 2.4 * gaussian_filter(glow, 48 * k); print("windows lit", lit)
    yf = np.arange(H)[:, None]; r = np.interp(X, *zip(*HILL)); rough = gaussian_filter1d(rng.standard_normal(W), 1.1 * k); r = (gaussian_filter1d(r, 5) + .9 * rough / rough.std()) * k; r[X < 250] = 9999; depth = np.clip((yf - P - np.minimum(r, 200 * k)[None]) / (430 * k), 0, 1); hill = (.0098 + .0085 * depth ** 1.2)[..., None] * np.array([.94, 1., 1.13]); up = lambda a, v=0.: np.concatenate([np.full((P,) + a.shape[1:], v), a])
    N = up(near)[..., None]; warmth = np.array([1., .74, .42]); full = up(moonlit) * N + hill * (1 - N); G = up(glow)[..., None]; full = full * (1 - G) + G ** .85 * np.array([.92, .66, .35]) + up(spill)[..., None] * warmth * (.018 + .62 * np.clip(up(Y), 0, .55)[..., None] * N); sky = (1 - up(near)) * step(1. * k, -1. * k, yf - P - r[None])
    return night_sky(W, H, 250 * k, seed, 1., np.zeros((H, W, 1)), np.zeros((H, W, 3)), full, sky, early=True)

if __name__ == "__main__":
    page, theme, W = sys.argv[1], sys.argv[2], int((sys.argv + [2400])[3]); n = {"home": 1, "publications": 2, "blog": 3, "teaching": 5}.get(page); spp = 8 if W < 2000 else 16; seed = {"home": 41, "publications": 42, "blog": 43, "teaching": 44, "projects": 45}[page]
    if page == "projects": rgb, a = village_morning(W) if theme == "light" else village_night(W, seed)
    elif theme == "light": rgb, a = photo_morning(n, W)
    else: rgb, a = model_night(page, W, seed, spp) if page in VIEWS else photo_night(n, W, seed)
    rgb, a = np.clip(rgb, 0, 1), np.clip(a, 0, 1); a = a if a.ndim == 2 else a[..., 0]; Image.fromarray((np.dstack([rgb, a]) * 255 + .5).astype("uint8"), "RGBA").save(f"{OUT}/{page}-{theme}.webp", quality=82, method=6)
    print(page, theme, os.path.getsize(f"{OUT}/{page}-{theme}.webp") // 1024, "KB")
