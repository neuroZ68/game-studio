/* cutscene.js: plays a scene.json (FORMAT.md beside plan.py) in three.js: camera, focus, cast, gaze, subtitles, skip. One ES module, no build step, MIT licence.
   three.js is handed in, so it works with 'three' (WebGLRenderer) and 'three/webgpu' (WebGPURenderer) alike. Used with r180 or newer.
     import * as THREE from 'three'; import { CutscenePlayer } from './cutscene.js';
     const cut = new CutscenePlayer(THREE, { stage: scene, dom: canvas.parentElement });      // every option: DEFAULTS below
     cut.on('line_started', ({ who, text, seconds }) => voices.say(who, text));               // shot_started {id, shot}, event {...}, cast_key {who, key}, transition {kind, what}, line_started, line_ended, finished {skipped}
     await cut.play('letter.json', { mara: gltf, joe: { object, animations } }, camera);      // done when the camera is back where the game had it
   and in the page's own loop, before it renders:  cut.update(dt);                            // seconds; without a number it takes its own clock
   One picture out of order: cut.clock = false; cut.seek(7.2). With a shot's name the time is that shot's own and may lie before or after it: cut.seek(-.5, 'S3').
   shot, event and key are the whole entries of the file: fields and kinds that the player does not know arrive there. Every number is a start value, every part can be switched off or replaced (`replace`).
   Depth of field is the page's: cut.focus = { distance (m), fstop, lens (mm), disc (what a point far behind the focus is blurred to, as a share of the picture's width) }. */
export const DEFAULTS = {
  stage: null, dom: null,            // THREE.Scene for stand-ins; element over which subtitles, bars and the ring are laid (it needs a position of its own, such as relative)
  render: null,                      // () => renderer.render(scene, camera), or your composer: draws one picture now. A dissolve needs it once at the cut, to hold the last picture; without it a dissolve becomes a fade
  origin: null,                      // Matrix4: where the scene's zero lies in the world
  // the parts
  moveCamera: true, moveCast: true, animate: true, gaze: true, transitions: true, subtitles: true, bars: true, canSkip: true,
  blocks: 'auto', labels: true,      // auto = a stand-in for everybody without a model, boxes and light if there is no model at all; all; none
  replace: {},                       // your own code in place of a part; the player still works out what it needs: camera(matrix, view, shot, seconds)  cast(who or what, object, matrix)  anim(who, object, clip, secondsIn)
                                     // gaze(who, object, {eyes, head, back in degrees})  subtitles(text)  bars(frame, open 0 to 1)  transition(kind, what, seconds since the cut)  point(what, time) -> [x, y, z] or null: names that only your game knows, such as "mara.hand"
  // camera
  blendOut: 0,                       // seconds from the last picture over to the game's camera; 0 is a cut
  hand: 1,                           // how much of the camera's shaking; 0 for tests and for players who get sick from it. The kinds themselves: HANDS; kinds of `ease` of your own: EASES
  eyesOfHides: 'head',               // in a shot through somebody's eyes: 'head' goes (hands stay in view), 'body', or '' for nothing
  longestStep: .25,                  // a picture that took longer than this holds the scene up: a hitch should not swallow a line
  // gaze: how much of the angle to the goal head and back take (the eyes do the rest); how far each goes, in degrees to the side and up or down; seconds
  headShare: .6, backShare: .1, eyesReach: [30, 25], headReach: [60, 40], backReach: [10, 6], eyesTime: .1, headTime: [.4, .7], headDelay: .04, backDelay: .1,
  blinkFrom: 30,                     // degrees: people tend to blink when they turn that far
  faceTime: .4,                      // seconds a `face` of the cast keys takes to come
  eyesApart: .064,                   // metres: each eye aims by itself, so near things are looked at and not past
  eyeShapeDegrees: 0,                // how far a full eyeLookIn/Out/Up/Down shape turns the eye. 0: measured on the model's eyeballs (30 if they are not found)
  // on the picture. size: of the picture's height; edge: distance from the lower edge, inside the safe area of a television; stays: seconds after the voice, unless the next line comes; barsRatio: 2.39 for a wider frame than the plan's
  speakerNames: false, subtitleSize: .044, subtitleWidth: .8, subtitleEdge: .07, subtitleStays: .4, barsRatio: 0,
  skipKeys: ['Space', 'Enter', 'Escape'], skipHold: .6, skipText: 'Hold to skip', fadeOut: .25, fadeIn: .35,
  // movement
  animBlend: .3, loops: ['idle', 'walk', 'run', 'talk', 'breath', 'listen', 'sit_idle']    // glTF has no field for what repeats: names that begin like this do
};
/* Kinds of `hand`; add your own or change these. slow, fast: size (rms) as a share of the picture's width, so that every lens shakes alike; rate, quick: changes a second; roll in degrees; move: the camera's own place,
   as a share of the width at the subject; reach: how far an operator lets the frame drift before he brings it back, and how often (seconds) */
export const HANDS = { tripod: { slow: .0005, rate: .35, fast: .00015, quick: 6, roll: 0, move: 0, reach: 0, every: 1.7 }, held: { slow: .0016, rate: .45, fast: .0005, quick: 5.5, roll: .3, move: .004, reach: .009, every: 1.7 }, mount: { slow: .003, rate: .3, fast: .0013, quick: 8, roll: .2, move: .002, reach: 0, every: 1.7 } };
export const EASES = {};             // name -> (seconds, length) => seconds on the clock of the keys
export const BONES = { head: ['head'], neck: ['neck', 'neck_01', 'neck1'], back: ['upperchest', 'spine2', 'spine_03', 'spine_05', 'chest', 'spine1', 'spine_02', 'spine'], left: ['lefteye', 'eye_l', 'eye.l', 'l_eye', 'facial_l_eye', 'eyel'], right: ['righteye', 'eye_r', 'eye.r', 'r_eye', 'facial_r_eye', 'eyer'] };   // names in small letters, the best first (Godot, Unreal, Mixamo)
const turned = (a, b, f) => { const u = a.turn ?? 0, d = (((b.turn ?? u) - u + 180) % 360 + 360) % 360 - 180; return (u + d * f) * Math.PI / 180; };      // between two directions, the short way round
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, w) => a + (b - a) * w, step = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }, RAD = Math.PI / 180;
const cap = (a, to) => a.map((v, i) => clamp(v, -to[i], to[i])), add = (a, b, k = 1) => a.map((x, i) => x + b[i] * k), sub = (a, b) => a.map((x, i) => x - b[i]), dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = a => Math.hypot(...a), unit = a => { const l = len(a) || 1; return a.map(x => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

// ---------------------------------------------------------------- noise that every player computes alike
const h = (n, s) => { let x = Math.imul(n, 374761393) + Math.imul(s, 668265263) >>> 0; x = Math.imul(x ^ x >>> 13, 1274126177) >>> 0; return ((x ^ x >>> 16) >>> 0) / 2147483647.5 - 1; };
const noise = (x, s) => { const i = Math.floor(x), f = x - i; return 2.5 * (h(i, s) * (1 - f) ** 3 + h(i + 1, s) * (3 * f ** 3 - 6 * f * f + 4) + h(i + 2, s) * (-3 * f ** 3 + 3 * f * f + 3 * f + 1) + h(i + 3, s) * f ** 3) / 6; };   // smooth, no beat, rms about 1
function curve(P, ts, u) {                                       // cubic Hermite, straight on beyond the ends
  const n = P.length; if (n === 1) return P[0]; let i = 0; for (let k = 0; k < n - 1; k++) if (ts[k] <= u) i = k;
  const d = Math.max(1e-6, ts[i + 1] - ts[i]), w = (u - ts[i]) / d, m = (j, k) => { const a = Math.min(j + 1, n - 1), b = Math.max(j - 1, 0); return (P[a][k] - P[b][k]) / Math.max(1e-6, ts[a] - ts[b]); };
  return P[0].map((_, k) => w > 1 ? P[i + 1][k] + m(i + 1, k) * (u - ts[i + 1]) : w < 0 ? P[0][k] + m(0, k) * (u - ts[0]) : (2 * w ** 3 - 3 * w * w + 1) * P[i][k] + (w ** 3 - 2 * w * w + w) * d * m(i, k) + (3 * w * w - 2 * w ** 3) * P[i + 1][k] + (w ** 3 - w * w) * d * m(i + 1, k));
}

/* The plan as numbers, without three.js: the same ones as plan.py. Throws an Error that says what is wrong with a plan. */
export class Plan {
  constructor(d, own = null) {                                    // own(what, time): names that only your game knows
    this.own = own; this.d = d = JSON.parse(typeof d === 'string' ? d : JSON.stringify(d)); this.cast = d.cast || {}; this.things = d.things || {}; this.shots = d.shots || []; let m = 0; this.ground = d.ground === undefined ? 0 : d.ground; this.size = d.size || [1920, 1080]; this.aspect = this.size[0] / this.size[1]; this.fps = d.fps || 30; this.total = 0;
    if (!this.shots.length) throw new Error('the plan has no shots'); const known = n => n in this.cast || n in this.things, ask = (a, where) => { if (!own && typeof a === 'string' && !known(a.split('.')[0])) throw new Error(`${where}: ${a} is neither in cast nor in things`); };
    for (const x of this.shots) { if (typeof x.transition === 'string') x.transition = { kind: x.transition, seconds: 1 }; if (!x.seconds || !x.camera?.length && !(x.eyes_of in this.cast)) throw new Error(`shot ${x.id} needs seconds, and a camera or eyes_of`); x.f0 = this.total; this.total += x.seconds; x.t0 = x.from ?? m; m = this.when(x, x.seconds); for (const k of x.camera || []) { ask(k.look, x.id); if (k.on && !known(k.on)) throw new Error(`${x.id}: camera on ${k.on}, who is neither in cast nor in things`); } [x.focus].flat().forEach(f => ask(f?.on ?? f, x.id)); }
    for (const n in this.cast) { if (!this.cast[n].keys?.length) throw new Error(`${n} has no keys`); this.cast[n].keys.forEach(k => ask(k.look, n)); }
    this.lines = []; let i = 0; for (const x of this.shots) for (const e of x.events || []) { const a = x.f0 + e.t, b = x.f0 + (e.until ?? x.seconds), q = { ...e, shot: x.id, at: a }; this.lines.push({ t: a, n: i++, what: 'event', e: q }); if (e.line) this.lines.push({ t: a, n: i++, what: 'line', e: q, long: b - a }, { t: b, n: i++, what: 'end' }); }
    this.lines.sort((a, b) => a.t - b.t || a.n - b.n);
  }
  // x.f0: second of film at which a shot begins; x.t0: moment of the scene at which it begins. They differ after a `from` or a `speed`
  shotAt(t) { let i = 0; this.shots.forEach((x, k) => { if (t >= x.f0 - 1e-4) i = k; }); return i; }
  when(x, s) { return x.t0 + s * (x.speed ?? 1); }                 // moment of the shot -> moment of the scene
  keyAt(K, T) { let i = 0; K.forEach((k, j) => { if (k.t <= T + 2e-4) i = j; }); return i; }
  box(n) { return this.things[n].box || this.things[n]; }
  thing(n, T) {                                                   // where its middle is and how far it has turned
    const [p, q] = this.box(n), rest = add(p, q).map(v => v / 2), K = this.things[n].keys; if (!K?.length) return { rest, mid: rest, turn: 0 }; const i = this.keyAt(K, T), a = K[i], b = K[Math.min(i + 1, K.length - 1)], f = b.t <= a.t || b.cut ? 0 : clamp((T - a.t) / (b.t - a.t), 0, 1), A = a.at || [0, 0, 0], B = b.at || [0, 0, 0];
    return { rest, mid: rest.map((v, k) => v + mix(A[k], B[k], f)), turn: turned(a, b, f) };
  }
  carried(k, W) { if (!k.on) return k.at; const c = this.cast[k.on] ? this.person(k.on, W) : this.thing(k.on, W), w = k.turns ? c.turn : 0, [x, y, z] = k.at; return add([x * Math.cos(w) + z * Math.sin(w), y, z * Math.cos(w) - x * Math.sin(w)], c.at || c.mid); }      // `turns`: the offset goes round with its carrier
  person(n, T) {
    const c = this.cast[n], K = c.keys, H = c.height ?? 1.75, low0 = c.sits ?? 0; let i = 0; K.forEach((k, j) => { if (k.t <= T + 2e-4) i = j; });
    const a = K[i], b = K[Math.min(i + 1, K.length - 1)], f = b.t <= a.t || b.cut ? 0 : clamp((T - a.t) / (b.t - a.t), 0, 1), at = a.at.map((x, k) => mix(x, b.at[k], f)), turn = turned(a, b, f), face = [Math.sin(turn), 0, Math.cos(turn)], low = mix(a.sits ?? low0, b.sits ?? low0, f), own = c.eyes ?? a.eyes ?? b.eyes;
    if (own) { const p = a.eyes ?? own, r = b.eyes ?? own, q = p.map((v, k) => mix(v, r[k], f)), eyes = [at[0] + face[2] * q[0] + face[0] * q[2], at[1] + q[1], at[2] - face[0] * q[0] + face[2] * q[2]]; return { at, turn, face, h: H, low, eyes, mid: at.map((v, k) => v + (eyes[k] - v) * .6) }; }      // lying, riding, a dragon: where the eyes are is said (to the left, up, to the front)
    return { at, turn, face, h: H, low, eyes: add([at[0], at[1] + H * .936 - low, at[2]], face, .09), mid: [at[0], at[1] + H * .55 - low, at[2]] };
  }
  point(x, T) { const mine = this.own?.(x, T); if (mine) return mine; if (typeof x !== 'string') return x; const [n, part] = x.split('.'); if (this.cast[n]) { const q = this.person(n, T); return part === 'eyes' ? q.eyes : q.mid; } return this.thing(n, T).mid; }
  focus(x, s) {
    const f = x.focus || x.see?.[0], T = this.when(x, s); if (!f) return null;
    if (Array.isArray(f) && typeof f[0] === 'object') { let i = 0; f.forEach((k, j) => { if (k.t <= s) i = j; }); const a = f[i], b = f[Math.min(i + 1, f.length - 1)], w = b.t <= a.t ? 0 : step(a.t, b.t, s), p = this.point(b.on, T); return this.point(a.on, T).map((v, k) => mix(v, p[k], w)); }
    return this.point(f, T);
  }
  camera(x, s) {                                                  // where the camera is at s seconds of a shot, before the hand
    if (!x.camera?.length) { const W = this.when(x, s), me = this.person(x.eyes_of, W), k = this.cast[x.eyes_of].keys.findLast(k => 'look' in k && k.t <= W + 2e-4)?.look ?? null, d = k === null ? me.face : unit(sub(this.point(k, W), me.eyes)); return { at: me.eyes, look: add(me.eyes, d, 2), lens: x.lens ?? 35, roll: 0 }; }      // nothing said: what these eyes see
    const K = x.camera, T = x.seconds, q = clamp(s / T, 0, 1), e = x.ease || 'through', u = EASES[e] && K.length > 1 ? EASES[e](s, T) : e === 'through' || K.length < 2 ? s : e === 'settle' ? (s < 0 ? 1.4 * s : s > T ? T + .6 * (s - T) : .6 * s + .4 * T * (1 - (1 - q) ** 2)) : T * q * q * (3 - 2 * q);
    const v = curve(K.map(k => [...this.carried(k, this.when(x, s)), ...this.point(k.look, this.when(x, s)), k.lens ?? x.lens ?? 35, k.roll ?? 0]), K.map(k => k.t ?? 0), u); return { at: v.slice(0, 3), look: v.slice(3, 6), lens: v[6], roll: v[7] };
  }
  sway(x, s) {                                                    // across, up (shares of the width), roll (degrees), own movement across, up. A function of time only: a picture out of order is the same picture
    const o = [0, 0, 0, 0, 0]; if (!HANDS[x.hand || 'tripod']) return o; const H = { slow: 0, rate: .4, fast: 0, quick: 6, roll: 0, move: 0, reach: 0, every: 1.7, ...HANDS[x.hand || 'tripod'] }; let seed = 2166136261; for (const c of String(x.id ?? '')) seed = Math.imul(seed ^ c.codePointAt(0), 16777619) >>> 0; seed &= 0xFFFFFF;
    const gust = clamp(noise(s * .45, seed + 1) * .9 + .1, .1, 1.6); for (const k of [0, 1]) { o[k] = H.slow * noise(s * H.rate, seed + 2 + k) + H.fast * gust * noise(s * H.quick, seed + 4 + k); o[3 + k] = H.move * noise(s * H.rate * .8, seed + 6 + k); } o[2] = H.roll * noise(s * H.rate * .6, seed + 8);
    if (H.reach) {                                                // the operator: the frame drifts off, is noticed after a second or two and brought back in a third of a second, a little too far
      const P = [], ts = [], j = Math.floor(s / H.every); for (let i = j - 2; i < j + 3; i++) { const c = (i + .3 * h(i, seed + 10)) * H.every, a = h(i, seed + 11), b = .6 * h(i, seed + 12); ts.push(c, c + .32 + .12 * h(i, seed + 13)); P.push([a, b], [-.18 * a + .15 * h(i, seed + 14), -.18 * b + .1 * h(i, seed + 15)]); }
      const v = curve(P, ts, s); o[0] += H.reach * v[0]; o[1] += H.reach * v[1];
    }
    return o;
  }
  // the camera with its hand: place, three directions, lens, depth of the focus
  view(x, s, hand = 1) {
    const c = this.camera(x, s); let f = unit(sub(c.look, c.at)), fp = this.focus(x, s); const deep = fp ? dot(sub(fp, c.at), f) : len(sub(c.look, c.at)), wide = 36 / c.lens, roll = (r, u, d) => { const a = Math.cos(d * RAD), b = Math.sin(d * RAD); return [r.map((v, i) => v * a + u[i] * b), u.map((v, i) => v * a - r[i] * b)]; }, r0 = unit(cross(f, Math.abs(f[1]) < .9999 ? [0, 1, 0] : [0, 0, -1]));   // straight down or up: the top of the picture is -z
    let [r, u] = roll(r0, cross(r0, f), c.roll), at = c.at; const o = this.sway(x, s).map(v => v * hand); if (o.some(v => v)) { const m = Math.min(wide * Math.max(deep, .1), 6); at = add(add(at, r, o[3] * m), u, o[4] * m); f = unit(add(add(f, r, o[0] * wide), u, o[1] * wide)); r = unit(add(r, f, -dot(r, f))); [r, u] = roll(r, cross(r, f), o[2]); }
    return { at, f, r, u, lens: c.lens, deep, fstop: x.fstop || 0 };
  }
}

const COLOURS = ['#e8a33d', '#5aa9e6', '#7bd389', '#e36588', '#b39ddb', '#f2e863'], GREYS = ['#7f8896', '#b9b2a2', '#8d9a94', '#a39bab', '#97a3b5'];

export class CutscenePlayer extends EventTarget {
  constructor(THREE, options = {}) { super(); this.T3 = THREE; Object.assign(this, DEFAULTS, options); this.clock = true; this.speed = 1; this.paused = false; this.playing = false; this.t = 0; this.total = 0; this.shot = -1; this.focus = null; this.camera = null; }
  _mine(part, on, ...args) { const f = this.replace[part]; if (f) { f(...args); return false; } return on; }      // does the player do this part itself? If the page replaced it, the page's code is called
  get _leads() { return this.moveCamera && !this.replace.camera; }
  on(name, f) { this.addEventListener(name, e => f(e.detail)); return this; }
  _send(name, detail = {}) { this.dispatchEvent(Object.assign(new Event(name), { detail })); }

  /* what: URL of a scene.json or its object. nodes: cast name -> Object3D (with .animations), a loaded glTF, or {object, animations}. camera: the game's; without one the player makes its own (this.camera), which the page renders with.
     The promise ends with `finished`; one that begins to play at once needs an object, not an address. */
  play(what, nodes = {}, camera = null) {
    if (typeof what === 'string' && !/^\s*\{/.test(what)) return fetch(what).then(r => { if (!r.ok) throw new Error(`${what}: ${r.status}`); return r.json(); }).then(d => this.play(d, nodes, camera));
    if (this.playing) this.stop(); this.plan = new Plan(what, this.replace.point); const T = this.T3; this.total = this.plan.total; this.playing = true; this.skipped = false; this.shot = -1; this._leave = ''; this._told = {}; this._keys = {}; this._hidden = ''; this._keptFor = -1; this.now = 0; this._hold = this._hint = this._open = 0; this._held = false; this._fresh = true; this._wall = null;
    this.camera = camera || new T.PerspectiveCamera(50, this.plan.aspect, .05, 500); this._back = { p: this.camera.position.clone(), q: this.camera.quaternion.clone(), fov: this.camera.fov, own: !camera }; this.world = this.origin || new T.Matrix4();
    this._ui(); this._cast(nodes); const done = new Promise(r => this._done = r); this.seek(0); return done;
  }
  /* Jump to a time. Signals that lie between are not sent, except shot_started. With a shot (its id) the time is that shot's own clock. */
  seek(time, inShot) { if (!this.playing) return; const L = this.plan.lines, at = inShot === undefined ? -1 : this.plan.shots.findIndex(x => x.id === inShot); this._leave = ''; this._open = 0; this.t = at >= 0 ? time + this.plan.shots[at].f0 : clamp(time, 0, this.total); this._show(at); this._next = L.findIndex(l => l.t >= this.t - 1e-4); if (this._next < 0) this._next = L.length; }
  pause() { this.paused = true; } resume() { this.paused = false; this._wall = null; }
  skip() { if (this.playing && !this._leave) { this.skipped = true; this._leave = 'dark'; this._u = 0; } }      // what a held key does: short fade, end state, `finished`
  stop() { if (this.playing) { this._giveBack(); this._clean(); this._done?.(); } }                              // breaks off, without `finished`
  update(dt) {
    if (!this.playing) return; if (dt === undefined) { const n = performance.now() / 1000; dt = this._wall === null ? 0 : n - this._wall; this._wall = n; }
    if (this._fresh) { dt = 0; this._fresh = false; }                                                            // the first picture is time 0
    this._ringStep(dt);
    if (this._leave === 'dark') { this._u += dt / Math.max(.001, this.fadeOut); this._dark(Math.min(1, this._u)); if (this._u >= 1) { this._leave = 'light'; this._u = 0; this._endState(); this._giveBack(); this._finish(false); } return; }
    if (this._leave === 'light') { this._u += dt / Math.max(.001, this.fadeIn); this._dark(1 - Math.min(1, this._u)); if (this._u >= 1) this._clean(); return; }   // the game plays already; only the black goes away
    if (this._leave === 'blend') { this._u += dt / this.blendOut; this._anim(this.now + this._u * this.blendOut); this._home(step(0, 1, this._u)); if (this._u >= 1) { this._giveBack(); this._finish(); } return; }
    if (!this.clock || this.paused) return; this.t += Math.min(dt, this.longestStep) * this.speed;
    if (this.t >= this.total - 1e-4) { this.t = this.total; this._fire(); this._endState(); if (this.blendOut > 0 && this._leads) { this._leave = 'blend'; this._u = 0; this._home(0); } else { this._giveBack(); this._finish(); } return; }
    this._show(); this._fire();
  }
  _finish(clean = true) { if (clean) this._clean(); this._send('finished', { skipped: this.skipped }); this._done?.(); }
  _fire() { const L = this.plan.lines; while (this.playing && this._next < L.length && L[this._next].t <= this.t + 1e-4) { const l = L[this._next++]; if (l.what === 'event') this._send('event', l.e); else if (l.what === 'line') this._send('line_started', { who: l.e.who, text: l.e.line, seconds: l.long }); else this._send('line_ended'); } }

  // ---------------------------------------------------------------- one moment
  _show(at = -1) {
    const P = this.plan; if (at < 0) at = P.shotAt(this.t); const x = P.shots[at], s = this.t - x.f0, how = x.transition || null;
    if (this.transitions && !this.replace.transition && how?.kind === 'dissolve' && at && s < (how.seconds ?? 1) && this._keptFor !== at) { this._keepPicture(P.shots[at - 1]); this._keptFor = at; }
    if (at !== this.shot) { this.shot = at; this._send('shot_started', { id: x.id ?? String(at), shot: x }); if (x.hand && x.hand !== 'still' && !HANDS[x.hand]) this._tell(`no hand called ${x.hand}: the camera stands still. Add it to HANDS`); if (how) this._send('transition', { kind: how.kind, what: how }); }
    this._throughEyesOf(x.eyes_of || ''); this._moment(x, s); this._between(at, s, how); this._overlay();
  }
  _moment(x, s) {
    const T = this.T3; this.now = this.plan.when(x, s);
    const v = this.plan.view(x, s, this.hand), m = new T.Matrix4().makeBasis(new T.Vector3(...v.r), new T.Vector3(...v.u), new T.Vector3(...v.f).negate()).setPosition(...v.at).premultiply(this.world);
    if (this._mine('camera', this.moveCamera, m, v, x, s)) { this._place(this.camera, m); this.camera.fov = 2 / RAD * Math.atan(18 / v.lens / Math.min(this.camera.aspect, this.plan.aspect)); this.camera.updateProjectionMatrix(); }   // what was planned is always inside: a wider window shows more at the sides, a narrower one above and below
    this.focus = { distance: v.deep, fstop: v.fstop, lens: v.lens, disc: v.fstop ? v.lens ** 2 / (v.fstop * Math.max(1, v.deep * 1000 - v.lens)) / 36 : 0 };
    this._stand(this.now); this._anim(this.now);
  }
  // ---------------------------------------------------------------- from one shot to the next
  _between(at, s, how) {
    const S = this.plan.shots, long = how?.seconds ?? 1; let black = 0; if (how && !this._mine('transition', this.transitions, how.kind, how, s)) how = null; const kind = k => k?.kind === 'dissolve' && !this.render ? 'fade' : k?.kind, next = this.transitions && !this.replace.transition && S[at + 1]?.transition;
    if (kind(how) === 'fade') black = 1 - step(0, long / 2, s); if (next && kind(next) === 'fade') black = Math.max(black, 1 - step(0, (next.seconds ?? 1) / 2, S[at].seconds - s)); this._dark(black); const k = this._el?.kept; if (k) k.style.opacity = how?.kind === 'dissolve' && this._keptFor === at ? 1 - step(0, long, s) : 0;
  }
  _keepPicture(before) {                                          // the end of the shot before is drawn once more, then it lies over the new shot and goes
    const c = this._el?.kept, from = this.dom?.querySelector('canvas:not([data-kept])'); if (!this.render || !c || !from) return this._tell('a dissolve needs `render` and `dom`: it becomes a fade'); this._throughEyesOf(before.eyes_of || ''); this._moment(before, before.seconds); this.render(); c.width = from.width; c.height = from.height; c.getContext('2d').drawImage(from, 0, 0);
  }
  _throughEyesOf(who) {
    if (this._hidden === who) return; for (const [n, on] of [[this._hidden, false], [who, true]]) { const q = this.people[n]; if (!q || !this.eyesOfHides) continue; if (q.doll || !q.bones || this.eyesOfHides === 'body') { if (on) { q.seen = q.node.visible; q.node.visible = false; } else q.node.visible = q.seen; } else { const b = q.bones.head.b; if (on) { q.big = b.scale.clone(); b.scale.setScalar(.001); } else b.scale.copy(q.big); q.headless = on; } } this._hidden = who;
  }

  _stand(T, toLast) { const t = this.T3; for (const n in this.people) { const p = this.plan.person(n, toLast ? Math.max(T, this.plan.cast[n].keys.at(-1).t) : T), q = this.people[n], m = new t.Matrix4().compose(new t.Vector3(...p.at), new t.Quaternion().setFromAxisAngle(new t.Vector3(0, 1, 0), p.turn), q.scale).premultiply(this.world); if (this._mine('cast', this.moveCast, n, q.node, m)) this._place(q.node, m); }
    for (const n in this.moving) { const p = this.plan.thing(n, toLast ? Math.max(T, this.plan.things[n].keys.at(-1).t) : T), q = this.moving[n], m = new t.Matrix4().makeRotationY(p.turn).setPosition(...p.mid).multiply(new t.Matrix4().makeTranslation(...p.rest.map(v => -v))).multiply(q.start).premultiply(this.world); if (this._mine('cast', this.moveCast, n, q.node, m)) this._place(q.node, m); }
    for (const n in this.plan.cast) { const K = this.plan.cast[n].keys, i = toLast ? K.length - 1 : this.plan.keyAt(K, T + 1e-4); if (this._keys[n] !== i) { this._keys[n] = i; this._send('cast_key', { who: n, key: K[i] }); } }
  }
  _place(o, m) { if (o.parent) { o.parent.updateWorldMatrix(true, false); m.premultiply(o.parent.matrixWorld.clone().invert()); } m.decompose(o.position, o.quaternion, o.isCamera ? new this.T3.Vector3() : o.scale); o.updateMatrixWorld(); }

  // ---------------------------------------------------------------- cast
  _cast(nodes) {
    const T = this.T3; this.people = {}; this.moving = {}; this._stage = new T.Group(); this._stage.applyMatrix4(this.world); let i = 0; const alone = !Object.keys(nodes).length;
    for (const n in this.plan.cast) {
      const g = nodes[n], node = g?.object || g?.scene || g, q = { node, looks: this._looks(n), mine: [] }; if (!node && this.blocks === 'none') continue; if (!node) { this._doll(n, COLOURS[i++ % 6], q); this._stage.add(q.node); this.people[n] = q; q.scale = new T.Vector3(1, 1, 1); continue; }
      i++; q.scale = node.getWorldScale(new T.Vector3()); this.people[n] = q; const clips = g.animations?.length ? g.animations : node.animations; if (clips?.length) { q.mixer = new T.AnimationMixer(node); q.acts = this._acts(n, clips, q); } else this._tell(`${n} has no animations and stands still`); this._face(n, q);
    }
    for (const n in nodes) { const o = nodes[n].object || nodes[n].scene || nodes[n]; if (this.plan.things[n]) { if (this.plan.things[n].keys?.length) { o.updateWorldMatrix(true, false); this.moving[n] = { node: o, start: this.world.clone().invert().multiply(o.matrixWorld) }; } } else if (!this.plan.cast[n]) this._tell(`${n} is neither in the plan's cast nor in its things`); }      // it stands where the box stands and moves as the box does
    if (this.blocks === 'all' || (this.blocks === 'auto' && alone)) this._boxes(nodes); this.stage?.add(this._stage);
  }
  _acts(n, clips, q) {                                             // [from when, movement, where its own clock stands at 0]. A key that repeats `do` goes on; `does` in an event lies over it until the event ends
    const find = (want, tell) => { if (!want) return null; const c = clips.find(c => c.name === want) || clips.find(c => c.name.toLowerCase().split(/[|/]/).pop() === want.toLowerCase()); if (!c && tell) this._tell(`${n} has no movement called ${want}; there are: ${clips.map(c => c.name).join(', ')}`); return c || null; };
    const base = [], over = [], cuts = new Set(), out = []; for (const k of this.plan.cast[n].keys) { const c = find(k.do, true); if (c && base.at(-1)?.[1] !== c) { const s = base.length ? k.t : Math.min(0, k.t); base.push([s, c, s]); cuts.add(s); } }
    for (const x of this.plan.shots) for (const e of x.events || []) if (e.who === n && (e.does || e.line)) { const c = e.line && find(`talk_${x.id}_${x.events.filter(q => q.line).indexOf(e) + 1}`) || find(e.does), s = this.plan.when(x, e.t), b = this.plan.when(x, e.until ?? x.seconds); if (c) { over.push([s, c, s, b]); cuts.add(s); cuts.add(b); } }
    for (const s of [...cuts].sort((a, b) => a - b)) { const now = over.findLast(o => o[0] <= s && s < o[3]) || base.findLast(b => b[0] <= s); if (now && out.at(-1)?.[1] !== now[1]) out.push([s, now[1], now[2]]); }
    for (const a of out) { a[3] = q.mixer.clipAction(a[1]); a[4] = this.loops.some(l => a[1].name.toLowerCase().split(/[|/]/).pop().startsWith(l)); } return out;
  }
  _anim(T) {                                                       // set from the time alone, so jumping needs no special care
    for (const n in this.people) {
      const q = this.people[n]; this._undo(q); if (q.acts?.length) {
        const S = q.acts; let j = S.findLastIndex(a => a[0] <= T); if (j < 0) j = 0; if (this._mine('anim', this.animate, n, q.node, S[j][1], T - S[j][2])) {
        const w = j ? step(0, 1, (T - S[j][0]) / this.animBlend) : 1;
        for (const a of new Set(S.map(a => a[3]))) { a.enabled = true; a.paused = false; a.clampWhenFinished = true; if (!a.isRunning()) a.play(); a.setEffectiveWeight(0); }
        for (const [a, k] of [[S[j], w], [S[j - 1], 1 - w]]) if (a && k > 0) { const d = a[1].duration, p = Math.max(0, T - a[2]); a[3].time = a[4] ? p % d : Math.min(p, d); a[3].setEffectiveWeight(k); }
        q.mixer.update(0); }
      }
      if (q.looks.length || q.shapes?.length) this._look(n, q, T, 1 - this._open);
    }
  }
  _tell(what) { if (!this._told[what]) { this._told[what] = 1; console.warn('cutscene: ' + what); } }

  // ---------------------------------------------------------------- gaze: eyes first, then the head, the upper back last and least
  _looks(n) { const out = [], K0 = this.plan.cast[n].keys[0]; if (this.gaze && !('look' in K0)) out.push([Math.min(0, K0.t), null, this.headTime[0], 0]); if (this.gaze) for (const k of this.plan.cast[n].keys) if ('look' in k && !(out.length && JSON.stringify(out.at(-1)[1]) === JSON.stringify(k.look))) { const s = out.length ? k.t : Math.min(0, k.t); let far = 0; if (out.length) { const a = this._angles(n, k.look, s), b = this._angles(n, out.at(-1)[1], s); far = Math.hypot(a[0] - b[0], a[1] - b[1]); } out.push([s, k.look, mix(...this.headTime, clamp(far / 90, 0, 1)), k.cut ? 0 : far, !!k.cut]); } return out; }
  _lift(who) { const n = typeof who === 'string' ? who.split('.')[0] : ''; return n && (n === who || who.endsWith('.eyes')) ? this.people?.[n]?.lift || 0 : 0; }      // a model whose eyes are not where the plan has them: people still meet each other's eyes
  _angles(n, what, T) { if (what === null) return [0, 0]; const p = this.plan.person(n, T), d = sub(this.plan.point(what, T), p.eyes), c = Math.cos(p.turn), s = Math.sin(p.turn), x = d[0] * c - d[2] * s, z = d[0] * s + d[2] * c, y = d[1] + this._lift(what) - this._lift(n); return [Math.atan2(x, z) / RAD, Math.atan2(y, Math.hypot(x, z)) / RAD]; }   // to the person's left and up, from straight ahead, in degrees
  _gaze(n, T) {                                                   // a function of time only: each new look is laid over the one before with its own weight
    const g = { eyes: [0, 0], head: [0, 0], back: [0, 0], aim: 0, blink: 0, near: 0 }, to = (k, a, w) => { g[k] = g[k].map((v, i) => mix(v, a[i], w)); };
    this.people[n].looks.forEach(([s, what, d, far, cut], i) => { const e = T - s; if (e < 0 && i) return; const a = this._angles(n, what, T), w = i && !cut ? [step(0, this.eyesTime, e), step(this.headDelay, this.headDelay + d, e), step(this.backDelay, this.backDelay + d + .2, e)] : [1, 1, 1]; to('eyes', a, w[0]); to('head', cap(a.map(v => v * this.headShare), this.headReach), w[1]); to('back', cap(a.map(v => v * this.backShare), this.backReach), w[2]); g.near = mix(g.near, what === null ? 0 : Math.atan(this.eyesApart / 2 / Math.max(.05, len(sub(this.plan.point(what, T), this.plan.person(n, T).eyes)))) / RAD, w[0]); g.aim = mix(g.aim, what === null ? 0 : 1, w[0]); if (i && far > this.blinkFrom) g.blink = Math.max(g.blink, step(0, .07, e) * (1 - step(.1, .24, e))); });
    return g;
  }
  _mien(n, T) {                                                   // face shapes and weights: every `face` is laid over the one before; {} lets it go
    const out = {}; let first = true; for (const k of this.plan.cast[n].keys) { if (!('face' in k)) continue; if (k.t > T && !first) break; const to = k.face || {}, w = first && k.t <= 0 ? 1 : step(0, this.faceTime, T - k.t); first = false; for (const f of new Set([...Object.keys(out), ...Object.keys(to)])) out[f] = mix(out[f] || 0, to[f] || 0, w); } return out;
  }
  _face(n, q) {
    q.shapes = []; q.full = {}; const asked = new Set(this.plan.cast[n].keys.flatMap(k => Object.keys(k.face || {}))); q.node.traverse(o => { for (const s in o.morphTargetDictionary || {}) if (asked.has(s) || (this.gaze && /^eye(Look|Blink)/.test(s))) q.shapes.push({ o, i: o.morphTargetDictionary[s], s, left: s.endsWith('Left') }); });
    for (const m of q.shapes) if (m.s.startsWith('eyeLook')) { const a = this.eyeShapeDegrees || this._shapeTurn(m); if (a) q.full[m.s] = a; } for (const f of asked) if (!q.shapes.some(m => m.s === f)) this._tell(`${n} has no face shape called ${f}`);
    const T = this.T3, all = [], found = {}, clean = s => s.toLowerCase().replace(/^.*:/, '').replace(/^mixamorig_?\d*_?/, ''); q.node.updateWorldMatrix(true, true); q.node.traverse(o => { if (o.isBone || o.type === 'Bone') all.push(o); });
    for (const part in BONES) for (const want of BONES[part]) if (!found[part]) found[part] = all.find(b => clean(b.name) === want); if (!found.head) { if (q.looks.length) this._tell(`${n} has no bone called Head: the gaze stays as it is`); return; }
    // at rest everybody looks along +z of the model: how each bone lies then is taken from the skin's bind pose, not from whatever it does now
    const inv = q.node.matrixWorld.clone().invert(); let sk; q.node.traverse(o => { if (o.isSkinnedMesh && !sk && o.skeleton.bones.includes(found.head)) sk = o; }); const rest = b => { const i = sk ? sk.skeleton.bones.indexOf(b) : -1, m = i < 0 ? b.matrixWorld.clone() : sk.bindMatrix.clone().invert().multiply(sk.skeleton.boneInverses[i].clone().invert()).premultiply(sk.matrixWorld); return m.premultiply(inv); };
    q.bones = {}; for (const p in found) if (found[p]) { const m = rest(found[p]), r = new T.Quaternion(), at = new T.Vector3(); m.decompose(at, r, new T.Vector3()); q.bones[p] = { b: found[p], rest: r, at }; }
    const L = q.bones.left, R = q.bones.right, has = (L && R ? (L.at.y + R.at.y) / 2 : q.bones.head.at.y + .075 / q.scale.y) * q.scale.y, c = this.plan.cast[n], plan = (c.height ?? 1.75) * .936; if (!c.sits && !c.eyes) q.lift = has - plan;
    if (Math.abs(has - plan) > .05) this._tell(`the eyes of ${n} are ${has.toFixed(2)} m high, the plan has them at ${plan.toFixed(2)}: with "height": ${(has / .936).toFixed(2)} the camera would meet them`); if (q.looks.length && !L && !q.shapes.length) this._tell(`${n} has neither eye bones nor eyeLook shapes: only the head follows`);
  }
  _shapeTurn({ o, i, s }) {                                       // degrees a shape turns an eyeball by: the best fitting rotation of the points it moves; 0 if they do not turn like a ball
    const P = o.geometry.attributes.position, Q = o.geometry.morphAttributes.position?.[i]; if (!Q || P.count > 6000) return 0; const get = /In|Out/.test(s) ? 'getX' : 'getY', a = [], rel = o.geometry.morphTargetsRelative;      // more points: skin and lashes, not eyeballs
    for (let k = 0; k < P.count; k++) { const z = P.getZ(k), x = P[get](k), u = Q.getZ(k) + (rel ? z : 0), v = Q[get](k) + (rel ? x : 0); if (Math.hypot(Q.getX(k) + (rel ? 0 : -P.getX(k)), Q.getY(k) + (rel ? 0 : -P.getY(k)), u - z) > 1e-5) a.push([z, x, u, v]); } if (a.length < 20) return 0;
    const m = [0, 1, 2, 3].map(k => a.reduce((t, p) => t + p[k], 0) / a.length); let c = 0, d = 0, off = 0, big = 0; for (const p of a) { p.forEach((v, k) => { p[k] = v - m[k]; }); c += p[0] * p[2] + p[1] * p[3]; d += p[0] * p[3] - p[1] * p[2]; } const w = Math.atan2(d, c), C = Math.cos(w), S = Math.sin(w);
    for (const p of a) { off += (p[0] * C - p[1] * S - p[2]) ** 2 + (p[0] * S + p[1] * C - p[3]) ** 2; big += p[0] ** 2 + p[1] ** 2; } return off < big * .01 && Math.abs(w) > .05 ? Math.abs(w) / RAD : 0;
  }
  _undo(q) { for (const m of q.mine) if (m.q ? m.b.quaternion.equals(m.q) : m.o.morphTargetInfluences[m.i] === m.v) { if (m.q) m.b.quaternion.copy(m.was); else m.o.morphTargetInfluences[m.i] = m.was; } q.mine = []; }      // the mixer writes only what changes: take our own part away first
  _turned(a) { const T = this.T3; return new T.Quaternion().setFromAxisAngle(new T.Vector3(0, 1, 0), a[0] * RAD).multiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(1, 0, 0), -a[1] * RAD)); }
  _look(n, q, T, share) {
    const t3 = this.T3, g = this._gaze(n, T), sum = (a, b, k) => [(a[0] + b[0] * k) * share, (a[1] + b[1] * k) * share], lim = e => cap(e, this.eyesReach).map(v => v * g.aim * share); if (!this._mine('gaze', true, n, q.node, g)) return; const near = g.near * g.aim * share;
    if (q.doll) { const a = sum(g.back, g.head, 1); q.doll.quaternion.copy(this._turned(a)); const e = lim(sub(g.eyes, a)); q.eyes.forEach((o, i) => o.quaternion.copy(this._turned([e[0] + near * (1 - 2 * i), e[1]]))); return; } const face = this._mien(n, T), lay = (left, right, eyes) => { for (const m of q.shapes) { const w = m.o.morphTargetInfluences, was = w[m.i], to = m.left ? left : right, x = m.left ? to[0] : -to[0]; let k = (face[m.s] || 0) * share; if (m.s.startsWith('eyeBlink')) k = Math.max(k, g.blink * share - was); else if (eyes && m.s.startsWith('eyeLook')) k += Math.max(0, /Up/.test(m.s) ? to[1] : /Down/.test(m.s) ? -to[1] : /Out/.test(m.s) ? x : -x) / (q.full[m.s] || 30); if (!k) continue; w[m.i] = clamp(was + k, 0, 1); q.mine.push({ o: m.o, i: m.i, was, v: w[m.i] }); } };      // what the animation writes stays underneath
    if (!q.bones || !q.looks.length) return lay([0, 0], [0, 0], false);
    q.node.updateWorldMatrix(true, true); const body = q.node.getWorldQuaternion(new t3.Quaternion()).invert(), here = b => b.getWorldQuaternion(new t3.Quaternion()).premultiply(body), set = (o, want) => { const was = o.b.quaternion.clone(); o.b.parent.updateWorldMatrix(true, false); o.b.quaternion.copy(here(o.b.parent).invert().multiply(want)); q.mine.push({ b: o.b, was, q: o.b.quaternion.clone() }); o.b.updateMatrixWorld(true); };   // works in the body's own directions, so it does not matter how the bones' axes lie
    const B = q.bones, turn = { back: sum(g.back, g.head, 0), neck: sum(g.back, g.head, .4), head: sum(g.back, g.head, 1) }, was = {}; for (const p in turn) if (B[p]) was[p] = here(B[p].b); for (const p in turn) if (B[p]) set(B[p], this._turned(turn[p]).multiply(was[p]));
    // the eyes are aimed from where the head really is now: it may nod and sway with the animation, the look stays on its goal
    const now = here(B.head.b).multiply(B.head.rest.clone().invert()), d = new t3.Vector3(0, 0, 1).applyQuaternion(this._turned(g.eyes)).applyQuaternion(now.clone().invert()), e = lim([Math.atan2(d.x, d.z) / RAD, Math.asin(clamp(d.y, -1, 1)) / RAD]);
    const each = { left: [e[0] - near, e[1]], right: [e[0] + near, e[1]] }; for (const p in each) if (B[p]) set(B[p], now.clone().multiply(this._turned(each[p])).multiply(B[p].rest));
    lay(each.left, each.right, !B.left);
  }

  // ---------------------------------------------------------------- stand-ins
  _part(to, geo, at, color, size) { const T = this.T3, m = new T.Mesh(geo, new T.MeshStandardMaterial({ color, roughness: .8 })); m.position.set(...at); if (size) m.scale.set(...size); m.castShadow = m.receiveShadow = true; to.add(m); return m; }
  _doll(n, col, q) {
    const T = this.T3, c = this.plan.cast[n], H = c.height ?? 1.75, y = H * .936 - (c.sits ?? 0), o = q.node = new T.Group(), ball = new T.SphereGeometry(.5, 28, 20), C = k => new T.Color(col).multiplyScalar(k), long = Math.max(.45, y - .145), head = q.doll = new T.Group(); head.position.y = y; o.add(head);
    this._part(o, new T.CapsuleGeometry(.21, long - .42, 8, 24), [0, long / 2, 0], C(.42), [1, 1, .62]); this._part(o, new T.CylinderGeometry(.048, .056, .2, 16), [0, y - .16, 0], C(.6)); this._part(head, ball, [0, .015, 0], C(1), [.165, .235, .19]); this._part(head, new T.BoxGeometry(.024, .05, .05), [0, -.025, .108], new T.Color(col).lerp(new T.Color('#fff'), .25));
    q.eyes = [-1, 1].map(s => { const e = new T.Group(); e.position.set(s * .033, .005, .074); head.add(e); this._part(e, ball, [0, 0, 0], '#ffffff', [.034, .034, .034]); this._part(e, ball, [0, 0, .0125], '#000000', [.016, .016, .016]); return e; }); if (this.labels) this._name(o, n, [0, y + .24, 0], col);
  }
  _name(to, text, at, col) {
    if (typeof document === 'undefined') return; const T = this.T3, c = document.createElement('canvas'), g = c.getContext('2d'), font = '600 44px system-ui,sans-serif'; g.font = font; c.width = Math.ceil(g.measureText(text).width) + 24; c.height = 64; g.font = font; g.lineWidth = 9; g.lineJoin = 'round'; g.strokeStyle = '#000b'; g.fillStyle = col; g.textBaseline = 'middle'; g.strokeText(text, 12, 32); g.fillText(text, 12, 32);
    const map = new T.CanvasTexture(c); map.colorSpace = T.SRGBColorSpace; const s = new T.Sprite(new T.SpriteMaterial({ map, depthTest: false, sizeAttenuation: false, transparent: true })); s.position.set(...at); s.renderOrder = 9; s.userData.tall = .05; s.userData.wide = c.width / 64; to.add(s); (this._names ??= []).push(s);
  }
  _boxes(given) {
    const T = this.T3, S = this._stage; Object.entries(this.plan.things).forEach(([n], i) => { if (given[n]) return; const [a, b] = this.plan.box(n), s = sub(b, a).map(v => Math.max(.004, Math.abs(v))), mid = add(a, b).map(v => v / 2), o = new T.Group(), m = this._part(o, new T.BoxGeometry(...s), [0, 0, 0], GREYS[i % 5]); o.position.set(...mid); S.add(o); if (this.plan.things[n].keys?.length) this.moving[n] = { node: o, start: new T.Matrix4().makeTranslation(...mid) }; m.add(new T.LineSegments(new T.EdgesGeometry(m.geometry), new T.LineBasicMaterial({ color: '#2a2e36' }))); if (this.labels) this._name(o, n, [0, 0, 0], '#dfe5ee'); });
    if (this.plan.ground !== null) { const f = this._part(S, new T.PlaneGeometry(60, 60), [0, this.plan.ground - .006, 0], '#333841'), grid = new T.GridHelper(30, 30, '#565e6b', '#474e5a'); f.rotation.x = -Math.PI / 2; f.castShadow = false; grid.position.y = this.plan.ground; S.add(grid); }
    const l = new T.DirectionalLight('#fff', 2.2); l.position.set(3, 7, 4.5); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); Object.assign(l.shadow.camera, { left: -7, right: 7, top: 7, bottom: -7, far: 25 }); l.shadow.normalBias = .02; S.add(l, l.target, new T.HemisphereLight('#b8c8e0', '#3a3d44', 1.5));
  }

  // ---------------------------------------------------------------- the end
  _endState() { const z = this.plan.shots.at(-1); this.now = this.plan.when(z, z.seconds); for (const n in this.people) { const K = this.plan.cast[n].keys, T = Math.max(this.now, K.at(-1).t); if (!this.skipped && len(sub(this.plan.person(n, T).at, this.plan.person(n, this.now).at)) > .05) this._tell(`${n} is still on the way when the scene ends and is put to the last key`); } this._stand(this.now, true); if (this.skipped) this._anim(this.now); }
  _home(w) { const c = this.camera, b = this._back; this._from ??= { p: c.position.clone(), q: c.quaternion.clone(), fov: c.fov }; if (!b.own) { c.position.lerpVectors(this._from.p, b.p, w); c.quaternion.slerpQuaternions(this._from.q, b.q, w); c.fov = mix(this._from.fov, b.fov, w); c.updateProjectionMatrix(); } this.focus.disc *= 1 - w; this._open = w; this._overlay(); }
  _giveBack() { const c = this.camera, b = this._back; this._throughEyesOf(''); for (const n in this.people) this._undo(this.people[n]); if (!b.own && this._leads) { c.position.copy(b.p); c.quaternion.copy(b.q); c.fov = b.fov; c.updateProjectionMatrix(); c.updateMatrixWorld(); } this._stage.removeFromParent(); this._stage.traverse(o => { o.geometry?.dispose?.(); o.material?.map?.dispose(); o.material?.dispose?.(); }); this._names = null; this.people = {}; this.moving = {}; this._from = null; this._keptFor = -1; this.focus = null; if (this._el) { this._el.bars.hidden = true; this._el.say.textContent = ''; this._el.ring.hidden = true; this._el.kept.remove(); } }
  _clean() { this.playing = false; this._leave = ''; this._off?.abort(); this._el?.root.remove(); this._el = null; }

  // ---------------------------------------------------------------- on the picture: HTML over the canvas
  _ui() {
    this._el?.root.remove(); this._off?.abort(); this._off = new AbortController(); this._el = null; if (!this.dom) return; const E = (css, to, tag = 'div') => { const e = document.createElement(tag); e.style.cssText = css; to?.append(e); return e; }, root = E('position:absolute;inset:0;overflow:hidden;pointer-events:none;z-index:5', this.dom), bars = E('position:absolute;box-shadow:0 0 0 9999px #000', root);
    const kept = E('position:absolute;inset:0;width:100%;height:100%;opacity:0', null, 'canvas'); kept.dataset.kept = ''; root.prepend(kept); const say = E('position:absolute;text-align:center;white-space:pre-line;text-wrap:balance;color:#fafaf5;font:500 20px/1.3 system-ui,"Segoe UI",Roboto,sans-serif;paint-order:stroke fill;-webkit-text-stroke:.16em #000c;text-shadow:0 .06em .2em #000a', root), ring = E('position:absolute;display:flex;align-items:center;gap:.6em;color:#fff;font:500 14px system-ui,sans-serif;text-shadow:0 0 4px #000,0 0 2px #000;opacity:0;transition:opacity .25s', root), dark = E('position:absolute;inset:0;background:#000;opacity:0', root);
    E('', ring, 'span').textContent = this.skipText; const disc = E('width:2.6em;height:2.6em;border-radius:50%;box-shadow:0 0 0 .2em #0007;-webkit-mask:radial-gradient(#0000 52%,#000 55%);mask:radial-gradient(#0000 52%,#000 55%)', ring); this._el = { root, kept, bars, say, ring, disc, dark };
    const o = { signal: this._off.signal, capture: true }, on = (v, e) => { if (!this.canSkip || this._leave || this.paused || !this.clock) return; this._held = v; this._hint = 1.6; if (e.cancelable && e.type.startsWith('key')) e.preventDefault(); };
    addEventListener('keydown', e => { if (this.skipKeys.includes(e.code)) on(true, e); else if (this.canSkip && !this.paused) this._hint = 1.6; }, o); addEventListener('keyup', e => { if (this.skipKeys.includes(e.code)) on(false, e); }, o); addEventListener('blur', () => { this._held = false; }, o); this.dom.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse') on(true, e); }, o); for (const k of ['pointerup', 'pointercancel']) addEventListener(k, () => { this._held = false; }, o);
  }
  _dark(v) { if (this._el) this._el.dark.style.opacity = v; }
  frameRect() { const e = this._el?.root, W = e?.clientWidth || 0, H = e?.clientHeight || 0, a = this.plan.aspect, r = this.barsRatio; let w = Math.min(W, H * a), y = w / a; if (r > a) y = w / r; else if (r) w = y * r; return { x: (W - w) / 2, y: (H - y) / 2, w, h: y, W, H }; }      // the planned picture inside the window
  _overlay() {
    for (const s of this._names || []) { const k = s.userData.tall * this.camera.fov / 50; s.scale.set(k * s.userData.wide, k, 1); } if (!this._el) return; const r = this.frameRect(), { bars, say, ring } = this._el, o = this._open, px = (e, q) => { for (const k in q) { const v = Math.round(q[k] * 10) / 10 + 'px'; if (e.style[k] !== v) e.style[k] = v; } };
    bars.hidden = !this._mine('bars', this.bars, r, o) || (r.W - r.w < 1 && r.H - r.h < 1); px(bars, { left: r.x * (1 - o), top: r.y * (1 - o), width: mix(r.w, r.W, o), height: mix(r.h, r.H, o) }); const size = Math.max(15, r.h * this.subtitleSize), below = r.h < 330 && r.H - r.y - r.h > size * 4;                  // a small picture with much black under it (a phone held upright): the text goes there
    px(say, { left: r.x + r.w * (below ? .04 : (1 - this.subtitleWidth) / 2), width: r.w * (below ? .92 : this.subtitleWidth), fontSize: size }); if (below) { px(say, { top: r.y + r.h + size * .7 }); say.style.bottom = ''; } else { px(say, { bottom: r.H - r.y - r.h * (1 - this.subtitleEdge) }); say.style.top = ''; }
    let text = this._leave ? '' : this._said(); if (!this._mine('subtitles', this.subtitles, text)) text = ''; if (say.textContent !== text) say.textContent = text; px(ring, { right: r.W - r.x - r.w * .95, bottom: r.H - r.y - r.h * .95, fontSize: Math.max(13, r.h * .026) });
  }
  _said() {
    const L = this.plan.lines.filter(l => l.what === 'line'), now = L.filter(l => { const hold = L.some(m => m.t > l.t && m.t < l.t + l.long + this.subtitleStays) ? 0 : this.subtitleStays; return this.t >= l.t - 1e-4 && this.t < l.t + l.long + hold - 1e-4; });
    return now.map(l => (now.length > 1 ? '- ' : '') + (this.speakerNames && (l.e.name || l.e.who) ? (l.e.name || l.e.who[0].toUpperCase() + l.e.who.slice(1)) + ': ' : '') + l.e.line).join('\n');
  }
  _ringStep(dt) { const e = this._el; this._hold = this._held && !this._leave ? Math.min(1, this._hold + dt / this.skipHold) : Math.max(0, this._hold - dt * 3); this._hint = this._held ? 1 : Math.max(0, this._hint - dt); if (e) { const on = !this._leave && (this._hint > 0 || this._hold > 0); e.ring.style.opacity = on ? 1 : 0; e.disc.style.background = `conic-gradient(#fff ${this._hold * 360}deg,#fff5 0)`; } if (this._hold >= 1 && !this._leave) this.skip(); }
}
