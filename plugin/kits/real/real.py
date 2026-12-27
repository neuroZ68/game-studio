"""Realistic people for cutscenes and close-ups. Blender 4.4+ (tried with 5.1), Cycles, a graphics card. Page: references/realism.md

Needs two things that are too big to lie here (both CC0; ask the user before a download, name file and size):
  scan.npz   made once with scans.py from "Human Base Meshes" of Blender Studio (human_base_meshes_bundle.blend, 49 MB)
  dl/        photographed surfaces and light panoramas, e.g. Poly Haven: dl/NAME_diff.jpg, _rough, _nor, _disp; dl/NAME_2k.hdr
Both in one folder: set REAL_HOME to it, or put them beside this file.
Coordinates: metres, front is -Y, height of the eyes = 0. eyes (+-.033,-.122,0), tip of the nose (0,-.166,-.03), mouth (0,-.147,-.0685), chin (0,-.145,-.105), hairline .07, crown .107
Examples: man.py (studio, stubble), old_man.py (sun, wrinkles, beard), table.py (things, also as film), candle.py (film with eyes and head that move), game.py + godot/ (the same man live), captain.py (old woman, clothes, place; maps.py draws her skin)
Another person: seed, shape(), then skin(tone, red, age), eyes(iris), hairmat(melanin, grey). The woman's scan (man=0): lips .010 further forward, hairline 1 cm too high for her: give your own p.scalp as captain.py does; wrinkles(folds=.5)
Order of calls: shape, lids, wrinkles, relax, skin, detail, eyes, lashes, tears, brows, grow"""
import bpy, math, os, time, numpy as np
from mathutils import Vector
A = np.array
def ease(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bell(P, c, r): return np.exp(-(((P - A(c)) / A(r)) ** 2).sum(-1))
class Noise:
    """smooth 3D noise for many points at once: sum of waves with random directions"""
    def __init__(s, seed): s.r = np.random.default_rng(seed)
    def __call__(s, P, size, n=40):
        K = s.r.normal(0, 1, (3, n)); K /= np.linalg.norm(K, axis=0); K *= math.tau / size * s.r.uniform(.6, 1.5, n); o = np.zeros(len(P))
        for i in range(0, len(P), 60000): o[i:i + 60000] = np.sin(P[i:i + 60000] @ K + s.r.random(n) * 0 + np.arange(n) * 2.399).sum(1)
        return o / math.sqrt(n / 2)
class Real:
    def __init__(s, scan, man=.5, seed=1, low=1.30, asym=.6):
        D = np.load(scan); s.r = np.random.default_rng(seed); s.no = Noise(seed); g_ = "M" if man >= .5 else "F"; man = float(man >= .5); V = D[g_] - [0, 0, .5 * (D[g_ + "eL"][:, 2].min() + D[g_ + "eL"][:, 2].max())]                      # eye height = 0. One scan or the other, never a mixture: their fine points are numbered differently and the surface tears
        f = D["f" + g_]; C = V[f].mean(1); k = C[:, 2] > low - 1.55; f = f[k]; ids, inv = np.unique(f, return_inverse=True); s.V = V[ids].astype(float); s.f = inv.reshape(-1, 4); s.fs = D["fs" + g_][k]; n = len(ids)
        s.isin = lambda *q: np.bincount(s.f.ravel(), np.repeat(np.isin(s.fs, q), 4), n) > 0
        e = (D[g_ + "eL"].min(0) + D[g_ + "eL"].max(0)) / 2; s.eye = A([e[0], e[1], 0.]); s.er = .0120; s.R = s.V.copy()
        w = [s.no(s.V, z, 12) for z in (.11, .07)]                                                  # nobody is symmetrical, and no two people alike
        s.V[:, 0] += asym * .0011 * w[0]; s.V[:, 2] += asym * .0009 * w[1] * (1 - np.clip(bell(np.abs(s.R) * [1, -1, 1], (.033, .118, 0), (.02, .02, .014)), 0, 1)); s.normals(); s.obj = []
    def normals(s): q = s.V[s.f]; m = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); N = np.stack([np.bincount(s.f.ravel(), np.repeat(m[:, i], 4), len(s.V)) for i in range(3)], 1); s.N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-15)
    def shape(s, c, r, d, both=True):
        """moves the flesh round a place (eye height = 0): shape((.05,-.12,-.04), (.02,.03,.02), (0,-.003,0))"""
        for g in (1, -1) if both and c[0] else (1,): w = bell(s.R, A(c) * [g, 1, 1], r)[:, None]; s.V += w * A(d) * [g, 1, 1]
        s.normals()
    def wrinkles(s, much=1., folds=1.):
        """a life in the face: forehead, frown, crow's feet, bags, folds beside nose and mouth, crossing fine lines, neck. Real grooves with raised edges, uneven on both sides. folds: depth of the lines beside nose and mouth (men 1, women .5; deeper pinches at the corner of the mouth)"""
        R = s.R; r = s.r; D = np.zeros(len(R)); front = ease(-R[:, 1], .055, .085)
        def line(pts, depth, w, side, ridge=.34):
            nonlocal D
            P = A(pts, float); P = np.vstack([P[0] + (P[1] - P[0]) * 0, P]); q = np.stack([R[:, 0] * side, R[:, 2]], 1); lo, hi = P.min(0) - .012, P.max(0) + .012; k = np.nonzero(((q > lo) & (q < hi)).all(1) & (R[:, 1] < -.02))[0]
            if not len(k): return
            x = q[k] + np.stack([s.no(s.V[k], .009, 10), s.no(s.V[k], .008, 10)], 1) * .00028; best = np.full(len(k), 9.); along = np.zeros(len(k)); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); L = seg.sum(); acc = 0
            for a, b, l in zip(P[:-1], P[1:], seg):
                if l < 1e-9: continue
                t = np.clip((x - a) @ (b - a) / l ** 2, 0, 1); d = np.linalg.norm(x - a - t[:, None] * (b - a), axis=1); m = d < best; best = np.where(m, d, best); along = np.where(m, (acc + t * l) / L, along); acc += l
            f = np.clip(np.sin(np.clip(along * .92 + .04, 0, 1) * math.pi), 0, 1) ** .55 * (1 + .22 * s.no(s.V[k], .006, 10)); depth_ = depth * .50; w = w * .74; D[k] += depth_ * much * f * (-np.exp(-(best / w) ** 2) + ridge * np.exp(-((best - 2.3 * w) / (1.5 * w)) ** 2))
        for i, z in enumerate((.0335, .0415, .0495, .0570, .0640)):
            for sd in (1, -1): j = r.uniform(-.0014, .0014, 6); x = np.linspace(-.004, .046 - .003 * i, 6); line([(a, z + .0038 * math.sin(a * 60 + i) + b - .10 * a * (a > .03)) for a, b in zip(x, j)], .00085 * (1 - .10 * i), .0011, sd)
        for sd in (1, -1):
            line([(.0075, .004), (.0080, .012), (.0066, .020), (.0075, .027)], .0011, .0013, sd); line([(.0125, .012), (.0135, .019), (.0125, .025)], .0006, .0010, sd)
            for a in (-44, -27, -11, 4, 18, 33): a_ = math.radians(a + r.uniform(-5, 5)); l = r.uniform(.013, .026); c = A([.0475, -.0015]); d = A([math.cos(a_), math.sin(a_)]); line([c + d * .0025, c + d * l * .5 + [0, r.uniform(-.0012, .0012)], c + d * l + [0, -.0015]], .00075, .00085, sd)
            line([(.0175, -.0105), (.026, -.0165), (.036, -.0170), (.045, -.0120)], .0010, .0012, sd, .9); line([(.018, -.016), (.027, -.0235), (.039, -.0245), (.050, -.0190)], .0009, .0014, sd, .8); line([(.0215, -.0205), (.030, -.030), (.042, -.033)], .0005, .0011, sd)
            line([(.0185, -.034), (.0245, -.044), (.0310, -.056), (.0350, -.070), (.0350, -.080 + .012 * (1 - folds))], .0030 * folds, .0021 * (1.6 - .6 * folds), sd, .75 * folds); line([(.0305, -.071), (.0335, -.082), (.0325, -.094)], .0015 * folds, .0015 * (1.4 - .4 * folds), sd, .6 * folds); line([(.044, -.045), (.050, -.060), (.050, -.076)], .0012 * folds, .0016, sd); line([(.055, -.040), (.060, -.056), (.059, -.074)], .0008 * folds, .0014, sd)
            for z in (-.150, -.166, -.182): line([(-.004, z), (.020, z + .003 + r.uniform(-.002, .002)), (.045, z + .012)], .0013, .0016, sd)
        fine = lambda sz, st: 1 - np.abs(np.clip(s.no(s.V * st, sz, 30), -1.6, 1.6)) * 1.25; D += much * front * (np.maximum(fine(.0042, [1, 1, .55]), 0) * -.00022 + np.maximum(fine(.0036, [.55, 1, 1]), 0) * -.00018) * (1 - s.lips()) * (1 - s.near_eye(.0025))
        D += much * .0010 * bell(np.stack([np.abs(R[:, 0]), R[:, 1], R[:, 2]], 1), (.034, -.125, -.0185), (.013, .02, .0055)); s.groove = np.clip(-D / .0009, 0, 1); s.V += s.N * (D * (1 - .9 * s.near_eye(.0016)))[:, None]; s.normals()
    # -------------------------------------------------------- skin
    def skin(s, tone=(.60, .37, .27), red=1., age=.4, freckles=.2, stubble=0., oily=.5, spots=.5, sss=.0017, pores=1., lips=.8, under=0., hair=(.05, .03, .02), zones=1., dry=0.):
        """zones 0: one grain all over (looks like leather close up); 1: pores beside the nose, crossed lines on the forehead, smooth lids, shine only on nose, forehead, chin and lower lid. dry: lips without gloss"""
        P, R, no = s.V, s.R, s.no; mir = np.abs(R) * [1, -1, 1]; mir = np.stack([np.abs(R[:, 0]), R[:, 1], R[:, 2]], 1); T = A(tone); dark = T.max() < .30; C = np.tile(T, (len(P), 1))
        def tint(w, col): C[:] = C * (1 - np.clip(w, 0, 1)[:, None]) + A(col) * np.clip(w, 0, 1)[:, None]
        blood = T * .55 + A([.50, .10, .07]) * (.5 * T.max() / .6); C *= (1 + .020 * no(P, .030) + .028 * no(P, .009) + .040 * no(P, .0030) + .035 * no(P, .0013, 60))[:, None]
        rz = bell(mir, (.0, -.165, -.032), (.013, .02, .012)) * .60 + bell(mir, (.050, -.120, -.036), (.024, .04, .020)) * .50 + bell(mir, (.076, -.04, -.025), (.014, .04, .034)) * .55 + bell(mir, (.0, -.145, -.105), (.018, .02, .012)) * .22 + bell(mir, (.015, -.150, -.044), (.007, .02, .009)) * .55
        tint(red * rz * (.72 + .32 * no(P, .006) + .22 * no(P, .0022)), blood); tint(.20 * red * np.clip(no(P, .016) - .4, 0, 1), blood)
        tint(.32 * bell(mir, (.028, -.125, -.0135), (.017, .02, .0055)) + .18 * bell(mir, (.016, -.125, .004), (.006, .02, .010)), T * A([.66, .56, .62]))           # under the eyes, inner corners
        tint(.70 * s.near_eye(.0022), blood * 1.0); tint(.55 * s.near_eye(.0042) * (s.V[:, 2] > .0004), T * A([.46, .34, .30])); s.lipm = l = s.lips(); lip = T * .42 + A([.40, .105, .085]) * (.62 if not dark else .22); tint(l * lips, lip); C *= (1 - .10 * l * np.clip(no(P * [6, 1, 1], .004), -1, 1))[:, None]
        fk = np.clip(no(P, .0031, 60) - 1.35, 0, .6) / .6 * (.4 + .6 * ease(no(P, .02), -.5, 1)) * np.clip(bell(mir, (.034, -.13, -.022), (.036, .06, .020)) * 1.4 + .15, 0, 1); tint(freckles * fk * .75, T * A([.52, .38, .30])); tint(spots * .55 * np.clip(no(P, .0085, 60) - 2.05, 0, .5) / .5, T * A([.60, .44, .36]))
        s.beard = b = s.beardmask(); tint(.45 * getattr(s, "groove", 0 * R[:, 0]), T * A([.62, .50, .48])); tint(under * s.scalp(getattr(s, "recede", 0)), A(hair)) if under else None; tint(stubble * .34 * b, T * A([.50, .52, .56])); C = np.clip(C, .004, .95)
        me = bpy.data.meshes.new("skin"); me.vertices.add(len(P)); me.vertices.foreach_set("co", P.astype(np.float32).ravel()); nf = len(s.f); me.loops.add(nf * 4); me.loops.foreach_set("vertex_index", s.f.ravel().astype(np.int32)); me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth(); o = bpy.data.objects.new("skin", me); bpy.context.scene.collection.objects.link(o)
        tz = np.clip(bell(mir, (0, -.16, -.02), (.016, .03, .035)) + bell(mir, (0, -.14, .045), (.035, .04, .022)) * .7 + bell(mir, (0, -.14, -.10), (.02, .03, .012)) * .5, 0, 1); rough = .47 - .13 * oily * tz + .03 * no(P, .012) - .16 * l + .03 * age; rough -= .30 * s.near_eye(.0014); rough += .16 * l * min(1.6, 1.6 * dry)
        lidz = np.clip(bell(mir, (.033, -.130, .0085), (.018, .030, .0075)) * 1.3, 0, 1); bag = np.clip(bell(mir, (.034, -.125, -.0165), (.019, .030, .0085)) * 1.3, 0, 1); brw = ease(R[:, 2], .018, .030) * ease(-R[:, 1], .070, .100); wing = bell(mir, (.021, -.145, -.030), (.015, .04, .016)); gloss = np.clip(tz * (1 + .25 * no(P, .012)) + .75 * bell(mir, (.033, -.125, -.0075), (.014, .02, .0035)), 0, 1)
        net = 1 - zones * (1 - np.clip(.36 + .34 * brw + .25 * bell(mir, (.0, -.14, -.10), (.02, .03, .012)) - .30 * lidz, .02, 1)); rough += zones * .085 * (1 - gloss) * (1 - l); rough += (.34 * under * s.scalp(getattr(s, 'recede', 0)) if under else 0); pore = np.clip(.42 + .9 * bell(mir, (.026, -.14, -.034), (.026, .04, .020)) + .5 * tz + .35 * b, 0, 1.5) * (1 - l) * (1 - .8 * s.near_eye(.004)) * (1 - .6 * s.isin(4, 5))
        pore = pore * (1 - zones) + zones * np.clip(.14 + 1.25 * wing + .55 * tz + .20 * brw - .5 * lidz - .3 * bag, .0, 1.6) * (1 - l) * (1 - .8 * s.near_eye(.004)); coat = 1 - zones * (1 - np.clip(1.9 * gloss + .12, 0, 2.2))
        for k, v in (("Col", np.hstack([C, np.ones((len(C), 1))])), ("rough", rough), ("pore", pore), ("lip", l), ("net", net), ("coat", coat)):
            q = me.attributes.new(k, "FLOAT_COLOR" if v.ndim == 2 else "FLOAT", "POINT"); q.data.foreach_set("color" if v.ndim == 2 else "value", v.astype(np.float32).ravel())
        m = bpy.data.materials.new("skin"); m.use_nodes = True; t = m.node_tree; N, L = t.nodes.new, t.links.new; bs = t.nodes["Principled BSDF"]; at = lambda k, o_="Fac": (lambda n_: (setattr(n_, "attribute_name", k), n_.outputs[o_])[1])(N("ShaderNodeAttribute"))
        def mth(op, a, b=None):
            q = N("ShaderNodeMath"); q.operation = op
            for v, i in ((a, 0), (b, 1)):
                if v is not None: L(v, q.inputs[i]) if hasattr(v, "node") else setattr(q.inputs[i], "default_value", v)
            return q.outputs[0]
        co = N("ShaderNodeTexCoord").outputs["Object"]
        def tex(kind, sc, **k):
            q = N(kind); L(co, q.inputs["Vector"]); q.inputs["Scale"].default_value = sc
            for a_, v in k.items(): q.inputs[a_].default_value = v
            return q
        por = tex("ShaderNodeTexVoronoi", 1050., Randomness=1.).outputs["Distance"]; por = mth("MULTIPLY", mth("SMOOTHSTEP" if False else "SUBTRACT", 1., mth("MINIMUM", mth("MULTIPLY", por, 2.6), 1.)), -1.); big = tex("ShaderNodeTexVoronoi", 520., Randomness=1.).outputs["Distance"]; big = mth("MULTIPLY", mth("SUBTRACT", 1., mth("MINIMUM", mth("MULTIPLY", big, 3.4), 1.)), -1.)
        cell = N("ShaderNodeTexVoronoi"); cell.feature = "DISTANCE_TO_EDGE"; L(co, cell.inputs["Vector"]); cell.inputs["Scale"].default_value = 1500.; net = mth("MINIMUM", mth("MULTIPLY", cell.outputs["Distance"], 5.), 1.); fine = tex("ShaderNodeTexNoise", 2600., Detail=3.).outputs[0]
        hgt = mth("ADD", mth("MULTIPLY", at("pore"), mth("ADD", mth("MULTIPLY", por, .55), mth("MULTIPLY", big, .9))), mth("ADD", mth("MULTIPLY", mth("MULTIPLY", net, at("net")), .30 + .25 * age), mth("MULTIPLY", fine, .35 - .13 * zones))); bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = 1.; bu.inputs["Distance"].default_value = .00021 * pores; L(hgt, bu.inputs["Height"])
        L(at("Col", "Color"), bs.inputs["Base Color"]); L(mth("ADD", at("rough"), mth("MULTIPLY", mth("SUBTRACT", fine, .5), .22 - .12 * zones)), bs.inputs["Roughness"]); L(bu.outputs[0], bs.inputs["Normal"]); bs.inputs["Subsurface Weight"].default_value = 1.; bs.inputs["Subsurface Radius"].default_value = (1., .34, .18) if not dark else (1., .45, .30); bs.inputs["Subsurface Scale"].default_value = sss; bs.inputs["Subsurface Anisotropy"].default_value = .8; bs.subsurface_method = "RANDOM_WALK_SKIN"; bs.inputs["Specular IOR Level"].default_value = .48; L(mth("MULTIPLY", at("coat"), .10 * oily), bs.inputs["Coat Weight"]); bs.inputs["Coat Roughness"].default_value = .22; me.materials.append(m); s.obj.append(o); s.C = C; return o
    def near_eye(s, w):
        d = np.linalg.norm(np.stack([np.abs(s.V[:, 0]), s.V[:, 1], s.V[:, 2]], 1) - s.eye, axis=1); return (1 - ease(d - s.er, .0002, w)) * (s.V[:, 1] < s.eye[1])
    lipshape = (1., 1., 0.)                                              # height of the upper lip, of the lower lip, how far the border dissolves (0 to 1)
    def lips(s):
        hu, hl, rag = s.lipshape; x = np.abs(s.R[:, 0]) / .0265; z = s.R[:, 2]; up = -.0685 + .0125 * hu * np.clip(1 - x ** 2.4, 0, 1) - .0022 * np.exp(-(x / .16) ** 2) + .0010 * np.exp(-((x - .32) / .15) ** 2); lo = -.0685 - .0145 * hl * np.clip(1 - x ** 2.2, 0, 1); s.nl = s.no(s.V, .006) if not hasattr(s, 'nl') else s.nl; q = np.clip(rag * (1 + .9 * np.sin(s.R[:, 0] * 310 + 2.1)), 0, 2); return ease(up - z + (.0004 + .0007 * rag) * s.nl, -.0011 - .0012 * q, .0009 + .0010 * q) * ease(z - lo + (.0004 + .0009 * rag) * s.nl, -.0014 - .0016 * q, .0010 + .0014 * q) * (x < 1.02) * (s.R[:, 1] < -.118)
    def beardmask(s):
        R = s.R; x = np.abs(R[:, 0]); n = s.no(s.V, .012) * .003; jaw = -.060 + .052 * ease(x, .040, .066) + .010 * ease(x, .060, .074); g = ease(jaw - R[:, 2] + n, -.004, .006) * ease(R[:, 2] + n, -.150, -.132) * ease(-R[:, 1], .035, .055); mo = np.clip(bell(np.stack([x, R[:, 2]], 1), (.014, -.0515), (.019, .0065)) * 1.8, 0, 1) * (R[:, 1] < -.125); return np.clip(np.maximum(g, mo), 0, 1) * (1 - s.lips() if not hasattr(s, "lipm") else 1 - s.lipm) * (1 - .75 * bell(np.stack([x, R[:, 2]], 1), (.017, -.092), (.006, .007)))
    # -------------------------------------------------------- hair: every hair a curve
    def scatter(s, mask, n):
        q = s.V[s.f]; ar = np.linalg.norm(np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]), axis=1) / 2 * mask[s.f].mean(1); i = s.r.choice(len(ar), n, p=ar / ar.sum()); u, v = s.r.random((2, n)); w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1); mixq = lambda X: (X[s.f[i]] * w[:, :, None]).sum(1); N = mixq(s.N); return mixq(s.V), N / np.linalg.norm(N, axis=1, keepdims=True), mixq(s.R)
    def curves(s, name, P, rad, mat, taper=.25):
        """P: hairs x points x 3; rad: thickness at the root in metres (a human hair .00004, drawn a little thicker)"""
        n, m = P.shape[:2]; h = bpy.data.hair_curves.new(name); h.add_curves([m] * n); h.position_data.foreach_set("vector", P.astype(np.float32).ravel()); t = np.linspace(0, 1, m); r = np.asarray(rad) * np.ones(n); r = r[:, None] * (1 - (1 - taper) * t ** 2); a = h.attributes.get("radius") or h.attributes.new("radius", "FLOAT", "POINT"); a.data.foreach_set("value", r.astype(np.float32).ravel()); o = bpy.data.objects.new(name, h); bpy.context.scene.collection.objects.link(o); h.materials.append(mat); s.obj.append(o); return o
    def hairmat(s, name, melanin=.75, red=.35, rough=.28, grey=0., vary=.25):
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes.new, t.links.new; t.nodes.remove(t.nodes["Principled BSDF"]); q = N("ShaderNodeBsdfHairPrincipled"); q.parametrization = "MELANIN"; i = N("ShaderNodeHairInfo"); out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); L(q.outputs[0], out.inputs[0]); q.inputs["Melanin Redness"].default_value = red; q.inputs["Roughness"].default_value = rough; q.inputs["Radial Roughness"].default_value = .45
        q.inputs["Random Roughness"].default_value = .2; q.inputs["Random Color"].default_value = vary; L(i.outputs["Random"], q.inputs["Random"])
        if grey: c = N("ShaderNodeMath"); c.operation = "GREATER_THAN"; L(i.outputs["Random"], c.inputs[0]); c.inputs[1].default_value = grey; u = N("ShaderNodeMath"); u.operation = "MULTIPLY"; L(c.outputs[0], u.inputs[0]); u.inputs[1].default_value = melanin - .05; d = N("ShaderNodeMath"); L(u.outputs[0], d.inputs[0]); d.inputs[1].default_value = .05; L(d.outputs[0], q.inputs["Melanin"])
        else: q.inputs["Melanin"].default_value = melanin
        return m
    def grow(s, name, mask, n, length, comb, mat, rad=.00005, lift=.5, bend=.8, clump=.5, clumps=600, curl=.0, pts=7, drop=.3, messy=.18):
        """hairs on the skin where mask > 0. comb(P) = direction to lie down in, lift 0 flat .. 1 upright, clump 0..1 draws tips together, curl metres"""
        P, N, R = s.scatter(mask, n); L_ = (length(R) if callable(length) else np.full(n, length)) * s.r.uniform(.65, 1.12, n); d = comb(R); d = d - N * (d * N).sum(1)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; d += s.r.normal(0, messy, (n, 3)); up = lift * s.r.uniform(.7, 1.3, n)[:, None]; t = np.linspace(0, 1, pts); Q = np.zeros((n, pts, 3)); Q[:, 0] = P - N * .0006; v = N * up + d * (1 - up * .6); v /= np.linalg.norm(v, axis=1, keepdims=True)
        for k in range(1, pts): h = v + d * bend * t[k] + A([0, 0, -1.]) * drop * t[k] * (L_ / .05)[:, None]; h /= np.linalg.norm(h, axis=1, keepdims=True); Q[:, k] = Q[:, k - 1] + h * (L_ / (pts - 1))[:, None]
        if clump:
            c = s.r.choice(n, min(clumps, n), replace=False); from_ = np.empty(n, int)
            for i in range(0, n, 4000): from_[i:i + 4000] = c[((P[i:i + 4000, None] - P[c][None]) ** 2).sum(2).argmin(1)]
            off = P - P[from_]; w = (clump * s.r.uniform(.5, 1.1, n)[:, None] * t[None] ** 1.5)[:, :, None]; Q = Q - w * off[:, None] * .95 + w * .55 * ((Q[from_] - P[from_][:, None]) - (Q - P[:, None]))
        if curl: ph = s.r.random(n) * 6.3; fr = s.r.uniform(5, 9, n); u = np.cross(d, N); Q += (np.sin(fr[:, None] * t + ph[:, None]) - np.sin(ph)[:, None])[:, :, None] * u[:, None] * curl * t[None, :, None] + (np.cos(fr[:, None] * t + ph[:, None]) - np.cos(ph)[:, None])[:, :, None] * N[:, None] * curl * t[None, :, None]
        return s.curves(name, Q, rad * s.r.uniform(.8, 1.15, n), mat)
    def scalp(s, recede=.0, sides=1.):
        R = s.R; hl = np.interp(R[:, 1], [-.155, -.135, -.115, -.090, -.066, -.050, -.034, -.018, .004, .03, .08], [.074 + .03 * recede, .071 + .03 * recede, .062 + .034 * recede, .040 + .016 * recede, .016, -.030, -.004, .012, -.010, -.062, -.085]) + .0022 * s.no(s.V, .010) + .0015 * s.no(s.V, .004); return ease(R[:, 2] - hl, -.004, .012) * (~s.isin(4, 5)) * np.where(np.abs(R[:, 0]) < .2, 1, 0)
    def brows(s, mat, thick=1., n=520, dz=0., arch=0., tail=1.25, stray=0., long=1., rad=.000036, mess=.14):
        """tail above 1.25: thinner towards the temple; stray: share of hairs that stand outside the band; long: 1.8 with n=20 for an old person's wiry ones"""
        for g in (1, -1):
            P0 = []; t = np.clip(s.r.beta(1.1, tail, n), 0, 1); x = g * (.0125 + t * .040); zc = .0170 + .0062 * np.sin(t * 2.35) - .0055 * ease(t, .62, 1.) + dz + arch * np.sin(t * 3.0); wd = .0040 * thick * (1 - .72 * t ** 1.4); z = zc + s.r.uniform(-1, 1, n) * wd * np.where(s.r.random(n) < stray, 1.9, 1.); P, N = s.front(x, z); d = np.stack([g * (.35 + .75 * t), np.full(n, .10) + .55 * t, .95 - 1.55 * t - .8 * (z - zc) / wd * .35], 1); d = d - N * (d * N).sum(1)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True); d += s.r.normal(0, mess, (n, 3)); l = long * s.r.uniform(.0055, .0095, n) * (1 - .25 * t); q = np.linspace(0, 1, 6); s.curves("brow", P[:, None] - N[:, None] * .0004 + (np.sin(q * s.r.uniform(2, 5, n)[:, None]) * s.r.normal(0, .0004 * long ** 2, n)[:, None])[:, :, None] * A([0, 0, 1.]) + d[:, None] * (l[:, None] * q)[:, :, None] + N[:, None] * (.0011 * np.sin(q * 2.2))[None, :, None] * long, rad * s.r.uniform(.6, 1.2, n), mat, .15)
    def front(s, x, z):
        """places on the front of the face for given x, z"""
        k = np.nonzero((s.V[:, 1] < -.075) & (s.N[:, 1] < -.15))[0]
        i = np.concatenate([k[((s.V[k][None, :, 0] - x[j:j + 40, None]) ** 2 + (s.V[k][None, :, 2] - z[j:j + 40, None]) ** 2).argmin(1)] for j in range(0, len(x), 40)]); return s.V[i] + np.stack([x - s.V[i, 0], 0 * x, z - s.V[i, 2]], 1), s.N[i]
    def lidline(s, g):
        """edges of the opening of one eye: x -> (upper place, lower place)"""
        c = s.eye * [g, 1, 1]; d = s.V - c; r = np.linalg.norm(d, axis=1); k = (r < s.er + .0026) & (d[:, 1] < -.0035) & (np.abs(d[:, 0]) < .0145); Q = s.V[k]; X = np.linspace(-.0125, .0125, 40); out = []
        for x in X:
            q = Q[np.abs(Q[:, 0] - c[0] - x) < .0006]
            if len(q) < 6: continue
            q = q[np.argsort(q[:, 2])]; gap = np.diff(q[:, 2]); i = gap.argmax()
            if gap[i] < .0016: continue
            up, lo = q[i + 1:], q[:i + 1]; out.append((up[up[:, 2] < up[0, 2] + .0009][:, 1].argmin() * 0 + x, up[np.argmin(up[:, 2] + .22 * up[:, 1])], lo[np.argmax(lo[:, 2] - .5 * lo[:, 1])]))
        return out
    def lashes(s, mat, up=130, low=55, long=.0068):
        for g in (1, -1):
            E = s.lidline(g); X = A([e[0] for e in E]) * g; o_ = np.argsort(X); X = X[o_]; U = A([e[1] for e in E])[o_]; W = A([e[2] for e in E])[o_]; U = s.smooth1(U); W = s.smooth1(W); s.lid = getattr(s, "lid", {}); s.lid[g] = (X, U, W)
            for Z, n, l0, sg in ((U, up, long, 1), (W, low, long * .55, -1)):
                t = s.r.uniform(.05, .99, n); i = t * (len(X) - 1); P = np.stack([np.interp(i, np.arange(len(X)), Z[:, j]) for j in range(3)], 1); c = s.eye * [g, 1, 1]; out = P - c; out /= np.linalg.norm(out, axis=1, keepdims=True); d = out * .9 + np.stack([g * (t - .42) * .95, np.full(n, -.55), np.full(n, -.22 * sg)], 1); d /= np.linalg.norm(d, axis=1, keepdims=True); d += s.r.normal(0, .07, (n, 3)); l = l0 * (.55 + .75 * np.sin(np.clip(t * 2.5 + .35, 0, 3.0))) * s.r.uniform(.7, 1.1, n); q = np.linspace(0, 1, 8); Q = P[:, None] + d[:, None] * (l[:, None] * q)[:, :, None] + A([0, 0, 1.])[None, None] * (sg * .62 * l[:, None] * q ** 2.1)[:, :, None]; s.curves("lash", Q, .000050, mat, .08)
    @staticmethod
    def smooth1(X):
        for _ in range(4): Y = X.copy(); Y[1:-1] = (X[:-2] + 2 * X[1:-1] + X[2:]) / 4; X = Y
        return X
    # -------------------------------------------------------- eyes
    def eyes(s, iris=(.17, .24, .28), inner=(.30, .19, .08), look=(0, 0), pupil=.0017, back=.0007, target=None):
        """look: degrees sideways, up. target: a place both eyes aim at exactly, e.g. the camera (better near the lens). back: the eyeball sits this far behind the lids"""
        def turn(g):
            if target is None: return (math.radians(-look[1]), 0, math.radians(look[0] - g * .8))
            w = A(target) - (s.eye * [g, 1, 1] + [0, back, 0]); return (-math.atan2(w[2], math.hypot(w[0], w[1])), 0, math.atan2(w[0], -w[1]))
        n = 1024; y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r = np.hypot(x, y); a = np.arctan2(y, x); R_ = s.r; fib = np.zeros((n, n))
        for k in (60, 95, 150, 230): fib += np.sin(a * k + 2.2 * np.sin(a * R_.integers(3, 9) + R_.random() * 6) + R_.random() * 6 + 1.6 * np.sin(r * R_.uniform(9, 16) + a * R_.integers(2, 6))) * (60 / k) ** .5
        fib = fib / 2.2; I, J = A(iris), A(inner); fib = fib + .5 * np.sin(a * 11 + 3 * np.sin(a * 4) + 4 * r); c = I * np.clip(1 + .62 * fib[..., None], .12, 3); col = ease(r, .34, .56); c = J * (1 + .35 * fib[..., None]) * (1 - col[..., None]) + c * col[..., None]; c *= (1 + .35 * np.exp(-((r - .47 - .03 * np.sin(a * 13 + 2 * np.sin(a * 5))) / .045) ** 2))[..., None]; crypt = np.clip(np.sin(a * 23 + 3 * np.sin(a * 7)) * np.sin(r * 26 + 2 * np.sin(a * 9)) - .55, 0, 1); c *= (1 - .55 * crypt * ease(r, .4, .5) * (1 - ease(r, .8, .95)))[..., None]; c *= (1 - .92 * ease(r, .74, 1.0))[..., None]; c *= (.62 + .38 * ease(-y, -.75, .25))[..., None]; pr = pupil / .0059; c *= ease(r, pr, pr + .035)[..., None]; c = np.clip(c, 0, 1)
        im = bpy.data.images.new("iris", n, n); q = np.ones((n, n, 4), np.float32); q[..., :3] = np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - .055); im.pixels.foreach_set(q.ravel()); im.pack(); mk = lambda nm: (lambda m: (setattr(m, "use_nodes", True), m)[1])(bpy.data.materials.new(nm))
        mi = mk("iris"); t = mi.node_tree; b = t.nodes["Principled BSDF"]; ti = t.nodes.new("ShaderNodeTexImage"); ti.image = im; t.links.new(ti.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .6; b.inputs["Specular IOR Level"].default_value = .1; bu = t.nodes.new("ShaderNodeBump"); bu.inputs["Distance"].default_value = .0002; bu.inputs["Strength"].default_value = .5; t.links.new(ti.outputs[0], bu.inputs["Height"]); t.links.new(bu.outputs[0], b.inputs["Normal"])
        mw = mk("white"); t = mw.node_tree; b = t.nodes["Principled BSDF"]; at = t.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"; t.links.new(at.outputs["Color"], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .12; b.inputs["Subsurface Weight"].default_value = .25; b.inputs["Subsurface Radius"].default_value = (1, .55, .4); b.inputs["Subsurface Scale"].default_value = .0014; b.inputs["Coat Weight"].default_value = .8; b.inputs["Coat Roughness"].default_value = .03
        mc = mk("cornea"); t = mc.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.376; b.inputs["Roughness"].default_value = .0; b.inputs["Base Color"].default_value = (1, 1, 1, 1); tr = t.nodes.new("ShaderNodeBsdfTransparent"); mx = t.nodes.new("ShaderNodeMixShader"); lp = t.nodes.new("ShaderNodeLightPath"); t.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], next(n_ for n_ in t.nodes if n_.type == "OUTPUT_MATERIAL").inputs[0])
        rl, rc = .0059, .0078; zl = math.sqrt(s.er ** 2 - rl ** 2); cc = zl - math.sqrt(rc ** 2 - rl ** 2); m = 96
        def lathe(prof, name, mat):
            V = [(rr * math.cos(math.tau * j / m), -h, rr * math.sin(math.tau * j / m)) for rr, h in prof for j in range(m)]; F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m) for i in range(len(prof) - 1) for j in range(m)]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); me.shade_smooth(); return me
        th = np.linspace(math.asin(rl / s.er), 2.4, 170); m = 320; white = lathe([(rl * .97, zl - .0003)] + [(s.er * math.sin(v), s.er * math.cos(v)) for v in th], "white", mw); P = A([v.co for v in white.vertices]); rr = np.hypot(P[:, 0], P[:, 2]); no = s.no; az = np.arctan2(P[:, 2], P[:, 0]); ves = np.clip(np.clip(1 - np.abs(no(np.stack([az * .0075, rr * .22, 0 * az], 1), .0021, 30)) * 5., 0, 1) * ease(rr, .0063, .0092) + .5 * np.clip(1 - np.abs(no(P, .0030, 24)) * 7., 0, 1) * ease(rr, .0066, .0100), 0, 1); cw = A([.36, .290, .250])[None] * (1 - .05 * no(P, .004)[:, None]); cw = cw * (1 - .72 * ves[:, None]) + A([.42, .085, .06]) * .72 * ves[:, None]; cw = cw * (1 + .10 * no(P, .0055)[:, None] * A([.2, .6, 1.])); lim = 1 - ease(rr, .0058, .0070); cw = cw * (1 - .55 * lim[:, None]) + A([.30, .27, .26]) * .55 * lim[:, None]; cn = ease(np.abs(P[:, 0]), .0078, .0112)[:, None]; cw = cw * (1 - .6 * cn) + A([.36, .15, .11]) * .6 * cn; cw = cw * (1 - .70 * ease(P[:, 2], -.0004, .0046) - .20 * ease(-P[:, 2], .0025, .0060))[:, None]; q = white.attributes.new("Col", "FLOAT_COLOR", "POINT"); q.data.foreach_set("color", np.hstack([cw, np.ones((len(cw), 1))]).astype(np.float32).ravel())
        m = 96; cor = lathe([(1e-6, cc + rc)] + [(rc * math.sin(v), cc + rc * math.cos(v)) for v in np.linspace(.02, math.asin(rl / rc), 24)] + [(rl * 1.01, zl - .0006)], "cornea", mc); ir = lathe([(1e-6, zl - .0016), (rl * .3, zl - .0014), (rl * .6, zl - .0010), (rl * 1.0, zl - .0001)], "iris", mi); uv = ir.uv_layers.new(name="uv")
        for l in ir.loops: v = ir.vertices[l.vertex_index].co; uv.data[l.index].uv = (v.x / rl * .5 + .5, v.z / rl * .5 + .5)
        for g in (1, -1):
            for me in (white, cor, ir): o = bpy.data.objects.new(me.name, me); bpy.context.scene.collection.objects.link(o); o.location = s.eye * [g, 1, 1] + [0, back, 0]; o.rotation_euler = turn(g); s.obj.append(o)
    def tears(s, rim=.0005, back=.0007):
        """what lies between lid and eyeball: the narrow wet edge of both lids, the flesh in the inner corner, a thin line of tears. Without it eyes look cut out. Call after lashes()"""
        S = bpy.context.scene
        def mat(name, col, rough, coat, cr):
            m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Subsurface Weight"].default_value = .8; b.inputs["Subsurface Radius"].default_value = (1, .3, .2); b.inputs["Subsurface Scale"].default_value = .0011; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = cr; c = t.nodes.new("ShaderNodeTexCoord"); n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 900.; n.inputs["Detail"].default_value = 3.; g = t.nodes.new("ShaderNodeNewGeometry"); t.links.new(g.outputs["Position"], n.inputs["Vector"]); r = t.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .7; r.color_ramp.elements[0].color = (*[v * .72 for v in col], 1); r.color_ramp.elements[1].color = (*[min(1, v * 1.18) for v in col], 1); t.links.new(n.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs["Base Color"]); u = t.nodes.new("ShaderNodeBump"); u.inputs["Distance"].default_value = .00025; t.links.new(n.outputs[0], u.inputs["Height"]); t.links.new(u.outputs[0], b.inputs["Normal"]); return m
        tone = np.clip(s.C[s.near_eye(.004) > .5].mean(0), .02, .9); mr = mat("lidrim", tone * [.98, .80, .74], .42, .18, .22); mf = mat("caruncle", tone * [1.0, .70, .63], .46, .14, .24)
        m = bpy.data.materials.new("tear"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Transmission Weight"].default_value = 1; b.inputs["IOR"].default_value = 1.33; b.inputs["Roughness"].default_value = .05
        for g, (X, U, W) in s.lid.items():
            c = s.eye * [g, 1, 1] + [0, back, 0]
            for Z, sg, th in ((W, 1, rim), (U, -1, rim * .5)):
                Z = np.stack([np.interp(np.linspace(0, len(Z) - 1, 90), np.arange(len(Z)), Z[:, j]) for j in range(3)], 1); rows = []; th = th * (.55 + .45 * np.sin(np.linspace(.25, 2.9, 90)) + .12 * np.sin(np.linspace(0, 17, 90)))[:, None]
                for u in np.linspace(0, 1, 7): q = Z + A([0, 0, sg]) * th * u - c; dd = np.linalg.norm(q, axis=1, keepdims=True); rows.append(c + q / dd * ((dd + .00005) * (1 - u ** 1.6) + (s.er + .00002) * u ** 1.6 + .00010 * math.sin(u * math.pi)))
                me = bpy.data.meshes.new("rim"); me.from_pydata(np.concatenate(rows).tolist(), [], [(i * 90 + j, i * 90 + j + 1, (i + 1) * 90 + j + 1, (i + 1) * 90 + j) for i in range(6) for j in range(89)]); me.shade_smooth(); me.materials.append(mr); o = bpy.data.objects.new("rim", me); S.collection.objects.link(o); s.obj.append(o)
                if sg > 0: P = rows[-1][6:-6]
            inn = min((U[0] + W[0]) / 2, (U[-1] + W[-1]) / 2, key=lambda v: abs(v[0])); bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(inn[0] + g * .0004, inn[1] + .0034, inn[2] - .0006)); o = bpy.context.object; o.name = "caruncle"; o.scale = (.0037, .0026, .0027); o.data.shade_smooth(); o.data.materials.append(mf); s.obj.append(o)
            cu = bpy.data.curves.new("tear", "CURVE"); cu.dimensions = "3D"; sp = cu.splines.new("POLY"); sp.points.add(len(P) - 1); [setattr(p, "co", (*q, 1)) for p, q in zip(sp.points, P)]; cu.bevel_depth = .00011; cu.bevel_resolution = 4; o = bpy.data.objects.new("tear", cu); cu.materials.append(m); S.collection.objects.link(o); s.obj.append(o)
    # -------------------------------------------------------- expression and repairs
    def lids(s, up, low):
        """closes the lids by degrees: up={1: 11, -1: 9} (1: her left eye), low the same from below. 5 awake, 10 tired. The corners run to a point"""
        for g in (1, -1):
            c = s.eye * [g, 1, 1]; d = s.V - c; rr = np.linalg.norm(d, axis=1); el = np.arctan2(d[:, 2], -d[:, 1]); wx = np.clip(1 - ((d[:, 0] * g - .0012) / .0150) ** 2, 0, 1) ** .8; near = 1 - ease(rr, .0150, .0215); wu = near * wx * ease(el, -.05, .22) * (1 - ease(el, .45, 1.15)) * (d[:, 1] < 0); wl = near * wx * ease(-el, -.05, .22) * (1 - ease(-el, .45, 1.1)) * (d[:, 1] < 0)
            ang = -math.radians(up[g]) * wu + math.radians(low[g]) * wl; cs, sn = np.cos(ang), np.sin(ang); y, z = -d[:, 1], d[:, 2]; s.V[:, 1] = c[1] - (y * cs - z * sn); s.V[:, 2] = c[2] + (z * cs + y * sn); dx = d[:, 0] * g; z = s.V[:, 2] - c[2]
            for x0, wd, zc, k_ in ((-.0112, .0030, -.0010, .62), (.0128, .0026, .0002, .35)): w = k_ * np.exp(-((dx - x0) / wd) ** 2) * np.exp(-((z - zc) / .0050) ** 2) * (1 - ease(rr, .0155, .0195)) * (d[:, 1] < 0); s.V[:, 2] -= w * (z - zc)
        s.normals()
    def relax(s, c, r, much=.7, rounds=30):
        """irons a small place smooth again where several shape() or wrinkles() have pinched it"""
        k = bell(s.V, c, r); on = k > .02; f = s.f[on[s.f].any(1)]; ids, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 4); n = len(ids); a_ = np.concatenate([f[:, i] for i in range(4)]); b_ = np.concatenate([f[:, (i + 1) % 4] for i in range(4)]); dg = np.maximum(np.bincount(a_, minlength=n), 1)[:, None]; X = s.V[ids]; w = (much * k[ids])[:, None]; w[~on[ids]] = 0
        for _ in range(rounds): X = X * (1 - w) + w * np.stack([np.bincount(a_, X[b_, i], n) for i in range(3)], 1) / dg
        s.V[ids] = X; s.normals()
    def detail(s, relief, colour, depth=.00125):
        """lays the two drawn maps of maps.py on the skin (they belong to the untouched scan, so they follow every shape())"""
        me = s.obj[0].data; th = np.arctan2(s.R[:, 0], -(s.R[:, 1] + .03)); q = np.stack([(th * .11 + .1375) / .275, (s.R[:, 2] + .165) / .25, 0 * th], 1); at = me.attributes.new("muv", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", q.astype(np.float32).ravel()); t = me.materials[0].node_tree; N, L = t.nodes.new, t.links.new; u = N("ShaderNodeAttribute"); u.attribute_name = "muv"
        def img(f): q = N("ShaderNodeTexImage"); q.image = bpy.data.images.load(f); q.image.colorspace_settings.name = "Non-Color"; q.extension = "EXTEND"; q.interpolation = "Cubic"; L(u.outputs["Vector"], q.inputs[0]); return q.outputs[0]
        bu = next(n for n in t.nodes if n.type == "BUMP"); bs = t.nodes["Principled BSDF"]; b2 = N("ShaderNodeBump"); b2.inputs["Distance"].default_value = depth; b2.inputs["Strength"].default_value = 1.; L(img(relief), b2.inputs["Height"]); L(b2.outputs[0], bu.inputs["Normal"]); cs = bs.inputs["Base Color"].links[0].from_socket; mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; L(cs, mx.inputs[6]); g2 = N("ShaderNodeVectorMath"); g2.operation = "SCALE"; g2.inputs[3].default_value = 2.; L(img(colour), g2.inputs[0]); L(g2.outputs[0], mx.inputs[7]); L(mx.outputs[2], bs.inputs["Base Color"])
def photo_mat(name, folder, base, metres=.25, bump=.0012, tint=(1, 1, 1), rough=1., box=True, sheen=0., disp_ext="png"):
    """a surface photographed for real (colour, roughness, normals, height; e.g. Poly Haven, CC0), laid on by the metre from three sides"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes.new, t.links.new; b = t.nodes["Principled BSDF"]; c = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / metres,) * 3; L(c.outputs["Object"], mp.inputs[0])
    def im(sfx, data):
        f = next((os.path.join(folder, base + "_" + sfx + e) for e in (".jpg", ".png") if os.path.exists(os.path.join(folder, base + "_" + sfx + e))), None); q = N("ShaderNodeTexImage"); q.image = bpy.data.images.load(f); q.image.colorspace_settings.name = "Non-Color" if data else "sRGB"; q.projection = "BOX" if box else "FLAT"; q.projection_blend = .25; L(mp.outputs[0], q.inputs[0]); return q.outputs[0]
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; L(im("diff", 0), mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); L(mx.outputs[2], b.inputs["Base Color"]); q = N("ShaderNodeMath"); q.operation = "MULTIPLY"; L(im("rough", 1), q.inputs[0]); q.inputs[1].default_value = rough; L(q.outputs[0], b.inputs["Roughness"]); bu = N("ShaderNodeBump"); bu.inputs["Distance"].default_value = bump; bu.inputs["Strength"].default_value = 1; L(im("disp", 1), bu.inputs["Height"]); L(bu.outputs[0], b.inputs["Normal"]); b.inputs["Sheen Weight"].default_value = sheen; b.inputs["Sheen Roughness"].default_value = .4; return m
def sweater(p, mat, neck=-.150, air=.007, roll=True, fuzz=None):
    """jumper with a rolled collar, grown from the body"""
    k = (p.R[:, 2] < neck + .02 * ease(p.R[:, 1], -.06, .04)); f = p.f[k[p.f].all(1)]; ids, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 4); P = p.V[ids].copy(); n = len(P); E = np.vstack([f[:, [i, (i + 1) % 4]] for i in range(4)]); a, b = E.T; dg = np.bincount(a, minlength=n)[:, None]
    for _ in range(90): P = .5 * P + .5 * np.stack([np.bincount(a, P[b, i], n) for i in range(3)], 1) / np.maximum(dg, 1)
    q = P[f]; m_ = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); N = np.stack([np.bincount(f.ravel(), np.repeat(m_[:, i], 4), n) for i in range(3)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; an = np.arctan2(P[:, 0], -P[:, 1] - .02); dn = ease(-P[:, 2], .17, .30); fold = (np.sin(an * 7 + 2.5 * np.sin(P[:, 2] * 22) + 1.3) * .5 + np.sin(an * 4.3 - P[:, 2] * 30) * .5) * .0045 * dn + np.maximum(0, np.sin(P[:, 2] * 95 + 3.2 * np.sin(an * 2.1) + 1.8 * np.sin(an * 5))) ** 2 * .0030 * ease(-P[:, 2], .165, .19) * (1 - ease(-P[:, 2], .20, .25)) + p.no(P, .03) * .0005; P += N * (air + fold)[:, None]; d = np.maximum(0, ((p.V[ids] - P) * N).sum(1) + .003); P += N * d[:, None]
    me = bpy.data.meshes.new("jumper"); me.from_pydata(P.tolist(), [], f.tolist()); me.shade_smooth(); me.materials.append(mat); o = bpy.data.objects.new("jumper", me); bpy.context.scene.collection.objects.link(o); p.obj.append(o)
    if roll:                                                                                      # collar: rings round the neck, folded over once
        T = np.linspace(0, math.tau, 220, endpoint=False); ring = []; nk = p.V[(p.R[:, 2] < -.10) & (p.R[:, 2] > -.30) & (np.abs(p.R[:, 0]) < .11)]
        prof = [(-.034, .013), (-.020, .010), (-.004, .0075), (.012, .007), (.022, .0085), (.026, .012), (.022, .0165), (.010, .019), (-.006, .021), (-.020, .0235), (-.027, .0225), (-.027, .018)]
        for h, r_ in prof:
            z0 = neck + h; row = []
            for t in T:
                u = A([math.sin(t), -math.cos(t)]); z = z0 + .034 * ease(-u[1], -1., 1.) * -1 + .030; s_ = nk[np.abs(nk[:, 2] - min(z, neck + .045)) < .006]; c_ = A([0, -.045]); w = s_[:, :2] - c_; al = np.arctan2(w[:, 0] * u[1] - w[:, 1] * u[0], w @ u); g = np.abs(al) < .12; rr = np.median(np.hypot(*w[g].T)) if g.any() else .065; row.append((rr, z))
            rr = A([q[0] for q in row]); zz = A([q[1] for q in row])
            for _ in range(14): rr = (np.roll(rr, 1) + 2 * rr + np.roll(rr, -1)) / 4
            rib = .0011 * np.sin(T * 58) * (1 if h < .024 else .4); wob = .0016 * np.sin(T * 3 + 1) + .0012 * np.sin(T * 7 + h * 60); rr = rr + r_ + rib + wob; ring += [(math.sin(t) * q, -.045 - math.cos(t) * q, z + .0015 * math.sin(t * 5 + 2)) for t, q, z in zip(T, rr, zz)]
        n_ = len(T); F = [(i * n_ + j, i * n_ + (j + 1) % n_, (i + 1) * n_ + (j + 1) % n_, (i + 1) * n_ + j) for i in range(len(prof) - 1) for j in range(n_)]; me = bpy.data.meshes.new("collar"); me.from_pydata(ring, [], F); me.shade_smooth(); me.materials.append(mat); o = bpy.data.objects.new("collar", me); bpy.context.scene.collection.objects.link(o); md = o.modifiers.new("s", "SUBSURF"); md.levels = md.render_levels = 2; p.obj.append(o)
    return o
def light(hdr=None, strength=1., turn=0, sun=None):
    S = bpy.context.scene; w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes["Background"]; bg.inputs[1].default_value = strength
    if hdr: e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(hdr); m = t.nodes.new("ShaderNodeMapping"); m.inputs["Rotation"].default_value[2] = math.radians(turn); c = t.nodes.new("ShaderNodeTexCoord"); t.links.new(c.outputs["Generated"], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], bg.inputs[0])
    if sun: o = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); o.data.energy, o.data.angle, o.data.color = sun[2], math.radians(.53), sun[3]; o.rotation_euler = (math.radians(90 - sun[1]), 0, math.radians(sun[0])); S.collection.objects.link(o)
def camera(at, dist, yaw, up=0., lens=85, fstop=2.8, size=(960, 1160), samples=160, exposure=0., look="AgX - Medium High Contrast"):
    S = bpy.context.scene; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(c); S.camera = c; a = math.radians(yaw); at = Vector(at); c.location = at + Vector((math.sin(a) * dist, -math.cos(a) * dist, up)); c.rotation_euler = (at - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.lens = lens; c.data.clip_start = .01; c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop; S.render.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "CUDA"; p.get_devices()
    for d in p.devices: d.use = d.type == "CUDA"
    S.cycles.device = "GPU"; S.cycles.samples = samples; S.cycles.use_denoising = True; S.cycles.denoiser = "OPENIMAGEDENOISE"; S.cycles.denoising_prefilter = "ACCURATE"; S.cycles.sample_clamp_indirect = 6; S.cycles.transparent_max_bounces = 16; S.render.resolution_x, S.render.resolution_y = size; S.view_settings.view_transform = "AgX"; S.view_settings.look = look; S.view_settings.exposure = exposure; return c
def render(path): bpy.context.scene.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); print("RENDER", os.path.basename(path), round(time.time() - t), "s", flush=True)
