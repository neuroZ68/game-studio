# Her clothes, run by captain.py (not alone): a jumper knitted stitch by stitch from yarn, over it a pea coat grown from the body, with seams, lint and wear.
# Change first: w0 (.0052 = width of a stitch in metres), ribs (knit and purl columns), the two yarn colours (color_ramp), tint of the coat, base() = height of the roll collar,
# open_ = how wide the coat stands open, prf = profile of the coat's collar (outwards, up), wear() = where the wool is rubbed.
# ------------------------------------------------------------ a jumper knitted stitch by stitch, over it a coat
wm = bpy.data.materials.new('yarn'); wm.use_nodes = True; wt_ = wm.node_tree; wb = wt_.nodes['Principled BSDF']; wb.inputs['Roughness'].default_value = .85; wb.inputs['Specular IOR Level'].default_value = .25; wb.inputs['Sheen Weight'].default_value = .5; wb.inputs['Sheen Roughness'].default_value = .5; hi = wt_.nodes.new('ShaderNodeHairInfo'); rmp = wt_.nodes.new('ShaderNodeValToRGB'); rmp.color_ramp.elements[0].color = (.42, .37, .29, 1); rmp.color_ramp.elements[1].color = (.62, .56, .46, 1); wt_.links.new(hi.outputs['Random'], rmp.inputs[0]); wt_.links.new(rmp.outputs[0], wb.inputs[0])
def knit(Pg, w_, ribs, rad, name, fuzz=1.):
    """Pg: grid rows x columns x 3 of places, one stitch between neighbours; ribs: +1 knit, -1 purl for each column"""
    nr, nc = Pg.shape[:2]; Pg = Pg.copy(); du = np.gradient(Pg, axis=1); dv = np.gradient(Pg, axis=0); Ng = np.cross(du, dv); Ng /= np.linalg.norm(Ng, axis=2, keepdims=True) + 1e-12; k = 14; t = np.arange((nc - 2) * k + 1) / k; i0 = np.minimum(t.astype(int), nc - 2); fr = t - i0; rb = ribs[i0]; rs = np.convolve(np.repeat(ribs, 8), np.ones(9) / 9, 'same')[np.minimum((t * 8).astype(int), nc * 8 - 1)]; ph = math.tau * t; out = []
    for r_ in range(1, nr - 1):
        jit = rn.normal(0, .05, (3, nc)); jx = np.interp(t, np.arange(nc), jit[0]); jy = np.interp(t, np.arange(nc), jit[1]); x = t + .23 * np.sin(2 * ph) + jx * .6; yv = r_ + .92 * -np.cos(ph) * 1. + jy; x = np.clip(x, 0, nc - 1.001); yv = np.clip(yv, 0, nr - 1.001); a_, b_ = x.astype(int), yv.astype(int); fx, fy = (x - a_)[:, None], (yv - b_)[:, None]; pick = lambda M: (M[b_, a_] * (1 - fx) + M[b_, a_ + 1] * fx) * (1 - fy) + (M[b_ + 1, a_] * (1 - fx) + M[b_ + 1, a_ + 1] * fx) * fy
        cen = pick(Pg) + pick(Ng) * (rad * 1.05 * -np.cos(2 * ph) * rb + rs * rad * 1.15)[:, None]; tg = np.gradient(cen, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-12; n1 = np.cross(tg, [0.03, .2, 1.]); n1 /= np.linalg.norm(n1, axis=1, keepdims=True); n2 = np.cross(tg, n1); s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(cen, axis=0), axis=1))]) / (rad * 9)
        for q in range(3): an = math.tau * (s_ + q / 3); out.append(cen + (n1 * np.cos(an)[:, None] + n2 * np.sin(an)[:, None]) * rad * .50)
    Q = np.stack(out); p.curves(name, Q, rad * .62, wm, 1.); 
    nf = int(Q.shape[0] * Q.shape[1] * .55 * fuzz); i, j = rn.integers(0, Q.shape[0], nf), rn.integers(1, Q.shape[1] - 6, nf); P0 = Q[i, j]; d1 = Q[i, j + 4] - Q[i, j - 1]; d1 /= np.linalg.norm(d1, axis=1, keepdims=True) + 1e-9; d2 = rn.normal(0, 1, (nf, 3)); d2 /= np.linalg.norm(d2, axis=1, keepdims=True); l_ = rn.uniform(.0012, .0045, nf)[:, None]; T_ = np.linspace(0, 1, 5); d3 = rn.normal(0, .6, (nf, 3)); F_ = np.stack([P0 + (d1 * .8 + d2 * .75) * l_ * u + d3 * l_ * u * u * .6 for u in T_], 1); p.curves(name + '_fuzz', F_, .000011, wm, .5)
def tub(Pg, name, mat, sink):
    nr, nc = Pg.shape[:2]; du = np.gradient(Pg, axis=1); dv = np.gradient(Pg, axis=0); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12; P_ = (Pg - n * sink).reshape(-1, 3); F = [(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j) for i in range(nr - 1) for j in range(nc - 1)]; m = bpy.data.meshes.new(name); m.from_pydata(P_.tolist(), [], F); m.shade_smooth(); m.materials.append(mat); o = bpy.data.objects.new(name, m); S.collection.objects.link(o); return o
dk = bpy.data.materials.new('inside'); dk.use_nodes = True; dk.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.12, .10, .075, 1); dk.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 1.
# radius of the neck all round, by height
nk = p.V[(p.R[:, 2] < -.085) & (p.R[:, 2] > -.26) & (np.abs(p.R[:, 0]) < .13) & ~p.isin(4, 5)]; CY = -.030; T = np.linspace(-math.pi, math.pi, 181)
def neckr(z, th): w_ = nk[np.abs(nk[:, 2] - z) < .005]; al = np.arctan2(w_[:, 0], -(w_[:, 1] - CY)); rr = np.hypot(w_[:, 0], w_[:, 1] - CY); return A([np.median(rr[np.abs((al - q + math.pi) % math.tau - math.pi) < .10]) if (np.abs((al - q + math.pi) % math.tau - math.pi) < .10).any() else .06 for q in th])
base = lambda th: -.182 + .040 * (1 - np.cos(th)) / 2 * 1.25                                         # foot of the collar: low in front, high behind
Tc = np.linspace(-math.pi, math.pi, 73); NR = A([np.minimum(neckr(z, Tc), .085) for z in np.arange(-.20, -.09, .01)])
for _ in range(6): NR = (np.roll(NR[:, :-1], 1, 1) + 2 * NR[:, :-1] + np.roll(NR[:, :-1], -1, 1)) / 4; NR = np.hstack([NR, NR[:, :1]])
def rneck(z, th): zi = np.clip((z + .20) / .01, 0, len(NR) - 1.001); i = zi.astype(int); f = zi - i; j = np.clip((th + math.pi) / math.tau * 72, 0, 71.999); k = j.astype(int); g = j - k; return (NR[i, k] * (1 - g) + NR[i, k + 1] * g) * (1 - f) + (NR[i + 1, k] * (1 - g) + NR[i + 1, k + 1] * g) * f
prof = A([(-.004, .0030), (.012, .0035), (.028, .0045), (.040, .0070), (.0455, .0120), (.041, .0165), (.030, .0185), (.016, .0200), (.002, .0220), (-.012, .0245), (-.018, .0240)])     # height, distance from the neck: up, over, down
w0 = .0052; ncol = 96; rows = 52; sP = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); sq = np.linspace(0, sP[-1], rows); hp, rp = np.interp(sq, sP, prof[:, 0]), np.interp(sq, sP, prof[:, 1])
for _ in range(3): hp[1:-1] = (hp[:-2] + 2 * hp[1:-1] + hp[2:]) / 4; rp[1:-1] = (rp[:-2] + 2 * rp[1:-1] + rp[2:]) / 4
Tt = np.linspace(-math.pi, math.pi, ncol + 1); Tt = np.concatenate([Tt, Tt[1:3] + math.tau]); Tw = (Tt + math.pi) % math.tau - math.pi; Pg = np.zeros((rows, len(Tt), 3))
for i in range(rows):
    z = base(Tw) + hp[i]; sag = .0030 * np.sin(Tw * 2 + 1.1) + .0022 * np.sin(Tw * 5 + .4 + hp[i] * 40); r0 = np.maximum(rneck(np.clip(z, -.2, -.095), Tw), rneck(np.clip(base(Tw) + .01, -.2, -.095), Tw) * .97); r_ = r0 + rp[i] * 1.05 + sag * ease(rp[i], .003, .02) + .0012 * np.sin(Tw * 9 + i * .3); Pg[i] = np.stack([np.sin(Tw) * r_, CY - np.cos(Tw) * r_, z + sag * .8 * ease(rp[i], .003, .02)], 1)
Pg = Pg[::-1]; ribs = np.where((np.arange(len(Tt)) // 2) % 2 == 0, 1., -1.); knit(Pg, w0, ribs, .00105, 'collar'); tub(Pg, 'collar_in', dk, .0012)
# the coat, grown from the body
def coat():
    k = (p.R[:, 2] < -.128 + .02 * ease(p.R[:, 1], -.06, .04)); f = p.f[k[p.f].all(1)]; ids, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 4); P = p.V[ids].copy(); n = len(P); E = np.vstack([f[:, [i, (i + 1) % 4]] for i in range(4)]); a_, b_ = E.T; dg = np.maximum(np.bincount(a_, minlength=n), 1)[:, None]; lap = lambda X: np.stack([np.bincount(a_, X[b_, i], n) for i in range(3)], 1) / dg
    for _ in range(160): P = .5 * P + .5 * lap(P)
    def nrm(P): q = P[f]; m_ = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); Nn = np.stack([np.bincount(f.ravel(), np.repeat(m_[:, i], 4), n) for i in range(3)], 1); return Nn / (np.linalg.norm(Nn, axis=1, keepdims=True) + 1e-12)
    Nn = nrm(P); body_ = P.copy(); an = np.arctan2(P[:, 0], -P[:, 1] - .02); return P, Nn, f, an, ids
P, Nn, f, an, ids = coat(); jum = P + Nn * .0060; out_ = np.maximum(0, ((p.V[ids] - jum) * Nn).sum(1) + .002); jum += Nn * out_[:, None]
jt = BVHTree.FromPolygons(jum.tolist(), f.tolist())
# front of the jumper: columns of stitches straight down
gx = np.arange(-.105, .1051, w0 * .98); gz = np.arange(-.345, -.150, w0 * .74); G2 = np.full((len(gz), len(gx), 3), np.nan)
for i, z in enumerate(gz):
    for j, x in enumerate(gx):
        q = jt.ray_cast(Vector((x, -.5, z)), Vector((0, 1, 0)))[0]
        if q: G2[i, j] = q
for i in range(len(gz)):
    for j in range(len(gx)):
        if np.isnan(G2[i, j, 0]): v = ~np.isnan(G2[:, j, 0]); G2[i, j] = G2[np.nonzero(v)[0][np.abs(np.nonzero(v)[0] - i).argmin()], j] if v.any() else [gx[j], -.05, gz[i]]; G2[i, j, 2] = gz[i]
for _ in range(4): G2[1:-1] = (G2[:-2] + 2 * G2[1:-1] + G2[2:]) / 4
G2[..., 1] -= .0015 * np.sin(G2[..., 0] * 60 + G2[..., 2] * 45) + .002
knit(G2, w0, np.where((np.arange(len(gx)) % 6) < 4, 1., -1.), .00108, 'chest', .8); tub(G2, 'chest_in', dk, .0014)
cloth = photo_mat('coat', SURF.rstrip('/'), 'caban', metres=.10, bump=.0005, tint=(.030, .040, .062), sheen=.12); t = cloth.node_tree; mx_ = next(n for n in t.nodes if n.type == 'MIX'); fs_ = mx_.inputs[6].links[0].from_socket; bw = t.nodes.new('ShaderNodeRGBToBW'); t.links.new(fs_, bw.inputs[0]); t.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .08; sc_ = t.nodes.new('ShaderNodeMath'); sc_.operation = 'MULTIPLY'; sc_.inputs[1].default_value = 3.2; t.links.new(bw.outputs[0], sc_.inputs[0]); t.links.new(sc_.outputs[0], mx_.inputs[6])
dn = ease(-P[:, 2], .16, .26); fold = (np.sin(an * 6 + 2.2 * np.sin(P[:, 2] * 24) + 1.3) * .5 + np.sin(an * 3.7 - P[:, 2] * 34) * .5) * .0050 * dn + p.no(P, .06) * .0011 + p.no(P, .022) * .0005; Q = P + Nn * (.0165 + fold)[:, None]; xo = Q[:, 0] - .010 * ease(-Q[:, 2], .16, .28); open_ = .066 * (1 - ease(-Q[:, 2], .165, .305)) ; cut = (np.abs(xo) < open_) & (Q[:, 1] < -.0) ; keep = ~cut[f].any(1); f2 = f[keep]; bd_ = np.intersect1d(np.unique(f2), np.unique(f[~keep])); Q[bd_, 0] = np.sign(xo[bd_]) * open_[bd_] + .010 * ease(-Q[bd_, 2], .16, .28); u_, inv = np.unique(f2, return_inverse=True); m = bpy.data.meshes.new('coat'); m.from_pydata(Q[u_].tolist(), [], inv.reshape(-1, 4).tolist()); m.shade_smooth(); m.materials.append(cloth); o = bpy.data.objects.new('coat', m); S.collection.objects.link(o); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0035; so.offset = 0
# where hands, weather and years have rubbed the wool: lighter, along edges and folds (attribute 'wear' of each piece)
t = cloth.node_tree; b_ = t.nodes['Principled BSDF']; c_ = b_.inputs['Base Color'].links[0].from_socket; at_w = t.nodes.new('ShaderNodeAttribute'); at_w.attribute_name = 'wear'; nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 120.; nz.inputs['Detail'].default_value = 6.; tc = t.nodes.new('ShaderNodeTexCoord'); t.links.new(tc.outputs['Object'], nz.inputs['Vector']); mu = t.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; rg = t.nodes.new('ShaderNodeMapRange'); rg.inputs[1].default_value = .42; rg.inputs[2].default_value = .78; rg.inputs[4].default_value = .50; t.links.new(nz.outputs[0], rg.inputs[0]); t.links.new(at_w.outputs['Fac'], mu.inputs[0]); t.links.new(rg.outputs[0], mu.inputs[1]); mw_ = t.nodes.new('ShaderNodeMix'); mw_.data_type = 'RGBA'; t.links.new(mu.outputs[0], mw_.inputs[0]); t.links.new(c_, mw_.inputs[6]); mw_.inputs[7].default_value = (.105, .115, .130, 1); t.links.new(mw_.outputs[2], b_.inputs['Base Color'])
def wear(me, v): q = me.attributes.new('wear', 'FLOAT', 'POINT'); q.data.foreach_set('value', np.asarray(v, np.float32).ravel())
# collar of the coat, turned up against the wind: a band round the neck, folded over
ct = BVHTree.FromPolygons(Q.tolist(), f.tolist()); ns = 121; ss = np.linspace(-1, 1, ns); prf = A([(-.004, -.012), (.000, .006), (.004, .026), (.009, .043), (.016, .050), (.024, .046), (.033, .032), (.043, .012), (.052, -.006), (.050, -.010)]); rows2 = []
for o_, h_ in prf:
    row = []
    for s_ in ss:
        th = math.pi - (1 - abs(s_)) * 0 ; ang = math.pi + s_ * math.radians(146) * (1 - .075 * ease(o_, .030, .052) ** 2); d = A([math.sin(ang), -math.cos(ang)]); fr_ = ease(abs(s_), .45, 1.); r0 = .083 + .010 * fr_; z0 = -.128 - .040 * fr_ ; lean = 1 + .55 * fr_; high = 1 - .30 * fr_; q = [d[0] * (r0 + o_ * lean), CY + .004 + d[1] * (r0 + o_ * lean), z0 + h_ * high]; q[2] += .0022 * math.sin(s_ * 9 + 1) + .0014 * math.sin(s_ * 21); q[0] += .0016 * math.sin(s_ * 13 + h_ * 60); row.append(q)
    rows2.append(row)
CP = A(rows2); CP += np.stack([p.no(CP.reshape(-1, 3), .045), p.no(CP.reshape(-1, 3), .038), p.no(CP.reshape(-1, 3), .030)], 1).reshape(CP.shape) * .0011 * ease(np.arange(len(CP)), 2, 8)[:, None, None]; m = bpy.data.meshes.new('ccol'); nC = ns; m.from_pydata(CP.reshape(-1, 3).tolist(), [], [(i * nC + j, i * nC + j + 1, (i + 1) * nC + j + 1, (i + 1) * nC + j) for i in range(len(prf) - 1) for j in range(nC - 1)]); m.shade_smooth(); m.materials.append(cloth); o = bpy.data.objects.new('ccol', m); S.collection.objects.link(o); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0044; so.offset = 0; sb = o.modifiers.new('b', 'SUBSURF'); sb.levels = sb.render_levels = 2
def lint(P, F, n, ln, name):                                   # short wool fibres that stand off the cloth
    q = P[F]; nn = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); ar = np.linalg.norm(nn, axis=1); nn = nn / (ar[:, None] + 1e-15); i = rn.choice(len(F), n, p=ar / ar.sum()); u, v = rn.random((2, n)); X = (q[i] * np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)[:, :, None]).sum(1); sg = np.where(rn.random(n) < .5, 1., -1.)[:, None]; d = nn[i] * sg * .5 + rn.normal(0, .6, (n, 3)); l = rn.uniform(.3, 1, n)[:, None] * ln; b = rn.normal(0, .5, (n, 3)); p.curves(name, np.stack([X + nn[i] * sg * .0017 + d * l * k + b * l * k * k for k in np.linspace(0, 1, 5)], 1), .000010, lm_, .5)
lm_ = bpy.data.materials.new('lint'); lm_.use_nodes = True; lm_.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.10, .12, .155, 1); lm_.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .9
nl = 8000 if quick else 80000
lint(Q, f2, nl, .0026, 'lint1'); lint(CP.reshape(-1, 3), A([(i * nC + j, i * nC + j + 1, (i + 1) * nC + j + 1, (i + 1) * nC + j) for i in range(len(prf) - 1) for j in range(nC - 1)]), nl, .0024, 'lint2')
# lapels, seams, a button
cb = BVHTree.FromPolygons(Q.tolist(), f.tolist())
def on_coat(x, z, out): q_, m_, _, _ = cb.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0))); return A(q_ + m_ * out) if q_ else A([x, -.05, z])
thread = []
def stitches(Lp, out):                                          # a seam: thread 3 mm, gap 1 mm
    d_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Lp, axis=0), axis=1))]); at_l = lambda v: np.stack([np.interp(v, d_, Lp[:, j]) for j in range(3)], -1); ou = lambda v: np.stack([np.interp(v, d_, out[:, j]) for j in range(3)], -1)
    for b_ in np.arange(0, d_[-1] - .004, .0042): v = b_ + np.linspace(0, .0031, 6); thread.append(at_l(v) + ou(v) * (.0004 * np.sin(np.linspace(0, math.pi, 6)) - .0001)[:, None])
for g in (1, -1):
    zs = np.linspace(-.176, -.335, 50); ws = np.linspace(0, 1, 16); Lp = np.zeros((50, 16, 3))
    for i, z in enumerate(zs):
        op = .066 * (1 - ease(-z, .165, .305)) + .001; wid = .058 * ease(-z, .340, .215) * (1 - .25 * ease(z, -.200, -.176)); wid = .060 * (1 - ease(-z, .205, .335)) * (.72 + .28 * ease(-z, .176, .200))
        for j, w_ in enumerate(ws): x = g * (op - .003 + w_ * wid) + .010 * ease(-z, .16, .28); Lp[i, j] = on_coat(x, z - .010 * w_, .0042 + .0040 * math.exp(-(w_ / .16) ** 2) + .0014 * math.sin(z * 70 + w_ * 3) * w_)
    for _ in range(3): Lp[1:-1] = (Lp[:-2] + 2 * Lp[1:-1] + Lp[2:]) / 4; Lp[:, 1:-1] = (Lp[:, :-2] + 2 * Lp[:, 1:-1] + Lp[:, 2:]) / 4
    m = bpy.data.meshes.new('lapel'); m.from_pydata(Lp.reshape(-1, 3).tolist(), [], [(i * 16 + j, i * 16 + j + 1, (i + 1) * 16 + j + 1, (i + 1) * 16 + j) for i in range(49) for j in range(15)]); m.shade_smooth(); m.materials.append(cloth); wear(m, np.clip(np.maximum(ease(ws, .90, 1.)[None] * .9, ease(-ws, -.10, 0)[None] * .55) * np.ones((50, 1)), 0, 1)); o = bpy.data.objects.new('lapel', m); S.collection.objects.link(o); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .0034; so.offset = 0
    du = np.gradient(Lp, axis=0); dv = np.gradient(Lp, axis=1); nn = np.cross(du, dv); nn /= np.linalg.norm(nn, axis=2, keepdims=True) + 1e-12; nn *= np.sign(-nn[..., 1:2]); stitches(Lp[:42, 13] + nn[:42, 13] * .0019, nn[:42, 13]); lint(Lp.reshape(-1, 3), A([(i * 16 + j, i * 16 + j + 1, (i + 1) * 16 + j + 1, (i + 1) * 16 + j) for i in range(49) for j in range(15)]), nl // 4, .0024, 'lint3')
wear(bpy.data.objects['ccol'].data, np.clip(np.maximum(np.array([0, 0, .1, .35, .55, .30, .05, .10, .75, .9])[:, None], ease(np.abs(ss), .955, .995)[None] * .8), 0, 1) * np.ones((len(prf), 1)))
for k_ in (-.0035, .0035):                                      # the seam where the sleeve is set in: two rows of thread beside a low welt
    for g in (1, -1): Lq = A([on_coat(g * (.132 + .012 * math.sin((z + .17) * 14)) + k_, z, .0008) for z in np.linspace(-.178, -.345, 60)]); stitches(Lq, np.tile([0, -1., .1], (60, 1)))
du = np.gradient(CP, axis=1); dv = np.gradient(CP, axis=0); nn = np.cross(du, dv); nn /= np.linalg.norm(nn, axis=2, keepdims=True) + 1e-12; mid = CP[7] * .38 + CP[8] * .62; nm = nn[7] * .38 + nn[8] * .62; nm *= np.sign((nm * (mid - A([0, CY, -.13]))).sum(1))[:, None]; stitches(mid[4:-4] + nm[4:-4] * .0020, nm[4:-4])
th_m = bpy.data.materials.new('thread'); th_m.use_nodes = True; th_m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.035, .045, .065, 1); th_m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .5; p.curves('seam', np.stack(thread), .00030, th_m, 1.)
horn = bpy.data.materials.new('horn'); horn.use_nodes = True; b_ = horn.node_tree.nodes['Principled BSDF']; b_.inputs[0].default_value = (.012, .010, .009, 1); b_.inputs['Roughness'].default_value = .28
for x_, z_ in ((.078, -.262), (-.078, -.262)):
    q_, m_, _, _ = cb.ray_cast(Vector((x_, -.6, z_)), Vector((0, 1, 0)))
    if not q_: continue
    R_ = m_.to_track_quat('Z', 'Y').to_matrix().to_4x4(); prof_ = [(0, .0016), (.0085, .0016), (.0100, .0030), (.0122, .0034), (.0138, .0022), (.0140, 0)]; V_ = [(r_ * math.cos(math.tau * k / 64), r_ * math.sin(math.tau * k / 64), h_) for r_, h_ in prof_ for k in range(64)]; m = bpy.data.meshes.new('button'); m.from_pydata(V_, [], [(i * 64 + k, i * 64 + (k + 1) % 64, (i + 1) * 64 + (k + 1) % 64, (i + 1) * 64 + k) for i in range(5) for k in range(64)]); m.shade_smooth(); m.materials.append(horn); o = bpy.data.objects.new('button', m); S.collection.objects.link(o); R_.translation = q_ + m_ * .0045; o.matrix_world = R_
