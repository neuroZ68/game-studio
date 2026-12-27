"""Step 1, normal Python (numpy, scipy, pillow): draws the fine relief and the fine colour of an old woman's skin as two maps of .08 mm a point -> REAL_HOME/out/relief.png, colour.png.
Places are metres on the UNTOUCHED scan (x sideways, z up, eyes at z = 0), depths are millimetres. real.py lays them on with p.detail(). man: change D['F'], D['FeL'] to 'M', 'MeL'.
Another person: first the seed (r = ...), then how many lines (each `range(...)`) and how deep (the last U(...) of each line; .1 fine, .4 deep), spots(620, ...) freckles, 420 little vessels, por = ... pores by zone."""
import os, math, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as G, zoom
from scipy.spatial import cKDTree
W_ = os.environ.get('REAL_HOME', os.path.dirname(os.path.abspath(__file__))); H = os.path.join(W_, 'out'); os.makedirs(H, exist_ok=True); K = os.path.join(W_, 'scan.npz'); r = np.random.default_rng(21); px = .00008
D = np.load(K); V = D['F'] - [0, 0, .5 * (D['FeL'][:, 2].min() + D['FeL'][:, 2].max())]; V = V[(V[:, 2] > -.21) & (V[:, 2] < .12) & (V[:, 1] < -.03)]
Y0, RR, U0, Z0, Z1 = -.03, .11, .1375, -.165, .085; W, Hh = int(2 * U0 / px), int((Z1 - Z0) / px)
fr = V[V[:, 1] < -.055]; o = np.argsort(fr[:, 1]); tree = cKDTree(fr[:, [0, 2]])
def uv(P):                                                     # face place (x, z) -> picture place
    P = np.asarray(P, float); d, i = tree.query(P, k=6); y = fr[i, 1].min(1); u = np.arctan2(P[:, 0], -(y - Y0)) * RR; return np.stack([(u + U0) / px, (Z1 - P[:, 1]) / px], 1)
CL = {k: Image.new('F', (W, Hh), 0.) for k in ('fine', 'mid', 'broad')}; SG = dict(fine=.00011, mid=.00022, broad=.00042); DR = {k: ImageDraw.Draw(v) for k, v in CL.items()}
def smooth(P, n=14):
    P = np.asarray(P, float); t = np.linspace(0, 1, len(P)); q = np.linspace(0, 1, n); c = [np.polyfit(t, P[:, j], min(len(P) - 1, 3)) for j in range(2)]; return np.stack([np.polyval(k, q) for k in c], 1)
def line(P, depth, kind='fine', wob=.00025, brk=.25):
    Q = smooth(P, max(8, int(np.linalg.norm(np.diff(np.asarray(P, float), axis=0), axis=1).sum() / .0009))); n = len(Q); w = G(r.normal(0, 1, (n, 2)), (1.6, 0)) * wob * 2.2; Q = uv(Q + w); t = np.linspace(0, 1, n); a = np.sin(np.pi * np.clip(t * .94 + .03, 0, 1)) ** .6 * np.clip(1 + brk * 2.4 * G(r.normal(0, 1, n), 1.3), .15, 1.7)
    wd = max(1, round(SG[kind] / px * 1.5))
    for i in range(n - 1): DR[kind].line([tuple(Q[i]), tuple(Q[i + 1])], fill=float(depth * (a[i] + a[i + 1]) / 2), width=wd)
rad = math.radians; U = r.uniform
for s in (1, -1):
    L = lambda P, *a, **k: line([(x * s, z) for x, z in P], *a, **k)
    for i in range(26):                                        # crow's feet: a fan, long ones and short ones, forked
        a = rad(U(-62, 48)); l = U(.007, .021) * (1 if i < 12 else .6) * (.7 if a > .1 else 1); c = np.array([.0465 + U(0, .003), -.001 + U(-.002, .002)]); d = np.array([math.cos(a), math.sin(a)]); b = U(-.0016, .0016) - .0012 * (a < 0); P = [c + d * .002, c + d * l * .5 + [0, b], c + d * l + [0, -.0012]]; L(P, U(.16, .42) * (1.1 if s > 0 else .9) * (1 if i % 3 < 2 else .6), ('broad', 'mid', 'fine')[i % 3])
        if r.random() < .5: e = a + rad(U(-28, 28)); L([c + d * l * .55, c + d * l * .55 + np.array([math.cos(e), math.sin(e)]) * l * .5], U(.06, .16))
    for i in range(20):                                        # under the eye: arcs along the lid, sinking to the outside
        z = -.0075 - .0011 * i + U(-.0005, .0005); a, b = .021 + U(0, .012), .036 + U(0, .013); f = lambda x: z - .0032 * (1 - ((x - .034) / .017) ** 2) - .06 * (x - .03); xs = np.linspace(a, b, 5); L([(x, f(x)) for x in xs], U(.07, .20) * (1 - .02 * i), 'fine' if i % 4 else 'mid')
    for i in range(120):                                       # crossing ones below it: crepe
        x, z = U(.020, .050), U(-.030, -.009); a = rad(U(-75, -25) if i % 2 else U(20, 70)); l = U(.002, .008); L([(x, z), (x + math.cos(a) * l * .5 + U(-.0004, .0004), z + math.sin(a) * l * .5), (x + math.cos(a) * l, z + math.sin(a) * l)], U(.04, .12))
    for i in range(13):                                        # upper lid: crepe folds
        z = .0062 + .0009 * i; a, b = .020 + U(0, .010), .036 + U(0, .012); xs = np.linspace(a, b, 5); L([(x, z + .0022 * (1 - ((x - .033) / .014) ** 2)) for x in xs], U(.05, .15))
    for i in range(26): x, z = U(.022, .046), U(.006, .016); l = U(.002, .005); a = rad(U(50, 130)); L([(x, z), (x + math.cos(a) * l, z + math.sin(a) * l)], U(.03, .08))
    for i in range(17):                                        # above the upper lip
        x = .0015 + i * .0016 + U(-.0006, .0006); zt = -.0455 - .10 * x + U(-.002, .002); L([(x, -.0565 - .12 * x), (x * 1.03 + U(-.0006, .0006), -.052 - .1 * x), (x * 1.10 + U(-.001, .001), zt)], U(.16, .42), 'mid' if i % 3 == 0 else 'fine')
    for i in range(11): x = .002 + i * .0022 + U(-.0007, .0007); L([(x, -.0800 + .15 * x), (x * 1.04, -.0835 + .1 * x), (x * 1.09, -.0880 + U(-.002, .002))], U(.06, .18))
    for i in range(260):                                       # cheeks: long weather lines from the ear down to the mouth, and across
        x, z = U(.030, .063), U(-.098, -.018); l = U(.006, .018) * (1 if x < .050 else .6); a = rad(-118 + 34 * (x - .03) / .04 + U(-14, 14)) if i % 5 < 3 else rad(-28 + U(-20, 20)); m = U(-.0009, .0009); L([(x, z), (x + math.cos(a) * l * .5 + m, z + math.sin(a) * l * .5 + m), (x + math.cos(a) * l, z + math.sin(a) * l)], U(.05, .16) * (.80 if x > .05 else .85), ('mid', 'fine', 'broad')[i % 3])
    for i in range(17):                                        # the creases of the lips: every 1.3 mm a deep one, fanning out, crossing the border here and there
        x = .0004 + i * .00132 + U(-.0004, .0004); d_ = U(.30, .62); L([(x * .98, -.0665), (x * 1.0 + U(-.0003, .0003), -.0615 - .06 * x), (x * 1.05 + U(-.0005, .0005), -.0575 + U(-.0010, .0022) - .10 * x)], d_ * .9, 'broad' if i % 3 else 'mid', brk=.45)
        x = .0009 + i * .00130 + U(-.0004, .0004); L([(x * .97, -.0690), (x * 1.0 + U(-.0004, .0004), -.0745 + .05 * x), (x * 1.06 + U(-.0006, .0006), -.0805 + U(-.0018, .0014) + .16 * x)], U(.32, .66), 'broad' if i % 3 else 'mid', brk=.45)
    for i in range(64): x = U(0, .0225); up_ = i % 2; z0 = -.0565 - .10 * x if up_ else -.0705; L([(x, z0), (x * 1.01 + U(-.0004, .0004), z0 - .0045), (x * 1.04 + U(-.0008, .0008), z0 - .0095 + .1 * x)], U(.16, .40), 'fine' if i % 2 else 'mid')
    for i in range(5): L([(.0065 + U(0, .002), -.004 - .002 * i), (.0095, -.0025 - .0022 * i), (.0130, -.004 - .0026 * i)], U(.05, .13))
    for i in range(6): x = .0045 + .0021 * i; L([(x, .001 + U(0, .004)), (x + .0008, .011), (x + U(-.001, .001), .018 + U(0, .010))], U(.08, .26) * (1 if i < 3 else .5), 'mid' if i < 2 else 'fine')
    for i in range(34): x, z = U(0, .045), U(-.165, -.118); l = U(.008, .028); L([(x, z), (x + l * .5, z + U(-.001, .002)), (x + l, z + U(0, .006))], U(.05, .20), 'mid' if i % 3 == 0 else 'fine')
    for i in range(36): x, z = U(0, .045), U(-.165, -.118); l = U(.004, .012); a = rad(U(55, 125)); L([(x, z), (x + math.cos(a) * l, z + math.sin(a) * l)], U(.04, .10))
for i in range(34):                                            # forehead
    x = U(-.050, .030); z = U(.024, .070); l = U(.010, .040); L2 = [(x + l * k, z + .0030 * math.sin((x + l * k) * 55 + z * 90) - 1.6 * (abs(x + l * k) - .02) ** 2 * (abs(x + l * k) > .02)) for k in np.linspace(0, 1, 5)]; line(L2, U(.06, .22), 'mid' if i % 3 == 0 else 'fine')
for i in range(620): x, z = U(-.055, .055), U(.018, .070); l = U(.0025, .009); a = rad((U(28, 52) if i % 2 else U(128, 152))); line([(x, z), (x + math.cos(a) * l, z + math.sin(a) * l)], U(.03, .085))
h = np.zeros((Hh, W), np.float32)                              # millimetres
for k, im in CL.items(): c = np.asarray(im, np.float32); s = SG[k] / px; g1 = G(c, s); h += -(g1 * 1.25 - G(c, s * 3.2) * .75)
wn = lambda s: (lambda q: q / q.std())(G(r.normal(0, 1, (Hh, W)).astype(np.float32), s))
zz = Z1 - (np.arange(Hh) + .5) * px; uu = (np.arange(W) + .5) * px - U0; uu, zz = np.meshgrid(uu.astype(np.float32), zz.astype(np.float32)); b2 = lambda u, z, a, b: np.exp(-((np.abs(uu) - u) / a) ** 2 - ((zz - z) / b) ** 2)
# every part of the face has its own grain: pores beside the nose, small ones on forehead and chin, none on the lids
wing = b2(.021, -.030, .012, .014); nose = b2(0, -.022, .012, .020); fore = b2(0, .045, .055, .020); chin = b2(0, -.098, .020, .012); cheek = b2(.050, -.045, .022, .030); lidz = np.clip(b2(.037, .0085, .017, .0065) * 1.4, 0, 1); bag = np.clip(b2(.038, -.0165, .018, .008) * 1.4, 0, 1); lipz = np.clip(b2(0, -.069, .024, .013) * 1.6, 0, 1); calm = np.clip(1 - .9 * lidz - .4 * bag, .1, 1)
h += (.0085 * wn(1.3) + .0115 * wn(3.2) + .013 * wn(9) * (.5 + .8 * cheek)) * calm
por = np.clip(1.0 * wing + .75 * nose + .30 * fore + .55 * chin + .34 * cheek + .07, 0, 1.15) * (1 - .95 * lidz) * (1 - .85 * bag) * (1 - lipz); st = .00086
for s_, dp, share in ((1.25, .085, .55), (1.9, .135, .30), (2.7, .150, .10)):                      # sizes of pores: sigma in points, depth in millimetres, how many of the places
    gx, gy = np.meshgrid(np.arange(0, W - 4, st / px), np.arange(0, Hh - 4, st / px * .9)); gx = np.clip(gx + r.uniform(-.55, .55, gx.shape) * st / px, 0, W - 1).astype(int).ravel(); gy = np.clip(gy + r.uniform(-.55, .55, gy.shape) * st / px, 0, Hh - 1).astype(int).ravel(); ok = r.random(len(gx)) < share * (.35 + .65 * np.clip(por[gy, gx], 0, 1)) * (1 if s_ < 2 else np.clip(por[gy, gx] * 1.3 - .25, 0, 1)); im = np.zeros((Hh, W), np.float32); im[gy[ok], gx[ok]] = r.uniform(.4, 1.2, ok.sum()) * por[gy[ok], gx[ok]]; h -= G(im, (s_ * 1.18, s_)) * (math.tau * s_ * s_ * 1.18) * dp
pores = np.clip(-(h - G(h, 9)) / .10, 0, 1)
h += .050 * wn(12) * b2(0, -.100, .018, .012); h = np.clip(h, -.5, .5); Image.fromarray(((h + .5) * 65535).astype(np.uint16)).save(os.path.join(H, 'relief.png'))
# colour: multiplies the skin colour; 0.5 = unchanged
C = np.ones((Hh, W, 3), np.float32); C *= (1 + .022 * wn(1.6) + .020 * wn(5) + .018 * wn(16) + .030 * wn(60))[..., None]
def spots(n, lo, hi, col, dens, soft):
    im = Image.new('F', (W, Hh), 0.); d = ImageDraw.Draw(im); m = 0
    while m < n:
        u, z = U(-.12, .12), U(-.16, .08)
        if r.random() > dens(abs(u), z): continue
        a, b = U(lo, hi) * (.4 + .6 * r.random()) / px, U(.6, 1.2); x, y = (u + U0) / px, (Z1 - z) / px; d.ellipse([x - a, y - a * b, x + a, y + a * b], fill=U(.35, 1.)); m += 1
    q = np.clip(G(np.asarray(im, np.float32), soft / px) * (1 + .3 * wn(4)), 0, 1)[..., None]; C[:] = C * (1 - q + q * np.array(col, np.float32))
sun = lambda u, z: .12 + .88 * np.exp(-((u - .045) / .035) ** 2 - ((z + .018) / .028) ** 2) + .55 * np.exp(-(u / .05) ** 2 - ((z - .045) / .022) ** 2) + .5 * np.exp(-(u / .02) ** 2 - ((z + .02) / .02) ** 2)
spots(620, .0002, .0008, (.78, .65, .57), sun, .00014); spots(34, .0010, .0024, (.82, .71, .62), sun, .0005); spots(6, .0024, .0040, (.80, .68, .58), lambda u, z: float(u > .05) * .9 + .05, .0004); spots(5, .0006, .0011, (.42, .28, .22), lambda u, z: float(z < -.02 and u > .02), .00012)
im = Image.new('F', (W, Hh), 0.); d = ImageDraw.Draw(im)      # broken little vessels: cheeks and wings of the nose
for i in range(420):
    if i % 3: u, z = r.normal(.050, .011), r.normal(-.034, .009)
    else: u, z = r.normal(.017, .005), r.normal(-.036, .006)
    a = U(0, 6.28); x, y = (u * r.choice([-1, 1]) + U0) / px, (Z1 - z) / px; f = U(.25, .9)
    for k in range(r.integers(5, 16)): a += r.normal(0, .5); x2, y2 = x + math.cos(a) * 4, y + math.sin(a) * 4; d.line([x, y, x2, y2], fill=f, width=1 + (i % 7 == 0)); x, y = x2, y2
q = np.clip(G(np.asarray(im, np.float32), .8) * 1.1, 0, .75)[..., None]; C = C * (1 - q + q * np.array([.86, .42, .40], np.float32))
dry = np.clip(wn(7) * .6 + wn(20) * .5, -1.4, 1.4)[..., None] * lipz[..., None]; C *= 1 + dry * np.array([.11, .13, .13], np.float32); C *= 1 - .20 * np.clip(b2(0, -.0645, .026, .0022), 0, 1)[..., None] * np.array([.5, 1, 1], np.float32); C *= 1 - pores[..., None] * por[..., None] * np.array([.10, .17, .19], np.float32)
grooves = np.clip(-h / .22, 0, 1)[..., None]; C = C * (1 - .34 * grooves + .34 * grooves * np.array([.80, .58, .52], np.float32)); Image.fromarray((np.clip(C * .5, 0, 1) * 255).astype(np.uint8)).save(os.path.join(H, 'colour.png'))
print('maps', W, Hh, h.min(), h.max())
