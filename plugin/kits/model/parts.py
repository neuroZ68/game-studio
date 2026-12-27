"""Ready parts for making game models with Blender from code. Blender 4.4 or newer (tried with 5.1), no add-ons. Run your script with tools/model.py run.

    import sys; sys.path.append(r"...folder of this file..."); from parts import *
    reset()
    body = loft("body", [(0,0,.2), (0,.5,.3)], [(.4,.2), (.5,.3)], paint("red paint", (.6,.05,.03), wear=.5, dirt=.4))
    bake([body, ...], size=2048);  export("model.glb")

All sizes in metres, z up, front is -Y. Every function returns the object it made. What is worth knowing:
- bake()    a material made of nodes (noise, wear, dirt) does not survive the export; this turns any number of objects with any such
            materials into ONE material with four pictures: colour, roughness+metal+shade in corners, normals (with rounded edges)
- Flesh     soft bodies: round cones and eggs that melt into each other, with colours; the way to an animal that is no toy robot
- unseen()  removes triangles nobody can see;  shade()  darkness in corners as vertex colours, for places
- tiles()   repeating surfaces for walls, ground, roofs (seamless by construction), laid on in metres with lay()
- skeleton(), skin(), loop(): bones from a list of joints, weights with rules, animations that close and whose feet stay put
"""
import bpy, bmesh, math, os, random, time, numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
TAU = math.tau

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.fps = 30; s.unit_settings.system = "METRIC"; return s
def _link(name, me, mat=None, smooth=35):
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    if smooth is not None:
        me.shade_smooth()
        if smooth < 180: me.set_sharp_from_angle(angle=math.radians(smooth))
    return o
def _new(name, verts, faces, mat=None, smooth=35):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); b = bmesh.new(); b.from_mesh(me)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return _link(name, me, mat, smooth)
def select(objs, active=None):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]
def apply(o):
    """makes all modifiers real"""
    select([o]); bpy.ops.object.convert(target="MESH"); return o
def join(objs, name=None):
    select(objs); bpy.ops.object.join(); o = bpy.context.object; o.name = name or o.name; return o
def pivot(o, p):
    """moves the turning point of an object to p (world), the shape stays"""
    d = o.matrix_world.inverted() @ Vector(p); o.data.transform(Matrix.Translation(-d)); o.location = Vector(p); return o

# ------------------------------------------------------------------ shapes one could measure with a ruler
def box(name, size, at=(0, 0, 0), mat=None, bevel=.006, seg=2, rot=(0, 0, 0)):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, verts=b.verts, vec=size)
    if bevel: bmesh.ops.bevel(b, geom=b.edges[:], offset=min(bevel, min(size) * .49), segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); o = _link(name, me, mat); o.location = at; o.rotation_euler = [math.radians(r) for r in rot]; return o
def outline(name, pts, width, axis="x", at=(0, 0, 0), mat=None, bevel=.004, seg=2):
    """a flat shape (list of 2D points) pulled out to a width: brackets, gables, planks with a cut, side walls"""
    P = [(0, x, z) if axis == "x" else (x, 0, z) if axis == "y" else (x, z, 0) for x, z in pts]; d = {"x": (width, 0, 0), "y": (0, width, 0), "z": (0, 0, width)}[axis]
    b = bmesh.new(); f = b.faces.new([b.verts.new(Vector(p) - Vector(d) / 2) for p in P]); r = bmesh.ops.extrude_face_region(b, geom=[f])
    bmesh.ops.translate(b, verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)], vec=d); bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if bevel: bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)
    me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); o = _link(name, me, mat); o.location = at; return o
def lathe(name, profile, n=24, axis="z", at=(0, 0, 0), mat=None, smooth=35, caps=True):
    """profile = [(radius, height), ...] turned around an axis: wheels, bottles, columns, bells, buckets. A profile that does not end on the axis
    is closed with a disc at both ends; caps=False leaves it open (a dish, a ring): then draw the profile there and back, so that it has a wall"""
    V, F, m = [], [], len(profile)
    for i in range(n):
        c, s = math.cos(TAU * i / n), math.sin(TAU * i / n)
        for r, h in profile: p = (r * c, r * s, h); V.append(p if axis == "z" else (h, p[0], p[1]) if axis == "x" else (p[1], h, p[0]))
    for i in range(n):
        for k in range(m - 1): j = (i + 1) % n; F.append((i * m + k, j * m + k, j * m + k + 1, i * m + k + 1))
    for k in (0, m - 1):
        if caps and profile[k][0] > 1e-6 and profile[0] != profile[-1]: F.append([i * m + k for i in range(n)])
    o = _new(name, V, F, mat, smooth); o.location = at; return o
def _frames(path):
    P = [Vector(p) for p in path]; T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]
    u = Vector((1, 0, 0)) if abs(T[0].x) < .8 else Vector((0, 0, 1)); out = []
    for p, t in zip(P, T): u = (u - t * u.dot(t)).normalized(); out.append((p, u, t.cross(u)))
    return out
def tube(name, path, r, mat=None, n=8, smooth=60, curve=0):
    """pipe, cable, rope, branch along points; r = one radius or one for each point; curve = extra points between two for round bends"""
    P = [Vector(p) for p in path]; rr = list(r) if hasattr(r, "__len__") else [r] * len(P)
    if curve:
        Q, q = [], []
        for i in range(len(P) - 1):
            a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
            for k in range(curve + 1): t = k / (curve + 1); Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)); q.append(rr[i] + (rr[i + 1] - rr[i]) * t)
        P, rr = Q + [P[-1]], q + [rr[-1]]
    V = [p + (u * math.cos(TAU * k / n) + v * math.sin(TAU * k / n)) * s for (p, u, v), s in zip(_frames(P), rr) for k in range(n)]
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(P) - 1) for k in range(n)]
    return _new(name, V, F + [list(range(n)), list(range((len(P) - 1) * n, len(P) * n))], mat, smooth)
def loft(name, centres, sizes, mat=None, n=28, square=4., axis="y", smooth=50, thick=0):
    """skin over cross-sections: car bodies, cabs, boats, tanks, shoes. sizes = [(half width, half height), ...];
    square 2 = ellipse, 4 = soft box, 10 = nearly a box (one number or one for each section); thick > 0: an open shell of that wall"""
    V = []; sq = list(square) if hasattr(square, "__len__") else [square] * len(centres)
    for c, (w, h), q in zip(centres, sizes, sq):
        for k in range(n):
            t = TAU * k / n; x, z = (math.copysign(abs(f) ** (2 / q), f) for f in (math.cos(t), math.sin(t)))
            V.append(Vector(c) + (Vector((x * w, 0, z * h)) if axis == "y" else Vector((x * w, z * h, 0)) if axis == "z" else Vector((0, x * w, z * h))))
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(centres) - 1) for k in range(n)]
    if not thick: F += [list(range(n)), list(range((len(centres) - 1) * n, len(centres) * n))]
    o = _new(name, V, F, mat, smooth)
    if thick: m = o.modifiers.new("wall", "SOLIDIFY"); m.thickness = thick; m.offset = -1; apply(o)
    return o
def cloth(name, corners, mat=None, sag=.05, n=(10, 8), folds=0, thick=.004, seed=1):
    """awnings, sails, flags, laundry: four corners, hanging through, with folds along the first side"""
    a, b, c, d = map(Vector, corners); V, F = [], []; w, h = n; R = random.Random(seed); ph = R.random() * 9
    for j in range(h + 1):
        for i in range(w + 1):
            u, v = i / w, j / h; p = (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v; p.z -= sag * 4 * u * (1 - u) * (.35 + .65 * 4 * v * (1 - v)) + folds * v * math.sin(ph + u * w * 1.3) ** 2; V.append(p)
    for j in range(h):
        for i in range(w): q = j * (w + 1) + i; F.append((q, q + 1, q + w + 2, q + w + 1))
    o = _new(name, V, F, mat, 180); m = o.modifiers.new("s", "SOLIDIFY"); m.thickness = thick; return apply(o)
def cut(o, tool, keep=False):
    """takes the shape of `tool` out of o (windows, wheel arches)"""
    m = o.modifiers.new("cut", "BOOLEAN"); m.object = tool; m.operation = "DIFFERENCE"; m.solver = "EXACT"; apply(o)
    if not keep: bpy.data.objects.remove(tool)
    return o

# ------------------------------------------------------------------ surfaces (made of nodes: bake() them before the export)
def paint(name, colour, rough=.5, metal=0., wear=0., under=(.35, .33, .31), under_metal=1., dirt=.3, dirt_colour=(.10, .075, .05), vary=.12, grain=0., grain_size=(40, 40, 4), bump=.15, scale=1., edge=.004):
    """one surface for nearly everything.  wear: what lies under the colour comes through at edges and in scratches;  dirt: in corners and
    towards the ground;  vary: no two spots alike;  grain + grain_size: wood, brushed metal, cloth (small number = long in this direction);
    edge: radius to which bake() rounds sharp edges.  Ideas: rubber rough .85 dirt .5 | old wood grain .6 rough .8 | chrome metal 1 rough .15 | cloth grain .3 (300,300,300) rough .95"""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; out, b = N("ShaderNodeOutputMaterial"), N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    geo, co = N("ShaderNodeNewGeometry"), N("ShaderNodeTexCoord")
    def noise(sc, det=6, rg=.6, vec=None):
        n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc * scale; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rg; L(vec or co.outputs["Object"], n.inputs["Vector"]); return n.outputs["Fac"]
    def ramp(x, lo, hi): r = N("ShaderNodeMapRange"); L(x, r.inputs[0]); r.inputs[1].default_value, r.inputs[2].default_value = lo, hi; r.interpolation_type = "SMOOTHSTEP"; return r.outputs[0]
    def math_(op, x, y): q = N("ShaderNodeMath"); q.operation = op; q.use_clamp = True; [L(v, q.inputs[i]) if hasattr(v, "node") else setattr(q.inputs[i], "default_value", v) for i, v in enumerate((x, y))]; return q.outputs[0]
    def mix(f, x, y):
        q = N("ShaderNodeMix"); q.data_type = "RGBA"; [L(v, q.inputs[i]) if hasattr(v, "node") else setattr(q.inputs[i], "default_value", v if i == 0 else (*v[:3], 1)) for i, v in ((0, f), (6, x), (7, y))]; return q.outputs[2]
    def mixf(f, x, y): q = N("ShaderNodeMix"); L(f, q.inputs[0]); [L(v, q.inputs[i]) if hasattr(v, "node") else setattr(q.inputs[i], "default_value", v) for i, v in ((2, x), (3, y))]; return q.outputs[0]
    dark, light = [c * (1 - vary * 2) for c in colour], [min(1, c * (1 + vary * 1.6) + vary * .02) for c in colour]
    col = mix(ramp(noise(3), .3, .7), dark, light); ro = mixf(ramp(noise(9), .3, .7), max(.03, rough - .1), min(1, rough + .12)); me = metal; height = noise(60, 3)
    if grain:
        mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = grain_size; L(co.outputs["Object"], mp.inputs[0]); g = noise(1, 8, .65, mp.outputs[0]); col = mix(math_("MULTIPLY", ramp(g, .42, .62), grain), col, [c * .35 for c in colour]); height = g
    if wear:
        bv = N("ShaderNodeBevel"); bv.inputs[0].default_value = edge * 2.2; bv.samples = 6; d = N("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"; L(bv.outputs[0], d.inputs[0]); L(geo.outputs["Normal"], d.inputs[1])
        ed = ramp(math_("ADD", math_("SUBTRACT", 1., d.outputs["Value"]), math_("MULTIPLY", math_("SUBTRACT", noise(22, 8, .7), .5), .5)), .13, .2); sc = math_("SUBTRACT", ramp(noise(11, 9, .75), .68 - .1 * wear, .7 - .1 * wear), 0.)
        w = math_("MULTIPLY", math_("ADD", ed, sc), min(1, wear * 1.6)); col = mix(w, col, under); ro = mixf(w, ro, .55); me = mixf(w, metal, under_metal)
    if dirt:
        ao = N("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .12; ao.samples = 8; pz = N("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], pz.inputs[0]); low = math_("SUBTRACT", 1., ramp(pz.outputs[2], 0., .45))
        f = math_("ADD", math_("SUBTRACT", 1., ramp(ao.outputs["AO"], .25, .95)), math_("MULTIPLY", low, .35)); f = math_("MULTIPLY", math_("MULTIPLY", f, ramp(noise(7, 8, .7), .2, .62)), min(1, dirt * 1.5)); col = mix(f, col, dirt_colour); ro = mixf(f, ro, .92); me = me if not hasattr(me, "node") and me == 0 else mixf(f, me, 0.)
    L(col, b.inputs["Base Color"]); L(ro, b.inputs["Roughness"]); L(me, b.inputs["Metallic"]) if hasattr(me, "node") else setattr(b.inputs["Metallic"], "default_value", me)
    bv2 = N("ShaderNodeBevel"); bv2.inputs[0].default_value = edge; bv2.samples = 6; bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = .004; L(height, bu.inputs["Height"]); L(bv2.outputs[0], bu.inputs["Normal"]); L(bu.outputs[0], b.inputs["Normal"])
    return m
def plain(name, colour, rough=.5, metal=0., glow=0., alpha=1.):
    """one flat colour, exported as it is: glass (alpha), lamps (glow), eyes"""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*colour, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Alpha"].default_value = alpha
    if glow: b.inputs["Emission Color"].default_value = (*colour, 1); b.inputs["Emission Strength"].default_value = glow
    if alpha < 1: m.surface_render_method = "BLENDED"
    m["keep"] = True; m["clear"] = alpha < .9; m.use_backface_culling = True; return m

def _gpu(s):
    p = bpy.context.preferences.addons["cycles"].preferences
    for k in ("CUDA", "HIP", "METAL", "ONEAPI", "OPTIX"):                                       # OPTIX last: here it compiled for minutes with paint()
        try:
            p.compute_device_type = k; p.get_devices(); d = [x for x in p.devices if x.type == k]
            if d: [setattr(x, "use", x.type == k) for x in p.devices]; s.cycles.device = "GPU"; return k
        except Exception: pass
    return "CPU"
def bake(objs, size=2048, name="baked", samples=24, shade=.35, density=None, folder=None):
    """All materials of these objects become ONE material with four pictures. Objects stay separate and keep names, places and parents.
    Objects that share a mesh share their place in the picture. Materials from plain() are left alone. shade: how much of the darkness
    in corners also goes into the colour (0 for strict realism). density={object name: 1.5} gives an object more room (a face, a dashboard).
    2048 takes under a minute, 4096 several: then run with --timeout 600, or bake two halves into two pictures of 2048."""
    s = bpy.context.scene; eng = s.render.engine; s.render.engine = "CYCLES"; _gpu(s); s.cycles.samples = samples; s.cycles.use_denoising = False
    seen, todo = set(), []
    for o in objs:
        if o.type != "MESH" or o.data.name in seen or not o.data.materials or all(m and m.get("keep") for m in o.data.materials): continue
        seen.add(o.data.name); todo.append(o)
    for o in todo:
        if o.data.users == 1 or True:
            sc = o.scale.copy()
            if o.data.users == 1 and (sc - Vector((1, 1, 1))).length > 1e-5: select([o]); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UVMap")
    select(todo); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0., area_weight=.3); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    for o in todo:
        k = (density or {}).get(o.name)
        if k: uv = o.data.uv_layers[0].data; a = np.empty(len(uv) * 2, np.float32); uv.foreach_get("uv", a); uv.foreach_set("uv", a * k)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=(max(4, size // 256) + 1.) / size, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
    mats = {m for o in todo for m in o.data.materials if m and not m.get("keep")}; img = {}
    for k in ("colour", "rough", "metal", "ao", "normal"):
        img[k] = bpy.data.images.new(f"{name}_{k}", size, size, float_buffer=False); img[k].colorspace_settings.name = "sRGB" if k == "colour" else "Non-Color"
    s.render.bake.margin = max(4, size // 256) // 2; s.render.bake.use_selected_to_active = False
    clear = [o for o in s.objects if o.type == "MESH" and o not in todo and not o.hide_render and (o not in objs or all(m and m.get("clear") for m in o.data.materials))]
    lift = [o for o in todo if o.data.attributes.get("noshade")]                                    # a point attribute "noshade" 0..1 keeps corners from darkening there (lids, face under a cap)
    if lift:
        img["lift"] = bpy.data.images.new(f"{name}_lift", size, size); img["lift"].colorspace_settings.name = "Non-Color"
    for k, kind, src in ((("lift", "EMIT", "noshade"),) if lift else ()) + (("colour", "EMIT", "Base Color"), ("rough", "EMIT", "Roughness"), ("metal", "EMIT", "Metallic"), ("ao", "AO", None), ("normal", "NORMAL", None)):
        undo = []
        for m in mats:
            t = m.node_tree; ti = t.nodes.new("ShaderNodeTexImage"); ti.image = img[k]; t.nodes.active = ti; ti.select = True; undo.append((t, ti))
            if src:
                b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); out = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); em = t.nodes.new("ShaderNodeEmission"); i = None if src == "noshade" else b.inputs[src]
                if src == "noshade": q_ = t.nodes.new("ShaderNodeAttribute"); q_.attribute_name = "noshade"; t.links.new(q_.outputs["Fac"], em.inputs[0])
                elif i.is_linked: t.links.new(i.links[0].from_socket, em.inputs[0])
                else: v = i.default_value; em.inputs[0].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
                t.links.new(em.outputs[0], out.inputs[0]); undo.append((t, em, b, out))
        select(todo); s.cycles.samples = samples if k != "ao" else samples * 3
        for o in clear if k == "ao" else (): o.hide_render = True                                  # glass and foreign things darken nothing
        t0 = time.time(); bpy.ops.object.bake(type=kind); print(f"  baked {k}: {time.time() - t0:.0f} s", flush=True)
        for o in clear: o.hide_render = False
        for u in undo:
            if len(u) == 4: u[0].links.new(u[2].outputs[0], u[3].inputs[0])
            u[0].nodes.remove(u[1])
    g = {k: np.empty(size * size * 4, np.float32) for k in img}
    for k in img: img[k].pixels.foreach_get(g[k]); g[k] = g[k].reshape(-1, 4)
    if lift: q = g["lift"][:, :1]; g["ao"][:, :3] = g["ao"][:, :3] * (1 - q) + q; bpy.data.images.remove(img.pop("lift"))
    if shade: g["colour"][:, :3] *= (1 - shade + shade * g["ao"][:, :1]); img["colour"].pixels.foreach_set(g["colour"].ravel())
    orm = np.ones_like(g["ao"]); orm[:, 0], orm[:, 1], orm[:, 2] = g["ao"][:, 0], g["rough"][:, 0], g["metal"][:, 0]; img["rough"].pixels.foreach_set(orm.ravel())
    folder = folder or bpy.app.tempdir                                                          # save first: setting a colour space on an unsaved picture empties it
    for k in ("colour", "rough", "normal"): img[k].filepath_raw = os.path.join(folder, f"{name}_{k}.png"); img[k].file_format = "PNG"; img[k].save(); img[k].pack()
    M = textured(name, img["colour"], img["rough"], img["normal"])
    for o in todo:
        for i, m in enumerate(o.data.materials):
            if m and not m.get("keep"): o.data.materials[i] = M
        ids = [i for i, m in enumerate(o.data.materials) if m == M]                    # one material, one draw call
        if len(ids) > 1:
            for p in o.data.polygons:
                if p.material_index in ids: p.material_index = ids[0]
            select([o]); bpy.ops.object.material_slot_remove_unused()
    s.render.engine = eng; return M
def unseen(objs, floor=True, rays=48, keep=()):
    """removes triangles from which no straight line leads outside: nobody can ever see them (one maker found 2,800 of 25,000 and spent them on
    rounder lamps). Do it before bake(). objs must be a list. Glass does not count as a cover. Not for things that open, turn or come apart: put them into keep."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); V, F, n = [], [], 0; glass = lambda o: any(m and getattr(m, "surface_render_method", "") == "BLENDED" for m in o.data.materials)
    for o in objs:
        if glass(o): continue
        V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [[i + n for i in p.vertices] for p in o.data.polygons]; n += len(o.data.vertices)
    tree = BVHTree.FromPolygons(V, F); lo = min(v.z for v in V); D = []
    for i in range(rays): z = 1 - 2 * (i + .5) / rays; a = i * 2.399963; q = math.sqrt(1 - z * z); D.append(Vector((q * math.cos(a), q * math.sin(a), z)))
    gone = 0
    for o in objs:
        if glass(o) or o in keep or o.data.users > 1: continue
        mw, nm = o.matrix_world, o.matrix_world.to_3x3().inverted().transposed(); b = bmesh.new(); b.from_mesh(o.data); dead = []; b.faces.ensure_lookup_table(); tri = {}
        for lp in b.calc_loop_triangles(): tri.setdefault(lp[0].face.index, []).append([l.vert.co.copy() for l in lp])
        for f in b.faces:
            seen = False                                                    # by triangles, because a warped face is not flat; from both sides, because normals may be wrong
            for t in tri.get(f.index, []):
                nrm = (nm @ (t[1] - t[0]).cross(t[2] - t[0])).normalized(); c = (t[0] + t[1] + t[2]) / 3
                for p in [mw @ c] + [mw @ c.lerp(v, .85) for v in t]:
                    for d in D:
                        k = d.dot(nrm)
                        if abs(k) < .03 or (floor and d.z < -.02): continue
                        if tree.ray_cast(p + nrm * (3e-4 if k > 0 else -3e-4), d)[0] is None: seen = True; break
                    if seen: break
                if seen: break
            if not seen: dead.append(f)
        gone += sum(len(f.verts) - 2 for f in dead); bmesh.ops.delete(b, geom=dead, context="FACES"); b.to_mesh(o.data); b.free()
    for o in [o for o in objs if not o.data.polygons]: objs.remove(o); bpy.data.objects.remove(o)       # wholly hidden: gone from the list as well
    print(f"unseen: {gone} triangles removed"); return gone
def shade(objs, samples=48, step=0, strength=.8):
    """darkness in corners and where things stand on each other, as vertex colours: costs no picture, works with tiles(), multiplies whatever is there.
    It needs points where the light changes: step=.5 first cuts long edges into pieces of that length (walls, ground)."""
    s = bpy.context.scene; eng = s.render.engine; s.render.engine = "CYCLES"; _gpu(s); s.cycles.samples = samples; done, todo = set(), []
    for o in objs:
        if o.type != "MESH" or o.data.name in done: continue
        done.add(o.data.name); todo.append(o); me = o.data
        if step:
            b = bmesh.new(); b.from_mesh(me)
            for _ in range(6):
                e = [x for x in b.edges if x.calc_length() > step * 1.5]
                if not e: break
                bmesh.ops.subdivide_edges(b, edges=e, cuts=1, use_grid_fill=True)
            bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 4]); b.to_mesh(me); b.free()
        at = me.color_attributes.get("Shade") or me.color_attributes.new("Shade", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = at
        if not me.materials: me.materials.append(plain("grey", (.6, .6, .6)))
    select(todo); s.render.bake.target = "VERTEX_COLORS"; bpy.ops.object.bake(type="AO"); s.render.bake.target = "IMAGE_TEXTURES"
    for o in todo:
        me = o.data; at = me.color_attributes["Shade"]; a = np.empty(len(at.data) * 4, np.float32); at.data.foreach_get("color", a); a = a.reshape(-1, 4); a[:, :3] = 1 - strength * (1 - np.clip(a[:, :3], 0, 1)); a[:, 3] = 1
        old = me.color_attributes.get("Col")
        if old and old.domain == "POINT": c = np.empty(len(old.data) * 4, np.float32); old.data.foreach_get("color", c); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); a[:, :3] *= c.reshape(-1, 4)[li][:, :3]
        at.data.foreach_set("color", a.ravel())
    s.render.engine = eng
def textured(name, colour, orm=None, normal=None, tint=None, strength=1.):
    """a material of finished pictures, wired so that the exporter understands it (shade in corners included)"""
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    t = m.node_tree; N, L = t.nodes.new, t.links.new; b = t.nodes["Principled BSDF"]; m.use_backface_culling = True; m["keep"] = True
    def im(i, data): n = N("ShaderNodeTexImage"); n.image = i; want = "Non-Color" if data else "sRGB"; i.colorspace_settings.name == want or setattr(i.colorspace_settings, "name", want); return n
    L(im(colour, 0).outputs[0], b.inputs["Base Color"])
    if orm:
        o = im(orm, 1); q = N("ShaderNodeSeparateColor"); L(o.outputs[0], q.inputs[0]); L(q.outputs[1], b.inputs["Roughness"]); L(q.outputs[2], b.inputs["Metallic"]); g = bpy.data.node_groups.get("glTF Material Output")
        if not g: g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree"); g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat"); g.nodes.new("NodeGroupInput")
        x = N("ShaderNodeGroup"); x.node_tree = g; L(q.outputs[0], x.inputs[0])
    if normal: n = N("ShaderNodeNormalMap"); n.inputs[0].default_value = strength; L(im(normal, 1).outputs[0], n.inputs[1]); L(n.outputs[0], b.inputs["Normal"])
    return m

# ------------------------------------------------------------------ repeating surfaces
def _cloud(n, beta=1.8, seed=0, lo=1, hi=None, stretch=(1, 1)):
    """seamless noise 0..1: random waves that all fit into the square"""
    r = np.random.default_rng(seed); fx = np.fft.fftfreq(n)[None] * n / stretch[0]; fy = np.fft.fftfreq(n)[:, None] * n / stretch[1]; k = np.sqrt(fx * fx + fy * fy); k[0, 0] = 1; a = k ** -beta; a[k < lo] = 0; a[0, 0] = 0
    if hi: a[k > hi] = 0
    z = np.fft.ifft2(np.fft.fft2(r.standard_normal((n, n))) * a).real; z = (z - z.mean()) / (z.std() + 1e-9); return np.clip(.5 + z / 5, 0, 1)
def tiles(name, kind, colour, metres=2., px=1024, seed=1, joint=None, depth=1., dirt=.35, folder=None):
    """kind: plaster | planks | bricks | stones (irregular) | slabs | rooftiles | sand.  One picture covers `metres`; nothing shows a seam."""
    n = px; y, x = np.mgrid[0:n, 0:n] / n; R = np.random.default_rng(seed); c = np.array(colour); cl = [_cloud(n, 1.6, seed + i) for i in range(3)]; fine = _cloud(n, .7, seed + 9, 20); J = np.zeros((n, n)); tone = np.zeros((n, n)); H = fine * .25; ro = .85
    def cells(rows, cols, shift, jw):
        r = np.floor(y * rows).astype(int); u = x * cols + shift * (r % 2) + (0 if shift else 0); k = np.floor(u).astype(int) % cols; fy, fx = y * rows % 1, u % 1; wob = (cl[0] - .5) * .25
        e = np.minimum(np.minimum(fy, 1 - fy) / rows, np.minimum(fx, 1 - fx) / cols) * metres; q = R.random((rows, cols)); return np.clip(1 - (e / jw + wob), 0, 1), q[r, k], fy, fx
    if kind == "plaster": H = cl[0] * .5 + fine * .35; chip = np.clip((cl[1] - .80) * 22, 0, 1); J = chip * .8; H = H - chip * .5; tone = (cl[2] - .5) * .5
    elif kind == "planks": rows = max(1, round(metres / .14)); J, q, fy, _ = cells(rows, 1, 0, .004); g = _cloud(n, 1.3, seed + 5, 2, stretch=(.06, 1)); tone = (q - .5) * .7 + (g - .5) * .9; H = g * .5 - J; ro = .75
    elif kind == "bricks": rows = 2 * max(1, round(metres / .15)); J, q, *_ = cells(rows, max(1, round(metres / .24)), .5, .012); tone = (q - .5) * .8; H = fine * .3 + cl[0] * .2 - J
    elif kind == "slabs": rows = 2 * max(1, round(metres / 1.)); J, q, *_ = cells(rows, max(1, round(metres / .6)), .5, .01); tone = (q - .5) * .5; H = fine * .25 + cl[0] * .3 - J
    elif kind == "stones":
        m = max(3, round(metres / .16)); gx, gy = np.meshgrid(np.arange(m), np.arange(m)); px_, py_ = (gx + .5 + (R.random((m, m)) - .5) * .6 + .25 * (gy % 2)) / m, (gy + .5 + (R.random((m, m)) - .5) * .5) / m; d1 = np.full((n, n), 9.); d2 = d1.copy(); q = d1 * 0; idv = R.random((m, m))
        for a_, b_, v_ in zip(px_.ravel(), py_.ravel(), idv.ravel()):
            dx = np.abs(x - a_ % 1); dx = np.minimum(dx, 1 - dx); dy = np.abs(y - b_ % 1); dy = np.minimum(dy, 1 - dy); d = np.sqrt(dx * dx + dy * dy); t = d < d1; d2 = np.where(t, d1, np.minimum(d2, d)); q = np.where(t, v_, q); d1 = np.where(t, d, d1)
        e = (d2 - d1) * m; J = np.clip(1 - e * 5, 0, 1); tone = (q - .5) * .6; H = np.sqrt(np.clip(e, 0, 1)) * 1.2 + fine * .2
    elif kind == "rooftiles":
        rows, cols = 2 * max(1, round(metres / .5)), max(2, round(metres / .2)); r = np.floor(y * rows).astype(int); fy = y * rows % 1; k = np.floor(x * cols).astype(int); fx = x * cols % 1; q = R.random((rows, cols))[r, k]; H = np.sin(fx * math.pi) ** .6 * 1.6 + (1 - fy) * .5; J = np.clip(1 - fx * 9, 0, 1) + np.clip(1 - (1 - fx) * 9, 0, 1) + np.clip(1 - (1 - fy) * 12, 0, 1); J = np.clip(J, 0, 1); tone = (q - .5) * .8 + (cl[0] - .5) * .5; H = H + fine * .1
    elif kind == "sand": H = cl[0] * .6 + fine * .4; tone = (cl[1] - .5) * .4
    shade = 1 + tone * .55 + (cl[1] - .5) * .25 + (fine - .5) * .12; col = np.clip(c[None, None] * shade[..., None], 0, 1); jc = np.array(joint if joint else [v * .38 for v in colour]); col = col * (1 - J[..., None] * .85) + jc * J[..., None] * .85
    if dirt: f = np.clip((cl[2] - .5) * 3, 0, 1)[..., None] * dirt * .6; col = col * (1 - f) + np.array((.10, .085, .06)) * f
    k = depth * n / metres * .012; gx, gy = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) * k * .5, (np.roll(H, -1, 0) - np.roll(H, 1, 0)) * k * .5; nn = np.stack([-gx, -gy, np.ones_like(gx)], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
    blur = np.fft.ifft2(np.fft.fft2(H) * np.exp(-((np.fft.fftfreq(n)[None] * n) ** 2 + (np.fft.fftfreq(n)[:, None] * n) ** 2) / (2 * 14 ** 2))).real; ao = np.clip(1 - np.clip(blur - H, 0, 1) * .9 - J * .25, .25, 1); rough = np.clip(ro + (cl[0] - .5) * .25 + J * .1, .2, 1)
    def img(sfx, a):
        i = bpy.data.images.new(f"{name}_{sfx}", n, n); i.colorspace_settings.name = "sRGB" if sfx == "colour" else "Non-Color"; A = np.ones((n, n, 4), np.float32); A[..., :3] = a; i.pixels.foreach_set(A.ravel()); i.filepath_raw = os.path.join(folder or bpy.app.tempdir, f"{name}_{sfx}.png"); i.file_format = "PNG"; i.save(); i.pack(); return i
    srgb = np.where(col <= .0031308, col * 12.92, 1.055 * np.power(np.maximum(col, 1e-9), 1 / 2.4) - .055); m = textured(name, img("colour", srgb), img("orm", np.stack([ao, rough, ao * 0], -1)), img("normal", nn * .5 + .5)); m["metres"] = metres; return m
def lay(o, metres=None, turn=False):
    """lays a repeating surface on in real metres, from the side each face looks to; turn: rotated by 90 degrees (boards upright)"""
    me = o.data; uv = me.uv_layers.active or me.uv_layers.new(name="UVMap"); mw = o.matrix_world.copy() if o.data.users == 1 else Matrix(); bpy.context.view_layer.update(); mw = o.matrix_world if o.data.users == 1 else Matrix.Diagonal((*o.scale, 1))
    for p in me.polygons:
        q = metres or (me.materials[p.material_index].get("metres", 2.) if me.materials else 2.); nrm = (mw.to_3x3() @ p.normal); a = [abs(v) for v in nrm]; k = a.index(max(a)); slope = math.sqrt(max(1e-6, 1 - a[2] ** 2)) if k != 2 else 1
        for li in p.loop_indices:
            v = mw @ me.vertices[me.loops[li].vertex_index].co; w = (v.y, v.z) if k == 0 else (v.x, v.z) if k == 1 else (v.x, v.y); w = (w[0], w[1] / a[k]) if k == 2 and a[2] < .95 and abs(nrm.y) > abs(nrm.x) else w; uv.data[li].uv = (w[1] / q, w[0] / q) if turn else (w[0] / q, w[1] / q)
    return o

# ------------------------------------------------------------------ soft bodies
class Flesh:
    """f = Flesh(); f.cone(a, b, ra, rb, colour); f.egg(centre, (rx,ry,rz), colour); f.carve(...); f.mirror(); o = f.mesh("fox", tris=9000)
    Shapes melt into what was there before; blend = how wide (metres). Later colours lie over earlier ones, with a soft border.
    Think in muscles, not in boxes: chest and hips as eggs, a belly line that rises to the back, thighs as flat eggs, thin lower legs."""
    def __init__(s): s.ops = []
    def cone(s, a, b, ra, rb, colour=None, blend=.03, both=False): s.ops.append(("cone", np.array(a, float), np.array(b, float), ra, rb, colour, blend, both, 1)); return s
    def egg(s, c, r, colour=None, blend=.03, rot=(0, 0, 0), both=False): s.ops.append(("egg", np.array(c, float), np.array(Euler([math.radians(x) for x in rot]).to_matrix()), np.array(r, float), 0, colour, blend, both, 1)); return s
    def carve(s, c, r, blend=.01, rot=(0, 0, 0), both=False, colour=None): s.egg(c, r, colour, blend, rot, both); s.ops[-1] = (*s.ops[-1][:-1], -1); return s
    def colour(s, c, r, colour, blend=.01, rot=(0, 0, 0), both=False): s.egg(c, r, colour, blend, rot, both); s.ops[-1] = (*s.ops[-1][:-1], 0); return s         # paints only
    def _dist(s, op, P):
        if op[0] == "cone":
            _, a, b, ra, rb = op[:5]; d = b - a; h = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - h[:, None] * d, axis=1) - (ra + (rb - ra) * h)
        q = (P - op[1]) @ op[2]; r = op[3]; k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1); return np.where(k0 < 1e-6, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
    def field(s, P):
        """distance (minus = inside) and colour for points"""
        D = np.full(len(P), 1e3); C = np.tile(np.array((.5, .5, .5)), (len(P), 1))
        for op in s.ops:
            col, k, both, sign = op[5:]; Q = P * np.array((-1, 1, 1)); d = np.minimum(s._dist(op, P), s._dist(op, Q)) if both else s._dist(op, P)
            if sign == 1: h = np.clip(.5 + .5 * (D - d) / k, 0, 1); w = h; D = D * (1 - h) + d * h - k * h * (1 - h)
            elif sign == -1: h = np.clip(.5 - .5 * (D + d) / k, 0, 1); w = h; D = D * (1 - h) - d * h + k * h * (1 - h)
            else: w = np.clip(.5 - .5 * d / k, 0, 1)
            if col is not None: C = C * (1 - w[:, None]) + np.array(col) * w[:, None]
        return D, C
    def mesh(s, name="body", voxel=None, tris=None, mat=None, colours=True):
        lo, hi = np.full(3, 9e9), np.full(3, -9e9)
        for op in s.ops:
            if op[-1] != 1: continue
            for p, r in ((op[1], op[3]), (op[2], op[4])) if op[0] == "cone" else ((op[1], op[3].max()),):
                for q in ((p, p * (-1, 1, 1)) if op[7] else (p,)): lo, hi = np.minimum(lo, q - r - op[6]), np.maximum(hi, q + r + op[6])
        vx = voxel or max(hi - lo) / 170; n = np.ceil((hi - lo) / vx).astype(int) + 4; lo = lo - 2 * vx; ax = [lo[i] + np.arange(n[i]) * vx for i in range(3)]; G = np.empty(n, np.float32)
        for i, x in enumerate(ax[0]): Y, Z = np.meshgrid(ax[1], ax[2], indexing="ij"); G[i] = s.field(np.stack([np.full(Y.size, x), Y.ravel(), Z.ravel()], 1))[0].reshape(n[1], n[2])
        try: import openvdb as vdb
        except ImportError: import pyopenvdb as vdb
        g = vdb.FloatGrid(background=3 * vx); g.copyFromArray(np.clip(G, -3 * vx, 3 * vx)); pts, quads = g.convertToQuads(isovalue=0.); pts = pts * vx + lo
        for _ in range(3):                                                                    # pull every point exactly onto the surface
            e = vx * .5; d = s.field(pts)[0]; gr = np.stack([s.field(pts + np.eye(3)[i] * e)[0] - s.field(pts - np.eye(3)[i] * e)[0] for i in range(3)], 1) / (2 * e); pts = pts - gr * (d / np.maximum((gr * gr).sum(1), .2))[:, None]
        me = bpy.data.meshes.new(name); me.from_pydata(pts.tolist(), [], quads.tolist()); o = _link(name, me, mat, 180); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
        if tris:
            now = len(me.polygons) * 2
            if now > tris: m = o.modifiers.new("d", "DECIMATE"); m.ratio = tris / now; m.use_symmetry = False; apply(o); me = o.data; me.shade_smooth()
        if colours: s.paint(o)
        return o
    def paint(s, o, attribute="Col"):
        """colours of the field as vertex colours; paint() them into a picture with vertex_paint() + bake() when they should be sharper than the points"""
        me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); C = s.field(v.reshape(-1, 3))[1]; at = me.color_attributes.get(attribute) or me.color_attributes.new(attribute, "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel()); me.color_attributes.active_color = at; return o
    def picture(s, o, size=1024, rough=.8, soft=.06, name="skin", noise=.12, folder=None):
        """the colours straight from the formulas into a picture: borders stay sharp whatever the number of points. Fine hair direction as noise."""
        me = o.data; select([o])
        if not me.uv_layers: me.uv_layers.new(name="UVMap"); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004); bpy.ops.object.mode_set(mode="OBJECT")
        me.calc_loop_triangles(); T = np.array([t.loops for t in me.loop_triangles]); V = np.array([t.vertices for t in me.loop_triangles]); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * size - .5; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        pos = np.full((size, size, 3), np.nan, np.float32)
        for a, b in zip(uv[T], co[V]):
            x0, y0 = np.floor(a.min(0) - 2).astype(int).clip(0, size - 1); x1, y1 = np.ceil(a.max(0) + 2).astype(int).clip(0, size - 1); X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); d = (a[1, 1] - a[2, 1]) * (a[0, 0] - a[2, 0]) + (a[2, 0] - a[1, 0]) * (a[0, 1] - a[2, 1])
            if abs(d) < 1e-9: continue
            w0 = ((a[1, 1] - a[2, 1]) * (X - a[2, 0]) + (a[2, 0] - a[1, 0]) * (Y - a[2, 1])) / d; w1 = ((a[2, 1] - a[0, 1]) * (X - a[2, 0]) + (a[0, 0] - a[2, 0]) * (Y - a[2, 1])) / d; w2 = 1 - w0 - w1; edge = 2.5 / max(1., math.sqrt(abs(d))); inn = np.minimum(np.minimum(w0, w1), w2) > -edge; core = np.minimum(np.minimum(w0, w1), w2) >= -1e-4; q = pos[Y[inn], X[inn]]; ok = core[inn] | np.isnan(q[:, 0]); p = w0[inn, None] * b[0] + w1[inn, None] * b[1] + w2[inn, None] * b[2]; pos[Y[inn][ok], X[inn][ok]] = p[ok]
        m = ~np.isnan(pos[..., 0]); C = np.ones((size, size, 4), np.float32) * .5; C[..., 3] = 1; c = s.field(pos[m].astype(float))[1]; r = np.random.default_rng(3); st = np.sin(pos[m] @ r.normal(0, 260, (3, 24)) + r.random(24) * 9).mean(1); c = np.clip(c * (1 + noise * st[:, None] * 2.2), 0, 1); C[m, :3] = np.where(c <= .0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 1e-9), 1 / 2.4) - .055)
        i = bpy.data.images.new(name, size, size); i.pixels.foreach_set(C.ravel()); i.filepath_raw = os.path.join(folder or bpy.app.tempdir, name + ".png"); i.file_format = "PNG"; i.save(); i.pack(); M = textured(name, i); M.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = rough; me.materials.clear(); me.materials.append(M); return o

# ------------------------------------------------------------------ bones, weights, loops
def skeleton(name, joints):
    """joints = {"hips": ((x,y,z) head, (x,y,z) tail, parent or None), ...}; write only the left side as "thigh.L", the right one is mirrored (left is +X)"""
    J = dict(joints)
    for k, (h, t, p) in joints.items():
        if k.endswith(".L"): J[k[:-2] + ".R"] = ((-h[0], *h[1:]), (-t[0], *t[1:]), p[:-2] + ".R" if p and p.endswith(".L") else p)
    r = bpy.data.objects.new(name, bpy.data.armatures.new(name)); bpy.context.scene.collection.objects.link(r); select([r]); bpy.ops.object.mode_set(mode="EDIT")
    for k, (h, t, p) in J.items(): b = r.data.edit_bones.new(k); b.head, b.tail = h, t; b.roll = 0
    for k, (h, t, p) in J.items():
        if p: r.data.edit_bones[k].parent = r.data.edit_bones[p]; r.data.edit_bones[k].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT"); return r
def skin(o, r, only=None, never=(), soft=.35, smooth=4):
    """weights by distance to the bones, along the surface smoothed. only={"Head": test(co)} : points for which the test is true go 100 % to this bone
    never=[(bone, test(co))]: this bone never moves these points (arm bones never the coat). Finished objects: bind(o, r, "Head") instead."""
    me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); mw = np.array(o.matrix_world); P = co @ mw[:3, :3].T + mw[:3, 3]; B = [b for b in r.data.bones if b.use_deform]; D = np.empty((len(P), len(B)))
    for i, b in enumerate(B): a, d = np.array(b.head_local), np.array(b.tail_local) - np.array(b.head_local); h = np.clip(((P - a) @ d) / max(d @ d, 1e-9), 0, 1); D[:, i] = np.linalg.norm(P - a - h[:, None] * d, axis=1)
    D += 1e-4; W = (D.min(1, keepdims=True) / D) ** (2 / soft)
    for i, b in enumerate(B):                                                                 # left bones never the right side
        if b.name.endswith((".L", ".R")): sg = 1 if b.name.endswith(".L") else -1; W[:, i] *= np.clip(.5 + sg * P[:, 0] / (.04 * np.ptp(P[:, 0]) + 1e-6), 0, 1)
        for bn, test in never:
            if bn == b.name: W[[k for k, c in enumerate(P) if test(c)], i] = 0
    E = np.array([e.vertices for e in me.edges]); W /= W.sum(1, keepdims=True) + 1e-12
    for _ in range(smooth): A = W.copy(); n = np.ones(len(W)); np.add.at(A, E[:, 0], W[E[:, 1]]); np.add.at(A, E[:, 1], W[E[:, 0]]); np.add.at(n, E.ravel(), 1); W = A / n[:, None]
    for bn, test in (only or {}).items(): k = [q for q, c in enumerate(P) if test(c)]; W[k] = 0; W[k, [b.name for b in B].index(bn)] = 1
    cutoff = np.sort(W, 1)[:, -4][:, None] if len(B) > 4 else 0; W[W < cutoff] = 0; W[W < .01] = 0; W /= W.sum(1, keepdims=True) + 1e-12; o.vertex_groups.clear()
    for i, b in enumerate(B):
        g = o.vertex_groups.new(name=b.name)
        for k in np.nonzero(W[:, i])[0]: g.add([int(k)], float(W[k, i]), "REPLACE")
    return _bind(o, r)
def bind(o, r, bone):
    """a hard part (eye, helmet, buckle) goes completely with one bone"""
    o.vertex_groups.clear(); o.vertex_groups.new(name=bone).add(list(range(len(o.data.vertices))), 1., "REPLACE"); return _bind(o, r)
def _bind(o, r): m = o.modifiers.new("Armature", "ARMATURE"); m.object = r; mw = o.matrix_world.copy(); o.parent = r; o.matrix_world = mw; return o
def step(t, phase, stride, lift, ground=.6):
    """where a foot is in a walk on the spot: (forward, up). While it stands it goes back evenly, so that nothing slides.
    speed of the figure = stride / (ground * seconds).  ground: share of the time it stands: walk .6 to .7, trot .45, run .3 to .4"""
    p = (t + phase) % 1
    if p < ground: return stride * (.5 - p / ground), 0.
    q = (p - ground) / (1 - ground); e = q * q * (3 - 2 * q); return stride * (e - .5), lift * math.sin(math.pi * q) ** 1.2
def loop(r, name, seconds, pose, ik=None):
    """pose(t, k) is called for t = 0..1; t = 1 gives the same as t = 0, so the loop closes. In it:
        k.turn(bone, x, y, z)  degrees about the axes of the WORLD (x to the left of the figure, y backwards, z up)   k.move(bone, (dx, dy, dz)) metres
        k.reach(name, (x, y, z))   the end of a leg or arm of two bones goes to this place, whatever the body does
    ik = {name: (lower bone, direction in which knee or elbow points, or None = as in the resting pose)}. What hangs on the lower bone (paw,
    hand) keeps its direction in the world, plus what you turn() it.  The result is plain keys on all bones, stored so that every loop is exported."""
    s = bpy.context.scene; fps = s.render.fps; n = max(2, round(seconds * fps)); select([r]); ad = r.animation_data_create(); ad.action = None; goal, M = {}, []; up = bpy.context.view_layer.update; PB = r.pose.bones
    class K:
        def turn(_, b, x=0, y=0, z=0): p = PB[b]; m = p.bone.matrix_local.to_3x3(); p.rotation_mode = "QUATERNION"; q = Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix(); p.rotation_quaternion = (m.inverted() @ q @ m).to_quaternion()
        def move(_, b, d): p = PB[b]; p.location = p.bone.matrix_local.to_3x3().inverted() @ Vector(d)
        def reach(_, k, p): goal[k] = Vector(p)
    def swing(p, a, old, new): m = Matrix.Translation(a) @ old.rotation_difference(new).to_matrix().to_4x4() @ Matrix.Translation(-a) @ p.matrix; p.matrix = m; up()
    def tip(L, rest=False):      # where the limb ends: the next joint, when the bone's own end lies somewhere else (imported skeletons)
        b = L.bone if rest else L; end = b.tail_local if rest else L.tail; heads = [(c.head_local if rest else c.matrix.translation) for c in b.children]
        near = min(heads, key=lambda q: (q - end).length) if heads else end; return near.copy() if (near - end).length > .05 * L.bone.length else end.copy()
    for f in range(n + 1):
        for p in PB: p.matrix_basis = Matrix()
        goal.clear(); pose((f % n) / n, K()); up()
        for k, T in goal.items():
            lb, hint = ik[k]; L = PB[lb]; U = L.parent; kids = [(c, c.matrix_basis.to_3x3()) for c in L.children]; A, B, C = U.matrix.translation.copy(), L.matrix.translation.copy(), tip(L); l1, l2 = (B - A).length, (C - B).length
            d = T - A; D = min(max(d.length, abs(l1 - l2) * 1.02 + 1e-5), (l1 + l2) * .999); d.normalize(); a = (l1 * l1 - l2 * l2 + D * D) / (2 * D)
            h = Vector(hint) if hint else (r.data.bones[lb].head_local - (r.data.bones[U.name].head_local + tip(L, True)) / 2); h = h - d * h.dot(d); h = h.normalized() if h.length > 1e-6 else Vector((0, 1, 0))
            knee = A + d * a + h * math.sqrt(max(0, l1 * l1 - a * a)); swing(U, A, B - A, knee - A); B2, C2 = L.matrix.translation.copy(), tip(L); swing(L, B2, C2 - B2, A + d * D - B2)
            for c, own in kids: w = c.bone.matrix_local.to_3x3() @ own; c.matrix = Matrix.Translation(c.matrix.translation) @ w.to_4x4()
            up()
        M.append({p.name: p.matrix.copy() for p in PB})
    act = bpy.data.actions.new(name); ad.action = act; order = sorted(r.pose.bones, key=lambda p: len(p.parent_recursive)); last = {}
    for f, m in enumerate(M):
        for p in order:
            loc = p.bone.matrix_local; par = p.parent; b = (par.bone.matrix_local.inverted() @ loc).inverted() @ m[par.name].inverted() @ m[p.name] if par else loc.inverted() @ m[p.name]; l, q, sc = b.decompose()
            if p.name in last and last[p.name].dot(q) < 0: q = -q
            last[p.name] = q; p.rotation_mode = "QUATERNION"; p.location, p.rotation_quaternion, p.scale = l, q, (1, 1, 1); p.keyframe_insert("location", frame=f); p.keyframe_insert("rotation_quaternion", frame=f)
    t = ad.nla_tracks.new(); t.name = name; t.strips.new(name, 0, act); t.mute = True; ad.action = None
    for p in r.pose.bones: p.matrix_basis = Matrix()
    return act

def marker(name, at, turn=0):
    """an empty point with a name: where a player starts, a lamp hangs, an enemy waits. Engines keep it"""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = at; e.rotation_euler.z = math.radians(turn); return e
def export(path, objs=None, jpg=False):
    """glb with modifiers applied, all loops, markers; prints what is in it"""
    if objs: select(objs)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=bool(objs), export_apply=True, export_yup=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_image_format="JPEG" if jpg else "AUTO", export_jpeg_quality=88, export_vertex_color="ACTIVE" if any(o.type == "MESH" and o.data.color_attributes for o in bpy.data.objects) else "MATERIAL")
    dg = bpy.context.evaluated_depsgraph_get(); n = 0
    for o in (objs or bpy.context.scene.objects):
        if o.type == "MESH": m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); n += len(m.loop_triangles)
    print(f"exported {os.path.basename(path)}: {n} triangles, {os.path.getsize(path)/2**20:.1f} MB")
