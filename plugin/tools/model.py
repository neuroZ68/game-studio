#!/usr/bin/env python3
"""Make 3D models with Blender unseen, and look at them the way a game will. One file; tried with Blender 5.1 on Windows.

  model.py run SCRIPT.py [ARGS...]                 run a Blender script in the background; prints its output, stops with an
                                                   error when the script fails (Blender alone reports success)
  model.py look FILE.glb [--out DIR]               pictures of the FINISHED file: four sides, above, close, game size, wireframe
        --light day|evening|studio  --views front,left,back,quarter,quarter2,top,low,face,game,wire,grey   --size 440
        --eye X Y Z --at X Y Z [--lens 35]         one picture from this place (Blender axes, metres): walk through a scene
        --anim NAME [--frames 8] [--view left]     a strip of one animation; --anim all makes one strip for each
  model.py check FILE.glb [--max-tris N]           counts what one overlooks: size, floating parts, inside-out faces, flicker,
                                                   materials that did not survive the export, loops that jump, sliding feet, tears
  model.py compare FILE.glb PICTURE --view left    puts the model beside a flat reference picture (white or transparent ground)
                                                   and measures outline and proportions, roughly also how much dark detail there is

  Historical models also use photo_compare.py for interactive photo matching from blockout to delivery.
  Options for all: --blender PATH (or BLENDER in the environment)  --timeout 170  --slots 2 (how many Blenders at once)
  Results are pictures and short lines; numbers point at a place, the picture decides.
"""
import json, os, sys, time, math
from pathlib import Path

INSIDE = "bpy" in sys.modules or (len(sys.argv) > 1 and "--inside--" in sys.argv)

# ================================================================== outside Blender
def outside():
    import argparse, glob, re, shutil, subprocess, tempfile
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices="run look check compare".split()); ap.add_argument("file"); ap.add_argument("rest", nargs="*")
    ap.add_argument("--out"); ap.add_argument("--light", default="day", choices="day evening studio".split()); ap.add_argument("--size", type=int, default=440)
    ap.add_argument("--views", default="quarter,quarter2,front,left,back,top,face,low,game,wire"); ap.add_argument("--view", default="left")
    ap.add_argument("--eye", nargs=3, type=float); ap.add_argument("--at", nargs=3, type=float); ap.add_argument("--lens", type=float, default=35)
    ap.add_argument("--anim"); ap.add_argument("--frames", type=int, default=8); ap.add_argument("--max-tris", type=int)
    ap.add_argument("--blender"); ap.add_argument("--timeout", type=int, default=170); ap.add_argument("--slots", type=int, default=2)
    argv, extra = sys.argv[1:], []
    if argv[:1] == ["run"] and len(argv) > 2:                      # everything after the script belongs to the script
        i = next((k for k, a in enumerate(argv) if a.endswith(".py")), 1); argv, extra = argv[:i + 1], argv[i + 1:]
    a = ap.parse_args(argv)
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8", errors="replace")
        except Exception: pass

    def find():
        for p in (a.blender, os.environ.get("BLENDER"), shutil.which("blender")):
            if p and Path(p).exists(): return str(p)
        hits = glob.glob(r"C:\Program Files\Blender Foundation\Blender *\blender.exe") + glob.glob("/Applications/Blender*.app/Contents/MacOS/Blender") \
            + glob.glob("/opt/blender*/blender") + glob.glob("/snap/bin/blender")
        if hits: return sorted(hits, key=lambda p: [int(n) for n in re.findall(r"\d+", p)])[-1]
        sys.exit("Blender not found: give --blender PATH or set BLENDER")
    blender = find()

    # first come, first served; a slot is a file that is locked as long as its owner lives
    lockdir = Path(os.environ.get("GAME_STUDIO_LOCKS") or Path(tempfile.gettempdir()) / "game_studio_locks"); lockdir.mkdir(exist_ok=True)
    def grab():
        for i in range(a.slots):
            f = open(lockdir / f"blender{i}.lock", "a+")
            try:
                if os.name == "nt":
                    import msvcrt; f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl; fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return f
            except OSError: f.close()
    t = time.time(); lock = grab()
    while not lock:
        if time.time() - t > 1800: sys.exit("waited 30 minutes for a free place")
        time.sleep(.5); lock = grab()
    if time.time() - t > 3: print(f"(waited {time.time()-t:.0f} s for a free place)")

    base = [blender, "-b", "--factory-startup", "--python-exit-code", "1"]
    if a.cmd == "run":
        cmd = base + ["--python", str(Path(a.file).resolve()), "--"] + extra
    else:
        a.file = str(Path(a.file).resolve()); a.out = str(Path(a.out or Path(a.file).parent / "look").resolve()); Path(a.out).mkdir(parents=True, exist_ok=True)
        if a.rest: a.rest = [str(Path(a.rest[0]).resolve())]
        cmd = base + ["--python", str(Path(__file__).resolve()), "--", "--inside--", json.dumps(vars(a))]
    flags = 0x08000000 if os.name == "nt" else 0                   # no window flashes up
    t = time.time()
    try: p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=a.timeout, creationflags=flags)
    except subprocess.TimeoutExpired as e:
        print((e.stdout or b"")[-1500:] if isinstance(e.stdout, str) else (e.stdout or b"").decode("utf8", "replace")[-1500:]); sys.exit(f"stopped after {a.timeout} s")
    noise = re.compile(r"^\s*$|^Blender \d|^Blender quit|^Fra:|\| (INFO|Saved)|render +\||^INFO |Draco|DeprecationWarning|use_nodes|HIPEW|Warning: Call `save|More than one shader node tex^\d\d:\d\d\.\d+ |^Info: ")
    text = "\n".join(l for l in (p.stdout + "\n" + p.stderr).splitlines() if not noise.search(l))
    print(text[-9000:]); print(f"({time.time()-t:.0f} s)")
    sys.exit(1 if p.returncode else 0)

# ================================================================== inside Blender
def inside():
    import bpy, bmesh, numpy as np
    from mathutils import Vector, Matrix
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    a = json.loads(sys.argv[-1]); S = bpy.context.scene
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.fps = 60          # so that keys made at 30 or 60 land on whole pictures
    f = a["file"].lower()
    if f.endswith((".glb", ".gltf")): bpy.ops.import_scene.gltf(filepath=a["file"])
    elif f.endswith(".fbx"): bpy.ops.import_scene.fbx(filepath=a["file"])
    elif f.endswith(".blend"): bpy.ops.wm.open_mainfile(filepath=a["file"]); S = bpy.context.scene
    else: sys.exit("glb, gltf, fbx or blend, please")
    for o in list(S.objects):                                     # the importer's helper shapes for bones are not part of the model
        if o.type == "MESH" and any(o == b.custom_shape for r in S.objects if r.type == "ARMATURE" for b in r.pose.bones): bpy.data.objects.remove(o)
    arms = [o for o in S.objects if o.type == "ARMATURE"]; meshes = [o for o in S.objects if o.type == "MESH" and not o.hide_render]
    if not meshes: sys.exit("no mesh in the file")

    def rest(on=True):
        for r in arms: r.data.pose_position = "REST" if on else "POSE"
        bpy.context.view_layer.update()
    def tris(only=None):
        """all triangles in the world: points, triangles, object number, material"""
        dg = bpy.context.evaluated_depsgraph_get(); P, T, O, M, n = [], [], [], [], 0
        for k, o in enumerate(only or meshes):
            e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
            v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
            mw = np.array(o.matrix_world); v = v @ mw[:3, :3].T + mw[:3, 3]
            t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
            if np.linalg.det(mw[:3, :3]) < 0: t = t[:, ::-1]
            m = np.empty(len(t), np.int32); me.loop_triangles.foreach_get("material_index", m)
            P.append(v); T.append(t + n); O.append(np.full(len(t), k)); M.append(m); n += len(v); e.to_mesh_clear()
        return np.concatenate(P), np.concatenate(T), np.concatenate(O), np.concatenate(M)
    if a["cmd"] != "look" or not a["anim"]: rest()
    P, T, O, M = tris(); lo, hi = P.min(0), P.max(0); mid, size = (lo + hi) / 2, hi - lo; R = float(np.linalg.norm(size)) / 2

    # ------------------------------------------------------------ pictures
    def stage(light):
        w = S.world = bpy.data.worlds.new("w"); w.use_nodes = True; bg = w.node_tree.nodes["Background"]
        sky, sun, ang, col, fill = {"day": ((.62, .74, .92), 4.6, (48, 0, 38), (1, .94, .84), .42), "evening": ((.34, .38, .58), 3.6, (72, 0, 62), (1, .62, .34), .32),
                                    "studio": ((.8, .8, .82), 1.6, (35, 0, 30), (1, 1, 1), .9)}[light]
        bg.inputs[0].default_value = (*sky, 1); bg.inputs[1].default_value = fill
        l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); l.data.energy = sun; l.data.color = col; l.data.angle = .02
        l.rotation_euler = [math.radians(x) for x in ang]; S.collection.objects.link(l)
        g = bpy.data.meshes.new("ground"); q = max(R * 90, 60); z = min(0., float(lo[2])) - .002
        g.from_pydata([(-q, -q, z), (q, -q, z), (q, q, z), (-q, q, z)], [], [(0, 1, 2, 3)]); gm = bpy.data.materials.new("ground"); gm.use_nodes = True
        b = gm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.36, .35, .33, 1); b.inputs["Roughness"].default_value = .95
        g.materials.append(gm); go = bpy.data.objects.new("ground", g); S.collection.objects.link(go)
        S.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in str(bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()) or bpy.app.version >= (5, 0) else "BLENDER_EEVEE_NEXT"
        try: S.eevee.taa_render_samples = 24; S.eevee.use_raytracing = False; S.eevee.use_fast_gi = True
        except Exception: pass
        S.view_settings.view_transform = "AgX"; S.view_settings.look = "AgX - Medium High Contrast"
        S.render.film_transparent = False; S.render.image_settings.file_format = "PNG"
        return go
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_start = .01; cam.data.clip_end = 2000
    def aim(eye, at, lens=50, ortho=None):
        cam.location = eye; d = Vector(at) - Vector(eye); cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        cam.data.type = "ORTHO" if ortho else "PERSP"; cam.data.lens = lens
        if ortho: cam.data.ortho_scale = ortho
    def shoot(path, w, h):
        S.render.resolution_x, S.render.resolution_y = w, h; S.render.filepath = path; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path, check_existing=False); px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
        return px.reshape(h, w, 4)
    def sheet(cells, cols, path):
        h, w = cells[0].shape[:2]; rows = -(-len(cells) // cols); A = np.ones((rows * h, cols * w, 4), np.float32)
        for i, c in enumerate(cells): r, k = divmod(i, cols); A[(rows - 1 - r) * h:(rows - r) * h, k * w:(k + 1) * w] = c
        im = bpy.data.images.new("sheet", cols * w, rows * h); im.pixels.foreach_set(A.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save(); print("picture:", path)
    DIR = {"front": (0, -1, .12), "left": (1, 0, .1), "back": (0, 1, .15), "quarter": (.75, -1, .45), "quarter2": (-.8, 1, .55), "top": (0, -.01, 1), "low": (-.6, -1, .04)}
    tmp = os.path.join(a["out"], "_t.png")

    if a["cmd"] == "look":
        go = stage(a["light"]); n = a["size"]; stem = Path(a["file"]).stem
        if a["eye"]:
            aim(a["eye"], a["at"] or tuple(mid), a["lens"]); p = os.path.join(a["out"], stem + "_eye.png"); shoot(p, n * 16 // 9, n); print("picture:", p); return
        if a["anim"]:
            acts = [x for x in bpy.data.actions if a["anim"] in ("all", x.name) or x.name.startswith(a["anim"] + "_")]
            if not acts: sys.exit("animations here: " + ", ".join(x.name for x in bpy.data.actions))
            for act in acts:
                play(bpy, arms, act); s, e = act.frame_range; cells = []
                for i in range(a["frames"]):
                    fr = s + (e - s) * i / a["frames"]; S.frame_set(int(fr), subframe=fr - int(fr))
                    d = Vector(DIR[a["view"]]).normalized(); aim(Vector(mid) + d * R * 3.1, mid, 50); cells.append(shoot(tmp, n * 2 // 3, n * 2 // 3))
                sheet(cells, 4, os.path.join(a["out"], f"{stem}_{act.name.split('|')[-1]}.png"))
            os.remove(tmp); return
        cells = []
        for v in a["views"].split(","):
            hidden = []
            if v == "game": d = Vector((.5, 1, .45)).normalized(); aim(Vector(mid) + d * R * 14, mid, 50)
            elif v == "face": aim(Vector(mid) + Vector((R * .55, -size[1] / 2 - R * .8, size[2] * .28)), (mid[0], lo[1] + size[1] * .15, lo[2] + size[2] * .72), 45)
            else: d = Vector(DIR.get(v, DIR["quarter"])).normalized(); aim(Vector(mid) + d * R * 2.75, mid, 50)
            if v in ("wire", "grey"):
                flat = bpy.data.materials.new("flat"); flat.use_nodes = True; flat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.6, .6, .6, 1); flat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .6
                old = [(s, s.material) for o in meshes for s in o.material_slots]
                for s, _ in old: s.material = flat
                if v == "wire":
                    nt = flat.node_tree; wi = nt.nodes.new("ShaderNodeWireframe"); wi.use_pixel_size = True; wi.inputs[0].default_value = .8; mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
                    mx.inputs[6].default_value = (.75, .75, .75, 1); mx.inputs[7].default_value = (.05, .1, .3, 1); nt.links.new(wi.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], nt.nodes["Principled BSDF"].inputs["Base Color"])
                cells.append(shoot(tmp, n, n))
                for s, m in old: s.material = m
            else: cells.append(shoot(tmp, n, n))
        os.remove(tmp); k = min(len(cells), 5 if len(cells) > 8 else 4); sheet(cells, k, os.path.join(a["out"], stem + "_look.png")); print("order:", a["views"], "| light:", a["light"]); return

    if a["cmd"] == "compare":
        ref = bpy.data.images.load(a["rest"][0]); w, h = ref.size; px = np.empty(w * h * 4, np.float32); ref.pixels.foreach_get(px); px = px.reshape(h, w, 4)
        lum = px[..., :3] @ np.array([.3, .59, .11]); mr = (px[..., 3] > .5) & (lum < .93)
        go = stage("studio"); go.hide_render = True; S.render.film_transparent = True; d = Vector(DIR[a["view"]]); d.z = 0 if a["view"] != "top" else 1; d.normalize()
        aim(Vector(mid) + d * R * 4, mid, ortho=R * 2.3); m = shoot(tmp, 1000, 1000); mm = m[..., 3] > .5; os.remove(tmp)
        def crop(mask, img):
            y, x = np.where(mask); y0, y1, x0, x1 = y.min(), y.max() + 1, x.min(), x.max() + 1; H = 400; W = max(1, round(H * (x1 - x0) / (y1 - y0)))
            yy = np.linspace(y0, y1 - 1, H).astype(int); xx = np.linspace(x0, x1 - 1, W).astype(int); return mask[yy][:, xx], img[yy][:, xx], (x1 - x0) / (y1 - y0)
        a1, i1, r1 = crop(mr, px); a2, i2, r2 = crop(mm, m); W = max(a1.shape[1], a2.shape[1])
        def pad(z): q = (W - z.shape[1]) // 2; return np.pad(z, ((0, 0), (q, W - z.shape[1] - q)) + ((0, 0),) * (z.ndim - 2))
        b1, b2 = pad(a1), pad(a2); print(f"outline overlap {(b1 & b2).sum() / (b1 | b2).sum():.2f} (1 = same outline) | length : height, picture {r1:.2f}, model {r2:.2f}")
        for nme, ax in (("height, from left to right", 0), ("width, from top to bottom", 1)):
            q = [np.array_split(z.sum(ax) / (z.shape[ax]), 8) for z in (a1, a2)]; q = [[float(x.mean()) for x in z] for z in q]
            if ax: q = [z[::-1] for z in q]
            print(f"  {nme}: picture " + " ".join(f"{x:.2f}" for x in q[0]) + " | model " + " ".join(f"{x:.2f}" for x in q[1]))
        dark = [float(((i[..., :3] @ np.array([.3, .59, .11])) < .31)[z].mean()) for z, i in ((a1, i1), (a2, i2))]; print(f"dark share: picture {dark[0]:.2f}, model {dark[1]:.2f}  (depends on the light: the same model gave 0.32 in the sun and 0.14 here; use it from round to round, not as an absolute)")
        c1, c2 = np.ones((400, W, 4), np.float32), np.ones((400, W, 4), np.float32); c1[b1] = pad(i1)[b1]; c2[b2] = pad(i2)[b2]; c1[..., 3] = c2[..., 3] = 1
        c3 = np.ones((400, W, 4), np.float32); c3[b1 & ~b2] = (.9, .2, .1, 1); c3[b2 & ~b1] = (.1, .4, .9, 1); c3[b1 & b2] = (.8, .8, .8, 1)
        sheet([c1, c2, c3], 3, os.path.join(a["out"], Path(a["file"]).stem + "_compare.png")); print("third picture: red is missing in the model, blue is too much"); return

    # ------------------------------------------------------------ check
    bad = []; say = lambda ok, s: (print(("  ok   " if ok else "  LOOK ") + s), None if ok else bad.append(s))
    print(f"size {size[0]:.2f} wide (x), {size[1]:.2f} long (y), {size[2]:.2f} high (z) m | lowest point {lo[2]:+.3f} | {len(T)} triangles in {len(meshes)} objects")
    big = sorted(((int((O == k).sum()), o.name) for k, o in enumerate(meshes)), reverse=True)[:6]; print("  most triangles:", ", ".join(f"{n} {t}" for t, n in big))
    if a["max_tris"]: say(len(T) <= a["max_tris"], f"triangles {len(T)} of {a['max_tris']}")
    say(abs(lo[2]) < .02, f"stands on the ground: lowest point at {lo[2]:+.3f} m")
    v0, v1, v2 = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; N = np.cross(v1 - v0, v2 - v0); A = np.linalg.norm(N, axis=1) / 2; Nn = N / np.maximum(A[:, None] * 2, 1e-12)
    # pieces: triangles that share points (points at the same place count as one)
    key = np.round(P / 1e-4).astype(np.int64); _, idx = np.unique(key, axis=0, return_inverse=True); idx = idx.ravel(); TT = idx[T]
    par = np.arange(idx.max() + 1)
    def root(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for t in TT:
        r0 = root(t[0]); par[root(t[1])] = r0; par[root(t[2])] = root(r0)
    pr = np.array([root(i) for i in range(len(par))]); _, isl = np.unique(pr[TT[:, 0]], return_inverse=True); nI = isl.max() + 1
    gap = float(np.clip(R * .004, .004, .03)); tree = thin = BVHTree.FromPolygons(P.tolist(), T.tolist())
    pairs = np.array(tree.overlap(tree), dtype=np.int64).reshape(-1, 2); ip = np.unique(isl[pairs], axis=0) if len(pairs) else np.zeros((0, 2), int)
    par = np.arange(nI)
    for x, y in ip: par[root(x)] = root(y)
    for i in range(nI):                                            # touching is not enough of a test: measure the distance
        pts = np.unique(T[isl == i])
        for q in pts[::max(1, len(pts) // 120)]:
            for _, _, u, _ in thin.find_nearest_range(Vector(P[q]), gap):
                if isl[u] != i: par[root(int(isl[u]))] = root(i)
    grp = np.array([root(i) for i in range(nI)]); gmin = {}; garea = {}
    for g in np.unique(grp): sel = grp[isl] == g; pts = P[np.unique(T[sel])]; gmin[g] = pts; garea[g] = A[sel].sum()
    main = max(garea, key=garea.get); fl = [g for g in gmin if g != main and gmin[g][:, 2].min() > lo[2] + .02]
    out = []
    for g in fl[:400]: sel = grp[isl] == g; out.append((float(garea[g]), meshes[int(np.bincount(O[sel]).argmax())].name, gmin[g].mean(0)))
    tiny = (R * .02) ** 2; small = sum(x[0] < tiny for x in out); out = [x for x in out if x[0] >= tiny]; out.sort(key=lambda x: -x[0]); say(not out, f"parts with a gap of more than {gap*100:.1f} cm on all sides (hang in the air): {len(out)}" + (f", and {small} tiny ones (leaves, crumbs?)" if small else "") + "".join(f"\n         {o} near ({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f})" for _, o, c in out[:8]))
    # what one sees from outside: is it the front of the face?
    dirs = [Vector(d).normalized() for d in ((1, 0, .2), (-1, 0, .2), (0, 1, .2), (0, -1, .2), (1, 1, .6), (-1, 1, .6), (1, -1, .6), (-1, -1, .6), (0, .01, 1), (.5, -1, .1), (-.5, 1, .1))]
    seen = wrong = 0; wo = {}; cull = [[bool(s.material and s.material.use_backface_culling) for s in o.material_slots] or [True] for o in meshes]
    for d in dirs:
        q = d.to_track_quat("Z", "Y").to_matrix(); ux, uy = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))
        for i in np.linspace(-1, 1, 70):
            for j in np.linspace(-1, 1, 70):
                h = thin.ray_cast(Vector(mid) + d * R * 2 + ux * float(i * R) + uy * float(j * R), -d)
                if h[0] is None: continue
                seen += 1
                if float(np.dot(Nn[h[2]], d)) < -.02:
                    wrong += 1; k = O[h[2]]; c = cull[k][min(M[h[2]], len(cull[k]) - 1)]; wo.setdefault((meshes[k].name, c), 0); wo[(meshes[k].name, c)] += 1
    ws = sorted(wo.items(), key=lambda x: -x[1])[:5]; hole = sum(n for (_, c), n in wo.items() if c)
    say(hole < seen * .001, f"holes in an engine (one sees the back of a one-sided face): {100*hole/max(seen,1):.1f} % of the view")
    if wrong - hole > seen * .002: say(False, f"faces that show their back but are saved as two-sided: {100*(wrong-hole)/seen:.1f} %, light falls on them wrongly in some engines: " + ", ".join(f"{n} ({c})" for (n, _), c in ws))
    # two skins that cut each other at a flat angle: the hidden one shows through as a dark slit or line
    if len(pairs):
        q = pairs[(pairs[:, 0] < pairs[:, 1]) & (isl[pairs[:, 0]] != isl[pairs[:, 1]])]; dt = (Nn[q[:, 0]] * Nn[q[:, 1]]).sum(1); q = q[(np.abs(dt) > .94) & (np.abs(dt) < .99999) & (np.minimum(A[q[:, 0]], A[q[:, 1]]) > (R * .004) ** 2)]; pk = {}
        for t, u in q:
            k = tuple(sorted((meshes[O[t]].name, meshes[O[u]].name))); pk.setdefault(k, []).append((P[T[t]].mean(0) + P[T[u]].mean(0)) / 2)
        vis = []
        for k, v in pk.items():                                    # only what can be seen from outside
            s = [c for c in v if any(thin.ray_cast(Vector(c) + d * (gap * .6), d)[0] is None for d in dirs)]
            if len(s) > 2: vis.append((len(s), k, np.median(np.array(s), 0)))
        vis.sort(key=lambda x: -x[0]); say(not vis, f"skins that cut through each other at a flat angle (the inner one shows as a slit or line): {sum(v[0] for v in vis)} places" + "".join(f"\n         {x} / {y}: {n} near ({c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f})" for n, (x, y), c in vis[:6]))
    # two faces in the same place: flicker
    fk = {}; order = np.argsort(-A)[:20000]; cen = (v0 + v1 + v2) / 3
    for t in order:
        if A[t] < 1e-6: continue
        for _, _, u, dist in thin.find_nearest_range(Vector(cen[t]), .0006):
            if u != t and isl[u] != isl[t] and np.dot(Nn[t], Nn[u]) > .9995 : k = tuple(sorted((meshes[O[t]].name, meshes[O[u]].name))); v = fk.setdefault(k, [0, cen[t], 0]); v[0] += float(A[t]); v[1:] = (cen[t], A[t]) if A[t] > v[2] else v[1:]; break
    s = sum(v[0] for v in fk.values()); say(s < max(2e-3, R * R * 2e-5), f"faces lying in the same plane at the same place (flicker): {s*1e4:.0f} cm2" + "".join(f"\n         {x} / {y}: {v[0]*1e4:.0f} cm2, most of it near ({v[1][0]:.2f}, {v[1][1]:.2f}, {v[1][2]:.2f})" for (x, y), v in sorted(fk.items(), key=lambda z: -z[1][0])[:5]))
    say((A < 1e-10).sum() < len(T) * .002, f"faces without area: {(A < 1e-10).sum()}")
    # materials
    mats = {s.material for o in meshes for s in o.material_slots if s.material}; tex = {n.image for m in mats if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
    draws = sum(max(1, len({s.material for s in o.material_slots})) for o in meshes); mem = sum(i.size[0] * i.size[1] * 4 * 1.33 for i in tex) / 2**20
    print(f"  materials {len(mats)}, about {draws} draw calls, {len(tex)} pictures: " + ", ".join(sorted({f'{i.size[0]}x{i.size[1]}' for i in tex})) + f", {mem:.0f} MB on the card uncompressed; file {os.path.getsize(a['file'])/2**20:.1f} MB")
    flat = [m.name for m in mats if m.node_tree and not any(n.type in ("TEX_IMAGE",) for n in m.node_tree.nodes)]; vc = sum(bool(o.data.color_attributes) for o in meshes)
    print(f"  materials of one flat colour: {len(flat)} of {len(mats)}" + (f"; vertex colours on {vc} objects" if vc else "; no vertex colours") + ("  <- a noise or wear pattern made with nodes does not survive the export: bake it" if len(flat) == len(mats) and not vc else ""))
    white = [m.name for m in mats if m.node_tree for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED" and not n.inputs["Base Color"].is_linked and min(n.inputs["Base Color"].default_value[:3]) > .79 and abs(n.inputs["Roughness"].default_value - .5) < .01]
    say(not white, f"materials that look like the untouched default (light grey, roughness 0.5): {white[:6]}")
    none = [o.name for o in meshes if not o.data.materials]; say(not none, f"objects without material: {none[:6]}")
    if tex:                                                       # how sharp: pixels for one metre
        dens = []
        for o in meshes:
            im = next((n.image for s in o.material_slots if s.material and s.material.node_tree for n in s.material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image), None)
            if not im or not o.data.uv_layers: continue
            me = o.data; me.calc_loop_triangles(); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2); lt = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", lt); q = uv[lt.reshape(-1, 3)]
            e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; ua = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / 2; sc = abs(o.matrix_world.determinant()) ** (1 / 3); wa = sum(t.area for t in me.loop_triangles) * sc * sc
            if wa > 0: dens.append((math.sqrt(max(ua, 1e-12) / wa) * im.size[0], o.name))
        if dens: dens.sort(); print(f"  sharpness of the pictures: {dens[0][0]:.0f} ({dens[0][1]}) to {dens[-1][0]:.0f} ({dens[-1][1]}) pixels per metre; from two metres away about 500 look sharp")
    neg = [o.name for o in meshes if o.matrix_world.determinant() < 0]; say(not neg, f"objects with mirrored scale: {neg[:6]}")
    # animation
    if arms:
        r = arms[0]; print(f"  skeleton {r.name}: {len(r.data.bones)} bones"); sk = [o for o in meshes if any(m.type == "ARMATURE" for m in o.modifiers)]
        none = sum(1 for o in sk for v in o.data.vertices if sum(g.weight for g in v.groups) < .01); say(none == 0, f"points without a bone: {none}")
        most = max((len([g for g in v.groups if g.weight > .001]) for o in sk for v in o.data.vertices), default=0); say(most <= 4, f"most bones on one point: {most} (engines use 4)")
        fps = S.render.fps / S.render.fps_base; E = {}
        for o in sk: e = np.empty(len(o.data.edges) * 2, np.int32); o.data.edges.foreach_get("vertices", e); E[o] = e.reshape(-1, 2)
        def shape(o):
            ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); ev.to_mesh_clear(); mw = np.array(o.matrix_world); return v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        rest(); L0 = {o: np.linalg.norm(np.diff(shape(o)[E[o]], axis=1)[:, 0], axis=1) for o in sk}; V0 = {o: shape(o) for o in sk}; rest(False)
        feet = [b.name for b in r.pose.bones if any(w in b.name.lower() for w in ("foot", "paw", "toe", "hoof")) and not any(w in b.name.lower() for w in ("ik", "ctrl", "pole"))]
        # the points each foot moves, at the bottom of the resting model
        fp = {}
        for b in feet:
            for o in sk:
                g = o.vertex_groups.get(b)
                if g:
                    vs = [v.index for v in o.data.vertices for x in v.groups if x.group == g.index and x.weight > .5]
                    if vs: z = V0[o][vs][:, 2]; vs = [i for i, h in zip(vs, z) if h < z.min() + R * .03]; fp.setdefault(b, []).append((o, vs))
        for act in bpy.data.actions:
            play(bpy, arms, act); s, e = act.frame_range; nf = max(2, int(round(e - s))); step = max(1, nf // 40); fr = list(range(int(s), int(e) + 1, step)); worst = (1, None, 0); low = 9; tr = {b: [] for b in fp}; B = {}
            for q in fr:
                S.frame_set(q)
                if q in (fr[0],): B[0] = [b.matrix.copy() for b in r.pose.bones]
                for o in sk:
                    V = shape(o); low = min(low, float(V[:, 2].min())); ln = np.linalg.norm(V[E[o][:, 0]] - V[E[o][:, 1]], axis=1); ra = np.where(L0[o] > R * .004, ln / np.maximum(L0[o], 1e-6), 1); k = int(ra.argmax())
                    if ra[k] > worst[0]: vg = max(o.data.vertices[int(E[o][k][0])].groups, key=lambda g: g.weight, default=None); worst = (float(ra[k]), o.vertex_groups[vg.group].name if vg else "?", q)
                    for b in fp:
                        for oo, vs in fp[b]:
                            if oo == o: tr[b].append(V[vs].mean(0))
            S.frame_set(int(e), subframe=e - int(e)); jump = max(((x.translation - b.matrix.translation).length, b.name) for x, b in zip(B[0], r.pose.bones)); name = act.name.split("|")[-1]
            print(f"  animation {name}: {(e-s)/fps:.2f} s"); say(jump[0] < R * .01, f"{name}: first and last picture differ by {jump[0]*100:.1f} cm ({jump[1]})")
            say(low > lo[2] - .015 and low < lo[2] + .25 * size[2], f"{name}: lowest point {low:+.3f} m"); say(worst[0] < 2.2, f"{name}: skin stretched up to {worst[0]:.1f} times (bone {worst[1]}, picture {worst[2]})")
            sp = []
            for b, t in tr.items():
                t = np.array(t); z = t[:, 2]
                if len(t) < 5 or np.ptp(z) < R * .02: continue
                on = (z < z.min() + np.ptp(z) * .12); v = np.diff(t[:, :2], axis=0) * fps / step; both = on[1:] & on[:-1]
                if both.sum() >= 2: sp.append((b, v[both].mean(0), v[both].std(0).max()))
            if sp:
                sv = [np.linalg.norm(x[1]) for x in sp]; say(max(x[2] for x in sp) < max(.25 * max(sv), .05) and np.ptp(sv) < .35 * max(max(sv), .15), f"{name}: feet on the ground move back at " + ", ".join(f"{x[0]} {np.linalg.norm(x[1]):.2f}±{x[2]:.2f}" for x in sp) + f" m/s  -> move the figure at {np.mean(sv):.2f} m/s in the game, then nothing slides")
    print("\n" + ("Nothing striking in the numbers. Now look at the pictures." if not bad else f"{len(bad)} places to look at.")) 

def play(bpy, arms, act):
    for r in arms:
        ad = r.animation_data or r.animation_data_create()
        for t in ad.nla_tracks: t.mute = True
        ad.action = act
        try:
            if act.slots and not ad.action_slot: ad.action_slot = next((s for s in act.slots if s.target_id_type == "OBJECT"), act.slots[0])
        except AttributeError: pass
        r.data.pose_position = "POSE"

if INSIDE: inside()
elif __name__ == "__main__": outside()
