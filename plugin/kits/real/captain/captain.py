"""Step 2, Blender: a ferry captain of sixty, in her wheelhouse in the evening; an invented person.   blender -b --python captain.py -- quick|mid|full [portrait] [eyes]   (maps.py first; make.py does all)
Needs REAL_HOME with scan.npz and dl/ (top of real.py). quick 15 s a picture, mid 1 minute, full 2 to 3. She wears dress.py and stands in place.py.
Another person: seed in Real(...), then the sh(place, size, push) lines from top to bottom (metres; 1 to 4 mm is a lot), p.lids (degrees: 5 awake, 12 tired), tone and red in p.skin, iris in p.eyes, grey and melanin in hairmat, KNOT and framing() for the hair."""
import sys, os; H = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/') + '/'; W = os.environ.get('REAL_HOME', H).replace('\\', '/').rstrip('/') + '/'; sys.path[:0] = [H, H + '../'];   # real.py lies beside this folder
os.makedirs(W + 'out', exist_ok=True)
from real import *
from mathutils.bvhtree import BVHTree
SURF = W + 'dl/'; a = sys.argv[sys.argv.index('--') + 1:]; quick = 'quick' in a; midq = 'mid' in a; shots = [k for k in ('portrait', 'eyes') if k in a] or ['portrait', 'eyes']; OUT = W + 'out/'
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; t0 = time.time(); rn = np.random.default_rng(5)
YAW = 24
# ------------------------------------------------------------ the head: a scan of a young woman, forty years later
p = Real(W + 'scan.npz', man=0, seed=23, asym=1.15, low=1.10); sh = p.shape
sh((.064, -.090, .022), (.014, .030, .020), (-.0032, .001, 0)); sh((.050, -.105, -.054), (.018, .030, .017), (-.0040, .0035, 0)); sh((.056, -.110, -.022), (.014, .02, .012), (.0012, -.0012, .0008))      # temples, cheeks in; cheekbones out
sh((.043, -.108, -.099), (.015, .026, .012), (.0016, -.0012, -.0042)); sh((.031, -.112, -.112), (.012, .02, .008), (-.001, .001, .0022)); sh((.035, -.132, -.045), (.012, .020, .013), (.0008, -.0026, -.0014))                             # jowls, dent before them, cheeks sunk on the fold
sh((0, -.155, -.0545), (.026, .020, .0055), (0, .0018, -.0022)); sh((0, -.155, -.0815), (.022, .020, .0055), (0, .0004, .0020)); sh((.020, -.150, -.076), (.008, .020, .007), (0, .0016, .0012)); sh((.012, -.155, -.0590), (.005, .02, .004), (0, .0008, -.0004))                                       # thinner lips
sh((0, -.150, -.007), (.0075, .020, .009), (0, -.0030, 0)); sh((0, -.167, -.031), (.011, .025, .012), (0, -.0010, -.0040)); sh((.013, -.152, -.036), (.007, .015, .009), (-.0012, 0, -.0004)); sh((.0055, -.165, -.030), (.0045, .02, .010), (-.0006, 0, 0)); sh((.030, -.125, -.108), (.014, .03, .014), (-.0024, 0, .0004))   # nose: a ridge, longer, broader
sh((0, -.142, -.104), (.017, .022, .012), (0, -.0030, -.0024)); sh((0, -.100, -.124), (.026, .036, .014), (0, 0, -.0070)); sh((.012, -.080, -.160), (.006, .02, .035), (0, -.0036, 0))                                                 # chin, slack under it, cords of the neck
sh((.034, -.135, .0125), (.017, .020, .0050), (0, -.0008, -.0022)); sh((.042, -.128, .010), (.010, .020, .0050), (0, -.0008, -.0022)); sh((.021, -.13, .010), (.007, .015, .006), (0, .0022, .0004)); sh((.030, -.128, -.0155), (.012, .02, .0050), (0, -.0018, -.0010)); sh((.026, -.128, -.0245), (.012, .02, .0050), (0, .0022, 0))   # heavy lids, bags, the hollow under them
sh((.075, -.045, -.048), (.012, .03, .012), (.0010, 0, -.0050))
sh((0, -.156, -.0600), (.024, .020, .0055), (0, .0022, -.0006)); sh((0, -.157, -.0790), (.012, .02, .005), (0, -.0008, 0)); sh((.0270, -.140, -.0665), (.009, .02, .007), (.0036, .0022, .0060), both=False); sh((.043, -.126, -.033), (.017, .025, .0125), (.0010, -.0044, .0044), both=False); sh((.036, -.130, -.0165), (.016, .02, .0050), (0, -.0012, .0016), both=False); sh((-.043, -.126, -.034), (.016, .025, .012), (-.0004, -.0014, .0012), both=False); sh((.036, -.130, -.050), (.010, .02, .012), (.0010, -.0016, .0016), both=False); sh((-.0265, -.140, -.0675), (.009, .02, .007), (-.0016, .0014, .0030), both=False); sh((-.030, -.135, .020), (.016, .02, .008), (0, 0, .0016), both=False)     # dry humour: one corner of the mouth, one brow
p.lids({1: 12.0, -1: 9.5}, {1: 8.5, -1: 3.0}); p.wrinkles(1.0, folds=.5)
p.relax((.0305, -.137, -.0610), (.0050, .02, .0060), .8); p.relax((-.0305, -.137, -.0650), (.0045, .02, .0050), .5)
w = ease(-p.R[:, 2], .110, .185); ph = math.radians(-14) * w; x, y = p.V[:, 0].copy(), p.V[:, 1] + .02; p.V[:, 0] = x * np.cos(ph) - y * np.sin(ph); p.V[:, 1] = x * np.sin(ph) + y * np.cos(ph) - .02; p.V[:, 2] += -.05 * w * p.V[:, 0]; p.normals()      # shoulders turned away from the head
print('shape', round(time.time() - t0, 1), flush=True)
# ------------------------------------------------------------ skin, with the drawn relief on top
grey = (.30, .27, .25); p.scalp = lambda recede=0., sides=1.: (lambda R: ease(R[:, 2] - np.interp(R[:, 1], [-.155, -.135, -.115, -.100, -.085, -.070, -.055, -.040, -.018, .004, .03, .08], [.0580, .0530, .0445, .034, .019, -.003, -.026, -.010, .010, -.010, -.062, -.085]) - .0016 * p.no(p.V, .010) - .0010 * p.no(p.V, .004), -.009, .024) * (~p.isin(4, 5)))(p.R)
p.lipshape = (.80, .90, .85); sk = p.skin(under=.38, hair=(.23, .20, .185), tone=(.50, .300, .215), red=1.75, age=1., freckles=.05, spots=.25, stubble=0, oily=.85, lips=.44, sss=.0016, pores=.62, dry=.75); p.detail(W + 'out/relief.png', W + 'out/colour.png')
# ------------------------------------------------------------ eyes
AIM = A([math.sin(math.radians(YAW - 1.5)) * 1.08, -.055 - math.cos(math.radians(YAW - 1.5)) * 1.08, -.036])                                          # the place both eyes look at: just beside the lens
p.eyes(iris=(.085, .100, .090), inner=(.135, .088, .038), target=AIM, pupil=.0019); lm = p.hairmat('lash', melanin=.90, red=.25); p.lashes(lm, up=92, low=40, long=.0050); p.tears()
bm = p.hairmat('brow', melanin=.84, red=.12, grey=.50, rough=.4); p.brows(bm, thick=1.05, n=640, dz=.0020, arch=.0008, tail=1.9, stray=.14, mess=.22, rad=.000034); p.brows(p.hairmat('wiry', melanin=.45, red=.05, grey=.85), thick=1.25, n=17, dz=.0024, arch=.0008, tail=1.5, long=1.75, mess=.38, rad=.000046)
# ------------------------------------------------------------ hair: combed back into a low knot, the wind has been at it
hm = p.hairmat('hair', melanin=.80, red=.10, grey=.70, rough=.30, vary=.25)
body = ~p.isin(4, 5); f_ = p.f[body[p.f].all(1) & (p.R[p.f][:, :, 2] > -.12).all(1)]; ids, inv = np.unique(f_, return_inverse=True); bvh = BVHTree.FromPolygons(p.V[ids].tolist(), inv.reshape(-1, 4).tolist())
KNOT = A([.050, .078, .002]); sc = p.scalp(0.) * (1 - .85 * ease(-p.R[:, 2], .000, .012) * (p.R[:, 1] < -.03))
def guides(n, mask, vol, step=16):
    P, Nn, R = p.scatter(mask, n); G_ = np.zeros((n, step, 3)); NN = np.zeros((n, step, 3)); layer = rn.random(n)
    for i in range(n):
        X = Vector(P[i]); nr = Vector(Nn[i]); tot = (Vector(KNOT) - X).length * 1.25; ds = tot / (step - 1); G_[i, 0] = P[i]; NN[i, 0] = nr; pos = X.copy(); side = rn.normal(0, .10)
        for k in range(1, step):
            d = Vector(KNOT) - pos; dist = d.length; up = Vector((0, 0, 1)) * (.42 * max(0, 1 - k / (step * .55)) if abs(P[i, 0]) < .055 else .10); d = d.normalized() + up; d = d - nr * d.dot(nr); d.normalize(); d = d + nr.cross(d) * side * (1 - k / step); pos = pos + d * ds
            q, m, _, _ = bvh.find_nearest(pos); nr = m if m.dot(pos - q) >= -1 else -m; pos = q; h = vol * (.04 + .96 * layer[i]) * ease(k / step, 0, .35) * (.45 + .55 * ease(q.z, .0, .07)); G_[i, k] = q + nr * h; NN[i, k] = nr
            if dist < .024: G_[i, k:] = G_[i, k] + (KNOT - G_[i, k]) * np.linspace(0, .7, step - k)[:, None]; NN[i, k:] = nr; break
    for _ in range(3): G_[:, 1:-1] = (G_[:, :-2] + 2 * G_[:, 1:-1] + G_[:, 2:]) / 4
    return P, G_, NN
def children(n, mask, GP, G_, NN, spread, mat, name, rad=.000040, wild=.0012, tip=.35):
    P, Nn, R = p.scatter(mask, n); m = G_.shape[1]; t = np.linspace(0, 1, m); Q = np.zeros((n, m, 3)); idx = np.zeros((n, 3), int); wt = np.zeros((n, 3))
    for i in range(0, n, 3000): d = ((P[i:i + 3000, None] - GP[None]) ** 2).sum(2); j = np.argpartition(d, 3, 1)[:, :3]; idx[i:i + 3000] = j; wt[i:i + 3000] = 1 / (np.take_along_axis(d, j, 1) + 1e-7)
    wt = wt ** 1.6; wt /= wt.sum(1, keepdims=True); Mv = (wt[:, :, None, None] * (G_[idx] - G_[idx][:, :, :1])).sum(1); Q = P[:, None] + Mv; own = idx[np.arange(n), wt.argmax(1)]; lock = G_[own] - Q; Q += lock * (spread * rn.uniform(.5, 1.1, n)[:, None] * ease(t, .05, .8)[None])[:, :, None]
    Nm = NN[own]; k1, k2, a1, a2 = rn.uniform(3, 9, n), rn.uniform(8, 20, n), rn.random(n) * 6.3, rn.random(n) * 6.3; T_ = np.gradient(Q, axis=1); T_ /= np.linalg.norm(T_, axis=2, keepdims=True) + 1e-9; B = np.cross(T_, Nm); am = np.abs(rn.normal(0, wild, n)); w1 = np.sin(k1[:, None] * t + a1[:, None]) - np.sin(a1)[:, None]; w2 = np.sin(k2[:, None] * t + a2[:, None]) - np.sin(a2)[:, None]; Q += (B * w1[:, :, None] + Nm * (.5 * np.abs(w1) + .25 * w2)[:, :, None]) * (am[:, None] * ease(t, 0, .3))[:, :, None]; Q[:, 0] -= Nn * .0006
    p.curves(name, Q, rad * rn.uniform(.75, 1.2, n), mat, tip)
GP, Gd, Gn = guides(700 if quick else 1500, sc, .0180); children(34000 if quick else 88000, sc * (1 + .8 * (p.R[:, 1] < -.05) + 1.6 * bell(p.R, (0, -.120, .070), (.060, .030, .022))), GP, Gd, Gn, .72, hm, 'hair'); children(2200, sc * 1., GP, Gd, Gn, .15, hm, 'loose', rad=.000032, wild=.0050)
edge = np.clip(sc, 0, 1) * (1 - ease(p.R[:, 2] - np.interp(p.R[:, 1], [-.155, -.135, -.115, -.090, -.066, -.050], [.074, .071, .062, .040, .016, -.010]), .004, .016)) * (p.R[:, 1] < -.045)
back = lambda R: np.stack([np.sign(R[:, 0]) * .35, .9 + 0 * R[:, 0], .45 + 0 * R[:, 0]], 1); front = (p.R[:, 1] < -.045)
line_ = np.interp(p.R[:, 1], [-.155, -.135, -.115, -.100, -.085, -.070, -.055, -.040], [.0580, .0530, .0445, .034, .019, -.003, -.026, -.010]); zone = np.exp(-((p.R[:, 2] - line_ - .001) / .0075) ** 2) * front * (~p.isin(4, 5))      # one and a half centimetres in which hair becomes skin
p.grow('baby', zone, 7000, lambda R: rn.uniform(.005, .020, len(R)), back, hm, rad=.000019, lift=.30, bend=.6, clump=.25, clumps=500, curl=.0012, pts=8, messy=.50, drop=.5); p.grow('baby2', edge * 1., 9000, lambda R: rn.uniform(.012, .045, len(R)), back, hm, rad=.000031, lift=.36, bend=.6, clump=.45, clumps=260, curl=.0024, pts=10, messy=.36, drop=.5)
def wisp(root, pts, n, spread, seed):                           # one loose lock: drawn by a few places it passes
    r_ = np.random.default_rng(seed); C = np.vstack([root, pts]); q = np.linspace(0, 1, 22); u = np.linspace(0, 1, len(C)); c = np.stack([np.interp(q, u, C[:, j]) for j in range(3)], 1)
    for _ in range(10): c[1:-1] = (c[:-2] + 2 * c[1:-1] + c[2:]) / 4
    off = r_.normal(0, 1, (n, 3)) * spread; ln = r_.uniform(.55, 1.05, n); Q = np.stack([np.stack([np.interp(q * l, q, c[:, j]) for j in range(3)], 1) for l in ln]); fan = (.25 + 1.1 * q ** 1.5)[None, :, None]; k = r_.uniform(4, 9, n)[:, None]; a_ = r_.random(n)[:, None] * 6.3; Q += off[:, None] * fan + (np.sin(k * q + a_) - np.sin(a_))[:, :, None] * r_.normal(0, .0011, (n, 1, 3)) * q[None, :, None] * 1.6; p.curves('wisp', Q, .000036 * r_.uniform(.7, 1.2, n), hm, .3)
def at_skin(x, z, out):  q, m, _, _ = bvh.ray_cast(Vector((x, -.4, z)), Vector((0, 1, 0))); return A(q + m * out)
def side_skin(g, y, z, out): q, m, _, _ = bvh.ray_cast(Vector((g * .4, y, z)), Vector((-g, 0, 0))); return A(q + m * out)
def framing(n, per, length, seed, side, wind):                 # locks that slipped out of the knot at temple and side: closed bundles that taper, a few single hairs
    r_ = np.random.default_rng(seed); R = p.R; m_ = np.clip(sc, 0, 1) * ease(-R[:, 1], .040, .055) * (1 - ease(-R[:, 1], .100, .114)) * (1 - ease(R[:, 2], .035, .052)) * (R[:, 0] * side > 0); P, Nn, Rr_ = p.scatter(m_, n); st = 30; allq = []
    for i in range(n):
        g = side; X = Vector(P[i]); nr = Vector(Nn[i]); L_ = length * r_.uniform(.45, 1.15); ds = L_ / (st - 1); d = (nr * .9 + Vector((g * .25, .75, .45))).normalized(); C = [P[i]]; mar = r_.uniform(.004, .013); k1, a1, am = r_.uniform(.8, 1.7), r_.random() * 6.3, r_.uniform(.25, .60); pos = X.copy(); swing = Vector(wind) + Vector((g * r_.uniform(-.05, .15), r_.uniform(-.10, .20), -1))
        for k in range(1, st):
            u = k / (st - 1); w_ = Vector((g * .55 * math.cos(k1 * 6.3 * u + a1), math.sin(k1 * 6.3 * u + a1), .25 * math.sin(k1 * 9 * u))) * am; d = (d * .74 + (swing + w_) * .26 * min(1, u * 5 + .25)).normalized(); pos = pos + d * ds; q, m, _, _ = bvh.find_nearest(pos); s_ = (pos - q).dot(m); mm = mar * min(1, k / 5)
            if s_ < mm: pos = q + m * mm
            C.append(A(pos))
        C = A(C)
        for _ in range(2): C[1:-1] = (C[:-2] + 2 * C[1:-1] + C[2:]) / 4
        h = int(per * r_.uniform(.35, 1.5)) + 3; q = np.linspace(0, 1, st); ln = np.where(r_.random(h) < .75, r_.uniform(.86, 1.0, h), r_.uniform(.45, .9, h)); Q = np.stack([np.stack([np.interp(q * l, q, C[:, j]) for j in range(3)], 1) for l in ln]); stray = np.where(r_.random(h) < .10, 3.2, 1.)[:, None, None]; off = r_.normal(0, 1, (h, 3)) * [.0011, .0011, .0011]; a_ = r_.random((h, 1)) * 6.3; k_ = r_.uniform(4, 9, (h, 1)); Q += off[:, None] * ((.9 + .7 * np.sin(q * 3.1)) * (1 - .80 * q ** 1.6))[None, :, None] * stray + (np.sin(k_ * q + a_) - np.sin(a_))[:, :, None] * r_.normal(0, .0006, (h, 1, 3)) * q[None, :, None] * stray; allq.append(Q)
    Q = np.concatenate(allq); p.curves('framing', Q, .000036 * r_.uniform(.7, 1.2, len(Q)), hm, .3)
framing(26, 60, .095, 4, 1., (.10, .35, .15)); framing(22, 64, .080, 6, -1., (-.55, .25, .35))
p.grow('fly', edge * (p.R[:, 1] < -.085) * 1., 34, lambda R: rn.uniform(.030, .075, len(R)), lambda R: np.stack([np.sign(R[:, 0] + .012) * .9, .25 + 0 * R[:, 0], -.15 + 0 * R[:, 0]], 1), hm, rad=.000028, lift=.95, bend=.7, clump=.10, clumps=20, curl=.0040, pts=14, messy=.40, drop=.7)
for k_, (x_, z_, n_) in enumerate(((-.030, .062, 26), (-.044, .050, 20), (.036, .056, 22), (.012, .066, 14))):               # wind-blown strands from the hairline, all to the same side, clear of the skin
    r0 = at_skin(x_, z_, 0); u_ = A([-.80, -.10, .42]) if x_ < .02 else A([.45, .30, .10]); L_ = (.062, .050, .070, .045)[k_]; N0 = at_skin(x_, z_, 1.) - r0; wisp(r0, [r0 + N0 * .010 + u_ * L_ * .22 + [0, 0, .004], r0 + N0 * .015 + u_ * L_ * .52, r0 + N0 * .014 + u_ * L_ * .80 + [0, 0, -.008], r0 + N0 * .012 + u_ * L_ * 1.02 + [0, 0, -.022]], n_, .00055, 30 + k_)
# the knot: a plait of three strands wound into a coil, low behind the ear, held by a pencil
def knot(c, axis, n):
    ax = Vector(axis).normalized(); e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1); q = np.linspace(0, 1, 110); allq = []; r_ = np.random.default_rng(8); e1, e2, ax = A(e1), A(e2), A(ax)
    an = q * math.tau * 2.35; Rk = .0250 - .0165 * q ** 1.15; cen = A(c) + np.outer(np.cos(an) * Rk, e1) + np.outer(np.sin(an) * Rk, e2) + np.outer(-.006 + .020 * q, ax); rad_ = np.outer(np.cos(an), e1) + np.outer(np.sin(an), e2); ph = q * math.tau * 5.5
    for j in range(3):
        f = ph + j * math.tau / 3; m = n // 3; mid = cen + rad_ * (.0052 * np.sin(f))[:, None] + ax * (.0040 * np.sin(2 * f))[:, None]; rr_ = np.sqrt(r_.random(m)) * .0041 * np.where(r_.random(m) < .05, 1.8, 1.); b0 = r_.random(m) * math.tau; th_ = b0[:, None] + 1.5 * np.sin(q * 9)[None]; wob = r_.normal(0, .0004, (m, 1, 3))
        allq.append(mid[None] + rad_[None] * (np.cos(th_) * rr_[:, None])[:, :, None] + ax[None, None] * (np.sin(th_) * rr_[:, None])[:, :, None] + wob * np.sin(q * 23)[None, :, None])
    p.curves('knot', np.concatenate(allq), .00004 * r_.uniform(.75, 1.2, 3 * m), hm, .7); k = r_.integers(0, 3 * m, 70); i0 = r_.integers(5, 80, 70); P0 = np.concatenate(allq)[k, i0]; d0 = P0 - A(c); d0 /= np.linalg.norm(d0, axis=1, keepdims=True); u = np.linspace(0, 1, 12)[None, :, None]; p.curves('knot_loose', P0[:, None] + (d0[:, None] * u + r_.normal(0, .55, (70, 1, 3)) * u ** 1.6 + A([0, 0, -.5]) * u ** 2) * r_.uniform(.008, .030, (70, 1, 1)), .000030, hm, .3)
kc = KNOT + A([.008, .010, -.012]); knot(kc, (.62, .74, .10), 6000 if quick else 15000)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.0165, location=kc); o = bpy.context.object; o.name = 'core'; cm = bpy.data.materials.new('core'); cm.use_nodes = True; cm.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.10, .09, .085, 1); cm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9; o.data.materials.append(cm)
def rod(a_, b_, r_, col, rough, sides=6):
    a_, b_ = Vector(a_), Vector(b_); bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r_, depth=(b_ - a_).length, location=(a_ + b_) / 2); o = bpy.context.object; o.rotation_euler = (b_ - a_).to_track_quat('Z', 'Y').to_euler(); m = bpy.data.materials.new('rod'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (*col, 1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = rough; o.data.materials.append(m); bv = o.modifiers.new('b', 'BEVEL'); bv.width = r_ * .15; bv.segments = 2; return o
pa, pb = kc + A([-.020, .012, -.036]), kc + A([.044, -.014, .036]); pd = (pb - pa) / np.linalg.norm(pb - pa); rod(pa, pb, .0037, (.42, .05, .03), .35); rod(pb, pb + pd * .004, .0036, (.55, .50, .42), .30, 24); rod(pb + pd * .004, pb + pd * .011, .0034, (.45, .20, .17), .8, 24)
for g in (1, -1):                                               # small silver ring in the ear
    e_ = p.V[p.isin(4, 5) & (p.V[:, 0] * g > 0)]; lo = e_[e_[:, 2].argmin()]; bpy.ops.mesh.primitive_torus_add(major_radius=.0062, minor_radius=.00065, major_segments=64, minor_segments=12, location=(lo[0] + g * .0004, lo[1], lo[2] - .0020), rotation=(0, math.pi / 2, .25 * g)); o = bpy.context.object; o.data.shade_smooth(); mm_ = bpy.data.materials.new('silver'); mm_.use_nodes = True; b_ = mm_.node_tree.nodes['Principled BSDF']; b_.inputs['Metallic'].default_value = 1; b_.inputs['Base Color'].default_value = (.75, .72, .68, 1); b_.inputs['Roughness'].default_value = .22; o.data.materials.append(mm_)
if not quick:                                                   # down: hardly visible, but it breaks the edge of the cheek
    dm = p.hairmat('down', melanin=.05, red=.15); dw = lambda R: np.stack([R[:, 0] * 3, 0 * R[:, 0] + .4, 0 * R[:, 0] - 1], 1); mx_ = np.abs(p.R[:, 0]); face = (~p.isin(2, 3)) * (1 - p.lipm) * (p.R[:, 2] > -.17) * (p.R[:, 1] < -.02) * (1 - p.near_eye(.004)) * 1.
    p.grow('down', face, 15000, .0012, dw, dm, rad=.000009, lift=.45, bend=.3, clump=0, pts=4, messy=.4); p.grow('down2', face * ease(mx_, .036, .056) * (1 - ease(p.R[:, 2], .000, .020)) + .5 * bell(np.stack([mx_, p.R[:, 1], p.R[:, 2]], 1), (.014, -.15, -.050), (.014, .03, .005)), 9000, lambda R: rn.uniform(.0018, .0042, len(R)), dw, dm, rad=.0000125, lift=.40, bend=.5, clump=.1, pts=6, messy=.30)
print('hair', round(time.time() - t0, 1), 'lids', {k: len(v[0]) for k, v in p.lid.items()}, flush=True)
exec(open(H + 'dress.py', encoding='utf8').read()); exec(open(H + 'place.py', encoding='utf8').read())
print('built', round(time.time() - t0, 1), flush=True)
c = camera((.004, -.055, -.052), 1.08, YAW, .015, lens=90, fstop=4.5, size=(600, 750) if quick else (1200, 1500), samples=48 if quick else 80 if midq else 256, exposure=EXPO); S.cycles.sample_clamp_indirect = 4; S.cycles_curves.shape = 'RIBBONS'
nearer = Vector((.033, -.133, 0)); c.data.dof.focus_distance = (nearer - c.location).length + .003
if 'portrait' in shots: render(OUT + ('q_' if quick else 'm_' if midq else 'raw_') + 'portrait.png')
at_ = Vector((.004, -.128, .003)); c.location = at_ + Vector((math.sin(math.radians(YAW - 7)) * .42, -math.cos(math.radians(YAW - 7)) * .42, .004)); c.rotation_euler = (at_ - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 122; c.data.dof.aperture_fstop = 11; c.data.dof.focus_distance = (Vector((.030, -.133, 0)) - c.location).length
S.render.resolution_x, S.render.resolution_y = (750, 500) if quick else (1500, 1000)
if 'eyes' in shots: render(OUT + ('q_' if quick else 'm_' if midq else 'raw_') + 'eyes.png')
