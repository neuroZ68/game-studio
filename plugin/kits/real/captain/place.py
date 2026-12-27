# The place and the light, run by captain.py (not alone): wheelhouse at dusk, out of focus; everything you should recognise is 8 cm or bigger.
# Change first: EXPO (exposure), the energies in lamp()/area() (warm key 11, blue window 4 x 1.35, rims 5 and 4.5, eye light .36), the sky colours (cr.elements), then the things from "D_ =" on.
# pl(right, depth, height) gives places as the camera sees them, in metres from her head.
# ------------------------------------------------------------ the wheelhouse in the evening
EXPO = .35
def area(at, to, en, sz, col, sy=None):
    l = bpy.data.objects.new('a', bpy.data.lights.new('a', 'AREA')); l.data.energy = en; l.data.size = sz; l.data.color = col; l.location = at; l.rotation_euler = (Vector(to) - l.location).to_track_quat('-Z', 'Y').to_euler(); S.collection.objects.link(l)
    if sy: l.data.shape = 'RECTANGLE'; l.data.size_y = sy
    l.visible_camera = False; return l
def lamp(*k): l = area(*k); l.data.shape = 'DISK'; return l
light(SURF + 'st_fagans_interior_2k.hdr', .10, turn=150)
face = (0, -.10, -.02)
area((math.sin(math.radians(YAW + 5)) * 1.0, -.055 - math.cos(math.radians(YAW + 5)) * 1.0, .16), face, .36, .11, (1, .90, .80))      # eye light: small and weak, beside the lens; without it the far eye goes dead
lamp((-.66, -.92, .52), face, 11.0, .26, (1, .84, .67))                # chart lamp, warm, front left and high
[area((1.25 + .02 * i, -.35 + i * .40, .30 + j * .42), face, 1.35, .36, (.66, .80, 1.), .38) for i in (-.5, .5) for j in (-.5, .5)]          # window on her other side: what is left of the day
area((-.95, .75, .45), (0, 0, .02), 5., .5, (.55, .72, 1.), .8)       # window behind: rim on hair and shoulder
area((.95, .85, .42), (0, 0, -.03), 4.5, .4, (.62, .78, 1.), .8)          # and the one behind on the other side
def emit(name, col, st):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = st; t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); return m
a_ = math.radians(YAW); F_ = A([-math.sin(a_), math.cos(a_), 0]); Rr = A([math.cos(a_), math.sin(a_), 0]); pl = lambda r_, d, z: tuple(F_ * d + Rr * r_ + A([0, 0, z]))   # places as the camera sees them: right, depth, height
def quad(c, w_, h_, mat, name='q'):
    P = [A(pl(c[0] + x, c[1], c[2] + z)) for x, z in ((-w_, -h_), (w_, -h_), (w_, h_), (-w_, h_))]; m = bpy.data.meshes.new(name); m.from_pydata([q.tolist() for q in P], [], [(0, 1, 2, 3)]); m.materials.append(mat); o = bpy.data.objects.new(name, m); S.collection.objects.link(o); return o
sky = bpy.data.materials.new('sky'); sky.use_nodes = True; t = sky.node_tree; e = t.nodes.new('ShaderNodeEmission'); co = t.nodes.new('ShaderNodeTexCoord'); sp = t.nodes.new('ShaderNodeSeparateXYZ'); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -4; mr.inputs[2].default_value = 9; rp_ = t.nodes.new('ShaderNodeValToRGB'); t.links.new(co.outputs['Object'], sp.inputs[0]); t.links.new(sp.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], rp_.inputs[0]); nz = t.nodes.new('ShaderNodeTexNoise'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.10, .10, .75); t.links.new(co.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], nz.inputs['Vector']); nz.inputs['Scale'].default_value = 1.; nz.inputs['Detail'].default_value = 5.; mr2 = t.nodes.new('ShaderNodeMapRange'); mr2.inputs[1].default_value = .35; mr2.inputs[2].default_value = .72; mr2.inputs[3].default_value = 1.12; mr2.inputs[4].default_value = .50; t.links.new(nz.outputs[0], mr2.inputs[0]); vm = t.nodes.new('ShaderNodeVectorMath'); vm.operation = 'SCALE'; t.links.new(rp_.outputs[0], vm.inputs[0]); t.links.new(mr2.outputs[0], vm.inputs[3]); t.links.new(vm.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0]); cr = rp_.color_ramp
cr.elements[0].position = 0; cr.elements[0].color = (.010, .016, .026, 1); cr.elements[1].position = 1; cr.elements[1].color = (.020, .045, .10, 1)
for ps, cl in ((.300, (.022, .034, .052)), (.312, (.30, .16, .085)), (.38, (.17, .15, .15)), (.55, (.060, .095, .165))): q = cr.elements.new(ps); q.color = (*cl, 1)
e.inputs[1].default_value = 1.15; quad((0, 30, 0), 26, 14, sky, 'sky')
hill = emit('hill', (.012, .017, .026), 1.); rr = np.random.default_rng(3); xs = np.linspace(-16, 16, 120); hh = .25 + .55 * np.abs(np.convolve(rr.normal(0, 1, 160), np.hanning(41) / 9, 'valid'))[:120]; V_ = [pl(x, 28, -.35) for x in xs] + [pl(x, 28, -.05 + h) for x, h in zip(xs, hh)]; m = bpy.data.meshes.new('hill'); m.from_pydata(V_, [], [(i, i + 1, i + 121, i + 120) for i in range(119)]); m.materials.append(hill); S.collection.objects.link(bpy.data.objects.new('hill', m))
for i in range(26):                                            # lights of the harbour
    x = rr.normal(-1.5, 3.2); z = rr.uniform(-.22, .10); cl = [(1, .62, .26), (1, .78, .48), (1, .50, .18), (.75, .88, 1)][rr.choice(4, p=[.45, .3, .15, .1])]; bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=rr.uniform(.012, .030), location=pl(x, 26, z)); bpy.context.object.data.materials.append(emit('l', cl, rr.uniform(14, 70)))
wood = photo_mat('wood', SURF.rstrip('/'), 'wood_table_worn', metres=.7, bump=.002, tint=(.42, .30, .22)); paint = photo_mat('paint', SURF.rstrip('/'), 'painted_plaster_wall', metres=1.1, bump=.002, tint=(.50, .56, .52))
def box(c, s_, mat):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = s_; o.location = pl(*c); o.rotation_euler = (0, 0, a_); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(mat); bv = o.modifiers.new('b', 'BEVEL'); bv.width = .006; bv.segments = 3; return o
D_ = 1.25
def metal(name, col, rough): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 1; b.inputs[0].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m
def plain(name, col, rough=.5): m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs[0].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; return m
brass, varn = metal('brass', (.46, .30, .13), .36), photo_mat('varnish', SURF.rstrip('/'), 'wood_table_worn', metres=.5, bump=.001, tint=(.75, .42, .24), rough=.55)
def ring(c, R_, r_, mat, tilt=0.): bpy.ops.mesh.primitive_torus_add(major_radius=R_, minor_radius=r_, major_segments=96, minor_segments=20, location=pl(*c), rotation=(math.pi / 2 + tilt, 0, a_)); o = bpy.context.object; o.data.shade_smooth(); o.data.materials.append(mat); return o
def bar(c0, c1, r_, mat): a0, b0 = Vector(pl(*c0)), Vector(pl(*c1)); bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r_, depth=(b0 - a0).length, location=(a0 + b0) / 2); o = bpy.context.object; o.rotation_euler = (b0 - a0).to_track_quat('Z', 'Y').to_euler(); o.data.shade_smooth(); o.data.materials.append(mat); return o
def ball(c, r_, mat, sz=1.): bpy.ops.mesh.primitive_uv_sphere_add(radius=r_, location=pl(*c)); o = bpy.context.object; o.scale[2] = sz; o.data.shade_smooth(); o.data.materials.append(mat); return o
box((.285, D_, .15), (.185, .06, 1.0), wood)                    # the broad post that carries the clock, a narrow one far left
box((-.70, D_, .15), (.075, .06, 1.0), wood); box((1.05, D_, .15), (.075, .06, 1.0), wood)
box((0, D_, -.235), (3.2, .09, .07), wood); box((0, D_, .50), (3.2, .09, .10), wood); box((0, D_ + .03, -.62), (3.2, .04, .72), paint)
# ship's clock: big enough (17 cm) to stay readable out of focus
ck = (.288, 1.205, .212); ring(ck, .076, .011, brass); quad((ck[0], 1.208, ck[2]), .001, .001, brass); bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.075, depth=.006, location=pl(ck[0], 1.206, ck[2]), rotation=(math.pi / 2, 0, a_)); bpy.context.object.data.materials.append(plain('dial', (.78, .74, .62), .35)); ink = plain('ink', (.01, .01, .012), .4)
for k in range(12): w_ = k * math.tau / 12; bar((ck[0] + math.sin(w_) * .054, 1.200, ck[2] + math.cos(w_) * .054), (ck[0] + math.sin(w_) * .068, 1.200, ck[2] + math.cos(w_) * .068), .0026 if k % 3 else .0042, ink)
for w_, l_, r_ in ((math.radians(217), .036, .0050), (math.radians(96), .056, .0036)): bar((ck[0], 1.196, ck[2]), (ck[0] + math.sin(w_) * l_, 1.196, ck[2] + math.cos(w_) * l_), r_, ink)      # twenty minutes past seven
# lamp on a bracket, upper left: warm glass between brass caps
lp = (-.265, 1.02, .175); glow = bpy.data.materials.new('glow'); glow.use_nodes = True; t = glow.node_tree; e = t.nodes.new('ShaderNodeEmission'); lw = t.nodes.new('ShaderNodeLayerWeight'); rp2 = t.nodes.new('ShaderNodeValToRGB'); rp2.color_ramp.elements[0].color = (1, .60, .25, 1); rp2.color_ramp.elements[1].color = (.55, .13, .02, 1); t.links.new(lw.outputs['Facing'], rp2.inputs[0]); t.links.new(rp2.outputs[0], e.inputs[0]); e.inputs[1].default_value = 3.2; t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
ball(lp, .030, glow, 1.35); bar((lp[0], lp[1], lp[2] + .036), (lp[0], lp[1], lp[2] + .062), .034, brass); bar((lp[0], lp[1], lp[2] + .062), (lp[0], lp[1], lp[2] + .085), .018, brass); bar((lp[0], lp[1], lp[2] - .062), (lp[0], lp[1], lp[2] - .038), .031, brass); bar((lp[0], lp[1], lp[2] + .085), (lp[0], lp[1], .60), .005, brass)
for k in range(4): w_ = k * math.pi / 2 + .5; bar((lp[0] + math.cos(w_) * .036, lp[1] + math.sin(w_) * .036, lp[2] - .05), (lp[0] + math.cos(w_) * .036, lp[1] + math.sin(w_) * .036, lp[2] + .05), .0022, brass)
l = bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'POINT')); l.data.energy = 1.6; l.data.color = (1, .55, .22); l.data.shadow_soft_size = .03; l.location = pl(lp[0], lp[1] - .06, lp[2]); S.collection.objects.link(l)
# the wheel behind her shoulder, a brass rail under the window
wh = (-.33, .62, -.335); ring(wh, .215, .014, varn); ring((wh[0], wh[1] - .012, wh[2]), .215, .0045, brass)
for k in range(8): w_ = k * math.tau / 8 + .30; u_, v_ = math.sin(w_), math.cos(w_); bar((wh[0], wh[1], wh[2]), (wh[0] + u_ * .215, wh[1], wh[2] + v_ * .215), .0095, varn); bar((wh[0] + u_ * .222, wh[1], wh[2] + v_ * .222), (wh[0] + u_ * .292, wh[1], wh[2] + v_ * .292), .0115, varn); ball((wh[0] + u_ * .292, wh[1], wh[2] + v_ * .292), .0145, varn)
bar((-1.4, 1.17, -.165), (1.4, 1.17, -.165), .008, brass)
