// node test.mjs            checks sim_kit.mjs, values.json and the copy of the kit inside range.html
// node test.mjs --write    first writes values.json anew and copies the kit into range.html
import * as K from './sim_kit.mjs';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
const { DEG, len, sub, add, mul, dot, addMul, norm } = K;
const here = new URL('.', import.meta.url), file = (n) => new URL(n, here), started = performance.now();

const rows = []; let failed = 0;
const part = (name) => rows.push({ part: name });
const show = (x) => (typeof x === 'number' ? (Number.isInteger(x) ? String(x) : Math.abs(x) < 1e-3 || Math.abs(x) >= 1e6 ? x.toExponential(2) : x.toFixed(4)) : String(x));
const near = (what, got, want, tol) => { const ok = Math.abs(got - want) <= tol; if (!ok) failed++; rows.push({ what, got: show(got), want: `${show(want)} +- ${show(tol)}`, ok }); };
const yes = (what, ok, got = '', want = 'yes') => { if (!ok) failed++; rows.push({ what, got: got === '' ? (ok ? 'yes' : 'no') : show(got), want: show(want), ok: !!ok }); };
const below = (what, got, limit) => yes(what, got <= limit, got, `<= ${show(limit)}`);

// ---------------------------------------------------------------- time, chance, integration
part('2 time, chance, integration');
{
  const flight = (frames) => { // frames: list of frame times that add up to 10 s
    const c = K.makeClock(1 / 60, 50); let s = { p: [0, 0, 0], v: [20, 30, 0] };
    for (const f of frames) K.tick(c, f, (dt) => { s = K.shotStep(s.p, s.v, { k: 0.01 }, dt); });
    return { c, s };
  };
  const even = (fps) => Array(fps * 10).fill(1 / fps), r = K.makeRng(7), wild = [];
  let sum = 0; while (sum < 10) { const f = Math.min(10 - sum, 0.002 + 0.05 * K.rnd(r)); wild.push(f); sum += f; }
  const all = [even(30), even(60), even(144), even(240), wild].map(flight);
  yes('same steps at 30, 60, 144, 240 and uneven fps', all.every((a) => a.c.steps === 600), all.map((a) => a.c.steps).join(' '), '600 each');
  yes('and exactly the same place', all.every((a) => len(sub(a.s.p, all[0].s.p)) === 0));
  const c = K.makeClock(1 / 60, 5); let n = 0; for (let i = 0; i < 20; i++) K.tick(c, 0.5, () => n++);
  yes('slow computer: 5 steps per frame, rest dropped', n === 100 && c.left < c.dt, n, 100);
}
{
  const r = K.makeRng(12345);
  near('mulberry32(12345), first number (published)', K.rnd(r), 0.9797282677609473, 1e-15);
  const a = K.makeRng(9), b = K.makeRng(9); let same = true, m = 0; for (let i = 0; i < 1e5; i++) { const x = K.rnd(a); same = same && x === K.rnd(b); m += x; }
  yes('same seed = same 100,000 numbers', same); near('their mean', m / 1e5, 0.5, 0.005);
}
{
  const go = (dt) => { let s = { x: 1, v: 0 }; for (let i = 0; i < Math.round(1 / dt); i++) s = K.springStep(s.x, s.v, 0, 3, 0.2, dt); return s.x; };
  near('exact spring: 10 steps a second = 1,000 steps', go(0.1), go(0.001), 1e-9);
  const lim = K.maxSpringDt(5000, 1), osc = (dt) => { let s = { p: [1, 0, 0], v: [0, 0, 0] }, m = 0; for (let i = 0; i < 400; i++) { s = K.eulerStep(s.p, s.v, mul(s.p, -5000), dt); m = Math.max(m, Math.abs(s.p[0])); } return m; };
  below('Euler spring at 0.9 of the limit stays bounded', osc(lim * 0.9), 5);
  yes('Euler spring at 1.05 of the limit blows up', osc(lim * 1.05) > 1e6, osc(lim * 1.05), '> 1e6');
  const pull = (p) => mul(p, -1 / Math.pow(len(p), 3)), E = (s) => dot(s.v, s.v) / 2 - 1 / len(s.p), T = 2 * Math.PI;
  let v = { p: [1, 0, 0], v: [0, 1, 0] }, k4 = v, far = 0; for (let i = 0; i < 200 * 60; i++) { v = K.verletStep(v.p, v.v, pull, T / 60); k4 = K.rk4Step(k4.p, k4.v, pull, T / 60); far = Math.max(far, Math.abs(len(v.p) - 1)); }
  below('Verlet orbit: radius error over 200 turns, 60 steps each', far, 0.01);
  yes('RK4 drifts one way instead (energy lost)', E(k4) < -0.5, E(k4) + 0.5, '< 0');
  let worst = 0; for (let i = 0; i < 50; i++) { const M = i * 0.12, e = 0.6, p = K.keplerPos(1, e, M), r = Math.hypot(...p), Ea = Math.atan2(p[1] / 0.8, p[0] + e); worst = Math.max(worst, Math.abs(r - (1 - e * Math.cos(Ea))), Math.abs(Math.sin(Ea - e * Math.sin(Ea) - M))); }
  below('Kepler: fulfils Kepler\'s equation', worst, 1e-9);
}
// ---------------------------------------------------------------- projectiles
part('3 projectiles');
{
  const at = (deg, v) => [0, Math.sin(deg * DEG) * v, Math.cos(deg * DEG) * v], fly = (v, env, o) => K.flyShot([0, 0, 0], v, env, o).land;
  near('range 100 m/s at 45 degrees, no drag (m)', fly(at(45, 100), {}).p[2], 1019.368, 0.01);
  near('the same with 20 steps a second', fly(at(45, 100), {}, { dt: 1 / 20 }).p[2], 1019.368, 0.2);
  near('flat fire: v = v0 / (1 + k v0 t)', len(K.flyShot([0, 1, 0], [0, 0, 800], { g: 0, k: 0.001 }, { maxTime: 1.0001 }).path.at(-1).v), 800 / 1.8, 0.01);
  let s = { p: [0, 0, 0], v: [0, 0, 0] }; for (let i = 0; i < 3600; i++) s = K.shotStep(s.p, s.v, { k: 0.01 }, 1 / 60);
  near('terminal speed (m/s)', -s.v[1], Math.sqrt(9.81 / 0.01), 1e-6);
  let e = Infinity, grows = 0; s = { p: [0, 0, 0], v: at(50, 300) }; for (let i = 0; i < 2000; i++) { s = K.shotStep(s.p, s.v, { k: 0.002 }, 1 / 60); const n = dot(s.v, s.v) / 2 + 9.81 * s.p[1]; if (n > e + 1e-9) grows++; e = n; }
  yes('energy with drag never grows (steps that did)', grows === 0, grows, 0);
  s = { p: [0, 0, 0], v: [0, 0, 0] }; for (let i = 0; i < 6000; i++) s = K.shotStep(s.p, s.v, { g: 0, k: 0.02, wind: [7, 0, 0] }, 1 / 60);
  near('dust in wind of 7 m/s after 100 s: 7 - 7 / (1 + 7 k t)', s.v[0], 7 - 7 / 15, 1e-3);
  const a = fly(at(30, 700), { k: 0.0006 }, { dt: 1 / 60 }).p[2], b = fly(at(30, 700), { k: 0.0006 }, { dt: 1 / 1000 }).p[2];
  near('long shot with drag: 60 Hz against 1,000 Hz (m)', a, b, 0.2);
}
// ---------------------------------------------------------------- sweeps
part('4 sweeps (truth: a slow march along the path by distance)');
{
  const v = [0, 0, 1500], dt = 1 / 60, wall = [[-1, -1, 0], [1, 1, 0.02]]; let miss = 0, dots = 0;
  for (let i = 0; i < 1000; i++) {
    let p = [0, 0, -100 + i * 0.025], hit = false, dotHit = false;
    for (let k = 0; k < 10 && !hit; k++) { const q = addMul(p, v, dt); if (K.segBox(p, q, ...wall)) hit = true; if (q[2] >= 0 && q[2] <= 0.02) dotHit = true; p = q; }
    if (!hit) miss++; if (!dotHit) dots++;
  }
  yes('1,500 m/s, 2 cm wall, 60 Hz: of 1,000 shots pass', miss === 0, miss, 0);
  yes('(testing only the end points instead: pass)', dots > 950, dots, 'nearly all');
  const r = K.makeRng(3), R = (s) => (K.rnd(r) * 2 - 1) * s, V = (s) => [R(s), R(s), R(s)];
  const dBox = (p, lo, hi) => len(sub(p, p.map((x, i) => K.clamp(x, lo[i], hi[i]))));
  const dTri = (p, a, b, c) => { // inside the prism: distance to the plane, else to the nearest edge
    const n = norm(K.cross(sub(b, a), sub(c, a))), q = addMul(p, n, -dot(sub(p, a), n));
    const ins = [[a, b], [b, c], [c, a]].every(([x, y]) => dot(K.cross(sub(y, x), sub(q, x)), n) >= 0);
    return ins ? Math.abs(dot(sub(p, a), n)) : Math.min(...[[a, b], [b, c], [c, a]].map(([x, y]) => len(sub(p, K.closestOnSeg(x, y, p)))));
  };
  const march = (a, b, rad, dist) => { const L = len(sub(b, a)); let t = 0; for (let i = 0; i < 4000; i++) { const d = dist(K.mix(a, b, t)) - rad; if (d < 1e-7) return t; t += d / L; if (t > 1) return null; } return t; };
  const cmp = (name, N, make) => {
    let bad = 0, hits = 0, worst = 0;
    for (let i = 0; i < N; i++) { const { h, truth, L } = make(); if (truth !== null) hits++; if ((h === null) !== (truth === null)) { bad++; continue; } if (h) { const d = Math.abs(h.t - truth) * L; worst = Math.max(worst, d); if (d > 2e-3) bad++; } }
    yes(`${name}: ${N} random cases, ${hits} hits, wrong`, bad <= N / 1000, bad, `<= ${N / 1000} (grazing)`);
  };
  const line = () => { const a = V(5), b = V(5); return [a, b, len(sub(b, a))]; };
  cmp('sphere', 3000, () => { const [a, b, L] = line(), c = V(1), q = 0.2 + K.rnd(r); return { L, h: K.sweepSphere(a, b, 0.3, c, q), truth: march(a, b, 0.3 + q, (p) => len(sub(p, c))) }; });
  cmp('capsule', 3000, () => { const [a, b, L] = line(), p = V(2), q = V(2); return { L, h: K.sweepCapsule(a, b, 0.2, p, q, 0.4), truth: march(a, b, 0.6, (x) => len(sub(x, K.closestOnSeg(p, q, x)))) }; });
  cmp('box, thick shot', 3000, () => { const [a, b, L] = line(), lo = V(1).map((x) => x - 0.5), hi = lo.map((x) => x + 0.05 + 1.5 * K.rnd(r)); return { L, h: K.sweepBox(a, b, 0.35, lo, hi), truth: march(a, b, 0.35, (x) => dBox(x, lo, hi)) }; });
  cmp('box, thin line', 3000, () => { const [a, b, L] = line(), lo = V(1).map((x) => x - 0.5), hi = lo.map((x) => x + 0.3 + 1.5 * K.rnd(r)); return { L, h: K.segBox(a, b, lo, hi), truth: march(a, b, 0, (x) => dBox(x, lo, hi)) }; });
  cmp('triangle, thick shot', 6000, () => { const [a, b, L] = line(), x = V(2), y = V(2), z = V(2); return { L, h: K.sweepTriangle(a, b, 0.3, x, y, z), truth: march(a, b, 0.3, (p) => dTri(p, x, y, z)) }; });
  let turned = 0; for (let i = 0; i < 2000; i++) { const [a, b] = line(), q = K.qAxis(V(1), R(3)), c = V(1), h = [0.4, 0.7, 1], t = K.segObb(a, b, c, h, q); if (t && t.t > 0) { const p = K.qUnrot(q, sub(K.mix(a, b, t.t), c)); if (Math.abs(Math.max(...p.map((x, k) => Math.abs(x) / h[k])) - 1) > 1e-6) turned++; if (dot(t.n, sub(b, a)) > 0) turned++; } }
  yes('turned box: hit lies on a face, normal looks back; wrong', turned === 0, turned, 0);
  const t = K.segSphere([0, 0, 0], K.relativeEnd([0, 0, 10], [3, 0, 8], [-3, 0, 2]), [3, 0, 8], 0.5); // both move; paths cross at half time
  near('moving target: meets at half of the step', t ? t.t : -1, 0.5, 0.06);
}
// ---------------------------------------------------------------- aiming
part('5 aiming, spread, recoil');
{
  near('lead: 100 m off, crossing at 10, shot 100 m/s (s)', K.leadTime([0, 0, 100], [10, 0, 0], 100), 100 / Math.sqrt(9900), 1e-12);
  yes('lead: target faster and running away = never', K.leadTime([0, 0, 100], [0, 0, 120], 100) === null);
  const a = K.aimPitch(500, 20, 100); let worst = 0;
  for (const p of [a.low, a.high]) { let s = { p: [0, 0, 0], v: [0, Math.sin(p) * 100, Math.cos(p) * 100] }; const T = 500 / s.v[2]; for (let i = 0; i < 100; i++) s = K.shotStep(s.p, s.v, {}, T / 100); worst = Math.max(worst, Math.abs(s.p[1] - 20)); }
  below('low and high arc both pass through the target (m off)', worst, 1e-6);
  const r = K.makeRng(5); let ok = 0, far = 0, tries = 200;
  for (let i = 0; i < tries; i++) {
    const g = [0, 2, 0], T = [(K.rnd(r) - 0.5) * 600, K.rnd(r) * 40, 100 + K.rnd(r) * 700], v = [(K.rnd(r) - 0.5) * 30, 0, (K.rnd(r) - 0.5) * 30], env = { k: 0.0005, wind: [K.rnd(r) * 8, 0, 0] };
    const s = K.solveAim(g, T, v, 700, env); if (s.ok) ok++;
    let p = g, u = mul(s.dir, 700), m = Infinity; for (let k = 0; k * 0.0005 < s.time + 0.01; k++) { const n = K.shotStep(p, u, env, 0.0005); m = Math.min(m, len(sub(K.closestOnSeg(p, n.p, addMul(T, v, (k + 0.5) * 0.0005)), addMul(T, v, (k + 0.5) * 0.0005)))); p = n.p; u = n.v; }
    far = Math.max(far, m);
  }
  yes('aim with drag, wind, moving target: solved', ok === tries, `${ok} of ${tries}`, 'all');
  below('  flown again in 0.5 ms steps, worst miss (m)', far, 0.05);
  const spread = (tight) => { let half = 0, out = 0, d = norm([1, 2, 3]); for (let i = 0; i < 20000; i++) { const x = K.coneDir(d, 0.05, K.rnd(r), K.rnd(r), tight), a = Math.acos(Math.min(1, dot(x, d))); if (a > 0.05 + 1e-9) out++; if (a < 0.025) half++; } return [half / 20000, out]; };
  const e = spread(0), t = spread(0.4);
  near('even spread: share inside half the radius', e[0], 0.25, 0.015); near('tight spread (0.4): the same', t[0], (1 - Math.exp(-0.78125)) / (1 - Math.exp(-3.125)), 0.015);
  yes('nobody outside the ring', e[1] + t[1] === 0, e[1] + t[1], 0);
  const peak = (dt) => { const s = { x: 0, v: K.kickFor(1.2, 4), xSide: 0, vSide: 0 }; let m = 0; for (let i = 0; i < 1 / dt; i++) { K.recoilStep(s, 4, dt); m = Math.max(m, s.x); } return m; };
  near('recoil of 1.2 degrees climbs (240 Hz)', peak(1 / 240), 1.2, 0.002); near('the same at 60 Hz', peak(1 / 60), 1.2, 0.02);
}
// ---------------------------------------------------------------- armour
part('6 tank armour');
{
  const S = K.SHELLS, plain = { ...S.ram, bite: 0 };
  const x = K.hitPlate(plain, 80, 60, 140);
  yes('the record says why', x.text === '80 mm at 60 degrees = 160 mm, shell 140 mm: stopped', x.text, '80 mm at 60 degrees = 160 mm, ...');
  const r = K.makeRng(11); let bad = 0, skips = 0;
  const power = (h) => (h.result === 'through' ? h.left : h.result === 'stopped' ? h.pen - h.need : -Infinity);
  for (let i = 0; i < 40000; i++) {
    const s = [S.ram, S.needle, S.torch][i % 3], mm = 5 + K.rnd(r) * 200, a = K.rnd(r) * 89, p0 = power(K.hitPlate(s, mm, a, s.pen));
    if (p0 === -Infinity) skips++;
    if (power(K.hitPlate(s, mm + K.rnd(r) * 40, a, s.pen)) > p0 + 1e-9) bad++;
    if (power(K.hitPlate(s, mm, Math.min(89.9, a + K.rnd(r) * 30), s.pen)) > p0 + 1e-9) bad++;
  }
  yes(`80,000 pairs (${skips} bounces): thicker or more tilted easier`, bad === 0, bad, 0);
  yes('bounce: 85 mm shell, 80 mm plate, 74 degrees', K.hitPlate(S.ram, 80, 74, 999).result === 'bounced');
  yes('no bounce: the same on 25 mm (shell > 3 x plate)', K.hitPlate(S.ram, 25, 74, 999).result === 'through');
  yes('a big shell turns into a thin plate more than into a thick one', K.angleAfterBite(S.ram, 30, 60) === 50 && K.angleAfterBite(S.ram, 200, 60) === 55);
  near('gun with 18 % loss per km after 2 km', K.penAtDistance(150, 0.18, 2000), 100.86, 0.01);
  const L = (gap) => [{ mm: 12, angleDeg: 30, gap: 0 }, { mm: 100, angleDeg: 30, gap }], left = (s, gap) => { const h = K.hitLayers(s, L(gap)); return h.result === 'through' ? h.left : -1; };
  yes('shaped charge: more air behind the skirt, less left', left(S.torch, 0) > left(S.torch, 0.3) && left(S.torch, 0.3) > left(S.torch, 0.6), [0, 0.3, 0.6].map((g) => left(S.torch, g).toFixed(0)).join(' > '), 'falling');
  yes('solid shot: the air does not matter', left(S.needle, 0) === left(S.needle, 1));
  let hits = 0; const N = 40000, rr = K.makeRng(2); for (let i = 0; i < N; i++) if (K.hitPlate(S.ram, 112, 45, S.ram.pen * (1 + S.ram.spread * K.penRoll(rr))).result === 'through') hits++;
  near('chance formula against 40,000 shots', K.passChance(S.ram, 112, 45), hits / N, 0.01);
  yes('switch off: spread is 0', K.penRoll(rr, false) === 0);
  const b = K.bounceDir(norm([0, -0.2, -1]), [0, 1, 0]); yes('bounced shell leaves the plate, flatter and slower', b.dir[1] > 0 && b.dir[1] < 0.2 && b.speed < 1, b.speed, '< 1');
  const T = K.TANK, shot = (y, s = S.ram, px = 0.5) => K.shootPlates(T.plates, [px, y, 10], [0, 0, -1], s);
  yes('tank: upper front stops Ram 85', shot(1.2).result === 'stopped', shot(1.2).text); yes('tank: lower front does not', shot(0.7).result === 'through', shot(0.7).text);
  const trap = K.shootPlates([{ name: 'slope', mm: 90, v: [[-1, 1, 0], [1, 1, 0], [1, 1.3, 1.2], [-1, 1.3, 1.2]] }, { name: 'roof', mm: 20, v: [[-1, 0.8, -1], [1, 0.8, -1], [1, 0.8, 3], [-1, 0.8, 3]] }], [0, 1.15, 5], [0, 0, -1], S.ram);
  yes('shot trap: bounces off the slope into the thin roof', trap.steps.length === 2 && trap.steps[1].name === 'roof', trap.steps.map((s) => s.name + ' ' + s.result).join(', '));
  const h = shot(0.7), run = (seed) => K.behindPlate(T.boxes, h.point, h.dir, S.ram, K.splinterPlan(S.ram, 70, h.left), K.makeRng(seed));
  let most = 0, hurt = 0; for (let i = 0; i < 300; i++) { const q = run(i); most = Math.max(most, q.total); if (q.hurt.length) hurt++; }
  yes('behind the plate: never more than the shell has', most <= S.ram.damage + 1e-9, most, `<= ${S.ram.damage}`); yes('  same seed = same crew report', run(4).text === run(4).text, run(4).text); yes('  something hurt in 300 shots', hurt > 290, hurt, '> 290');
}
// ---------------------------------------------------------------- bullets in walls
part('7 bullets in walls');
{
  const wall = (z, cm, material, name) => ({ name, material, lo: [-5, -5, z], hi: [5, 5, z + cm / 100] }), go = (list, round = K.ROUNDS.rifle, d = [0, 0, 1], o) => K.traceBullet(list, [0, 0, 0], d, round, o);
  const a = go([wall(2, 4, 'wood', 'door'), wall(4, 2, 'plaster', 'wall'), wall(6, 6, 'brick', 'brick'), { ...wall(8, 25, 'flesh', 'guard'), target: true }]);
  near('door, plaster, brick: joules left at the guard', a.steps[3].before, 1800 - 180 - 24 - 720, 1e-6); near('  damage there', a.steps[3].damage, 34 * Math.sqrt(876 / 1800), 1e-6);
  near('60 degrees through 4 cm is a way of (cm)', go([wall(2, 4, 'wood')], K.ROUNDS.rifle, [0, Math.sin(60 * DEG), Math.cos(60 * DEG)]).steps[0].cm, 8, 1e-6);
  const s = go([wall(2, 30, 'brick')]); near('stuck in brick after (cm)', s.path.at(-1).p[2] * 100 - 200, 15, 1e-6);
  yes('steel plate at 70 degrees: glances off', go([wall(1, 1, 'steel')], K.ROUNDS.rifle, [0, Math.sin(70 * DEG), Math.cos(70 * DEG)]).steps[0].result === 'bounced');
  const r = K.makeRng(1); let bad = 0, up = 0;
  for (let i = 0; i < 5000; i++) {
    const m = Object.keys(K.MATERIALS)[i % 7], cm = K.rnd(r) * 12, E = (c) => go([wall(1, c, m)]).energy; if (E(cm + K.rnd(r)) > E(cm)) bad++;
    const w = [0, 1, 2, 3].map((k) => wall(1 + k, K.rnd(r) * 6, Object.keys(K.MATERIALS)[Math.floor(K.rnd(r) * 7)])), t = go(w, K.ROUNDS.heavy, norm([K.rnd(r) - 0.5, K.rnd(r) - 0.5, 2]), { rng: r }).path; for (let k = 1; k < t.length; k++) if (t[k].energy > t[k - 1].energy + 1e-9) up++;
  }
  yes('thicker wall lets more through: cases of 5,000', bad === 0, bad, 0); yes('energy grows somewhere on 5,000 paths of 4 walls', up === 0, up, 0);
}
// ---------------------------------------------------------------- explosions
part('8 explosions');
{
  const blast = { p: [0, 1, 0], damage: 100, impulse: 400, inner: 1, outer: 9, power: 1 }, wall = [[1.5, 0, -1], [1.7, 1.2, 1]];
  const free = () => 1, cover = (a, b) => (K.segBox(a, b, ...wall) ? 0 : 1), thin = (a, b) => (K.segBox(a, b, ...wall) ? 0.4 : 1), man = (x) => K.bodyPoints([x, 0.9, 0], [0.25, 0.9, 0.25]);
  const o = K.blastAt(blast, man(4), free), c = K.blastAt(blast, man(4), cover), t = K.blastAt(blast, man(4), thin);
  yes('low wall: damage open > thin cover > solid cover > 0', o.damage > t.damage && t.damage > c.damage && c.damage > 0, [o, t, c].map((x) => x.damage.toFixed(0)).join(' > '), 'falling');
  yes('  push behind the wall smaller too', len(c.impulse) < len(o.impulse), len(c.impulse), `< ${show(len(o.impulse))}`);
  let bad = 0, last = Infinity; for (let d = 0.5; d < 12; d += 0.1) { const x = K.blastAt(blast, man(d), free).damage; if (x > last + 1e-9) bad++; last = x; }
  yes('farther is never worse', bad === 0 && last === 0, bad, 0);
  near('front at 100 m arrives before sound (s)', K.frontArrival(100), (100 - 7.2) / 340, 1e-6); yes('  and later the farther', K.frontArrival(5) < K.frontArrival(10));
  near('light crate: capped at 12 m/s', len(K.capImpulse([0, 400, 0], 2, 12)) / 2, 12, 1e-9);
  const N = 2000, items = Array.from({ length: N }, (_, i) => ({ p: [i * 2, 0, 0], hp: 50, blast })), ev = K.chainReaction(items, 0, free, K.makeRng(1));
  yes(`${N} barrels in a row: each goes off once, no deep calls`, ev.length === N && new Set(ev.map((e) => e.i)).size === N, ev.length, N);
  yes('  in order of time', ev.every((e, i) => !i || e.t >= ev[i - 1].t), ev.at(-1).t, 'rising (last in s)');
  yes('  a barrel behind solid cover stays', K.chainReaction([items[0], { ...items[1], p: [4, 0.5, 0] }], 0, cover).length === 1);
  let m = [0, 0, 0], hit = 0; for (let i = 0; i < 4000; i++) { const d = K.splinterDir(i, 4000); m = add(m, d); if (K.segSphere([0, 0, 0], mul(d, 50), [12, 5, 9], 4)) hit++; }
  below('splinters are balanced (sum of 4,000 directions)', len(m), 2); near('formula against 4,000 rays on a 4 m ball', K.splintersOn(4000, 16 * Math.PI, len([12, 5, 9])), hit, 4);
}
// ---------------------------------------------------------------- rigid bodies
part('9 rigid bodies');
{
  const floor = (o = {}) => K.makeBody({ box: [10, 0.5, 10], p: [0, -0.5, 0], ...o }), run = (w, s, dt = 1 / 60) => { for (let i = 0; i < Math.round(s / dt); i++) K.worldStep(w, dt); return w; };
  const slope = (deg) => { const w = K.makeWorld(), q = K.qAxis([0, 0, 1], -deg * DEG), up = K.qRot(q, [0, 1, 0]), b = K.makeBody({ box: [0.5, 0.25, 0.5], mass: 10, q, p: mul(up, 0.75) }); w.bodies.push(K.makeBody({ box: [40, 0.5, 5], q }), b); const p = b.p; run(w, 2); return len(sub(b.p, p)); };
  near('slope 25 degrees, friction 0.5 (holds to 26.6): slid (m)', slope(25), 0, 0.001); near('slope 28 degrees: slid in 2 s (m)', slope(28), 2 * 9.81 * (Math.sin(28 * DEG) - 0.5 * Math.cos(28 * DEG)), 0.02);
  near('slope 40 degrees: slid in 2 s (m)', slope(40), 2 * 9.81 * (Math.sin(40 * DEG) - 0.5 * Math.cos(40 * DEG)), 0.1);
  const stack = (n, dt = 1 / 60, h = 0.5) => { const w = K.makeWorld(); w.bodies.push(floor()); for (let i = 0; i < n; i++) w.bodies.push(K.makeBody({ box: [h, h, h], mass: 20, p: [0.02 * h * (i % 2), h + i * 2 * h * 1.001, 0] })); run(w, 10, dt); return w; };
  const five = stack(5); near('stack of five after 10 s: height of the top one (m)', five.bodies[5].p[1], 4.5, 0.02); yes('  asleep', five.bodies.every((b) => !b.im || b.asleep));
  near('five small ones (20 cm)', stack(5, 1 / 60, 0.1).bodies[5].p[1], 0.9, 0.01); near('stack of ten', stack(10).bodies[10].p[1], 9.5, 0.05);
  const top5 = five.bodies[5]; K.removeBody(five, five.bodies[1]); run(five, 2); near('lowest box of the sleeping stack removed: top comes down to (m)', top5.p[1], 3.5, 0.02);
  const gone = K.makeWorld(); gone.bodies.push(floor()); for (let i = 0; i < 6; i++) for (let y = 0; y < 3; y++) gone.bodies.push(K.makeBody({ box: [0.3, 0.3, 0.3], mass: i % 2 ? 5 : 400, p: [i * 1.5 - 4, 0.3 + y * 0.6, 0] })); run(gone, 0.3); gone.bodies.splice(1, 1); K.worldStep(gone, 1 / 60);
  below('one body removed: fastest of the towers beside it (m/s)', Math.max(...gone.bodies.slice(3).map((b) => len(b.v))), 0.01);
  const sunk = K.makeWorld(), sb = K.makeBody({ box: [0.5, 0.5, 0.5], mass: 20, p: [0, 0.4, 0] }); sunk.bodies.push(floor(), sb); let hop = 0; for (let i = 0; i < 240; i++) { K.worldStep(sunk, 1 / 60); hop = Math.max(hop, sb.p[1]); } near('box set 10 cm into the floor: comes out without a hop (m)', hop, 0.5, 0.003);
  const space = K.makeWorld(0), s1 = K.makeBody({ box: [0.5, 0.5, 0.5], mass: 20 }), s2 = K.makeBody({ box: [0.5, 0.5, 0.5], mass: 20, p: [0.9, 0, 0] }); space.bodies.push(s1, s2); run(space, 0.5); yes('two overlapping boxes without gravity: come apart', s2.p[0] - s1.p[0] > 0.97, s2.p[0] - s1.p[0], '> 0.97'); below('  and do not shoot away (m/s)', len(sub(s2.v, s1.v)), 0.01);
  const ball = K.makeWorld(), b = K.makeBody({ ball: 0.2, mass: 1, p: [0, 2.2, 0], bounce: 0.6 }); ball.bodies.push(floor({ bounce: 0 }), b); let top = 0, down = false; for (let i = 0; i < 100; i++) { K.worldStep(ball, 1 / 60); if (b.v[1] > 0) down = true; if (down) top = Math.max(top, b.p[1] - 0.2); }
  near('ball with bounce 0.6 dropped from 2 m comes back to (m)', top, 0.72, 0.06);
  const spin = K.makeWorld(0); spin.calming = 0; spin.bodies.push(K.makeBody({ box: [0.1, 0.5, 1], mass: 10, w: [3, 4, 1] })); const e0 = K.worldEnergy(spin); let hi = 0; for (let i = 0; i < 1200; i++) { K.worldStep(spin, 1 / 60); hi = Math.max(hi, K.worldEnergy(spin)); } below('tumbling plank: energy over 20 s / at the start', hi / e0, 1.005);
  const pile = (seed) => { const w = K.makeWorld(), r = K.makeRng(seed); w.bodies.push(floor()); for (const [x, z] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) w.bodies.push(K.makeBody({ box: x ? [0.5, 3, 4] : [4, 3, 0.5], p: [x * 3, 2.5, z * 3] }));
    for (let i = 0; i < 50; i++) { const p = [K.rnd(r) * 3 - 1.5, 1 + i, K.rnd(r) * 3 - 1.5]; w.bodies.push(i % 4 ? K.makeBody({ box: [0.2 + 0.2 * K.rnd(r), 0.25, 0.2 + 0.25 * K.rnd(r)], mass: 15, p, q: K.qAxis([K.rnd(r), K.rnd(r), 1], 3 * K.rnd(r)) }) : K.makeBody({ ball: 0.25, mass: 10, p, bounce: 0.4 })); } return w; };
  const w = pile(4); let e = K.worldEnergy(w), rise = 0, deep = 0, shot = null, t0 = performance.now(); for (let i = 0; i < 900; i++) { K.worldStep(w, 1 / 60); const n = K.worldEnergy(w); rise = Math.max(rise, n - e); e = n; if (i === 399) shot = w.bodies.map((x) => x.p); if (i > 600) for (const c of w.contacts) for (const k of c.points) deep = Math.min(deep, k.gap); } const ms = (performance.now() - t0) / 900;
  below('heap of 50 falls: largest rise of energy in one step (J)', rise, 5); below('  deepest overlap at the end (m)', -deep, 0.01); yes('  all asleep after 15 s', w.bodies.every((x) => !x.im || x.asleep)); yes('  none got out of the pit', w.bodies.every((x) => !x.im || (x.p[1] > 0 && Math.abs(x.p[0]) < 2.6)));
  const w2 = run(pile(4), 400 / 60); yes('  same seed = same heap after 400 steps, to the last bit', shot.every((x, i) => len(sub(x, w2.bodies[i].p)) === 0)); below('  milliseconds per step on this computer', ms, 12);
  const thin = K.makeWorld(0); thin.bodies.push(K.makeBody({ box: [0.01, 2, 2] })); const chip = K.makeBody({ box: [0.05, 0.05, 0.05], mass: 0.2, p: [-3, 0.3, 0.2], v: [180, 0, 0], w: [9, 5, 3] }); thin.bodies.push(chip); run(thin, 1); yes('splinter at 180 m/s does not cross a 2 cm wall', chip.p[0] < 0, chip.p[0], '< 0');
}
// ---------------------------------------------------------------- ropes, cloth
part('10 ropes and cloth');
{
  const r = K.makeRope([0, 5, 0], [0, 2, 0], 12, 6); r.im[12] = 1 / 40; for (let i = 0; i < 600; i++) K.softStep(r, 1 / 60, { drag: 1, parts: 20 });
  near('rope of 6 kg with 40 kg on it: pull at the top (N)', r.load[0], (40 + 6 * 11 / 13) * 9.81, 12); near('  length (3 m)', 5 - r.p[12][1], 3, 0.01);
  const soft = (dt) => { const s = K.makeRope([0, 5, 0], [0, 4, 0], 1, 2, { give: 0.001 }); s.im[1] = 1 / 10; for (let i = 0; i < 20 / dt; i++) K.softStep(s, dt, { drag: 2 }); return 4 - s.p[1][1]; };
  near('elastic rope, 1 mm per newton, 10 kg: longer by (m)', soft(1 / 60), 0.0981, 0.001); near('  the same at 30 Hz', soft(1 / 30), 0.0981, 0.001);
  const period = (dt) => { const s = K.makeRope([0, 0, 0], [0.2, -Math.sqrt(4 - 0.04), 0], 1, 2); let t = 0, a = 0, n = 0, x = 0.2; while (n < 5) { K.softStep(s, dt, { drag: 0 }); t += dt; if (x > 0 && s.p[1][0] <= 0) { if (!n) a = t; n++; } x = s.p[1][0]; } return (t - a) / 4; };
  near('pendulum of 2 m: period (s)', period(1 / 60), 2 * Math.PI * Math.sqrt(2 / 9.81) * 1.0006, 0.02); near('  the same at 144 Hz', period(1 / 144), period(1 / 60), 0.02);
  const c = K.makeCloth([-1, 3, 0], [2, 0, 0], [0, 0, 2], 12, 12, 1.5); for (let i = 0; i < 400; i++) { K.softStep(c, 1 / 60, { balls: [{ p: [0, 2, 1], r: 0.4 }], floor: 0 }); }
  yes('cloth on a ball: all points outside it and finite', c.p.every((p) => Number.isFinite(p[0]) && len(sub(p, [0, 2, 1])) > 0.399)); const st = Math.max(...c.links.filter((l) => l[3] < 1e-5).map(([a, b, rest]) => len(sub(c.p[b], c.p[a])) / rest)); below('  worst stretched thread', st, 1.06);
}
// ---------------------------------------------------------------- vehicles, water
part('11 vehicles, water');
{
  const flat = K.heightRay(() => 0), idle = { gas: 0, brake: 0, steer: 0 }, go = (car, inp, s, ray = flat) => { for (let i = 0; i < s * 60; i++) K.carStep(car, inp, ray, 1 / 60); return car; };
  const car = go(K.makeCar(), idle, 5); near('car at rest sinks into its springs by (m)', car.wheels[0].squeeze, K.sag(1.8), 0.002); below('  and creeps (m/s)', len(car.body.v), 0.001);
  const hill = go(K.makeCar({ p: [0, 1, 0] }), { gas: 0, brake: 1, steer: 0 }, 5, K.heightRay((x, z) => 0.2 * z)); below('  parked on a 20 % slope with the brake on (m/s)', len(hill.body.v), 0.02);
  const f = go(K.makeCar({ brake: 1e6 }), idle, 3); f.body.v = [0, 0, 25]; const z = f.body.p[2]; go(f, { gas: 0, brake: 1, steer: 0 }, 5); near('full braking from 25 m/s: way (m)', f.body.p[2] - z, 25 * 25 / (2 * 1.1 * 9.81), 1.5);
  const t = go(K.makeCar(), idle, 2); t.body.v = [0, 0, 30]; go(t, { gas: 0.5, brake: 0, steer: 1 }, 6); yes('full lock at 30 m/s: still on its wheels', K.qRot(t.body.q, [0, 1, 0])[1] > 0.9, K.qRot(t.body.q, [0, 1, 0])[1], '> 0.9'); yes('  and it did turn left (+x)', t.body.p[0] > 5, t.body.p[0], '> 5');
  const s = { x: 0, z: 0, heading: 0, left: 3, right: 5 }; let lo = 0, hi = 0; for (let i = 0; i < 4000; i++) { K.tankStep(s, 3, 5, 1 / 60, { grip: 1 }); lo = Math.min(lo, s.x); hi = Math.max(hi, s.x); } near('tank, tracks 3 and 5 m/s: circle across (m)', hi - lo, 2.6 * 8 / 2, 0.01);
  const p = { x: 0, z: 0, heading: 0, left: 0, right: 0 }; for (let i = 0; i < 300; i++) K.tankStep(p, -2, 2, 1 / 60); below('tracks against each other: turns on the spot (m moved)', Math.hypot(p.x, p.z), 1e-9);
  const b = K.makeBody({ box: [0.5, 0.5, 0.5], mass: 500, p: [0, 1.5, 0], q: K.qAxis([1, 0, 1], 0.3) }), pts = [-1, 1].flatMap((x) => [-1, 1].flatMap((y) => [-1, 1].map((q) => [x / 4, y / 4, q / 4]))); let wet = 0; for (let i = 0; i < 1800; i++) { wet = K.floatStep(b, pts, 1, () => 0, 1 / 60, { drag: 3 }); b.v = [b.v[0], b.v[1] - 9.81 / 60, b.v[2]]; b.p = addMul(b.p, b.v, 1 / 60); b.q = K.qStep(b.q, b.w, 1 / 60); }
  near('crate half as dense as water: part under water', wet, 0.5, 0.01); near('  its middle at the surface (m)', b.p[1], 0, 0.02); below('  speed after 30 s', len(b.v), 0.01);
  yes('a spring that shoots back never pulls the wheel into the road', K.suspension(0.05, -2, 20000, 1500) === 0 && K.suspension(-0.1, 1, 20000, 1500) === 0);
  yes('grip: rises to the peak, then falls', K.tyreGrip(0.07) < K.tyreGrip(0.14) && K.tyreGrip(0.5) < K.tyreGrip(0.14)); near('  at the peak', K.tyreGrip(0.14), 1.1, 1e-12);
}
// ---------------------------------------------------------------- particles
part('12 particles');
{
  const e = { carry: 0 }; let n = 0; for (let i = 0; i < 600; i++) n += K.emitCount(e, 40, 1 / 60); near('40 a second for 10 s at 60 Hz', n, 400, 1);
  const o = { gravity: 0, drag: 2, swirl: 0, swirlSize: 1, wind: [0, 0, 0], bounce: 0, height: null }, speed = (fps) => { const s = K.makePool(1); K.spawn(s, 0, 0, 0, 10, 0, 0, 9, 1, 0); for (let i = 0; i < fps; i++) K.stepPool(s, 1 / fps, o); return s.vx[0]; };
  near('drag 2: speed after 1 s at 30 Hz', speed(30), 10 * Math.exp(-2), 1e-4); near('  at 144 Hz', speed(144), 10 * Math.exp(-2), 1e-4);
  const a = new Float64Array(3), b = new Float64Array(3), r = K.makeRng(8), q = new Float64Array(4), q2 = new Float64Array(4); let div = 0, big = 0, slope = 0; for (let i = 0; i < 500; i++) {
    const p = [K.rnd(r) * 9 - 4, K.rnd(r) * 9 - 4, K.rnd(r) * 9 - 4], h = 1e-4; let d = 0; for (let k = 0; k < 3; k++) { const x = p.slice(), y = p.slice(); x[k] += h; y[k] -= h; K.curlNoise(x, a); K.curlNoise(y, b); d += (a[k] - b[k]) / (2 * h); K.noiseSlope(x, q); const up = q[0]; K.noiseSlope(y, q); K.noiseSlope(p, q2); slope = Math.max(slope, Math.abs((up - q[0]) / (2 * h) - q2[k + 1])); }
    div = Math.max(div, Math.abs(d)); K.curlNoise(p, a); big = Math.max(big, Math.hypot(...a)); }
  below('noise slope against differences', slope, 1e-5); below('curl noise: largest divergence', div, 1e-4); yes('  while the flow itself is alive', big > 1, big, '> 1');
  const s = K.makePool(10000), rr = K.makeRng(1), full = { gravity: -0.5, drag: 1, swirl: 2, swirlSize: 1.5, wind: [1, 0, 0], bounce: 0.3, height: () => 0 }, c = { carry: 0 };
  const step = () => { for (let k = K.emitCount(c, 12000, 1 / 60); k > 0; k--) K.spawn(s, 0, 0.1, 0, K.rnd(rr) - 0.5, 2, K.rnd(rr) - 0.5, 1, 1, 0); K.stepPool(s, 1 / 60, full); };
  for (let i = 0; i < 120; i++) step(); const t0 = performance.now(); for (let i = 0; i < 200; i++) step(); const ms = (performance.now() - t0) / 200;
  const old = K.makePool(10000); for (let i = 0; i < 10000; i++) K.spawn(old, K.rnd(rr) * 9, 1, K.rnd(rr) * 9, 0, 1, 0, 1e9, 1, 0);
  const memory = (o) => { const list = []; for (let i = 0; i < 60; i++) K.stepPool(old, 1 / 60, o); for (let k = 0; k < 12; k++) { const m = process.memoryUsage().heapUsed; for (let i = 0; i < 12; i++) K.stepPool(old, 1 / 60, o); const d = process.memoryUsage().heapUsed - m; if (d >= 0) list.push(d / 12e4); } return list.sort((x, y) => x - y)[list.length >> 1]; }; // negative = the collector ran in between and hid it
  yes('pool full: refuses, never grows', s.count <= 10000 && s.refused > 0, s.count, '<= 10000'); below('update without swirl: new bytes per particle and frame', memory({ ...full, swirl: 0 }), 1); below('  with swirl (V8 boxes three numbers; no objects)', memory(full), 64); below('  milliseconds per frame with curl noise', ms, 12);
  let bad = 0; for (let i = 0; i < s.count; i++) if (!(s.y[i] >= 0) || s.age[i] >= s.life[i]) bad++; yes('  under the ground or overdue', bad === 0, bad, 0);
}
// ---------------------------------------------------------------- values.json
// [function, arguments, answer worked out apart from the kit or undefined, tolerance]. "$ram" means refs.ram.
const S = K.SHELLS, P = Math.PI, refs = { ram: S.ram, needle: S.needle, torch: S.torch, wood: K.MATERIALS.wood, brick: K.MATERIALS.brick, steel: K.MATERIALS.steel, core: { ...S.needle, slope: 1.3 } };
const cases = [
  ['rnd', [{ s: 12345 }], 0.9797282677609473], ['rnd', [{ s: 0 }], 0.26642920868471265], ['rnd', [{ s: 4294967295 }]], ['seedOf', [1, 2, 3]], ['seedOf', [77, 0, 4000000000]],
  ['cross', [[1, 2, 3], [4, 5, 6]], [-3, 6, -3]], ['basis', [[0, 1, 0]]], ['basis', [[0, 0, -1]]], ['qRot', [[0, 0.7071067811865476, 0, 0.7071067811865476], [0, 0, 1]], [1, 0, 0]], ['qStep', [[0, 0, 0, 1], [0, 2, 0], 0.1]],
  ['eulerStep', [[0, 0, 0], [1, 2, 0], [0, -10, 0], 0.1], { p: [0.1, 0.1, 0], v: [1, 1, 0] }], ['maxSpringDt', [400, 1], 0.1],
  ['springStep', [1, 0, 0, 1, 1, 0.25], { x: 0.534416051, v: -2.051689182 }], ['springStep', [1, 0, 0, 2, 0.3, 0.1]], ['springStep', [0, 5, 2, 1, 2, 0.05]], ['keplerPos', [1, 0.5, P], [-1.5, 0]], ['keplerPos', [2, 0.3, 1]],
  ['dragK', [0.3, 0.0001, 0.01], 0.0018375], ['terminalSpeed', [0.01], 31.32092], ['flatRange', [100, P / 4], 1019.367992], ['shotAccel', [[100, 0, 0], { k: 0.001, wind: [0, 0, 0] }], [-10, -9.81, 0]], ['shotStep', [[0, 0, 0], [0, 50, 700], { k: 0.0005, wind: [5, 0, 0] }, 1 / 60]], ['tracerOffset', [[0.2, -0.1, 0.5], 12.5, 25], [0.1, -0.05, 0.25]],
  ['segSphere', [[0, 0, 0], [0, 0, 10], [0, 0, 5], 1], { t: 0.4, n: [0, 0, -1] }], ['segSphere', [[0, 2, 0], [0, 2, 10], [0, 0, 5], 1], null], ['segCapsule', [[-5, 0.5, 0], [5, 0.5, 0], [0, 0, 0], [0, 2, 0], 1], { t: 0.4, n: [-1, 0, 0] }],
  ['segBox', [[0, 0, -5], [0, 0, 5], [-1, -1, 0], [1, 1, 0.5]], { t: 0.5, tOut: 0.55, n: [0, 0, -1] }], ['segBox', [[3, 0, -5], [3, 0, 5], [-1, -1, 0], [1, 1, 0.5]], null], ['sweepBox', [[1.2, 1.2, -5], [1.2, 1.2, 5], 0.5, [-1, -1, 0], [1, 1, 1]]], ['segTriangle', [[0.2, 0.2, 1], [0.2, 0.2, -1], [0, 0, 0], [1, 0, 0], [0, 1, 0]], { t: 0.5, n: [0, 0, 1] }],
  ['leadTime', [[0, 0, 100], [10, 0, 0], 100], 1.005038], ['leadTime', [[0, 0, 100], [0, 0, 120], 100], null], ['aimPitch', [500, 0, 100], { low: 0.256331711, high: 1.314464616 }], ['aimPitch', [2000, 0, 100], null], ['coneDir', [[0, 0, 1], 0.1, 0.25, 0, 0]], ['coneDir', [[0, 0, 1], 0.1, 0.5, 0.3, 0.4]], ['kickFor', [1.2, 4], 81.98222, 1e-4],
  ['penAtDistance', [150, 0.18, 2000], 100.86], ['penAtSpeed', [150, 500, 1000]], ['impactDeg', [[0, 0, -1], [0, 1, 1]], 45], ['effectiveMm', [80, 60], 160], ['effectiveMm', [80, 60, 1.4], 211.121265794], ['skipAngle', ['$ram', 100], 70], ['skipAngle', ['$ram', 42.5], 80], ['skipAngle', ['$ram', 20], 90], ['angleAfterBite', ['$ram', 100, 60], 55],
  ['hitPlate', ['$ram', 80, 60, 140, 'front']], ['hitPlate', ['$ram', 90, 75, 200]], ['hitPlate', ['$core', 80, 60, 200, 'front']], ['passChance', ['$core', 100, 45, 0]], ['hitPlate', ['$torch', 80, 60, 170]], ['hitLayers', ['$torch', [{ mm: 12, angleDeg: 0, gap: 0 }, { mm: 100, angleDeg: 30, gap: 0.5 }], { metres: 0, roll: 0 }]], ['passChance', ['$ram', 112, 45, 0]], ['passChance', ['$ram', 100, 45, 0], 1], ['rollChance', [0.5], 0.125], ['bounceDir', [[0, -0.6, -0.8], [0, 1, 0]]],
  ['throughWall', [1800, '$brick', 6], { through: true, energy: 1080, depthCm: 6 }], ['throughWall', [500, '$brick', 6], { through: false, energy: 0, depthCm: 4.166667 }], ['damageLeft', [34, 450, 1800], 17],
  ['falloff', [5, 1, 9, 1], 0.5], ['falloff', [5, 1, 9, 2], 0.25], ['frontArrival', [10]], ['pressurePulse', [0.05, 0.05], 0], ['splintersOn', [1000, 1, 10], 0.795775], ['capImpulse', [[0, 400, 0], 2, 12], [0, 24, 0]],
  ['springForce', [[0, 0, 0], [0, 2, 0], [0, 0, 0], [0, 1, 0], 1, 100, 10], [0, 110, 0]], ['springFor', [300, 1.5, 0.5]], ['suspension', [0.05, -2, 20000, 1500], 0], ['tyreGrip', [0.07], 0.825], ['tyreGrip', [-0.28], -0.95], ['curveAt', [[0, 0, 0.2, 1, 1, 0], 0.6], 0.5],
];
const answer = (c) => { const args = structuredClone(c[1]).map((a) => (typeof a === 'string' && a[0] === '$' ? refs[a.slice(1)] : a)); return K[c[0]](...args); };
const same = (a, b, tol) => { // only what b names is compared
  if (b === null || typeof b !== 'object') return typeof b === 'number' ? Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)) : a === b;
  return a !== null && typeof a === 'object' && Object.keys(b).every((k) => same(a[k], b[k], tol));
};
const tidy = (x) => (typeof x === 'number' ? (Object.is(x, -0) ? 0 : Number(x.toPrecision(12))) : Array.isArray(x) ? x.map(tidy) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, tidy(v)])) : x);
if (process.argv.includes('--write')) {
  const head = { about: 'Check a port of sim_kit.mjs: call fn with args, compare with out; relative tolerance 1e-6 (floats: 1e-4). "$ram" = refs.ram. by "hand" = the answer was also worked out apart from the kit.', refs };
  const lines = cases.map((c) => '    ' + JSON.stringify({ fn: c[0], args: c[1], out: c[0] === 'rnd' ? answer(c) : tidy(answer(c)), by: c[2] === undefined ? 'kit' : 'hand' }));
  writeFileSync(file('values.json'), JSON.stringify(head, null, 2).replace(/\n\}$/, `,\n  "cases": [\n${lines.join(',\n')}\n  ]\n}\n`));
}
const inPage = () => { const names = []; const body = readFileSync(file('sim_kit.mjs'), 'utf8').replace(/\r/g, '').replace(/^export (const|function) (\w+)/gm, (_, k, n) => { names.push(n); return `${k} ${n}`; }); return `const Kit = (() => {\n${body}return { ${names.join(', ')} };\n})();\n`; };
const MARK = ['/* KIT: a copy of sim_kit.mjs, made by "node test.mjs --write" - do not edit here */\n', '/* END OF KIT */'];
part('values.json, range.html');
{
  const wrong = cases.filter((c) => c[2] !== undefined && !same(answer(c), c[2], c[3] ?? 1e-6)); yes(`${cases.filter((c) => c[2] !== undefined).length} answers worked out by hand: wrong`, wrong.length === 0, wrong.map((c) => c[0] + JSON.stringify(answer(c))).join(' ') || 0, 0);
  const j = existsSync(file('values.json')) && JSON.parse(readFileSync(file('values.json'), 'utf8')); const off = j ? j.cases.filter((c) => !same(answer([c.fn, c.args]), c.out, 1e-9)) : [1]; yes(`values.json, ${j ? j.cases.length : 0} cases: wrong`, off.length === 0, off.length, 0);
  if (existsSync(file('range.html'))) {
    let h = readFileSync(file('range.html'), 'utf8').replace(/\r/g, ''); const a = h.indexOf(MARK[0]), b = h.indexOf(MARK[1]);
    if (process.argv.includes('--write') && a >= 0 && b > a) { h = h.slice(0, a) + MARK[0] + inPage() + h.slice(b); writeFileSync(file('range.html'), h); }
    yes('range.html carries exactly this kit', a >= 0 && h.slice(a + MARK[0].length, h.indexOf(MARK[1])) === inPage());
  } else yes('range.html exists', false);
}
// ---------------------------------------------------------------- the table
const cut = (s, n) => (s.length > n ? s.slice(0, n - 1) + '~' : s.padEnd(n));
for (const r of rows) console.log(r.part ? `\n${r.part}` : `${r.ok ? ' ok  ' : 'FAIL '} ${cut(r.what, 62)} ${cut(r.got.replace(/\n/g, ' / '), 40)} ${r.want}`);
const n = rows.filter((r) => !r.part).length;
console.log(`\n${n - failed} of ${n} right, ${((performance.now() - started) / 1000).toFixed(1)} s`);
process.exit(failed ? 1 : 0);
