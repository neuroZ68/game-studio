"""moves.py: standing, walking and talking for any rigged person. Runs inside Blender, needs nothing else.

    blender -b --python moves.py -- person.glb out.glb '{"idle":{}, "walk":{"speed":1.4}, "talk":{"say":"You came back. I knew you would.","mood":"warm"}, "style":{"weight":0.3}}'

The third part may also be the name of a .json file (easier where the shell eats quotes). In and out: .glb; .blend and .fbx also work.
From another script in Blender:  import moves; report = moves.make(rig, meshes, options)

WHAT YOU CAN SAY
  a movement     its name begins with idle, walk or talk ("talk_angry", "walk_slow"), or give "kind":"talk". As many as you like in one run.
                 One that exists under the same name is replaced, all others stay.
  idle           seconds, mood
  walk           speed (metres a second), cadence (steps a minute; normally found from the legs), mood
  talk           say: the text; words in *stars* carry the stress, without stars the longest words do. mood, tempo (1 = normal), seconds (fits the length of
                 a recorded voice), hand ("Left", "Right" or null), start and rest (seconds of silence before and after), lang ("en"; anything else reads letters as written)
  mood           calm, warm, urgent, sad, or your own numbers: {"like":"warm", "smile":0.5} (names in MOODS below)
  style          weight 0 light to 1 heavy; energy 0 to 1; arms: metres that the clothes give way to a hanging arm (0.02; more = closer to the body); aim: the point the eyes look at, in metres [to his left, up, to the front], normally a player's eyes
                 0.9 m in front. weight and energy can also stand in one movement alone.
  when names are strange   bones {"LeftHand":"b_17"} (names of Godot's humanoid), shapes {"jawOpen":"MyJaw"}, swing ["cape"] (more loose bones), figure (which skeleton)

WHAT IS MEASURED, never typed in: where his front is, leg and arm lengths, how the arms leave the maker (T or A pose), where the palm looks, how far each finger is already
bent, the real points of the soles (bare or in shoes), how thick the forearm and how wide hips and clothes are (the arms hang as close as they can without touching), where
the eyes sit and how many degrees a full look shape turns them.

WHAT THE NUMBERS MEAN. They are starting values that looked right on three figures (a heavy soldier, a light young woman, a man in a sweater) and
on rebuilt ones (T pose with eye bones, Unreal names without toes, turned round, scaled).
None of them is a rule; look at the pictures and change them.
  knees          A carrying leg is nearly straight: 176.5 degrees standing (180 is a stick), 177 at the landing of the heel, 171 just after it, 175 in mid stance, 177 before the
                 other foot lands. The hips are NOT lowered by a guess: 16 mm too low already bends a standing knee to 158 degrees and 31 mm to 148, and people see a sneaking
                 figure. `reach` finds the highest hips for every picture, `under` lays a smooth curve below them.
  standing       ankles 0.95 (light) to 1.37 (heavy) times as far out as the hip joints; the free foot 45 mm ahead and turned out 13 degrees, the other 7; hips move over the
                 carrying foot, the free side sinks 3 to 4 degrees and the trunk leans back over it. Weight changes sides once in 6 to 7.5 s; one breath in about 3.4 s,
                 1 percent of the chest and 1.5 degrees of the back, shoulders 2 degrees.
  eyes           jump in 0.07 s, the head starts 0.09 s later, needs 0.5 to 0.75 s and takes 62 percent of the way; a blink goes with every jump (closes in 0.07, opens in 0.17 s).
  walking        step length = 0.0062 x steps a minute (metres, for legs of 0.92 m; people keep this ratio at every speed), so 1.4 m/s gives about 0.72 m and 116 steps.
                 A foot is on the ground for 59 percent of its round. It lands with the toes 20 degrees up, is flat after 8.5 percent, lifts the heel from 30 percent on and
                 leaves at 66 degrees with the toes bent up to 40. `measure_feet` rolls the real sole over the ground degree by degree, so nothing slides at the printed speed;
                 play it at another speed and it will. The feet pass 12 to 16 mm above the ground.
                 Pelvis turns 7 degrees with the leg, shoulders 6 to 10 the other way, the free hip sinks 3 to 4. Arms swing 17 to 20 degrees each way; their middle is shifted until
                 the hands go as far behind the hip as in front of it. The head keeps only 18 percent of what the trunk does.
  talking        SOUND turns letters into 13 mouths, MOUTH says how each looks (jaw, funnel, pucker, wide, upper lip, lower lip, pressed, rolled in). A stressed vowel lasts 0.19 s, others
                 0.10 to 0.115, consonants 0.06, m b p f v 0.075; last word of a phrase a third longer; 0.55 s silence after a full stop, 0.28 after a comma. m b p always get one
                 picture with closed lips. Round lips begin two pictures early. Brows, lids and cheeks come 0.10 s before the stressed vowel, the hand rises 0.3 s before and falls on it.
  loose hair     a soft spring, about two swings a second at the root, slower towards the tip, never more than 25 degrees off.
  pictures       30 a second; the last is the same as the first.

THE FILE. From .glb to .glb the movements are written straight into a copy of the source: meshes, pictures, shapes and other movements stay byte for byte. Otherwise (or with
"write":"export") Blender's own exporter writes it; that may merge pictures. In Blender there is one NLA track per movement, with the same name on body and face.
THE REPORT names what is missing on the figure. It measures the sole's own points on every picture, and lets Blender play the track and compares.
Where the heel of a shoe hangs partly on the lower leg (some MakeHuman shoes) it moves a few mm more than the report says: the sole is measured as belonging to the foot.
NOT IN IT: turning on the spot, running, stairs, sitting; hands never touch anything; clothes are not simulated; the tongue stays still; a gesture is not checked against wide clothes.
Tried with Blender 5.1. Names of VRM faces and a jaw bone are known to the tables but were never tried.
"""
import bpy, json, math, re, sys, time, unicodedata, zlib
import numpy as np
from mathutils import Matrix, Quaternion, Vector as V

FPS = 30
TAU = math.tau
S, C = math.sin, math.cos
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
SIDES = (('Left', 1), ('Right', -1))
FINGERS = ('Index', 'Middle', 'Ring', 'Little')


# ------------------------------------------------------------------ small tools
def ss(a, b, x):                                  # 0 before a, 1 after b, soft in between
    t = max(0., min(1., (x - a) / (b - a))) if b > a else float(x >= b)
    return t * t * (3 - 2 * t)
def bump(t, c, w):                                # a soft hill of half width w round c
    d = abs(t - c) / w
    return 0. if d >= 1 else (1 - d * d) ** 2
def keys(t, ks):                                  # soft way through (time, value) points
    if t <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t <= b: return va + (vb - va) * ss(a, b, t)
    return ks[-1][1]
def flow(t, ks):                                  # the same without stopping at every point
    i = max(0, min(len(ks) - 2, sum(k[0] <= t for k in ks) - 1)); d = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(ks, ks[1:])]; m = [d[0]] + [2 * a * b / (a + b) if a * b > 0 else 0. for a, b in zip(d, d[1:])] + [d[-1]]
    h = ks[i + 1][0] - ks[i][0]; u = max(0., min(1., (t - ks[i][0]) / h)); return (1 + 2 * u) * (1 - u) ** 2 * ks[i][1] + u * (1 - u) ** 2 * h * m[i] + u * u * (3 - 2 * u) * ks[i + 1][1] + u * u * (u - 1) * h * m[i + 1]
def mix(a, b, k): return a + (b - a) * k
def rot(axis, deg): return Quaternion(axis, math.radians(deg))
def turn(x=0, y=0, z=0): return rot(Z, z) @ rot(Y, y) @ rot(X, x)      # x: nod forward, y: lean, left side down, z: turn to his left
def slerp(a, b, k): return a.slerp(b if a.dot(b) >= 0 else -b, k)
def between(a, b): return a.rotation_difference(b)
def about(axis, a, b):                            # signed angle (degrees) round axis from a to b
    axis = axis.normalized(); a = a - axis * a.dot(axis); b = b - axis * b.dot(axis)
    return math.degrees(math.atan2(axis.dot(a.cross(b)), a.dot(b))) if a.length > 1e-6 and b.length > 1e-6 else 0.
def under(raw, soft):                             # a smooth closed curve that lies on raw from below: whatever sticks out is pulled down hard, the rest only a little
    n = len(raw); D = np.eye(n) * -2 + np.roll(np.eye(n), 1, 0) + np.roll(np.eye(n), -1, 0); Q = soft * D.T @ D; w = np.ones(n); z = raw
    for _ in range(40): z = np.linalg.solve(np.diag(w) + Q, w * raw); w = np.where(z > raw, np.minimum(w * 2.5, 400.), np.maximum(w * .8, .6))
    return z - max(0., (z - raw).max())


# ------------------------------------------------------------------ whose bone is it
SKIP = {'ik', 'twist', 'roll', 'pole', 'target', 'corrective', 'helper', 'ctrl', 'end', 'nub', 'socket', 'attach', 'weapon', 'tweak', 'mch', 'aim', 'share'}
ROLE = {'UpperLeg': 'thigh upleg upperleg', 'LowerLeg': 'calf shin lowerleg knee', 'Foot': 'foot ankle', 'Toes': 'toes toe toebase ball',
        'Shoulder': 'shoulder clavicle collar', 'UpperArm': 'upperarm arm uparm', 'LowerArm': 'forearm lowerarm elbow lowarm', 'Hand': 'hand wrist', 'Eye': 'eye eyeball'}
ROLE = {w: r for r, ws in ROLE.items() for w in ws.split()}
SWING = ('hair', 'tail', 'braid', 'plait', 'bun', 'earring', 'fringe', 'bangs')
def words_of(name): return [w.lower() for w in re.findall(r'[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+', name.split(':')[-1])]
def find_bones(rig, own, notes):
    """-> {Godot humanoid name: bone name}, spine bones from the hips up, neck bones"""
    bones = rig.data.bones; got = {}; fingers = {}; legs = {}; depth = lambda b: len(b.parent_recursive)
    for b in sorted(bones, key=depth):
        w = words_of(b.name)
        if SKIP & set(w): continue
        side = 'Left' if {'l', 'left'} & set(w) else 'Right' if {'r', 'right'} & set(w) else ''
        t = ''.join(x for x in w if x.isalpha() and x not in ('l', 'r', 'left', 'right', 'j', 'bip', 'def', 'org', 'mixamorig', 'bone', 'jnt', 'cc', 'base') or x == 'base' and 'toe' in w)
        if side:
            f = re.match(r'(thumb|index|middle|ring|little|pinky)', t)
            if f:
                f = {'pinky': 'Little'}.get(f[1], f[1].title())
                if f == 'Thumb' or 'metacarpal' not in t: fingers.setdefault((side, f), []).append(b.name)
            elif t in ROLE: got.setdefault(side + ROLE[t], b.name)
            elif t == 'leg': legs[side] = b.name
        elif t in ('head', 'jaw'): got.setdefault(t.title(), b.name)
    for side, b in legs.items(): got.setdefault(side + ('LowerLeg' if side + 'UpperLeg' in got else 'UpperLeg'), b)
    for (side, f), bs in fingers.items():
        for part, b in zip(('Metacarpal', 'Proximal', 'Distal') if f == 'Thumb' else ('Proximal', 'Intermediate', 'Distal'), bs): got[side + f + part] = b
    got.update(own)
    need = ['Head'] + [s + p for s, _ in SIDES for p in ('UpperLeg', 'LowerLeg', 'Foot')]; miss = [n for n in need if n not in got]
    if miss: raise SystemExit('moves: no bone found for ' + ', '.join(miss) + '. Name them with "bones": {"' + miss[0] + '": "<bone>"}. This skeleton has: ' + ' '.join(b.name for b in bones))
    up = lambda n: [bones[got[n]]] + list(bones[got[n]].parent_recursive)
    if 'Hips' not in got: got['Hips'] = next(b for b in up('LeftUpperLeg') if b in up('RightUpperLeg') and b in up('Head')).name        # where the legs and the head meet
    line = []
    for b in up('Head')[1:]:
        if b.name == got['Hips']: break
        line.insert(0, b)
    neck = [b.name for b in line if 'neck' in b.name.lower()]; spine = [b.name for b in line if b.name not in neck]
    if not neck and len(spine) > 1 and 'LeftUpperArm' in got and bones[spine[-1]] not in up('LeftUpperArm'): neck = [spine.pop()]
    for what, ns in (('shoulder bones', ['LeftShoulder', 'RightShoulder']), ('arms', ['LeftUpperArm', 'LeftLowerArm', 'RightUpperArm', 'RightLowerArm']), ('hands', ['LeftHand', 'RightHand']), ('fingers', ['LeftIndexProximal', 'RightIndexProximal']), ('toe bones: the foot stays stiff when the heel lifts', ['LeftToes', 'RightToes'])):
        if any(n not in got for n in ns): notes.append('no ' + what)
    if not spine: notes.append('no spine bones')
    if not neck: notes.append('no neck bone')
    return got, spine, neck


# ------------------------------------------------------------------ the figure, measured
class Pose:
    """what a movement asks for in one picture"""
    def __init__(s): s.turns = {}; s.head = (0, 0, 0); s.follow = .25; s.arms = {}; s.feet = {}; s.knee = {}; s.hip = (0, 0); s.breath = 0.; s.face = {}; s.look = (0, 0); s.far = 0.; s.jaw = 0.
    def turn(s, bone, x=0, y=0, z=0): s.turns[bone] = turn(x, y, z) @ s.turns.get(bone, Quaternion())

class Body:
    def __init__(s, rig, meshes, opt):
        s.rig, s.meshes, s.notes = rig, meshes, []; mw = rig.matrix_world
        s.n, s.spine, s.neck = find_bones(rig, opt.get('bones', {}), s.notes); bones = s.bones = rig.data.bones; n = s.n
        a = (mw @ bones[n['LeftUpperLeg']].head_local) - (mw @ bones[n['RightUpperLeg']].head_local); s.yaw = -math.atan2(a.y, a.x); Rf = Matrix.Rotation(s.yaw, 3, 'Z')      # his left is +X, his front is -Y
        s.scale = mw.to_scale().x; T = {b.name: Rf @ (mw @ b.head_local) for b in bones}; mid = lambda p: (T[n['Left' + p]] + T[n['Right' + p]]) / 2
        s.org = V((mid('UpperLeg').x, mid('Foot').y, 0)); s.H = {k: v - s.org for k, v in T.items()}; s.Rf = Rf
        s.B = {b.name: (Rf @ mw.to_3x3().normalized() @ b.matrix_local.to_3x3()).to_quaternion() for b in bones}
        s.order = [b.name for b in sorted(bones, key=lambda b: len(b.parent_recursive))]; s.par = {b.name: b.parent.name if b.parent else None for b in bones}; s.role = {b: r for r, b in n.items()}
        s.leg = {sd: ((s.h(sd + 'LowerLeg') - s.h(sd + 'UpperLeg')).length, (s.h(sd + 'Foot') - s.h(sd + 'LowerLeg')).length) for sd, _ in SIDES}
        s.legs = sum(sum(v) for v in s.leg.values()) / 2; s.hipw = (s.h('LeftUpperLeg').x - s.h('RightUpperLeg').x) / 2
        s.arms = [sd for sd, _ in SIDES if sd + 'UpperArm' in n and sd + 'LowerArm' in n]
        s.skin(); s.measure_feet(); s.measure_shapes(opt.get('shapes', {})); s.measure_eyes(); s.give = float(opt.get('style', {}).get('arms', .02)); s.measure_arms()
        s.swing = [b for b in s.order if any(k in b.lower() for k in tuple(opt.get('swing', ())) + SWING) and s.role.get(b) is None and not SKIP & set(words_of(b))]
    def h(s, role): return s.H[s.n[role]]
    def fig(s, m, co): return (np.asarray(co, np.float64).reshape(-1, 3) @ np.array(m.matrix_world.to_3x3()).T + np.array(m.matrix_world.translation)) @ np.array(s.Rf).T - np.array(s.org)

    def skin(s):
        """all points of the figure at rest, with their share in: foot, toes and the arms"""
        carrier = {}
        for b in s.order:                          # every bone belongs to the nearest named one above it
            r = s.role.get(b); carrier[b] = r if r else carrier.get(s.par[b])
        cat = lambda r: None if r is None else 1 + ('Right' in r) if r.endswith('Toes') else 3 + ('Right' in r) if r.endswith('Foot') else 5 + ('Right' in r) if any(k in r for k in ('LowerArm', 'Hand', 'Thumb') + FINGERS) else 7 if 'Arm' in r else 0
        P, W = [], []
        for m in s.meshes:
            me = m.data; cats = [cat(carrier.get(g.name)) for g in m.vertex_groups]
            if not any(c for c in cats if c):
                if not any(k in str(carrier.get(g.name)) for g in m.vertex_groups for k in ('Hips', 'UpperLeg')): continue
            co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); w = np.zeros((len(me.vertices), 8))
            for i, v in enumerate(me.vertices):
                for g in v.groups:
                    c = cats[g.group] if g.group < len(cats) else None
                    if c is not None: w[i, c] += g.weight
            P.append(s.fig(m, co)); W.append(w)
        s.pts = np.concatenate(P) if P else np.zeros((0, 3)); s.wt = np.concatenate(W) if W else np.zeros((0, 8)); s.wt /= np.maximum(s.wt.sum(1), 1e-6)[:, None]

    def measure_feet(s):
        """soles: how high the ankle stands over the ground, and how the foot rolls over heel, ball and toes without sliding"""
        s.foot = {}
        for sd, sg in SIDES:
            k = (sg < 0) + 0; A = s.h(sd + 'Foot'); toes = sd + 'Toes' in s.n; own = s.wt[:, 1 + k] + s.wt[:, 3 + k]; sel = (own > .5) | (own > .1) & (s.pts[:, 2] < A.z) & (np.hypot(s.pts[:, 0] - A.x, s.pts[:, 1] - A.y) < .3 * s.legs); p = s.pts[sel]; w = s.wt[sel]; wt = w[:, 1 + k] / np.maximum(w[:, 1 + k] + w[:, 3 + k], 1e-6)
            if len(p) < 8: p = np.array([[A.x + x, A.y + y, 0] for x in (-.04, .04) for y in (.05, -.08, -.16)]); wt = np.array([0, 0, 1.] * 2) * toes; s.notes.append('no points on the ' + sd.lower() + ' foot: a sole at height 0 is assumed')
            q = p - np.array(A)
            d = (s.h(sd + 'Toes') - A) if toes else V(q[np.argmin(q[:, 1])]); d.z = 0; y0 = math.degrees(math.atan2(d.x, -d.y)); R = np.array(rot(Z, -y0).to_matrix())
            q = q @ R.T; J = R @ np.array(s.h(sd + 'Toes') - A) if toes else np.array([0, -.12, 0]); wt = wt if toes else wt * 0
            low = q[:, 2] < q[:, 2].min() + .06; q, wt = q[low], wt[low]; F = dict(pts=q, wt=wt, J=J, yaw=y0, high=-q[:, 2].min(), toes=toes, inner=-(q[:, 0] * sg).min(), long=float(np.ptp(q[:, 1])))
            F['cap'] = 40. if toes else 0.; s.foot[sd] = F; tab = {0: (0., 0.)}
            for way in (1, -1):                    # roll in steps of one degree round whatever point is lowest
                y = 0.; a = s.shape_foot(F, 0, 0)
                for g in range(1, 81 if way > 0 else 41):
                    b = s.shape_foot(F, way * g, min(g, F['cap']) if way > 0 else 0); i = np.argmin(b[:, 2]); y += a[i, 1] - b[i, 1]; tab[way * g] = (y, -b[:, 2].min() - F['high']); a = b
            F['roll'] = np.array([tab[g] for g in range(-40, 81)])
        s.high = (s.foot['Left']['high'] + s.foot['Right']['high']) / 2; s.sole = s.high - (s.h('LeftFoot').z + s.h('RightFoot').z) / 2      # above 0: shoes reach below the ground of the file
    def shape_foot(s, F, pitch, bend):             # points of the foot round the ankle
        def r(q, d): c, i = C(math.radians(d)), S(math.radians(d)); return np.stack([q[:, 0], q[:, 1] * c - q[:, 2] * i, q[:, 1] * i + q[:, 2] * c], 1)
        a = r(F['pts'], pitch)
        if not bend or not F['toes']: return a
        J = F['J'][None]; return a * (1 - F['wt'][:, None]) + (r(J, pitch) + r(F['pts'] - J, pitch - bend)) * F['wt'][:, None]
    def ankle(s, sd, x, y, yaw=0., pitch=0.):      # foot on the ground: flat it would stand at x, y; pitch > 0 lifts the heel, < 0 the toes
        F = s.foot[sd]; g = min(79.99, max(-40, pitch)) + 40; i = int(g); o = F['roll'][i] * (1 - g + i) + F['roll'][i + 1] * (g - i)
        return V((x, y, F['high'])) + rot(Z, yaw) @ V((0, o[0], o[1])), yaw, pitch, max(0., min(pitch, F['cap']))

    def measure_arms(s):
        """how the arms and hands leave the maker, where they hang free of hips and clothes"""
        s.arm = {}; body = s.pts[(s.wt[:, 5:].sum(1) < .2)] if len(s.pts) else s.pts
        for sd in s.arms:
            sg = 1 if sd == 'Left' else -1; h = lambda r: s.h(sd + r); a = dict(u=(h('LowerArm') - h('UpperArm')).normalized(), lu=(h('LowerArm') - h('UpperArm')).length); has = lambda r: sd + r in s.n
            a['f'] = (h('Hand') - h('LowerArm')).normalized() if has('Hand') else a['u']; a['lf'] = (h('Hand') - h('LowerArm')).length if has('Hand') else a['lu'] * .9
            a['down'] = math.degrees(a['u'].angle(V((0, 0, -1)))); a['d'] = a['f']; a['n'] = V((0, 0, -1)); a['fingers'] = has('IndexProximal') and has('LittleProximal') and has('MiddleProximal')
            if a['fingers']:
                a['d'] = d = (h('MiddleProximal') - h('Hand')).normalized(); ac = h('IndexProximal') - h('LittleProximal'); a['up'] = (ac - d * ac.dot(d)).normalized(); a['n'] = d.cross(ac).normalized() * sg      # out of the palm
            else: a['n'] = (a['n'] - a['d'] * a['n'].dot(a['d'])).normalized() if a['down'] > 60 else V((-sg, 0, 0))
            a['drop'] = max(0, min(6, (a['down'] - 10) * .07)); s.arm[sd] = a
            k = 5 + (sg < 0); own = s.pts[s.wt[:, k] > .7] if len(s.pts) else s.pts; root = h('UpperArm'); fo = np.array(h('LowerArm')); ax = np.array(a['f']); rad = .045; thick = .03
            if len(own) > 20:
                q = own - fo; t = q @ ax; r = np.linalg.norm(q - t[:, None] * ax, axis=1); m = (t > .2 * a['lf']) & (t < .95 * a['lf']); rad = float(np.percentile(r[m], 90)) if m.any() else rad
                q = own - np.array(h('Hand') if has('Hand') else h('LowerArm')); t = q @ np.array(a['d']); m = (t > .03) & (t < .12); thick = float(np.percentile(np.abs(q[m] @ np.array(a['n'])), 90)) if m.any() else thick
            a['rad'], a['thick'] = rad, thick; a['out'], a['hin'] = 22., 0.
            for out in np.arange(5, 24, .5):       # smallest angle at which forearm and hand stay clear
                hin = min(6., out * .6); tu, tf = s.hang(sg, out, 3, hin), s.hang(sg, out - hin, 15, 0); E = root + tu * a['lu']; ok = True
                for t in (.35, .7, 1., 1.25, 1.55):
                    p = E + tf * a['lf'] * t; near = body[(np.abs(body[:, 2] - p.z) < .03) & (np.abs(body[:, 1] - p.y) < .08) & (body[:, 0] * sg > 0)] if len(body) else body
                    if len(near) and p.x * sg - (rad if t <= 1 else thick) < np.percentile(near[:, 0] * sg, 95) - s.give: ok = False; break
                if ok: a['out'], a['hin'] = float(out), hin; break
    @staticmethod
    def hang(sg, out, fwd, hin=0): o, f = math.radians(out), math.radians(fwd); return V((sg * S(o), -S(f) * C(o), -C(o) * C(f))).normalized()

    # ---- face
    def measure_shapes(s, own):
        """which shape of which mesh does what: Apple's 52 names in any spelling, MakeHuman's units, VRM's and Oculus' mouths"""
        s.own = own; s.keyed = [m for m in s.meshes if m.data.shape_keys and len(m.data.shape_keys.key_blocks) > 1]; s.shape = {m.name: match([k.name for k in m.data.shape_keys.key_blocks[1:]], own) for m in s.keyed}
        s.can = set().union(*[set(v) for v in s.shape.values()]) if s.shape else set(); s.byvis = 'jawOpen' not in s.can and any(k.startswith('viseme_') for k in s.can)
        if not s.can: s.notes.append('no face shapes known to me: mouth, lids and brows stay still' + (' (a jaw bone opens the mouth)' if 'Jaw' in s.n else ''))
        else:
            for what, ns in (('mouth', ['jawOpen', 'viseme_aa']), ('lids', ['eyeBlinkLeft']), ('brows', ['browInnerUp', 'browDownLeft', 'browOuterUpLeft'])):
                if not s.can & set(ns): s.notes.append('no shapes for the ' + what)
    def moved(s, key):                             # points that a shape moves: (mesh, before, after)
        best = None
        for m in s.keyed:
            for name, _ in s.shape[m.name].get(key, [])[:1]:
                kb = m.data.shape_keys.key_blocks; a = np.empty(len(m.data.vertices) * 3); b = a.copy(); kb[0].data.foreach_get('co', a); kb[name].data.foreach_get('co', b); a, b = s.fig(m, a), s.fig(m, b); d = np.linalg.norm(b - a, axis=1)
                if d.max() < 1e-5: continue
                i = d > .35 * d.max(); nm = ' '.join([m.name, m.data.name] + [x.name for x in m.data.materials if x]).lower(); ball = bool(re.search('eye|cornea|iris|sclera', nm)) and not re.search('brow|lash|light|lid|teeth|skin|body', nm); sc = (ball, d.max())
                if best is None or sc > best[0]: best = (sc, m, a[i], b[i])
        return best
    def measure_eyes(s):
        s.eye = {}; s.look = {}; H = s.h('Head'); s.eyebones = 'LeftEye' in s.n and 'RightEye' in s.n; s.eyeshapes = {'eyeLookOutLeft', 'eyeLookUpLeft', 'eyeLookInLeft'} <= s.can
        top = max((s.fig(m, [v for c in m.bound_box for v in c])[:, 2].max() for m in s.meshes), default=H.z + .24); s.headsize = max(.12, min(.4, top - H.z))
        for sd, sg in SIDES:
            c = s.h(sd + 'Eye').copy() if s.eyebones else None
            for way in ('Out', 'In', 'Up', 'Down'):
                b = s.moved(f'eyeLook{way}{sd}')
                if not b: continue
                p, q = b[2], b[3]; U, _, Vt = np.linalg.svd((p - p.mean(0)).T @ (q - q.mean(0))); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T; s.look[way + sd] = max(6., math.degrees(math.acos(max(-1, min(1, (np.trace(R) - 1) / 2)))))
                if c is None and b[0][0]: allp = np.empty(len(b[1].data.vertices) * 3); b[1].data.vertices.foreach_get('co', allp); allp = s.fig(b[1], allp); allp = allp[allp[:, 0] * sg > 0]; c = V((allp.min(0) + allp.max(0)) / 2) if len(allp) and np.ptp(allp[:, 0]) < .05 else V((p.min(0) + p.max(0)) / 2) + V((0, .01, 0))
            if c is None:
                b = s.moved('eyeBlink' + sd); c = V((b[2].min(0) + b[2].max(0)) / 2) + V((0, .012, 0)) if b else H + V((sg * .032, -.085, .085)) * (s.headsize / .21)
            s.eye[sd] = c
        s.eyes = 'bones' if s.eyebones else 'shapes' if s.eyeshapes else None
        if not s.eyes: s.notes.append('eyes cannot turn (no eye bones, no look shapes): the head does all the looking')

    # ---- from a wish to turned bones
    def reach(s, p):
        """the highest hips at which every leg still has the knee angle that the movement asks for; never guessed"""
        W = p.turns.get('Hips', Quaternion()); H = s.h('Hips'); best = 9.
        for sd, _ in SIDES:
            if p.knee.get(sd, 179) is None: continue   # a leg in the air: its foot is fitted to the hips, not the hips to it
            a, b = s.leg[sd]; k = math.radians(p.knee.get(sd, 179)); L2 = a * a + b * b - 2 * a * b * C(k); j = H + V((*p.hip, 0)) + W @ (s.h(sd + 'UpperLeg') - H); A = p.feet[sd][0]
            best = min(best, A.z + math.sqrt(max(1e-4, L2 - (j.x - A.x) ** 2 - (j.y - A.y) ** 2)) - j.z)
        return best
    def solve(s, p, hz, aim):
        """-> turn of every bone against its rest (figure axes) as W, places as P; report values in s.last"""
        W, P, face = {}, {}, dict(p.face); absolute = {}; I = Quaternion(); hips = s.n['Hips']; last = s.last = {}; top = s.spine[-1] if s.spine else hips
        share = {}
        for c, at in (('Spine', 0.), ('Chest', .5), ('UpperChest', 1.)):          # three wishes spread over as many spine bones as there are
            b = s.spine[int(round(at * (len(s.spine) - 1)))] if s.spine else hips; share.setdefault(b, []).append(c)
        for b in s.order:
            pa = s.par[b]; r = s.role.get(b); Wp = W[pa] if pa else I; sd = 'Left' if r and r.startswith('Left') else 'Right'; part = r[len(sd):] if r and r.startswith(sd) else r
            P[b] = (P[pa] + Wp @ (s.H[b] - s.H[pa]) * (1 + p.breath if pa == top else 1) if pa else s.H[b].copy())
            if b == hips: P[b] = s.H[b] + V((p.hip[0], p.hip[1], hz))
            if b in absolute: W[b] = absolute[b]; continue
            q = p.turns.get(r, I) if r else I
            for c in share.get(b, ()): q = p.turns.get(c, I) @ q
            W[b] = Wp @ q
            if b == top:                           # the head is steered against the ground, so it stays quiet over a moving trunk
                Rh = turn(*p.head) @ slerp(I, W[b], p.follow); Wt = W[b]
                for i, k in enumerate(s.neck): absolute[k] = slerp(W[b], Rh, .5 * (i + 1) / len(s.neck))
                absolute[s.n['Head']] = Rh; e = Wt.to_euler('XYZ'); s.Wa = slerp(rot(Z, math.degrees(e.z)), Wt, .5)                     # arms hang half from the chest, half from gravity
            if part == 'UpperArm' and sd in p.arms: s.solve_arm(sd, p.arms[sd], absolute); W[b] = absolute[b]
            if part == 'UpperLeg':
                A, yaw, pitch, bend = p.feet[sd]; F = s.foot[sd]; y0 = F['yaw']; a, l = s.leg[sd]; T = A - P[b]; d = min(T.length, (a + l) * .99995); last['short' + sd] = T.length - d; T.normalize(); fw = rot(Z, yaw * .8) @ V((0, -1, 0)); fo = (fw - T * fw.dot(T)).normalized()
                c = (a * a + d * d - l * l) / (2 * a * d); K = P[b] + T * (a * c) + fo * (a * math.sqrt(max(0, 1 - c * c))); E = P[b] + T * d; last['knee' + sd] = math.degrees(math.acos(max(-1, min(1, (a * a + l * l - d * d) / (2 * a * l)))))
                def fr(v, f): z = v.normalized(); y = (f - z * f.dot(z)).normalized(); return Matrix((y.cross(z), y, z)).transposed().to_quaternion()
                f0 = rot(Z, y0 * .6) @ V((0, -1, 0)); k, f = s.n[sd + 'LowerLeg'], s.n[sd + 'Foot']; W[b] = fr(K - P[b], fo) @ fr(s.H[k] - s.H[b], f0).inverted(); absolute[k] = fr(E - K, fo) @ fr(s.H[f] - s.H[k], f0).inverted()
                absolute[f] = rot(Z, yaw) @ rot(X, pitch) @ rot(Z, -y0)
                if F['toes']: absolute[s.n[sd + 'Toes']] = rot(Z, yaw) @ rot(X, pitch - bend) @ rot(Z, -y0)
            if part == 'Jaw' and 'jawOpen' not in s.can: W[b] = Wp @ rot(X, 20 * p.jaw)
        Wh, Ph = W[s.n['Head']], P[s.n['Head']]; target = V((aim.x, aim.y - 8 * p.far, aim.z))
        for sd, sg in SIDES:                       # each eye turns to its goal by itself; the head may move under it
            e = Ph + Wh @ (s.eye[sd] - s.h('Head')); d = target - e; g = rot(Z, p.look[0]) @ d; g = g.normalized(); g = (g + V((0, 0, math.tan(math.radians(p.look[1]))))).normalized(); d = Wh.inverted() @ g
            yaw = max(-38, min(38, math.degrees(math.atan2(d.x, -d.y)))); up = max(-30, min(28, math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))))
            if s.eyebones: b = s.n[sd + 'Eye']; W[b] = Wh @ rot(Z, yaw) @ rot(X, -up)
            if s.eyeshapes:
                o, i = ('Out', 'In') if sg > 0 else ('In', 'Out'); lk = lambda w, v: face.__setitem__(f'eyeLook{w}{sd}', max(0., min(1., v / s.look.get(w + sd, 28))))
                if not s.eyebones: lk(o, yaw); lk(i, -yaw)
                lk('Up', up); lk('Down', -up)
            last['gaze' + sd] = (yaw, up)
            if up < -4: face['eyeBlink' + sd] = min(1., face.get('eyeBlink' + sd, 0) + (-up - 4) * .006)            # lids go down with the eyes
        return W, P, face
    def solve_arm(s, sd, w, out):
        a = s.arm[sd]; sg = 1 if sd == 'Left' else -1; tu, tf, palm = w['u'].normalized(), w['f'].normalized(), w['palm'].normalized(); Q = between(a['u'], tu); Qf = between(Q @ a['f'], tf) @ Q; Qh = between(Qf @ a['d'], tf) @ Qf
        tw = about(tf, Qh @ a['n'], palm); out[s.n[sd + 'UpperArm']] = s.Wa @ rot(tu, tw * .2) @ Q; out[s.n[sd + 'LowerArm']] = s.Wa @ rot(tf, tw * .62) @ Qf
        if sd + 'Hand' in s.n: pn = rot(tf, tw) @ Qh @ a['n']; out[s.n[sd + 'Hand']] = s.Wa @ rot(tf.cross(pn), w['flex']) @ rot(tf, tw) @ Qh
        s.palm_twist = tw
    def fingers(s, p, sd, curl=1., fan=1., thumb=1.):
        """fingers bend towards the palm, seen from how they already bend at rest"""
        a = s.arm.get(sd)
        if not a or not a['fingers']: return
        d, n = a['d'], a['n']; curl = curl if hasattr(curl, '__len__') else (curl,) * 4
        for f, c, k, rest in zip(FINGERS, curl, (.75, .95, 1.05, 1.15), (2.5, 0, -1.5, -4)):
            ns = [sd + f + x for x in ('Proximal', 'Intermediate', 'Distal')]
            if any(x not in s.n for x in ns): continue
            v1 = (s.h(ns[1]) - s.h(ns[0])).normalized(); v2 = (s.h(ns[2]) - s.h(ns[1])).normalized(); off = about(n, d, v1); v1f = rot(n, -off) @ v1; ax = d.cross(n).normalized(); e1 = about(ax, d, v1f); ax1 = rot(n, off) @ ax; e2 = about(ax1, v1, v2)
            fan0 = rest * (1 if about(n, d, a['up']) > 0 else -1); p.turns[ns[0]] = rot(ax, 25 * c * k - e1) @ rot(n, (fan0 * fan) - off * (1 - .3 * fan)); p.turns[ns[1]] = rot(ax1, 30 * c * k - e2); p.turns[ns[2]] = rot(ax1, 19 * c * k - e2)
        t = [sd + 'Thumb' + x for x in ('Metacarpal', 'Proximal', 'Distal')]
        if all(x in s.n for x in t):
            v = (s.h(t[2]) - s.h(t[0])).normalized(); goal = (d * .86 + a['up'] * .42 + n * (.24 + .12 * thumb)).normalized(); p.turns[t[0]] = slerp(Quaternion(), between(v, goal), .55); ax = (s.h(t[2]) - s.h(t[1])).cross(n * .6 - a['up'] * .8).normalized(); p.turns[t[1]] = rot(ax, 6 * thumb); p.turns[t[2]] = rot(ax, 13 * thumb)

    def swing_hair(s, sol):
        """loose bones (hair, tail, braid) follow their parent like a soft spring; round after round for four seconds, so that the loop closes"""
        n = len(sol) - 1
        for b in s.swing:
            pa = s.par[b]
            if not pa: continue
            kid = next((k for k in s.order if s.par[k] == b), None); arm = s.H[kid] - s.H[b] if kid else (s.H[b] - s.H[pa]) if pa in s.swing else V((0, .03, -.12))
            if arm.length < .01: arm = V((0, .03, -.12))
            deep = sum(k in s.swing for k in (x.name for x in s.bones[b].parent_recursive)); w = TAU * max(1.1, 2.0 - .25 * deep); vel = V((0, 0, 0)); track = []; rounds = math.ceil(4 * FPS / n) + 1; size = arm.length
            at = lambda i: (sol[i % n][1][b], sol[i % n][0][pa] @ arm); x = at(0)[0] + at(0)[1]
            for i in range(rounds * n):
                (p0, a0), (p1, a1) = at(i), at(i + 1); q = between(a0, x - p0); ang = math.degrees(a0.angle(x - p0)); track.append(slerp(Quaternion(), q, min(1, 25 / max(ang, 1e-3))) @ sol[i % n][0][pa])
                for k in range(1, 7):
                    pv, goal = p0.lerp(p1, k / 6), a0.lerp(a1, k / 6).normalized() * size; vel += ((pv + goal - x) * w * w - vel * 2 * .42 * w) / (6 * FPS); y = pv + (x + vel / (6 * FPS) - pv).normalized() * size; vel = (y - x) * (6 * FPS); x = y
            track = track[-n:]
            for i in range(n + 1): W, P, f = sol[i]; W[b] = track[i % n]
            for i in range(n + 1):
                W, P, f = sol[i]
                for k in s.order:                  # children move along
                    if k != b and b in [x.name for x in s.bones[k].parent_recursive]: pk = s.par[k]; P[k] = P[pk] + W[pk] @ (s.H[k] - s.H[pk]); W[k] = W[pk]


# ------------------------------------------------------------------ names of face shapes
LR = lambda *a: [x + y for x in a for y in ('Left', 'Right')]
ARKIT = LR('browDown', 'browOuterUp', 'cheekSquint', 'eyeBlink', 'eyeLookDown', 'eyeLookIn', 'eyeLookOut', 'eyeLookUp', 'eyeSquint', 'eyeWide', 'mouthDimple', 'mouthFrown', 'mouthLowerDown', 'mouthPress', 'mouthSmile', 'mouthStretch', 'mouthUpperUp', 'noseSneer', 'jaw', 'mouth') + ['browInnerUp', 'cheekPuff', 'jawForward', 'jawOpen', 'mouthClose', 'mouthFunnel', 'mouthPucker', 'mouthRollLower', 'mouthRollUpper', 'mouthShrugLower', 'mouthShrugUpper', 'tongueOut']
ALIAS = {'jawOpen': [('mouth-open', 1.)], 'mouthPucker': [('mouth-pursing', .5), ('mouth-protusion', .6)], 'mouthFunnel': [('mouth-eversion', .5)], 'browInnerUp': [('eyebrows-left-inner-up', 1.), ('eyebrows-right-inner-up', 1.)]}
for _s in ('Left', 'Right'):
    _l = _s.lower(); ALIAS.update({'eyeBlink' + _s: [(f'eye-{_l}-closure', 1.), ('blink' + _s, 1.), (f'Fcl_EYE_Close_{_s[0]}', 1.)], 'eyeWide' + _s: [(f'eye-{_l}-opened-up', 1.)], 'eyeSquint' + _s: [(f'eye-{_l}-slit', .6)], 'browDown' + _s: [(f'eyebrows-{_l}-down', 1.)], 'browOuterUp' + _s: [(f'eyebrows-{_l}-extern-up', 1.)],
                                 'mouthSmile' + _s: [('mouth-corner-puller', .5)], 'mouthPress' + _s: [('mouth-compression', .5)], 'mouthStretch' + _s: [('mouth-retraction', .4)], 'mouthUpperUp' + _s: [('mouth-elevation', .4)], 'mouthLowerDown' + _s: [('mouth-depression', .4)], 'noseSneer' + _s: [(f'nose-{_l}-elevation', .8)]})
VISEME = {'PP': ['viseme_PP'], 'FF': ['viseme_FF'], 'TH': ['viseme_TH'], 'DD': ['viseme_DD', 'viseme_nn'], 'KK': ['viseme_kk'], 'CH': ['viseme_CH'], 'SS': ['viseme_SS'], 'RR': ['viseme_RR'], 'aa': ['viseme_aa', 'aa', 'Fcl_MTH_A', 'A'], 'E': ['viseme_E', 'ee', 'Fcl_MTH_E', 'E'], 'I': ['viseme_I', 'viseme_ih', 'ih', 'Fcl_MTH_I', 'I'], 'O': ['viseme_O', 'viseme_oh', 'oh', 'Fcl_MTH_O', 'O'], 'U': ['viseme_U', 'viseme_ou', 'ou', 'Fcl_MTH_U', 'U']}


ALL_ON = 'the file had every face shape switched on at rest (a slip of an exporter): switched off'
def all_on(w): return len(w) > 4 and sum(x > .99 for x in w) > .8 * len(w)
def match(names, own):
    """{Apple's name: [(shape of this mesh, share)]}"""
    plain = lambda x: re.sub(r'[^a-z0-9]', '', re.split(r'[.:]|__', x)[-1].lower()); have = {plain(k): k for k in names}; mp = {}
    for k in ARKIT:
        p = plain(k); short = p[:-4] + 'l' if p.endswith('left') else p[:-5] + 'r' if p.endswith('right') else p; hit = next((have[q] for q in (p, short) if q in have), None)
        if hit and k not in own: mp[k] = [(hit, 1.)]
        else:
            hits = [(have[plain(a)], f) for a, f in ([(own[k], 1.)] if k in own else ALIAS.get(k, [])) if plain(a) in have]
            if hits: mp[k] = hits
    for k, al in VISEME.items():
        hit = next((have[plain(a)] for a in al if plain(a) in have), None)
        if hit: mp['viseme_' + k] = [(hit, 1.)]
    return mp


# ------------------------------------------------------------------ speech
#          jaw  funnel pucker wide  upper lower press roll
MOUTH = {'-': (.00, .00, .00, .00, .00, .00, .00, .00),
         'PP': (.00, .00, .00, .00, .00, .00, .34, .24), 'FF': (.05, .00, .00, .08, .30, .00, .00, .62), 'TH': (.11, .00, .00, .10, .10, .16, .00, .00), 'DD': (.09, .00, .00, .12, .08, .16, .00, .00), 'KK': (.13, .00, .00, .08, .08, .14, .00, .00),
         'CH': (.06, .46, .30, .00, .10, .10, .00, .00), 'SS': (.03, .00, .00, .30, .10, .20, .00, .00), 'RR': (.09, .24, .26, .00, .04, .08, .00, .00),
         'aa': (.36, .00, .00, .08, .17, .32, .00, .00), 'E': (.22, .00, .00, .28, .15, .24, .00, .00), 'I': (.11, .00, .00, .42, .13, .19, .00, .00), 'O': (.25, .42, .38, .00, .00, .08, .00, .00), 'U': (.10, .32, .82, .00, .00, .05, .00, .00)}
VOWEL = {'aa', 'E', 'I', 'O', 'U'}
SOUND = [('tsch', 'CH'), ('sch', 'CH'), ('tch', 'CH'), ('igh', 'aa I'), ('eau', 'O'), ('sh', 'CH'), ('ch', 'CH'), ('th', 'TH'), ('ph', 'FF'), ('wh', 'U'), ('qu', 'KK U'), ('ck', 'KK'), ('ng', 'KK'), ('gh', ''), ('oo', 'U'), ('ou', 'aa U'), ('ow', 'O U'), ('oa', 'O'), ('oi', 'O I'), ('oy', 'O I'), ('ee', 'I'), ('ea', 'I'),
         ('ie', 'I'), ('ei', 'E I'), ('ai', 'E I'), ('ay', 'E I'), ('ey', 'E I'), ('au', 'O'), ('aw', 'O'), ('ew', 'U'), ('ue', 'U'), ('eu', 'O I'), ('a', 'aa'), ('e', 'E'), ('i', 'I'), ('o', 'O'), ('u', 'U'), ('y', 'I'), ('w', 'U'), ('m', 'PP'), ('b', 'PP'), ('p', 'PP'), ('f', 'FF'), ('v', 'FF'), ('s', 'SS'), ('z', 'SS'), ('x', 'KK SS'), ('c', 'KK'), ('k', 'KK'), ('g', 'KK'), ('q', 'KK'), ('h', ''),
         ('j', 'CH'), ('r', 'RR'), ('t', 'DD'), ('d', 'DD'), ('n', 'DD'), ('l', 'DD')]
ENGLISH = {'you': 'I U', 'your': 'I O RR', 'the': 'TH E', 'to': 'DD U', 'do': 'DD U', 'two': 'DD U', 'who': 'U', 'i': 'aa I', 'my': 'PP aa I', 'by': 'PP aa I', 'why': 'U aa I', 'one': 'U aa DD', 'once': 'U aa DD SS', 'come': 'KK aa PP', 'some': 'SS aa PP', 'have': 'aa FF', 'are': 'aa RR', 'was': 'U O SS', 'said': 'SS E DD', 'would': 'U U DD', 'could': 'KK U DD', 'should': 'CH U DD', 'there': 'TH E RR', 'where': 'U E RR',
           'they': 'TH E I', 'what': 'U O DD', 'of': 'O FF', 'people': 'PP I PP DD', 'know': 'DD O U', 'now': 'DD aa U', 'how': 'aa U', 'down': 'DD aa U DD', 'love': 'DD aa FF', 'gone': 'KK O DD', 'give': 'KK I FF', 'live': 'DD I FF', 'through': 'TH RR U', 'enough': 'I DD aa FF', 'eye': 'aa I', 'eyes': 'aa I SS', 'were': 'U E RR', 'no': 'DD O U', 'go': 'KK O U', 'so': 'SS O U', 'me': 'PP I', 'we': 'U I', 'he': 'I', 'she': 'CH I', 'be': 'PP I'}
WEAK = set('a an the and or but if of to in on at for from with by as is are was were be been am do does did have has had will would could should can may might must that this these those there here then than so not no yes i you he she it we they me him her us them my your his its our their what who when where how why just very too some any all'.split())
def sounds(word, lang):
    w = word.lower(); out = []
    if lang == 'en':
        if w in ENGLISH: return ENGLISH[w].split()
        w = re.sub(r'^kn', 'n', re.sub(r'^wr', 'r', re.sub(r'mb$', 'm', w))); vowels = len(re.findall('[aeiouy]+', w)); m = re.search(r'([aiou])([bcdfgklmnprstvz])e(s|d)?$', w)
        if m and vowels > 1: w = w[:m.start()] + {'a': 'ay', 'i': 'igh', 'o': 'ow', 'u': 'oo'}[m[1]] + m[2] + (m[3] or '')
        elif vowels > 1: w = re.sub(r'([^aeiouytd])ed$', r'\1d', re.sub(r'([^aeiouy])e$', r'\1', w))
    t = ''
    for ch in w.replace('ß', 's').replace('ä', 'e').replace('ö', 'o').replace('ü', 'u'):
        b = unicodedata.normalize('NFD', ch)[0]
        if not b.isascii() and b.isalpha():       # other scripts: the sound is in the letter's name ("HIRAGANA LETTER KA")
            nm = unicodedata.name(b, 'X A').split()[-1].lower(); b = nm if nm.isalpha() and len(nm) < 6 else 'aeo'[ord(ch) % 3]; b = b[1:] if re.fullmatch('e[flmnrs]', b) else b[:-1] if 'CYRILLIC' in unicodedata.name(ch, '') and re.fullmatch('[^aeiouy]+[ae]', b) else b
        t += b
    while t:
        hit = next(((k, v) for k, v in SOUND if t.startswith(k)), None); k, v = hit or (t[0], ''); t = t[len(k):]
        for x in v.split():
            if not out or out[-1] != x: out.append(x)
    return out
MOODS = {  # smile, frown, brows: inner up / down, narrow eyes, resting lids | speed of speech, size of mouth, nods, tilt, hand | head down, lean forward (degrees)
    'calm':   dict(smile=.07, frown=0, inner=.03, down=.05, narrow=.10, lids=.09, speed=1., open=1., nod=1., tilt=1., hand=.85, head=0, lean=1.5),
    'warm':   dict(smile=.32, frown=0, inner=.08, down=0, narrow=.13, lids=.08, speed=.96, open=1., nod=1., tilt=1.7, hand=1., head=0, lean=2.),
    'urgent': dict(smile=0, frown=.05, inner=.05, down=.34, narrow=.22, lids=.03, speed=1.2, open=1.2, nod=1.5, tilt=.6, hand=1.25, head=1, lean=4.),
    'sad':    dict(smile=0, frown=.32, inner=.50, down=.05, narrow=.08, lids=.24, speed=.8, open=.8, nod=.6, tilt=1.3, hand=.5, head=6, lean=0.)}
def mood_of(B, m):
    if isinstance(m, dict): return {**MOODS[m.get('like', 'calm')], **m}
    if m not in MOODS: B.notes.append(f'mood "{m}" is not in my table ({", ".join(MOODS)}): calm taken; your own numbers work too: "mood": {{"like": "calm", "smile": 0.2}}'); m = 'calm'
    return MOODS[m]
def read_text(text, o, mood):
    """-> sounds [(time, name, strength)], stresses [(time, strength, word)], pauses [(from, to)], end of speech"""
    lang = o.get('lang', 'en'); sp = 1 / (mood['speed'] * o.get('tempo', 1.)); t = o.get('start', .5); ev = [(0., '-', 1.), (t - .06, '-', 1.)]; stress, pause = [], []; phrases = re.findall(r'[^.!?…,;:—–\n。、！？]+[.!?…,;:—–\n。、！？]*', text) or [text]
    for ph in phrases:
        ws = re.findall(r"\*?[^\W_]+(?:['’][^\W_]+)*\*?", ph); star = [w for w in ws if '*' in w]; clean = [re.sub(r"[^\w]", '', w) for w in ws]
        if not ws: continue
        longest = max(range(len(ws)), key=lambda i: (len(clean[i]) * (1 if lang != 'en' or clean[i].lower() not in WEAK else .3), i)); last_t = -9
        for i, w in enumerate(clean):
            hit = '*' in ws[i] if star else i == longest or len(w) >= 6 and w.lower() not in WEAK; sn = sounds(w, lang); sn = sn or ['E']; glide = len(sn) > 1 and sn[0] in ('I', 'U') and sn[1] in VOWEL; vs = [k for k, x in enumerate(sn) if x in VOWEL and not (glide and k == 0)]; main = vs[0] if vs else 0; end = i == len(ws) - 1
            for k, x in enumerate(sn):
                v = k in vs; strong = hit and k == main; d = (.19 if strong else .115 if k == main or k + 1 == len(sn) else .10) if v else .075 if x in ('PP', 'FF') else .06
                d *= sp * (1.35 if end and v else 1.); c = t + d * .5; ev.append((round(c * FPS) / FPS if x in ('PP', 'FF') else c, x, (1.18 if strong else 1. if hit else .84) if v else 1.)); t += d
                if strong and c - last_t > .55: stress.append((c, 1.25 if star else 1. if len(w) > 3 else .75, w.lower())); last_t = c
        gap = .55 if re.search(r'[.!?…\n。！？]', ph) else .28; ev.append((t + .10, '-', 1.)); pause.append((t, t + gap * sp)); ev.append((t + max(.12, gap * sp - .06), '-', 1.)); t += gap * sp
    return ev, stress, pause, pause[-1][0]
def mouth_track(ev, n, L):
    """mouth numbers for every picture; lips really touch on m b p, rounding starts early and ends late"""
    ts = [e[0] for e in ev]; out = np.zeros((n, 8)); shut = np.zeros(n); vis = []
    for i in range(n):
        t = i / FPS; k = max(0, min(len(ev) - 2, int(np.searchsorted(ts, t, 'right')) - 1)); a, b = ev[k], ev[k + 1]; u = ss(a[0], b[0], t) if b[0] > a[0] else 1.
        out[i] = np.array(MOUTH[a[1]]) * a[2] * (1 - u) + np.array(MOUTH[b[1]]) * b[2] * u; vis.append({a[1]: 1 - u, b[1]: u} if a[1] != b[1] else {a[1]: 1.}); shut[i] = max([bump(t, e[0], .075) for e in ev if e[1] == 'PP' and abs(e[0] - t) < .08] + [0])
    for c in (1, 2): out[:, c] = np.max([np.pad(out[:, c], 2, 'edge')[k:k + n] for k in range(5)], 0)
    rnd = np.minimum(1, out[:, 2] / .5)
    for c, k in ((3, .9), (4, .8), (5, .5)): out[:, c] *= 1 - k * rnd
    def soft(x, sd): g = np.exp(-.5 * (np.arange(-4, 5) / sd) ** 2); return np.convolve(np.pad(x, 4, 'edge'), g / g.sum(), 'valid')
    for c, sd in ((0, .6), (1, .9), (2, .9), (3, .9), (4, .6), (5, .6)): out[:, c] = soft(out[:, c], sd)
    for c in (0, 4, 5): out[:, c] *= 1 - shut
    for c in (1, 2, 3): out[:, c] *= 1 - .45 * shut
    return out, vis


# ------------------------------------------------------------------ what the movements share
def glance(t, L, looks, slow):
    """looks [(time, yaw, pitch)]: the eyes jump in 0.07 s, the head follows 0.09 s later and slowly. -> eyes, head"""
    e = list(looks[-1][1:]); h = list(looks[-1][1:])
    for a, x, y in looks:
        k = ss(a, a + .07, t); q = ss(a + .09, a + .09 + slow, t); e = [mix(e[0], x, k), mix(e[1], y, k)]; h = [mix(h[0], x, q), mix(h[1], y, q)]
    return e, h
def lids(p, t, L, times, m):
    k = max([ss(-.10, -.035, d) * (1 - ss(.035, .20, d)) for d in ((t - c + L / 2) % L - L / 2 for c in times)] + [0]); r = m['lids']
    p.face['eyeBlinkLeft'] = r + (1 - r) * k; p.face['eyeBlinkRight'] = r * 1.15 + (1 - r * 1.15) * k
def expression(p, m, k=1.):
    f = p.face
    for sd, a in (('Left', 1.), ('Right', .92)):
        for n, v in (('mouthSmile', m['smile'] * a), ('cheekSquint', m['smile'] * .4 * a), ('mouthFrown', m['frown']), ('browDown', m['down'] * (1.1 if sd == 'Right' else 1)), ('eyeSquint', m['narrow'] * a), ('browOuterUp', m['smile'] * .25 * a)): f[n + sd] = f.get(n + sd, 0) + v * k
    f['browInnerUp'] = f.get('browInnerUp', 0) + m['inner'] * k
def arm_at_rest(B, sd, st, fwd=3., bend=12., out=0., palm=28.):
    a = B.arm[sd]; sg = 1 if sd == 'Left' else -1; o = a['out'] + out + 1.5 * st['weight']; q = math.radians(palm)
    return dict(u=B.hang(sg, o, fwd), f=B.hang(sg, o - a['hin'], fwd + bend), palm=V((-sg * C(q), S(q), 0)), flex=5.)
def blend_arm(a, b, k): return {x: a[x].lerp(b[x], k) if isinstance(a[x], V) else mix(a[x], b[x], k) for x in a}
def stand(B, st, w, br):
    """weight on the right leg for w = 1, on the left for w = -1; the free hip sinks, the spine leans back over it, the shoulders tilt the other way; br: breath -1 to 1"""
    p = Pose(); W = st['weight']; k = w * mix(1.25, .95, W); b = mix(1.1, .9, W)
    p.turn('Hips', x=1.2, y=3.4 * k, z=2.8 * k); p.turn('Spine', x=.4 - .5 * br * b, y=-2.7 * k, z=-.9 * k); p.turn('Chest', x=-1.5 - 1.5 * br * b, y=-2.3 * k, z=-.7 * k); p.turn('UpperChest', x=-1.2 - 1.2 * W - 1.6 * br * b, y=-1. * k, z=-.4 * k)
    p.breath = (.008 + .003 * W) * br; p.follow = .25; p.head = (0, .5 * k, 0)
    fw = B.hipw * (.95 + .42 * W); lim = max(F['inner'] for F in B.foot.values()) + .012; fw = max(fw, lim); free = .02 + .012 * W
    p.feet = {'Right': B.ankle('Right', -fw, .012 + .015 * W, -7), 'Left': B.ankle('Left', fw + free, -.045, 13)}; p.knee = {'Right': 176.5, 'Left': 176.5}
    p.hip = (-(.33 * B.hipw + max(0, fw - B.hipw) * .6) * w + free * .35, .004 - (B.h('LeftUpperLeg').y + B.h('RightUpperLeg').y) / 2)
    for sd, sg in SIDES:
        if sd + 'Shoulder' in B.n and sd in B.arm: p.turn(sd + 'Shoulder', y=(B.arm[sd]['drop'] - 2.0 * br * b) * sg, z=(1 + 2 * W) * sg)
    return p

def idle(B, o, st, aim):
    W, E = st['weight'], st['energy']; L = o.get('seconds', mix(6., 7.5, W) * mix(1.15, .85, E)); L = round(L * FPS) / FPS; m = mood_of(B, o.get('mood', st.get('mood', 'calm'))); breaths = max(1, round(L / 3.4)); u = lambda x: x * L
    looks = [(u(.31), 24, -1), (u(.40), 17, 1), (u(.50), 0, 0), (u(.72), -21, -2), (u(.86), 0, 0)]; blinks = [u(.13), u(.32), u(.51), u(.73), u(.93)]; slow = mix(.5, .75, W)
    def at(t):
        w = keys(t / L, [(0, 1), (.21, 1), (.21 + 1.5 / L, -.8), (.68, -.8), (.68 + 1.5 / L, 1), (1.01, 1)]); br = S(TAU * breaths * t / L - .6); p = stand(B, st, w, br); a = TAU * t / L
        e, h = glance(t, L, looks, slow); hs = .62 if B.eyes else 1.; p.look = e; p.head = (B.aim_head[1] + m['head'] - h[1] * hs + .5 * br, p.head[1] + h[0] * .05, B.aim_head[0] + h[0] * hs); p.turn('UpperChest', z=h[0] * .12); p.turn('Chest', z=h[0] * .06)
        for sd, sg in SIDES:
            if sd in B.arm: g = S(a + sg); p.arms[sd] = arm_at_rest(B, sd, st, 3 + 1.4 * g - 1.5 * w * sg, 12 + 1.5 * S(a + .7 * sg) + (3 if sg > 0 else 0), out=.6 * br); B.fingers(p, sd, 1. + .06 * g + .12 * W + (0 if sg > 0 else .08))
        lids(p, t, L, blinks, m); expression(p, m); k = bump(t, u(.60), .7); f = p.face; f['mouthPressLeft'] = .05 + .15 * k; f['mouthPressRight'] = .05 + .13 * k; up = bump(t, u(.35), u(.09)); f['browOuterUpLeft'] += .16 * up; f['browInnerUp'] += .05 * up; f['jawOpen'] = .01 * (1 + br); f['noseSneerLeft'] = f['noseSneerRight'] = .02 * (1 + br); return p
    return L, at, 0.

def walk(B, o, st, aim):
    W, E = st['weight'], st['energy']; v = float(o.get('speed', 1.35)); m = mood_of(B, o.get('mood', st.get('mood', 'calm'))); l = B.legs + B.high
    ratio = .0062 * (l / .92) ** 1.5 * mix(.96, 1.06, W); cadence = o.get('cadence', math.sqrt(max(v, .2) * 60 / ratio)); n = max(12, round(120 * FPS / cadence)); L = n / FPS; step = v * L / 2; ST = max(.55, min(.68, .59 + .05 * (1.4 - v))); big = step / (.80 * l); B.walk_info = dict(step=step, cadence=120 / L, speed=v)
    if v * v / (9.81 * l) > .5: B.notes.append(f'{v:g} m/s is running for these legs (walking ends near {math.sqrt(.5 * 9.81 * l):.1f}); it is still made as a walk')
    toes = all(F['toes'] for F in B.foot.values()); land = -min(24, 20 * big); off = min(68, 66 * big ** .5) if toes else 50.
    halfw = max(B.hipw * mix(.55, .95, W), max(F['inner'] for F in B.foot.values()) + .006); hy = .0 - (B.h('LeftUpperLeg').y + B.h('RightUpperLeg').y) / 2
    pitch = lambda q: flow(q, [(0, land), (.085, 0), (mix(.29, .32, W), 0), (.42, .16 * off), (.5, .42 * off), (ST, off)])
    def on(sd, q, front): sg = 1 if sd == 'Left' else -1; return B.ankle(sd, halfw * sg, front + v * L * q, mix(4, 7, W) * sg, pitch(q))
    def swing(sd, q, front):
        sg = 1 if sd == 'Left' else -1; u = (q - ST) / (1 - ST); d = 1e-3; a, yaw, p0, b0 = on(sd, ST, front); b, _, p1, _ = on(sd, 0, front); va = (a.y - on(sd, ST - d, front)[0].y) / d * (1 - ST); vb = (on(sd, d, front)[0].y - b.y) / d * (1 - ST)
        h = 2 * u ** 3 - 3 * u * u + 1, u ** 3 - 2 * u * u + u, -2 * u ** 3 + 3 * u * u, u ** 3 - u * u; y = h[0] * a.y + h[1] * va * .7 + h[2] * b.y + h[3] * vb * .55; g = flow(u, [(0, p0), (.10, p0 + 3), (.62, -2), (.92, land), (1, land)]); bend = b0 * (1 - ss(0, .4, u))
        z = mix(a.z, b.z, ss(0, 1, u)) + .028 * l * S(math.pi * u) ** 2; need = .016 * S(math.pi * u) ** .4 - B.shape_foot(B.foot[sd], g, bend)[:, 2].min(); z = .5 * (z + need + math.sqrt((z - need) ** 2 + (.012 * S(math.pi * u)) ** 2)) if 0 < u < 1 else z
        return V((a.x, y, z)), yaw, g, bend
    foot = lambda sd, q, front: on(sd, q, front) if q <= ST else swing(sd, q, front)
    def trunk(t):
        a = TAU * t / L; c = C(a - .1); s_ = S(a - .3); p = Pose(); pel = mix(7.5, 6.5, W) * min(1.3, big); sh = mix(6.5, 9.5, W) * min(1.3, big) * mix(.8, 1.2, E); tilt = mix(3.8, 2.8, W)
        p.turn('Hips', x=1.5 + 1.2 * v, y=-tilt * s_, z=-pel * c); y = tilt * s_; z = (pel + sh) * c; p.turn('Spine', x=.3, y=.45 * y, z=.25 * z); p.turn('Chest', x=-.8 - .2 * v, y=.5 * y, z=.4 * z); p.turn('UpperChest', x=-1.2 + .9 * C(2 * a - .7), y=.2 * y, z=.35 * z); p.hip = (mix(.016, .026, W) * s_, hy); p.follow = .18; return p, a, c, s_
    def posed(t, front):
        p, a, c, s_ = trunk(t); p.knee = {}
        for sd, sg in SIDES: q = (t / L + (0 if sg > 0 else .5)) % 1; p.feet[sd] = foot(sd, q, front); p.knee[sd] = keys(q, [(0, 177), (.11, 171), (.25, 175), (.5, 177), (.55, 179.3)]) if q < ST + .06 else None
        return p
    def lowest(front): return min(B.reach(posed(i * L / 2 / 16, front)) for i in range(17))
    front = max((-step * k for k in np.arange(.30, .90, .03)), key=lowest); front = max((front + step * k for k in np.arange(-.03, .031, .004)), key=lowest)           # the foot lands where the hips have to sink least during the whole step
    swingA = {sd: [mix(17, 20, 1 - W) * min(1.35, big) * mix(.75, 1.25, E), 0.] for sd in B.arm}
    def arms(p, a):
        for sd, sg in SIDES:
            if sd not in B.arm: continue
            A, off_ = swingA[sd]; k = -sg * C(a - .22); late = -sg * C(a - .55); p.arms[sd] = arm_at_rest(B, sd, st, off_ + A * k, 15 + 9 * late, out=1. + .8 * k, palm=24); p.arms[sd]['flex'] = 5 - 5 * late; B.fingers(p, sd, mix(1.05, 1.35, W) + .08 * late)
            if sd + 'Shoulder' in B.n: p.turn(sd + 'Shoulder', y=(B.arm[sd]['drop'] - .8 * C(2 * a)) * sg, z=(1 + 2 * W - 3 * k) * sg)
    for _ in range(4):                             # the hands swing as far back as forward, seen from the hip joint
        ys = {sd: [] for sd in B.arm}
        for i in range(0, n, max(1, n // 16)):
            p = posed(i / FPS, front); arms(p, TAU * i / n); W_, P_, _ = B.solve(p, 0., aim)
            for sd in B.arm: ys[sd].append(P_[B.n.get(sd + 'Hand', B.n[sd + 'LowerArm'])].y - (B.h(sd + 'UpperLeg').y + hy))
        for sd, y in ys.items(): swingA[sd][1] += math.degrees((max(y) + min(y)) / 2 / (B.arm[sd]['lu'] + B.arm[sd]['lf']))
    B.walk_info['hands'] = {sd: (round(-min(y) * 100), round(max(y) * 100)) for sd, y in ys.items()}
    ps = [posed(i / FPS, front) for i in range(n)]; hz = under(np.array([B.reach(p) for p in ps]), .5); shift = {}
    for sd, sg in SIDES:                           # the free leg is stretched before it lands, not in the last picture: the foot reaches a little further and comes back with the ground
        ks, geo = {}, {}; A, Bl = B.leg[sd]
        for i, p in enumerate(ps):
            u = ((i / n + (0 if sg > 0 else .5)) % 1 - ST) / (1 - ST)
            if u < .62: continue
            H = B.h('Hips'); h = H + V((*p.hip, hz[i])) + p.turns['Hips'] @ (B.h(sd + 'UpperLeg') - H); f = p.feet[sd][0]; ks[u] = math.degrees(math.acos(max(-1, min(1, (A * A + Bl * Bl - (f - h).length_squared) / (2 * A * Bl))))); geo[u] = (i, h, f)
        us = sorted(ks); u0, u1 = us[0], us[1]; m0 = (ks[u1] - ks[u0]) / (u1 - u0) * (1 - u0)
        for u in us:
            e = (u - u0) / (1 - u0); k = (2 * e ** 3 - 3 * e * e + 1) * ks[u0] + (e ** 3 - 2 * e * e + e) * m0 + (3 * e * e - 2 * e ** 3) * 176.5; k = max(ks[u], min(177., k)); i, h, f = geo[u]; L2 = A * A + Bl * Bl - 2 * A * Bl * C(math.radians(k)); far = L2 - (f.z - h.z) ** 2 - (f.x - h.x) ** 2
            if far > 0 and f.y < h.y: shift[sd, i] = max(-.09, min(.09, h.y - math.sqrt(far) - f.y)) * ss(0, .4, e)
    def at(t):
        p = posed(t, front); a = TAU * t / L; arms(p, a)
        for sd, _ in SIDES: f = p.feet[sd]; p.feet[sd] = (f[0] + V((0, shift.get((sd, round(t * FPS) % n), 0.), 0)),) + f[1:]
        c = C(a - .1); p.head = (1. + m['head'] - .9 * C(2 * a - 1.), -.5 * S(a - .3), .8 * c); p.far = 1.; p.look = (0, 0); lids(p, t, L, (.55 * L,), m); expression(p, m); p.face['jawOpen'] = .012; p.ground = v; return p
    return L, at, v

def talk(B, o, st, aim):
    W, E = st['weight'], st['energy']; m = mood_of(B, o.get('mood', st.get('mood', 'calm'))); text = o.get('say', 'You came back. I knew you would.'); ev, stress, pause, end = read_text(text, o, m); L = end + o.get('rest', .95)
    if 'seconds' in o: k = o['seconds'] / L; ev = [(a * k, b, c) for a, b, c in ev]; stress = [(a * k, b, c) for a, b, c in stress]; pause = [(a * k, b * k) for a, b in pause]; end *= k; L = o['seconds']
    n = round(L * FPS); L = n / FPS; mouth, vis = mouth_track(ev, n + 1, L); rnd = np.random.RandomState(zlib.crc32(text.encode()) % 2 ** 31); B.talk_info = dict(seconds=L, syllables=sum(e[1] in VOWEL for e in ev), stressed=[w for _, _, w in stress])
    if B.byvis: B.notes.append('mouth made from viseme shapes')
    hand = o.get('hand', 'Left'); hand = hand if hand in B.arm else None; amp = m['hand'] * mix(.75, 1.25, E); first = stress[0][0] if stress else .5; stop = max(end + .05, (stress[-1][0] if stress else 0) + .45)
    marks = [0.] + [b for a, b in pause[:-1]] + [end]; pose = [(0., 0., 0.)] + [(rnd.uniform(-1, 1) * 1., (1 if i % 2 else -1) * rnd.uniform(.6, 1.), rnd.uniform(-1, 1)) for i in range(max(0, len(marks) - 2))]        # another head for every sentence
    pose = [(0, 0, 0)] + pose[1:] + [(.0, .5, 0.)]; long = [(a, b) for a, b in pause[:-1] if b - a > .35]; looks = []
    for i, (a, b) in enumerate(long[:4]): looks += [(a + .10, (13 if i % 2 else -13), -4), (b - .04, 0, 0)]
    looks = looks or [(L * .02, 0, 0)]; blinks = [.18] + [a + .12 for a, _ in long] + [end + .22]
    for i in range(len(blinks) - 1, 0, -1):
        if blinks[i] - blinks[i - 1] > 3.8: blinks.insert(i, (blinks[i] + blinks[i - 1]) / 2)
    beat = lambda t, early, wide: sum(k * bump(t, a - early, wide) for a, k, _ in stress); ask = text.rstrip().endswith(('?', '？'))
    def at(t):
        i = min(int(round(t * FPS)), n); br = S(TAU * max(1, round(L / 3.2)) * t / L); on = ss(.1, .6, t) * (1 - ss(end, L - .05, t)); p = stand(B, st, mix(1, .72, on), br); lift = beat(t, .32, .24); down = beat(t, .02, .28) - .4 * lift; nod = m['nod'] * mix(.8, 1.2, E)
        sway = [keys(t, [(0, 0)] + [(x + .30, pose[j][c]) for j, x in enumerate(marks[1:-1], 1)] + [(end + .2, pose[-1][c] if c else 0), (L, 0)]) for c in range(3)] if len(marks) > 2 else [0, .8 * on, 0]
        e, h = glance(t, L, looks, .45); hs = .35 if B.eyes else .8; p.look = (e[0] + .4 * S(t * 7.3) * on, e[1] + .25 * S(t * 5.1) * on)
        p.head = (B.aim_head[1] + m['head'] + nod * 4.6 * down + sway[0] * 1.5 - h[1] * hs - (3 * bump(t, end, .5) if ask else 0) - .8 * on, p.head[1] + sway[1] * 2.6 * m['tilt'], B.aim_head[0] + h[0] * hs + sway[2] * 2.5)
        p.turn('Spine', x=m['lean'] * on); p.turn('UpperChest', x=1.1 * nod * down, z=2. * on * (1 if hand == 'Right' else -1)); p.hip = (p.hip[0], p.hip[1] - .004 * m['lean'] * on)
        for sd, sg in SIDES:
            if sd not in B.arm: continue
            r = arm_at_rest(B, sd, st, 3, 13 + (3 if sg > 0 else 0)); g = 0.
            if sd == hand:
                g = ss(max(.03, first - .85), first - .04, t) * (1 - ss(stop, min(stop + .75, L - .02), t)); hit = beat(t, .0, .20); wait = beat(t, .30, .22); self_ = max([ss(a - .45, a - .1, t) * (1 - ss(a + .35, a + .8, t)) for a, _, w in stress if w in ('i', 'me', 'my', 'mine', 'myself', 'ich', 'mich', 'mir')] + [0])
                up = math.radians(-4 + 9 * min(1.2, amp) + 10 * wait * amp - 15 * hit * amp); inn = math.radians(4 - 9 * hit * amp); offer = dict(u=B.hang(sg, B.arm[sd]['out'] + 5, 16 + 6 * hit * amp), f=V((-sg * S(inn) * C(up), -C(up), S(up) - .4 * (1 - min(1, amp)))), palm=V((-sg * .72, .10, .62 + .25 * hit)), flex=-6 - 10 * hit * amp)
                own = dict(u=B.hang(sg, B.arm[sd]['out'] + 7, 18), f=V((-sg * .66, -.62, .42)), palm=V((-sg * .15, 1., .1)), flex=12.); goal = blend_arm(offer, own, self_); r = blend_arm(r, goal, g)
                B.fingers(p, sd, [mix(1.05, c, g) for c in (.30 - .15 * hit, .46 - .1 * hit, .62, .74)], 1 + .8 * g, 1 - .6 * g)
                if sd + 'Shoulder' in B.n: p.turn(sd + 'Shoulder', y=-2 * g * sg, z=-2 * g * sg)
            else: B.fingers(p, sd, 1.1 + .1 * W)
            p.arms[sd] = r
        f = p.face; expression(p, m); lids(p, t, L, blinks, m); j, fu, pu, wi, uu, lo, pr, ro = mouth[i]; j *= m['open'] * mix(.9, 1.1, E); rd = 1 - .8 * min(1, pu / .6); p.jaw = j
        for sd, a in (('Left', 1.), ('Right', .94)):
            for nm, x in (('mouthStretch', wi * .5 * a), ('mouthUpperUp', uu * a), ('mouthLowerDown', lo * a), ('mouthPress', pr * a)): f[nm + sd] = x
            f['mouthSmile' + sd] = (f['mouthSmile' + sd] + .10 * wi) * rd; f['mouthFrown' + sd] *= rd
        f.update(jawOpen=min(.7, j), mouthFunnel=fu, mouthPucker=pu, mouthRollLower=ro, mouthRollUpper=ro * .4 * (pr > .05))
        for x, k in vis[i].items():
            if x != '-' and B.byvis: f['viseme_' + x] = k
        b = beat(t, .10, .34); q = m['down'] > .2; f['browInnerUp'] += (.07 if q else .20) * b + (.35 * bump(t, end - .1, .55) if ask else 0); after = bump(t, end + .45, .6) * m['smile']
        for sd, a in (('Left', 1.), ('Right', .75)): f['browOuterUp' + sd] += (.05 if q else .32) * a * b + (.25 * bump(t, end - .1, .55) if ask else 0); f['browDown' + sd] += (.36 if q else 0) * b; f['eyeSquint' + sd] += (.22 if q else 0) * b + .35 * after; f['eyeWide' + sd] = (.05 if q else .16) * b; f['cheekSquint' + sd] += .16 * b * (.5 + m['smile'] * 2) + .5 * after; f['mouthSmile' + sd] += .8 * after * a
        return p
    return L, at, 0.
KINDS = {'idle': idle, 'walk': walk, 'talk': talk}


# ------------------------------------------------------------------ into Blender
def curves(o, name, data):                        # data {(path, index): values}; first key on picture 0
    ac = bpy.data.actions.new(name); ad = o.animation_data or o.animation_data_create(); ad.action = ac
    for (path, i), v in data.items():
        fc = ac.fcurve_ensure_for_datablock(o, path, index=i) if hasattr(ac, 'fcurve_ensure_for_datablock') else ac.fcurves.new(path, index=i)
        fc.keyframe_points.add(len(v)); co = np.empty(2 * len(v), np.float32); co[::2] = np.arange(len(v)); co[1::2] = v; fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', [1] * len(v)); fc.update()
    slot = getattr(ad, 'action_slot', None); ad.action = None; tr = ad.nla_tracks.new(); tr.name = name; sp = tr.strips.new(name, 0, ac)
    if slot and not sp.action_slot: sp.action_slot = slot
    tr.mute = True; return tr
def make(rig, meshes, options, say=print):
    """makes the movements named in options on this rig; returns the report as a dictionary"""
    scene = bpy.context.scene; scene.render.fps = FPS; scene.render.fps_base = 1; st = {'weight': .4, 'energy': .5, **options.get('style', {})}
    B = Body(rig, meshes, options); eye = (B.eye['Left'] + B.eye['Right']) / 2; a = st.get('aim'); a = a or (0, max(eye.z - .35, min(eye.z + .35, 1.65)), .9); aim = V((a[0], -a[2] + 0., a[1])); d = aim - eye
    yaw, up = math.degrees(math.atan2(d.x, -d.y)), math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))); k = .4 if B.eyes else 1.; B.aim_head = (max(-50, min(50, yaw)) * k, -max(-30, min(30, up)) * k); rep = {}; B.made = {}
    say(f'figure: legs {B.legs:.3f} m, ankle {B.high * 100:.1f} cm over the sole' + (f' (shoes reach {B.sole * 1000:.0f} mm below the ground of the file: hips go up by that)' if B.sole > .002 else '') + f', hips {B.hipw * 200:.0f} cm between the joints, eyes at {eye.z:.2f} m, turned by {B.eyes or "nothing"}' + (f' (a full shape turns them {B.look.get("OutLeft", 0):.0f} degrees out, {B.look.get("UpLeft", 0):.0f} up, {B.look.get("DownLeft", 0):.0f} down)' if B.eyeshapes else ''))
    for sd in B.arm: a_ = B.arm[sd]; say(f'  {sd.lower()} arm {a_["lu"] + a_["lf"]:.2f} m, leaves the maker {a_["down"]:.0f} degrees off the body, hangs free at {a_["out"]:.1f} degrees; forearm {a_["rad"] * 100:.1f} cm thick')
    if B.swing: say('  swinging after the head: ' + ' '.join(B.swing[:12]))
    for x in [rig] + [m.data.shape_keys for m in B.keyed]:
        if x.animation_data: x.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    for m in B.keyed:
        ks = m.data.shape_keys.key_blocks[1:]; slip = all_on([k_.value for k_ in ks]); known = {x for hits in B.shape[m.name].values() for x, _ in hits}
        if slip: B.notes.append(ALL_ON)
        for k_ in ks:
            if slip or k_.name in known: k_.value = 0
    for name, o in options.items():
        kind = o.get('kind') if isinstance(o, dict) else None; kind = kind or next((k for k in KINDS if name.lower().startswith(k)), None)
        if name in ('style', 'bones', 'shapes', 'swing', 'figure', 'write'): continue
        if kind not in KINDS: B.notes.append(f'"{name}": I make {", ".join(KINDS)}; say which with "kind"'); continue
        L, at, v = KINDS[kind](B, o, {**st, **{k: o[k] for k in ('weight', 'energy') if k in o}}, aim); n = round(L * FPS); ps = [at(i / FPS) for i in range(n)]
        raw = np.array([B.reach(p) for p in ps]); hz = under(raw, .5 if kind == 'walk' else 6.); sol = []; knee = []; short = 0.
        for p, z in zip(ps, hz): sol.append(B.solve(p, z, aim)); knee.append((B.last['kneeLeft'], B.last['kneeRight'])); short = max(short, B.last['shortLeft'], B.last['shortRight'])
        sol.append((dict(sol[0][0]), dict(sol[0][1]), dict(sol[0][2]))); B.swing_hair(sol); data = {}; hips = B.n['Hips']; I = Quaternion()
        for b in B.order:
            q = np.array([(B.B[b].inverted() @ ((W[B.par[b]].inverted() if B.par[b] else I) @ W[b]) @ B.B[b])[:] for W, _, _ in sol])
            for i in range(1, len(q)): q[i] *= 1 if q[i] @ q[i - 1] >= 0 else -1
            closing = np.abs(q[-1]) - np.abs(q[0]); assert np.abs(closing).max() < 1e-6, 'loop'
            for i in range(4): data[(f'pose.bones["{b}"].rotation_quaternion', i)] = q[:, i]
        loc = np.array([(B.B[hips].inverted() @ (P[hips] - B.H[hips]) / B.scale)[:] for _, P, _ in sol]);
        for i in range(3): data[(f'pose.bones["{hips}"].location', i)] = loc[:, i]
        chest = B.spine[-1] if B.spine else None
        if chest:
            br = np.array([1 + p.breath for p in ps + ps[:1]]); kids = [b for b in B.order if B.par[b] == chest]
            for i in range(3):
                data[(f'pose.bones["{chest}"].scale', i)] = br
                for b in kids: data[(f'pose.bones["{b}"].scale', i)] = 1 / br
        for x in [rig] + [m.data.shape_keys for m in B.keyed]:
            if x.animation_data:
                for tr in [t for t in x.animation_data.nla_tracks if t.name == name]: x.animation_data.nla_tracks.remove(tr)
        track = curves(rig, name, data); used = sorted(set().union(*[set(f) for _, _, f in sol]))
        for m in B.keyed:
            d = {}
            for k in used:
                for shape, f in B.shape[m.name].get(k, []): key = (f'key_blocks["{shape}"].value', 0); d[key] = d.get(key, 0) + f * np.array([x[2].get(k, 0.) for x in sol])
            if d: tr = curves(m.data.shape_keys, name + '_' + m.name, {k: np.clip(x, 0, 1) for k, x in d.items()}); tr.name = name
        B.made[name] = (sol, [p.breath for p in ps + ps[:1]]); rep[name] = r = check(B, ps, sol, np.array(knee), v, short); r['played'] = replay(B, track, sol); k = np.array(knee)
        say(f'{name}: {n} pictures = {L:.2f} s, loop difference {r["loop"]:.4f} degrees, hips {(hz.min()) * 1000:+.0f} to {hz.max() * 1000:+.0f} mm')
        if kind == 'walk': i_ = B.walk_info; say(f'  speed {v:.2f} m/s, step {i_["step"]:.2f} m, {i_["cadence"]:.0f} steps a minute; carrying knee {k[0, 0]:.0f} at the landing, {r["mid"]:.0f} in mid stance, never under {r["stance"]:.0f}; hands from {i_["hands"]} cm (front, back of the hip)')
        else:
            c = r['carry']; say(f'  carrying knee {c.min():.0f} to {c.max():.0f}, the loose one down to {k.min():.0f}')
            if kind == 'talk': i_ = B.talk_info; say(f'  {i_["syllables"]} syllables, stress on: {", ".join(i_["stressed"]) or "nothing"}')
        say(f'  feet slide {r["slide"]:.1f} mm a picture at worst, {r["slide_mean"]:.2f} on average; lowest point {r["low"]:+.1f} mm, highest sole {r["high"]:.0f} mm; leg too short by {short * 1000:.1f} mm; what Blender plays differs from the plan by {r["played"]:.2f} mm')
    for pb in rig.pose.bones: pb.matrix_basis = Matrix()
    B.notes = list(dict.fromkeys(B.notes))
    say('could not do: ' + '; '.join(B.notes) if B.notes else 'nothing was missing'); rep['notes'] = B.notes; rep['body'] = B; return rep
def check(B, ps, sol, knee, v, short):
    """measured on the finished pictures with the real points of the soles"""
    low, high, slides, mid, stance, carry = 9, 0, [], [], [], []; n = len(ps); prev = {}
    for i in range(n + 1):
        p = ps[i % n]; z = {}
        for sd, _ in SIDES:
            A = sol[i][1][B.n[sd + 'Foot']]; q = B.shape_foot(B.foot[sd], p.feet[sd][2], p.feet[sd][3]) @ np.array(rot(Z, p.feet[sd][1]).to_matrix()).T + np.array(A); z[sd] = q[:, 2].min(); low = min(low, z[sd]); high = max(high, z[sd])
            if sd in prev:
                on = (q[:, 2] < z[sd] + .0015) & (prev[sd][:, 2] < prev[sd][:, 2].min() + .0015) & (q[:, 2] < .003) & (prev[sd][:, 2] < .003)
                if on.any(): d = (q - prev[sd])[on]; slides.append(float(np.hypot(d[:, 0], d[:, 1] - v / FPS).mean()))
            prev[sd] = q
        if i < n:
            if v:
                f = i / n; f = f if f < .5 else f - .5; k = knee[i][0 if i / n < .5 else 1]; stance.append(k)
                if .2 < f < .3: mid.append(k)
            else: carry.append(knee[i].max())
    d = max(math.degrees(sol[0][0][b].rotation_difference(sol[-1][0][b]).angle) for b in B.order)
    return dict(low=low * 1000, high=high * 1000, slide=max(slides + [0]) * 1000, slide_mean=float(np.mean(slides or [0])) * 1000, loop=d, mid=float(np.mean(mid)) if mid else 0, stance=min(stance, default=0), carry=np.array(carry))
def replay(B, track, sol):
    """lets Blender play the track and compares feet, hands and head with the plan"""
    hidden = [(m, m.hide_viewport) for m in B.meshes]; rig = B.rig; worst = 0.; ad = rig.animation_data
    for m, _ in hidden: m.hide_viewport = True
    track.mute = False; org = B.org
    for pb in rig.pose.bones: pb.matrix_basis = Matrix()
    for i in (0, len(sol) // 3, 2 * len(sol) // 3):
        bpy.context.scene.frame_set(i)
        for r in ('LeftFoot', 'RightFoot', 'LeftHand', 'Head'):
            if r in B.n: q = B.Rf @ (rig.matrix_world @ rig.pose.bones[B.n[r]].head) - org; worst = max(worst, (q - sol[i][1][B.n[r]]).length)
    track.mute = True
    for m, h in hidden: m.hide_viewport = h
    return worst * 1000


# ------------------------------------------------------------------ files
def inside(path):                                 # what a .glb holds, read from its own list
    import struct
    with open(path, 'rb') as f: f.read(12); n, _ = struct.unpack('<II', f.read(8)); j = json.loads(f.read(n))
    acc = j.get('accessors', []); return dict(meshes=len(j.get('meshes', [])), materials=len(j.get('materials', [])), pictures=len(j.get('images', [])), triangles=sum(acc[p['indices']]['count'] // 3 for m in j.get('meshes', []) for p in m['primitives'] if 'indices' in p), shapes=len({t for m in j.get('meshes', []) for t in m.get('extras', {}).get('targetNames', [])}), bones=max([len(s['joints']) for s in j.get('skins', [])] + [0])), [a.get('name') for a in j.get('animations', [])]
def write_into(src, dst, B):
    """puts the movements into a copy of the .glb itself: meshes, pictures, shapes and other movements stay as they are, byte for byte. -> None, or the reason why not"""
    import struct
    raw = open(src, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; j = json.loads(raw[20:20 + n]); blob = raw[28 + n:28 + n + struct.unpack('<I', raw[20 + n:24 + n])[0]] if len(raw) > 28 + n else b''; nodes = j['nodes']
    if not j.get('buffers') or 'uri' in j['buffers'][0]: return 'the file keeps its data elsewhere'
    dad = {c: i for i, x in enumerate(nodes) for c in x.get('children', [])}; joints = {i for k in j.get('skins', []) for i in k['joints']}; at = {nodes[i].get('name'): i for i in joints}
    def local(x): return Matrix([x['matrix'][k::4] for k in range(4)]) if 'matrix' in x else Matrix.LocRotScale(V(x.get('translation', (0, 0, 0))), Quaternion((lambda q: (q[3], *q[:3]))(x.get('rotation', (0, 0, 0, 1)))), V(x.get('scale', (1, 1, 1))))
    def world(i): return (world(dad[i]) if i in dad else Matrix()) @ local(nodes[i])
    if any(b not in at for b in B.order): return 'bones have other names in the file'
    G = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0))) @ B.Rf.inverted(); Gq = G.to_quaternion(); M = {b: world(at[b]) for b in B.order}; R0 = {b: m.to_quaternion() for b, m in M.items()}      # G: from the figure's axes to those of the file
    off = max((G @ (B.H[b] + B.org) - M[b].translation).length for b in B.order)
    if off > .001: return f'the figure stands {off * 1000:.0f} mm away from its bind pose'
    old = [a for a in j.get('animations', []) if a.get('name') in B.made]; stay = [a for a in j.get('animations', []) if a.get('name') not in B.made]; used = lambda anims: {k for a in anims for q in a['samplers'] for k in (q['input'], q['output'])}
    acc, views = j['accessors'], j['bufferViews']; free = sorted(used(old) - used(stay)); fv = sorted({acc[k]['bufferView'] for k in free if 'bufferView' in acc[k]} - {a['bufferView'] for k, a in enumerate(acc) if k not in free and 'bufferView' in a}); out = bytearray()
    for k, v in enumerate(views):                  # what the replaced movements used is given back
        if k in fv or v.get('buffer', 0): continue
        while len(out) % 16: out.append(0)
        a = v.get('byteOffset', 0); v['byteOffset'] = len(out); out += blob[a:a + v['byteLength']]
    def put(x, kind):
        x = np.asarray(x, np.float32)
        while len(out) % 4: out.append(0)
        v = dict(buffer=0, byteOffset=len(out), byteLength=x.nbytes); out.extend(x.tobytes()); a = dict(componentType=5126, count=x.size // {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[kind], type=kind); a.update(dict(min=[float(x.min())], max=[float(x.max())]) if kind == 'SCALAR' else {})
        if fv: k = fv.pop(0); views[k] = v
        else: views.append(v); k = len(views) - 1
        a['bufferView'] = k
        if free: k = free.pop(0); acc[k] = a
        else: acc.append(a); k = len(acc) - 1
        return k
    chest = B.spine[-1] if B.spine else None; hips = B.n['Hips']
    for b in B.order:
        x = nodes[at[b]]
        if 'matrix' in x: t, q, z = local(x).decompose(); del x['matrix']; x.update(translation=list(t), rotation=[q.x, q.y, q.z, q.w], scale=list(z))
    for x in nodes + j['meshes']:
        if all_on(x.get('weights', [])): x['weights'] = [0] * len(x['weights'])
    for name, (sol, breath) in B.made.items():
        ch, sm = [], []; T = put(np.arange(len(sol)) / FPS, 'SCALAR')
        def add(i, path, x, kind): sm.append(dict(input=T, output=put(x, kind), interpolation='LINEAR')); ch.append(dict(sampler=len(sm) - 1, target=dict(node=i, path=path)))
        full = [{b: Gq @ W[b] @ Gq.inverted() @ R0[b] for b in B.order} for W, _, _ in sol]
        for b in B.order:
            pa = B.par[b]; still = (world(dad[at[b]]).to_quaternion() if at[b] in dad else Quaternion()).inverted(); q = np.array([((w[pa].inverted() if pa else still) @ w[b])[:] for w in full])
            for i in range(1, len(q)): q[i] *= 1 if q[i] @ q[i - 1] >= 0 else -1
            q[-1] = q[0] if q[0] @ q[-1] > 0 else -q[0]; add(at[b], 'rotation', q[:, [1, 2, 3, 0]], 'VEC4'); s0 = np.array(nodes[at[b]].get('scale', (1, 1, 1)))
            if b == hips: inv = (world(dad[at[b]]) if at[b] in dad else Matrix()).inverted(); add(at[b], 'translation', [(inv @ (G @ (P[b] + B.org)))[:] for _, P, _ in sol], 'VEC3')
            if chest and (b == chest or pa == chest): add(at[b], 'scale', [s0 * ((1 + x) if b == chest else 1 / (1 + x)) for x in breath], 'VEC3')
        for i, x in enumerate(nodes):
            if 'mesh' not in x: continue
            m = j['meshes'][x['mesh']]; names = m.get('extras', {}).get('targetNames', []); mp = match(names, B.own)
            if not mp or len(names) != len(m['primitives'][0].get('targets', [])): continue
            w = np.tile(np.array(x.get('weights', m.get('weights', [0] * len(names))), float), (len(sol), 1)); fresh = set()
            for k, hits in mp.items():
                for shape, f in hits:
                    c = names.index(shape)
                    if c not in fresh: w[:, c] = 0; fresh.add(c)
                    w[:, c] += f * np.array([y[2].get(k, 0.) for y in sol])
            add(i, 'weights', np.clip(w, 0, 1), 'SCALAR')
        stay.append(dict(name=name, channels=ch, samplers=sm))
    for k in fv: views[k] = dict(buffer=0, byteOffset=0, byteLength=4)
    for k in free: acc[k] = dict(componentType=5126, count=1, type='SCALAR')
    j['animations'] = stay; out += b'\0' * (-len(out) % 4); j['buffers'][0]['byteLength'] = len(out); t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); t += b' ' * (-len(t) % 4)
    with open(dst, 'wb') as f: f.write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(t) + len(out), len(t), 0x4E4F534A) + t + struct.pack('<II', len(out), 0x004E4942) + bytes(out))
def allowed(op, **kw): have = op.get_rna_type().properties.keys(); return {k: v for k, v in kw.items() if k in have}      # options come and go between Blender versions
def main(a):
    t0 = time.time(); src, dst = a[0], a[1]; txt = a[2] if len(a) > 2 else '{"idle":{},"walk":{},"talk":{}}'; options = json.loads(txt if txt.lstrip().startswith('{') else open(txt, encoding='utf8').read())
    if src.lower().endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=src)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = FPS
        if src.lower().endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=src)
        else: bpy.ops.import_scene.gltf(filepath=src, **allowed(bpy.ops.import_scene.gltf, bone_heuristic='BLENDER', disable_bone_shape=True, merge_vertices=False))
    rigs = [o for o in bpy.data.objects if o.type == 'ARMATURE']; mine = lambda r: [m for m in bpy.data.objects if m.type == 'MESH' and (m.find_armature() == r)]
    if not rigs: raise SystemExit('moves: no skeleton in ' + src)
    rig = bpy.data.objects[options['figure']] if 'figure' in options else max(rigs, key=lambda r: (len(mine(r)), len(r.data.bones))); print(f'moves: {rig.name}, {len(rig.data.bones)} bones, {len(mine(rig))} meshes, read in {time.time() - t0:.0f} s')
    rep = make(rig, mine(rig), options, lambda x: print('moves: ' + x))
    if dst.lower().endswith('.blend'): bpy.ops.wm.save_as_mainfile(filepath=dst)
    else:
        why = 'asked for' if options.get('write', 'into') != 'into' else 'the source is not a .glb' if not src.lower().endswith('.glb') else write_into(src, dst, rep['body'])
        if why: print('moves: written by Blender\'s exporter: ' + why); bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', **allowed(bpy.ops.export_scene.gltf, export_yup=True, export_animation_mode='NLA_TRACKS', export_force_sampling=False, export_optimize_animation_size=False, export_morph_normal=False, export_image_format='AUTO', export_extras=True, export_anim_slide_to_zero=True))
        now, anims = inside(dst); same = ''
        if src.lower().endswith('.glb'): was, _ = inside(src); diff = [f'{k} {was[k]} -> {now[k]}' for k in now if was[k] != now[k]]; same = ', the same as before' if not diff else ', CHANGED: ' + ', '.join(diff)
        print('moves: file holds ' + ', '.join(f'{v} {k}' for k, v in now.items()) + same + '; movements: ' + ', '.join(anims))
    print(f'moves: done in {time.time() - t0:.0f} s')
if __name__ == '__main__' and '--' in sys.argv: main(sys.argv[sys.argv.index('--') + 1:])
