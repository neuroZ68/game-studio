// sim_kit.mjs - tested game-physics rules without pictures and without an engine.
// Read a function, port it, check the port with values.json. No dependencies.
//
// Conventions: metres, seconds, kilograms, radians; y is up, right-handed. Armour alone speaks
// millimetres and degrees (names end in Deg), because designers and players do.
// Armour angles count from the plate's normal: 0 = straight on, 90 = grazing.
// Vectors are [x, y, z]; FVector, Unity's and Godot's Vector3 can all be indexed the same way.
// Unreal: centimetres, z up, left-handed. Unity: y up, left-handed. Convert at the border, not in here;
// in a left-handed engine only cross() and the quaternion functions care.
// Functions return new values. Those that change their first argument say "changes".
//
//  1 vectors and quaternions   2 time, chance, integration   3 projectiles      4 sweeps
//  5 aiming, spread, recoil    6 tank armour                 7 bullets in walls 8 explosions
//  9 rigid bodies             10 ropes and cloth            11 vehicles, water 12 particles

// ------------------------------------------------------------------ 1 vectors and quaternions
export const DEG = Math.PI / 180;
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const addMul = (a, b, s) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a) => Math.sqrt(dot(a, a));
export const norm = (a) => { const l = len(a); return l > 1e-12 ? mul(a, 1 / l) : [0, 0, 0]; };
export const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
export const smooth = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };

// Two directions at right angles to unit vector d and to each other. The usual "cross with up" fails
// when d IS up, which is exactly when somebody fires straight into the air; this one has no such case.
export function basis(d) {
  const s = d[2] >= 0 ? 1 : -1, a = -1 / (s + d[2]), b = d[0] * d[1] * a;
  return [[1 + s * d[0] * d[0] * a, s * b, -s * d[0]], [b, s + d[1] * d[1] * a, -d[1]]];
}

// Quaternions are [x, y, z, w].
export const qAxis = (axis, angle) => { const s = Math.sin(angle / 2), n = norm(axis); return [n[0] * s, n[1] * s, n[2] * s, Math.cos(angle / 2)]; };
export const qMul = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]];
export function qRot(q, v) {
  const u = [q[0], q[1], q[2]], t = addMul(cross(u, v), v, q[3]);
  return addMul(v, cross(u, t), 2);
}
export const qUnrot = (q, v) => qRot([-q[0], -q[1], -q[2], q[3]], v);
// Turn q by angular velocity w (world axes) for dt. Renormalising every step keeps boxes from shearing.
export function qStep(q, w, dt) {
  const d = qMul([w[0], w[1], w[2], 0], q), h = dt / 2;
  const r = [q[0] + d[0] * h, q[1] + d[1] * h, q[2] + d[2] * h, q[3] + d[3] * h];
  const l = Math.hypot(r[0], r[1], r[2], r[3]);
  return [r[0] / l, r[1] / l, r[2] / l, r[3] / l];
}

// ------------------------------------------------------------------ 2 time, chance, integration
// Physics runs in equal steps whatever the frame rate; the picture is blended between the last two
// steps. Without it a jump is higher at 144 Hz than at 30 Hz.
export const makeClock = (dt = 1 / 60, maxSteps = 5) => ({ dt, maxSteps, left: 0, steps: 0, dropped: 0 });
// Changes clock. Calls step(dt) as often as due and returns alpha 0..1: draw mix(previous, current, alpha).
export function tick(clock, frameSeconds, step) {
  clock.left += Math.max(0, frameSeconds);
  let n = 0;
  while (clock.left >= clock.dt - 1e-9 && n < clock.maxSteps) { step(clock.dt); clock.left -= clock.dt; clock.steps++; n++; }
  if (clock.left >= clock.dt) { // too slow a computer: forget the backlog, or every frame has more to do than the last
    const lost = Math.floor(clock.left / clock.dt) * clock.dt;
    clock.left -= lost; clock.dropped += lost;
  }
  return clamp(clock.left / clock.dt, 0, 1);
}

// Seeded random numbers (mulberry32). The state is one 32-bit integer, so it fits in a save game.
// Port: all sums and products wrap at 32 bits, unsigned (C#, C++: uint; GDScript: "& 0xFFFFFFFF" after each line).
export const makeRng = (seed) => ({ s: seed >>> 0 });
export function rnd(r) { // changes r; 0 <= result < 1
  r.s = (r.s + 0x6D2B79F5) >>> 0;
  let t = r.s;
  t = Math.imul(t ^ (t >>> 15), t | 1);
  t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}
// One seed out of several numbers, e.g. (match, player, shot): server and client then roll the same
// spread, and one more random spark somewhere does not move the next bullet.
export function seedOf(...parts) {
  let h = 2166136261;
  for (const p of parts) { h = Math.imul(h ^ (p >>> 0), 16777619) >>> 0; h = (h ^ (h >>> 13)) >>> 0; }
  return h;
}

// Semi-implicit Euler: speed first, then position with the NEW speed. As cheap as the wrong order, but
// it does not pump energy into springs. Enough for bodies, debris, characters.
export function eulerStep(p, v, a, dt) { const v2 = addMul(v, a, dt); return { p: addMul(p, v2, dt), v: v2 }; }
// It blows up when a spring is stiffer than the step allows. Stay under a third of this limit.
export const maxSpringDt = (stiffness, mass) => 2 / Math.sqrt(stiffness / mass);
// Stiff springs (camera, recoil, doors, UI): do not integrate, use the exact solution. Stable at any dt
// and the same at any frame rate. hz = swings per second, ratio: 1 = no overshoot, 0.3 = wobbly.
export function springStep(x, v, target, hz, ratio, dt) {
  const w = 2 * Math.PI * hz, d = x - target;
  if (Math.abs(ratio - 1) < 1e-4) {
    const e = Math.exp(-w * dt), j = (v + w * d) * dt;
    return { x: target + e * (d + j), v: e * (v - w * j) };
  }
  if (ratio < 1) {
    const wd = w * Math.sqrt(1 - ratio * ratio), e = Math.exp(-ratio * w * dt), c = Math.cos(wd * dt), s = Math.sin(wd * dt);
    return { x: target + e * (d * c + (v + ratio * w * d) / wd * s), v: e * (v * c - (w * w * d + ratio * w * v) / wd * s) };
  }
  const q = Math.sqrt(ratio * ratio - 1), r1 = -w * (ratio - q), r2 = -w * (ratio + q);
  const c2 = (v - r1 * d) / (r2 - r1), c1 = d - c2, e1 = Math.exp(r1 * dt), e2 = Math.exp(r2 * dt);
  return { x: target + c1 * e1 + c2 * e2, v: c1 * r1 * e1 + c2 * r2 * e2 };
}
// Orbits and other long smooth paths: velocity Verlet keeps an orbit closed for thousands of turns.
export function verletStep(p, v, accel, dt) {
  const half = addMul(v, accel(p), dt / 2), p2 = addMul(p, half, dt);
  return { p: p2, v: addMul(half, accel(p2), dt / 2) };
}
// RK4 is far more exact per step but slowly loses (or gains) energy: good for a prediction line, not for years of orbit.
export function rk4Step(p, v, accel, dt) {
  const a1 = accel(p, v), v2 = addMul(v, a1, dt / 2);
  const a2 = accel(addMul(p, v, dt / 2), v2), v3 = addMul(v, a2, dt / 2);
  const a3 = accel(addMul(p, v2, dt / 2), v3), v4 = addMul(v, a3, dt), a4 = accel(addMul(p, v3, dt), v4);
  return {
    p: addMul(p, add(add(v, v4), mul(add(v2, v3), 2)), dt / 6),
    v: addMul(v, add(add(a1, a4), mul(add(a2, a3), 2)), dt / 6) };
}
// Fast close orbits: put them on rails. Position in the orbit's plane, the body it circles at [0, 0].
export function keplerPos(axis, ecc, meanAnomaly) {
  let E = meanAnomaly;
  for (let i = 0; i < 12; i++) E -= (E - ecc * Math.sin(E) - meanAnomaly) / (1 - ecc * Math.cos(E));
  return [axis * (Math.cos(E) - ecc), axis * Math.sqrt(1 - ecc * ecc) * Math.sin(E)];
}

// ------------------------------------------------------------------ 3 projectiles
// env = { g, k, wind }. k (1/m) is all the drag a game needs: the shot loses about k * 100 % of its speed per metre.
export const dragK = (cd, area, mass, airDensity = 1.225) => 0.5 * airDensity * cd * area / mass;
export const terminalSpeed = (k, g = 9.81) => Math.sqrt(g / k);
export const flatRange = (speed, pitch, g = 9.81) => speed * speed * Math.sin(2 * pitch) / g; // no drag, level ground
export function shotAccel(v, env) {
  const w = env.wind || [0, 0, 0], r = sub(v, w), s = -(env.k || 0) * len(r); // drag works against the AIR, so wind is free
  return [r[0] * s, r[1] * s - (env.g ?? 9.81), r[2] * s];
}
// Midpoint step: without drag it is exact at any dt, with drag good to centimetres at 1/60 s.
export function shotStep(p, v, env, dt) {
  const v2 = addMul(v, shotAccel(addMul(v, shotAccel(v, env), dt / 2), env), dt);
  return { p: addMul(p, add(v, v2), dt / 2), v: v2 };
}
// Whole flight until the ground: for aiming lines, tables and tests.
export function flyShot(p, v, env, { dt = 1 / 120, maxTime = 60, groundY = 0 } = {}) {
  const path = [{ t: 0, p, v }];
  for (let i = 1; i * dt <= maxTime; i++) {
    const n = shotStep(p, v, env, dt);
    if (n.p[1] <= groundY && n.p[1] < p[1]) {
      const f = clamp((p[1] - groundY) / (p[1] - n.p[1]), 0, 1), land = { t: (i - 1 + f) * dt, p: mix(p, n.p, f), v: mix(v, n.v, f) };
      path.push(land);
      return { path, land };
    }
    p = n.p; v = n.v; path.push({ t: i * dt, p, v });
  }
  return { path, land: null };
}
// Tracer. The bullet starts at the eye (so it hits the crosshair) but the player sees a gun: shift the
// drawn line towards the muzzle and let the shift fade over the first metres.
export const tracerOffset = (muzzleMinusEye, travelled, fadeOver = 25) => mul(muzzleMinusEye, 1 - smooth(travelled / fadeOver));
// The tail must not reach back behind the gun in the first frames.
export const tracerTail = (p, v, length, travelled) => addMul(p, norm(v), -Math.min(length, travelled));

// ------------------------------------------------------------------ 4 sweeps
// Test the whole way of a step, a -> b, never only the end point: at 1,500 m/s one step of 1/60 s is 25 m.
// Result: { t, n } with t = 0..1 along a -> b and n the surface normal, or null. Starting inside gives t = 0.
// A target that moves too: use relativeEnd(), i.e. see the shot from the target.
export const relativeEnd = (b, targetBefore, targetAfter) => sub(b, sub(targetAfter, targetBefore));
export const nearest = (...hits) => hits.reduce((m, h) => (h && (!m || h.t < m.t) ? h : m), null);

export function segSphere(a, b, c, r) {
  const d = sub(b, a), m = sub(a, c), A = dot(d, d), B = dot(m, d), C = dot(m, m) - r * r;
  if (C <= 0) return { t: 0, n: len(m) > 1e-9 ? norm(m) : [0, 1, 0] };
  const D = B * B - A * C;
  if (A < 1e-18 || B >= 0 || D < 0) return null;
  const t = (-B - Math.sqrt(D)) / A;
  return t <= 1 ? { t, n: norm(addMul(m, d, t)) } : null;
}
export function closestOnSeg(p, q, x) {
  const d = sub(q, p), l = dot(d, d);
  return l < 1e-18 ? p : addMul(p, d, clamp(dot(sub(x, p), d) / l, 0, 1));
}
export function segCapsule(a, b, p, q, r) {
  const start = sub(a, closestOnSeg(p, q, a));
  if (dot(start, start) <= r * r) return { t: 0, n: len(start) > 1e-9 ? norm(start) : [0, 1, 0] };
  const d = sub(b, a), e = sub(q, p), ee = dot(e, e), m = sub(a, p);
  let side = null;
  if (ee > 1e-18) { // the tube between the two ends: a circle, seen along the axis
    const de = dot(d, e), me = dot(m, e), A = dot(d, d) - de * de / ee, B = dot(m, d) - me * de / ee, C = dot(m, m) - me * me / ee - r * r;
    const D = B * B - A * C;
    if (A > 1e-15 && D >= 0) {
      const t = (-B - Math.sqrt(D)) / A, along = (me + t * de) / ee;
      if (t >= 0 && t <= 1 && along >= 0 && along <= 1) side = { t, n: norm(sub(addMul(m, d, t), mul(e, along))) };
    }
  }
  return nearest(side, segSphere(a, b, p, r), segSphere(a, b, q, r));
}
// Box from corner lo to corner hi. Also gives tOut, where the line leaves: that is the wall's thickness for free.
export function segBox(a, b, lo, hi) {
  let t = 0, tOut = Infinity, axis = -1, sign = 0;
  for (let i = 0; i < 3; i++) {
    const d = b[i] - a[i];
    if (Math.abs(d) < 1e-12) { if (a[i] < lo[i] || a[i] > hi[i]) return null; continue; }
    let t0 = (lo[i] - a[i]) / d, t1 = (hi[i] - a[i]) / d, s = -1;
    if (t0 > t1) { const h = t0; t0 = t1; t1 = h; s = 1; }
    if (t0 > t) { t = t0; axis = i; sign = s; }
    if (t1 < tOut) tOut = t1;
    if (t > tOut) return null;
  }
  if (t > 1 || tOut < 0) return null;
  const n = [0, 0, 0];
  if (axis >= 0) n[axis] = sign; else { const d = norm(sub(a, b)); n[0] = d[0]; n[1] = d[1]; n[2] = d[2]; } // started inside
  return { t, tOut, n };
}
// Turned box: turn the line instead and use the simple box.
export function segObb(a, b, centre, half, q) {
  const h = segBox(qUnrot(q, sub(a, centre)), qUnrot(q, sub(b, centre)), mul(half, -1), half);
  return h && { t: h.t, tOut: h.tOut, n: qRot(q, h.n) };
}
export function segTriangle(a, b, v0, v1, v2) { // both sides count; n looks towards a
  const d = sub(b, a), e1 = sub(v1, v0), e2 = sub(v2, v0), h = cross(d, e2), det = dot(e1, h);
  if (Math.abs(det) < 1e-14) return null;
  const f = 1 / det, s = sub(a, v0), u = f * dot(s, h), q = cross(s, e1), v = f * dot(d, q), t = f * dot(e2, q);
  if (u < -1e-9 || v < -1e-9 || u + v > 1 + 1e-9 || t < 0 || t > 1) return null; // the small slack closes the seam between neighbours
  const n = norm(cross(e1, e2));
  return { t, n: dot(n, d) > 0 ? mul(n, -1) : n };
}
// A thick shot (grenade, cannon ball): grow the target by the shot's radius and test the thin line.
// Growing a box by its corners alone would hit thin air beside edges, so faces and rounded edges are tested apart.
export const sweepSphere = (a, b, rad, c, r) => segSphere(a, b, c, r + rad);
export const sweepCapsule = (a, b, rad, p, q, r) => segCapsule(a, b, p, q, r + rad);
export function sweepBox(a, b, rad, lo, hi) {
  let best = null;
  for (let i = 0; i < 3; i++) {
    const l = lo.slice(), h = hi.slice(); l[i] -= rad; h[i] += rad;
    best = nearest(best, segBox(a, b, l, h));
    const j = (i + 1) % 3, k = (i + 2) % 3;
    for (const J of [lo[j], hi[j]]) for (const K of [lo[k], hi[k]]) {
      const p = [0, 0, 0], q = [0, 0, 0];
      p[i] = lo[i]; q[i] = hi[i]; p[j] = q[j] = J; p[k] = q[k] = K;
      best = nearest(best, segCapsule(a, b, p, q, rad));
    }
  }
  return best && { t: best.t, n: best.n };
}
export function sweepTriangle(a, b, rad, v0, v1, v2) {
  const o = mul(norm(cross(sub(v1, v0), sub(v2, v0))), rad), m = mul(o, -1);
  const inside = segTriangle(add(a, o), add(a, m), v0, v1, v2); // touching already at the start, above the middle of the triangle
  if (inside) return { t: 0, n: norm(inside.t > 0.5 ? o : m) };
  return nearest(
    segTriangle(a, b, add(v0, o), add(v1, o), add(v2, o)), segTriangle(a, b, add(v0, m), add(v1, m), add(v2, m)),
    segCapsule(a, b, v0, v1, rad), segCapsule(a, b, v1, v2, rad), segCapsule(a, b, v2, v0, rad));
}

// ------------------------------------------------------------------ 5 aiming, spread, recoil
// When does a straight shot of this speed meet a target at rel (seen from the gun) moving with vel? null = never.
export function leadTime(rel, vel, speed) {
  const A = dot(vel, vel) - speed * speed, B = dot(rel, vel), C = dot(rel, rel);
  if (Math.abs(A) < 1e-9) return B < 0 ? -C / (2 * B) : null; // exactly as fast as the shot
  const D = B * B - A * C;
  if (D < 0) return null;
  const s = Math.sqrt(D), t1 = (-B - s) / A, t2 = (-B + s) / A, lo = Math.min(t1, t2), hi = Math.max(t1, t2);
  return lo > 0 ? lo : hi > 0 ? hi : null;
}
// Pitch for a target `dist` away and `height` above, without drag. low = direct fire, high = mortar. null = out of reach.
export function aimPitch(dist, height, speed, g = 9.81) {
  const s2 = speed * speed, D = s2 * s2 - g * (g * dist * dist + 2 * height * s2);
  if (D < 0) return null;
  return { low: Math.atan2(s2 - Math.sqrt(D), g * dist), high: Math.atan2(s2 + Math.sqrt(D), g * dist) };
}
// The full thing: moving target, drop, drag, wind. Shoot in the head, look by how much it misses, move the
// aim by that much, repeat. Three to five rounds are plenty. ok = false: out of reach.
export function solveAim(from, target, targetVel, speed, env, { tries = 10, dt = 1 / 120, close = 0.02, maxTime = 20 } = {}) {
  const t0 = leadTime(sub(target, from), targetVel, speed);
  if (t0 === null) return { ok: false, dir: norm(sub(target, from)), time: 0, miss: Infinity };
  let aim = addMul(target, targetVel, t0), best = { ok: false, dir: [0, 0, 0], time: 0, miss: Infinity };
  for (let k = 0; k < tries; k++) {
    const dir = norm(sub(aim, from));
    let p = from, v = mul(dir, speed), t = 0, near = Infinity, nearT = 0, gap = [0, 0, 0];
    while (t < maxTime) {
      const n = shotStep(p, v, env, dt), r0 = sub(addMul(target, targetVel, t), p), r1 = sub(addMul(target, targetVel, t + dt), n.p);
      const c = closestOnSeg(r0, r1, [0, 0, 0]), l = len(c); // nearest approach inside this step
      if (l < near) { near = l; gap = c; nearT = t + dt * (len(sub(r1, r0)) > 1e-9 ? len(sub(c, r0)) / len(sub(r1, r0)) : 0); }
      else if (l > near + speed * dt * 2) break; // flying away again
      p = n.p; v = n.v; t += dt;
    }
    if (near < best.miss) best = { ok: near <= close, dir, time: nearT, miss: near };
    if (near <= close) break;
    aim = add(aim, gap);
  }
  return best;
}
// A direction inside a cone. u1, u2 are random 0..1, so it always eats exactly two numbers (replays!).
// tight = 0: even over the disc (shotgun). tight = 0.4: denser in the middle, yet never outside the ring
// that the crosshair shows (rifle, tank gun). Two common mistakes: radius = u1 without the root clumps
// in the middle by accident; random yaw plus random pitch gives a square.
export function coneDir(dir, halfAngle, u1, u2, tight = 0) {
  let r = Math.sqrt(u1);
  if (tight > 0) r = tight * Math.sqrt(-2 * Math.log(1 - u1 * (1 - Math.exp(-1 / (2 * tight * tight)))));
  const [e1, e2] = basis(dir), a = r * halfAngle, f = 2 * Math.PI * u2, s = Math.sin(a);
  return norm(add(mul(dir, Math.cos(a)), add(mul(e1, s * Math.cos(f)), mul(e2, s * Math.sin(f)))));
}
// Recoil = a spring that each shot kicks. Say how far one shot shall climb and how fast it comes back;
// this gives the kick for springStep(..., ratio = 1): v += kickFor(1.2, 4) climbs exactly 1.2.
export const kickFor = (climb, hz) => climb * 2 * Math.PI * hz * Math.E;
// Changes r = { x, v, xSide, vSide }. x is added to the camera; the aim itself stays where the player put it.
export function recoilStep(r, hz, dt) {
  const a = springStep(r.x, r.v, 0, hz, 1, dt), b = springStep(r.xSide, r.vSide, 0, hz, 1, dt);
  r.x = a.x; r.v = a.v; r.xSide = b.x; r.vSide = b.v;
}

// ------------------------------------------------------------------ 6 tank armour
// Simplified rules in the manner of well-known tank games; every number is invented for play.
// pen: mm of steel at the muzzle. lossPerKm: share lost per km. bite: degrees by which the shell turns
// into the plate (normalisation). skipDeg: from this angle it bounces. spread: 0.1 = up to 10 % up or down.
// gapLoss: share of a shaped charge's jet lost per metre of air behind the first layer.
// slope (may be left out = 1): how hard slant is for this shell. 1 = only the longer way through the plate, as for
// a jet; 1.2 to 1.5 for solid shot, more for a small hard core. Known in outline, not looked up: tune it by the map in range.html.
export const SHELLS = {
  ram:    { name: 'Ram 85',    kind: 'solid', calibre: 85, speed: 780,  pen: 150, lossPerKm: 0.18, bite: 5, skipDeg: 70, spread: 0.1, gapLoss: 0,   damage: 180 },
  needle: { name: 'Needle 50', kind: 'solid', calibre: 50, speed: 1150, pen: 205, lossPerKm: 0.32, bite: 2, skipDeg: 68, spread: 0.1, gapLoss: 0,   damage: 110 },
  torch:  { name: 'Torch 90',  kind: 'jet',   calibre: 90, speed: 520,  pen: 240, lossPerKm: 0,    bite: 0, skipDeg: 82, spread: 0.1, gapLoss: 0.6, damage: 150 },
};
export const penAtDistance = (pen, lossPerKm, metres) => pen * Math.pow(1 - lossPerKm, metres / 1000);
// If the game flies the shell anyway, take its real speed instead: slower = less.
export const penAtSpeed = (pen, speed, muzzleSpeed) => pen * Math.pow(speed / muzzleSpeed, 1.4);
export const impactDeg = (dir, normal) => Math.acos(clamp(Math.abs(dot(norm(dir), norm(normal))), 0, 1)) / DEG;
// A big shell crushes a thin plate instead of glancing off: from calibre = plate on, the bounce angle
// rises, and from calibre = 3 x plate it never bounces. A ramp, so that 1 mm does not decide everything.
export function skipAngle(shell, mm) {
  if (shell.kind === 'jet') return shell.skipDeg;
  return shell.skipDeg + (90 - shell.skipDeg) * clamp((shell.calibre / mm - 1) / 2, 0, 1);
}
export function angleAfterBite(shell, mm, angleDeg) {
  return Math.max(0, angleDeg - (shell.kind === 'jet' ? 0 : shell.bite * clamp(shell.calibre / mm, 1, 2)));
}
export const effectiveMm = (mm, angleDeg, slope = 1) => mm / Math.pow(Math.max(0.01, Math.cos(angleDeg * DEG)), slope);
// roll -1..1 for the spread, middle values more often. on = false: always 0, the shot is pure arithmetic.
export function penRoll(rng, on = true) { return on ? rnd(rng) + rnd(rng) - 1 : 0; }
// Chance that penRoll gives at least r.
export const rollChance = (r) => (r <= -1 ? 1 : r >= 1 ? 0 : r < 0 ? 1 - (1 + r) * (1 + r) / 2 : (1 - r) * (1 - r) / 2);
export function passChance(shell, mm, angleDeg, metres = 0) {
  if (angleDeg >= skipAngle(shell, mm)) return 0;
  const pen = penAtDistance(shell.pen, shell.lossPerKm, metres), need = effectiveMm(mm, angleAfterBite(shell, mm, angleDeg), shell.slope);
  return shell.spread > 0 ? rollChance((need / pen - 1) / shell.spread) : pen >= need ? 1 : 0;
}

// One plate. pen = what the shell can do right now. The record says everything a player needs to
// understand a failed shot; text is made to be shown as it is.
export function hitPlate(shell, mm, angleDeg, pen, name = '') {
  const limit = skipAngle(shell, mm), used = angleAfterBite(shell, mm, angleDeg), need = effectiveMm(mm, used, shell.slope);
  const R = Math.round, bent = R(used) !== R(angleDeg) ? ` (bites in to ${R(used)})` : '';
  const what = `${name ? name + ': ' : ''}${R(mm)} mm at ${R(angleDeg)} degrees`;
  const rec = { name, mm, angleDeg, used, limit, need, pen, left: 0, result: 'stopped', text: '' };
  if (angleDeg >= limit) { rec.result = 'bounced'; rec.text = `${what}, bounces from ${R(limit)} on: bounced`; return rec; }
  if (pen >= need) { rec.result = 'through'; rec.left = pen - need; }
  rec.text = `${what}${bent} = ${R(need)} mm, shell ${R(pen)} mm: ${rec.result}`;
  if (rec.result === 'stopped' && R(pen) >= R(need)) rec.text += ' (by less than 1 mm)';
  return rec;
}
// Several layers one behind the other: [{ mm, angleDeg, gap, name }], gap = metres of air before this layer.
// Solid shot: each layer simply costs its thickness; air costs nothing.
// Shaped charge: goes off at the FIRST layer, and from there the jet loses gapLoss per metre of air. That
// is why a thin skirt far in front beats the same steel added to the main plate - for this kind only.
export function hitLayers(shell, layers, { metres = 0, roll = 0 } = {}) {
  let pen = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1 + shell.spread * roll);
  const steps = [];
  for (let i = 0; i < layers.length; i++) {
    const L = layers[i];
    if (i > 0 && shell.kind === 'jet') pen *= Math.max(0, 1 - shell.gapLoss * (L.gap || 0));
    const s = hitPlate(shell, L.mm, L.angleDeg, pen, L.name || (layers.length > 1 ? `layer ${i + 1}` : ''));
    steps.push(s); pen = s.left;
    if (s.result !== 'through') break;
  }
  const last = steps[steps.length - 1];
  return { result: last.result, steps, left: last.left, text: steps.map((s) => s.text).join('\n') };
}
// Bounce: the shell keeps most speed along the plate and little across it, so it leaves flatter than it came.
export function bounceDir(dir, normal, keepAcross = 0.35, keepAlong = 0.95) {
  const n = norm(normal), across = dot(dir, n), v = add(mul(addMul(dir, n, -across), keepAlong), mul(n, -across * keepAcross));
  return { dir: norm(v), speed: len(v) };
}
// A shot at a model of flat plates: [{ name, v: [corners, convex, in order], mm, spaced }].
// spaced = true: skirt or track, the shell goes on to what lies behind. result: through, stopped, bounced,
// passed (only through spaced parts, body not hit) or miss. One bounce is followed: the "shot trap".
// Turret, gun and hull move against each other: bring from and dir into the frame of each part (qUnrot), or
// turn that part's plates once per shot, and hand all of them in together.
export function shootPlates(plates, from, dir, shell, { metres = 0, roll = 0, reach = 40, bounces = 1 } = {}) {
  let pen = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1 + shell.spread * roll), p = from, d = norm(dir), lastSpaced = null;
  const steps = [], path = [from];
  const done = (result, thick = 0, normal = null) => ({ result, steps, path, point: path[path.length - 1], dir: d, normal, left: pen, thick,
    text: steps.length ? steps.map((s) => s.text).join('\n') : 'missed' });
  for (let guard = 0; guard < 12; guard++) {
    const start = addMul(p, d, 1e-4), end = addMul(p, d, reach);
    let hit = null, plate = null;
    for (const q of plates) for (let i = 2; i < q.v.length; i++) {
      const h = segTriangle(start, end, q.v[0], q.v[i - 1], q.v[i]);
      if (h && (!hit || h.t < hit.t)) { hit = h; plate = q; }
    }
    if (!hit) {
      path.push(addMul(p, d, 3));
      return done(steps.length === 0 ? 'miss' : steps[steps.length - 1].result === 'bounced' ? 'bounced' : 'passed');
    }
    p = mix(start, end, hit.t); path.push(p);
    if (lastSpaced && shell.kind === 'jet') pen *= Math.max(0, 1 - shell.gapLoss * len(sub(p, lastSpaced)));
    const s = hitPlate(shell, plate.mm, impactDeg(d, hit.n), pen, plate.name);
    steps.push(s);
    if (s.result === 'stopped') { pen = 0; return done('stopped', plate.mm, hit.n); }
    if (s.result === 'bounced') {
      const b = bounceDir(d, hit.n); d = b.dir; pen = penAtSpeed(pen, b.speed, 1);
      if (shell.kind === 'jet' || bounces-- <= 0) { path.push(addMul(p, d, 2)); return done('bounced', plate.mm, hit.n); }
      continue;
    }
    pen = s.left; lastSpaced = p;
    if (!plate.spaced) return done('through', plate.mm, hit.n);
  }
  return done('stopped');
}
// Behind the plate: how many splinters, how wide. A shot that barely made it throws them wide and weak.
export function splinterPlan(shell, mm, left) {
  const ease = clamp(left / (shell.pen * 0.5), 0, 1);
  if (shell.kind === 'jet') return { count: Math.round(clamp(shell.calibre / 8, 4, 30)), coneDeg: lerp(16, 10, ease), share: 0.4 };
  return { count: Math.round(clamp(shell.calibre / 8 + mm / 8, 6, 40)), coneDeg: lerp(45, 22, ease), share: lerp(0.4, 0.6, ease) };
}
// boxes: [{ name, lo, hi, hp, stops, crew }], stops 0..1 = share of a splinter's force that ends in this box.
// Half the damage travels in the shell itself, the rest in the splinters; what no box catches is lost.
export function behindPlate(boxes, point, dir, shell, plan, rng, reach = 5) {
  const taken = boxes.map(() => 0), rays = [], d0 = norm(dir);
  for (let i = 0; i <= plan.count; i++) {
    const d = i === 0 ? d0 : coneDir(d0, plan.coneDeg * DEG, rnd(rng), rnd(rng));
    const worth = shell.damage * (i === 0 ? 1 - plan.share : plan.share / plan.count), end = addMul(point, d, reach);
    const hits = [];
    boxes.forEach((b, k) => { const h = segBox(point, end, b.lo, b.hi); if (h) hits.push({ t: h.t, k }); });
    hits.sort((x, y) => x.t - y.t || x.k - y.k);
    let force = 1, stop = 1;
    for (const h of hits) {
      const s = force * boxes[h.k].stops; taken[h.k] += worth * s; force -= s;
      if (force < 0.05) { stop = h.t; break; }
    }
    rays.push({ to: mix(point, end, stop), main: i === 0 });
  }
  const hurt = boxes.map((b, k) => ({ name: b.name, crew: !!b.crew, damage: taken[k], hp: b.hp, out: taken[k] >= b.hp })).filter((b) => b.damage > 0.5);
  hurt.sort((a, b) => b.damage - a.damage);
  return { hurt, rays, total: taken.reduce((a, b) => a + b, 0),
    text: hurt.length ? hurt.map((b) => `${b.name} ${b.out ? 'out' : `${Math.round(b.damage)} of ${b.hp}`}`).join(', ') : 'nothing important hit' };
}
// An invented little tank, front towards +z, for tests and for the range page.
export const TANK = (() => {
  const both = (name, mm, v, spaced = false) => [ // left and right side from one drawing
    { name, mm, spaced, v }, { name, mm, spaced, v: v.map(([x, y, z]) => [-x, y, z]) }];
  const wide = (name, mm, x0, y0, z0, x1, y1, z1, spaced = false) => ({ name, mm, spaced, v: [[-x0, y0, z0], [x0, y0, z0], [x1, y1, z1], [-x1, y1, z1]] });
  return {
    plates: [
      wide('lower front', 70, 0.9, 0.45, 1.9, 0.9, 0.95, 2.3), wide('upper front', 95, 0.9, 0.95, 2.3, 0.9, 1.45, 1.5),
      wide('hull roof', 20, 0.9, 1.45, 1.5, 0.9, 1.45, -2), wide('hull rear', 35, 0.9, 1.45, -2, 0.9, 0.45, -2), wide('floor', 15, 0.9, 0.45, -2, 0.9, 0.45, 1.9),
      ...both('hull side', 45, [[0.9, 0.45, 1.9], [0.9, 0.95, 2.3], [0.9, 1.45, 1.5], [0.9, 1.45, -2], [0.9, 0.45, -2]]),
      ...both('track', 20, [[0.95, 0.1, 1.9], [1.4, 0.1, 1.9], [1.4, 1, 2.2], [0.95, 1, 2.2]], true),
      ...both('side skirt', 12, [[1.4, 0.1, 1.9], [1.4, 1, 2.2], [1.4, 1, -2.1], [1.4, 0.1, -1.9]], true),
      wide('turret front', 105, 0.55, 1.45, 1, 0.5, 2.05, 0.8), wide('gun shield', 45, 0.38, 1.52, 1.25, 0.38, 1.95, 1.15, true),
      ...both('turret cheek', 85, [[0.55, 1.45, 1], [0.95, 1.45, 0.3], [0.85, 2.05, 0.25], [0.5, 2.05, 0.8]]),
      ...both('turret side', 55, [[0.95, 1.45, 0.3], [0.9, 1.45, -0.9], [0.8, 2.05, -0.85], [0.85, 2.05, 0.25]]),
      wide('turret rear', 45, 0.9, 1.45, -0.9, 0.8, 2.05, -0.85), wide('turret roof', 20, 0.85, 2.05, 0.8, 0.85, 2.05, -0.85),
      { name: 'cupola', mm: 60, spaced: false, v: [[0.2, 2.05, 0.2], [0.6, 2.05, 0.2], [0.55, 2.3, 0.15], [0.25, 2.3, 0.15]] },
      { name: 'cupola roof', mm: 15, spaced: false, v: [[0.25, 2.3, 0.15], [0.55, 2.3, 0.15], [0.55, 2.3, -0.25], [0.25, 2.3, -0.25]] },
    ],
    boxes: [
      { name: 'driver', crew: true, lo: [-0.7, 0.55, 0.9], hi: [-0.2, 1.35, 1.4], hp: 40, stops: 0.8 },
      { name: 'radio operator', crew: true, lo: [0.2, 0.55, 0.9], hi: [0.7, 1.35, 1.4], hp: 40, stops: 0.8 },
      { name: 'gearbox', lo: [-0.5, 0.5, 1.45], hi: [0.5, 0.9, 1.9], hp: 90, stops: 0.7 },
      { name: 'gunner', crew: true, lo: [-0.6, 1.2, 0.2], hi: [-0.15, 2, 0.6], hp: 40, stops: 0.8 },
      { name: 'loader', crew: true, lo: [0.2, 1.2, -0.3], hi: [0.65, 2, 0.15], hp: 40, stops: 0.8 },
      { name: 'commander', crew: true, lo: [-0.6, 1.2, -0.7], hi: [-0.15, 2, -0.25], hp: 40, stops: 0.8 },
      { name: 'gun breech', lo: [-0.12, 1.55, -0.1], hi: [0.12, 1.85, 0.8], hp: 80, stops: 0.8 },
      { name: 'ammunition', lo: [0.45, 0.6, -0.8], hi: [0.85, 1.2, 0.5], hp: 60, stops: 0.6 },
      { name: 'engine', lo: [-0.6, 0.55, -1.9], hi: [0.6, 1.35, -1.0], hp: 120, stops: 0.8 },
    ],
  };
})();

// ------------------------------------------------------------------ 7 bullets in walls
// Every centimetre costs a fixed number of joules, so a wall has a thickness that stops the round for
// certain, which players can learn ("brick stops a pistol"). A share per centimetre would never reach zero.
// skipDeg: glancing off from this angle on (90 = never). bend: degrees of random turn when ALL energy is lost.
export const MATERIALS = {
  plaster: { perCm: 12,   skipDeg: 90, bend: 2 },
  wood:    { perCm: 45,   skipDeg: 90, bend: 6 },
  glass:   { perCm: 60,   skipDeg: 85, bend: 4 },
  flesh:   { perCm: 28,   skipDeg: 90, bend: 8 },
  brick:   { perCm: 120,  skipDeg: 80, bend: 14 },
  concrete:{ perCm: 230,  skipDeg: 78, bend: 14 },
  steel:   { perCm: 2400, skipDeg: 65, bend: 20 },
};
// pierce < 1: a hard or slim bullet that walls slow down less.
export const ROUNDS = {
  pistol: { name: 'pistol', energy: 500,  damage: 28, pierce: 1 },
  rifle:  { name: 'rifle',  energy: 1800, damage: 34, pierce: 1 },
  heavy:  { name: 'heavy',  energy: 3600, damage: 60, pierce: 0.8 },
};
// Damage follows speed (root of energy): a round that lost half its energy still does 71 %.
export const damageLeft = (damage, energy, fullEnergy) => damage * Math.sqrt(clamp(energy / fullEnergy, 0, 1));
export function throughWall(energy, material, cm, pierce = 1) {
  const cost = material.perCm * cm * pierce, stopsAt = energy / (material.perCm * pierce);
  return cost < energy ? { through: true, energy: energy - cost, depthCm: cm } : { through: false, energy: 0, depthCm: stopsAt };
}
// A round through a row of boxes [{ name, lo, hi, material, target }].
// In an engine you do not get tOut: cast the same ray BACKWARDS from beyond the wall to find the exit.
// rng = null: no bending and no luck at all.
export function traceBullet(boxes, from, dir, round, { rng = null, reach = 200, maxHits = 16 } = {}) {
  let p = from, d = norm(dir), E = round.energy, gone = 0;
  const steps = [], path = [{ p, energy: E }];
  let inside = null;
  for (let k = 0; k < maxHits && gone < reach; k++) {
    const end = addMul(p, d, reach - gone), all = reach - gone;
    let hit = null, box = null;
    for (const b of boxes) { if (b === inside) continue; const h = segBox(p, end, b.lo, b.hi); if (h && (!hit || h.t < hit.t)) { hit = h; box = b; } }
    if (!hit) { path.push({ p: end, energy: E }); break; }
    const m = MATERIALS[box.material], at = mix(p, end, hit.t), angle = impactDeg(d, hit.n);
    gone += all * hit.t;
    const s = { name: box.name || box.material, material: box.material, angleDeg: angle, enter: at, exit: null, cm: 0, before: E, after: 0,
      damage: box.target ? damageLeft(round.damage, E, round.energy) : 0, target: !!box.target, result: 'stopped', text: '' };
    steps.push(s); path.push({ p: at, energy: E }); inside = box;
    if (angle >= m.skipDeg) {
      const b = bounceDir(d, hit.n, 0.4, 0.85); d = b.dir; E *= b.speed * b.speed; p = addMul(at, hit.n, 1e-4);
      s.result = 'bounced'; s.after = E; s.text = `${s.name}: glances off at ${Math.round(angle)} degrees, ${Math.round(s.before)} -> ${Math.round(E)} J`;
      continue;
    }
    s.cm = Math.min(hit.tOut - hit.t, 1e9) * all * 100;
    const w = throughWall(E, m, s.cm, round.pierce);
    s.exit = addMul(at, d, w.depthCm / 100); E = w.energy; s.after = E; path.push({ p: s.exit, energy: E });
    if (!w.through) { s.text = `${s.name}: ${s.cm.toFixed(1)} cm of ${box.material}, stuck after ${w.depthCm.toFixed(1)} cm`; break; }
    s.result = 'through'; s.text = `${s.name}: ${s.cm.toFixed(1)} cm of ${box.material}, ${Math.round(s.before)} -> ${Math.round(E)} J`;
    gone += s.cm / 100; p = s.exit;
    if (rng) d = coneDir(d, m.bend * DEG * (1 - E / s.before), rnd(rng), rnd(rng)); // the more it lost here, the more it turns
  }
  return { steps, path, energy: E, damage: damageLeft(round.damage, E, round.energy), text: steps.map((s) => s.text).join('\n') || 'nothing hit' };
}

// ------------------------------------------------------------------ 8 explosions
// blast = { p, damage, impulse, inner, outer, power }. Full effect up to inner, nothing from outer on.
// power 1 = straight line (fair, readable), 2 = steep. True physics (1/r^3) feels like "all or nothing".
export function falloff(dist, inner, outer, power = 1) {
  if (dist <= inner) return 1;
  return dist >= outer ? 0 : Math.pow((outer - dist) / (outer - inner), power);
}
// Seven points of a body (middle and near each side). One ray to the centre makes cover all or nothing.
export function bodyPoints(centre, half, q = [0, 0, 0, 1]) {
  const f = 0.8, L = [[0, 0, 0], [f, 0, 0], [-f, 0, 0], [0, f, 0], [0, -f, 0], [0, 0, f], [0, 0, -f]];
  return L.map((l) => add(centre, qRot(q, [l[0] * half[0], l[1] * half[1], l[2] * half[2]])));
}
// lets(a, b) asks the game's own ray test: 1 = free, 0 = solid cover, between = thin cover.
export function blastAt(blast, points, lets) {
  let share = 0, seen = 0, push = [0, 0, 0];
  for (const x of points) {
    const d = sub(x, blast.p), r = len(d), f = falloff(r, blast.inner, blast.outer, blast.power);
    const l = f > 0 ? lets(blast.p, x) : 0;
    seen += l / points.length; share += f * l / points.length;
    push = addMul(push, r > 1e-6 ? mul(d, 1 / r) : [0, 1, 0], f * l / points.length);
  }
  return { damage: blast.damage * share, seen, impulse: mul(push, blast.impulse), text: `sees ${Math.round(seen * 100)} % of the body: ${Math.round(blast.damage * share)} damage` };
}
// Light things must not leave for orbit: limit the change of speed, not the impulse.
export function capImpulse(impulse, mass, maxSpeed) { const l = len(impulse), m = mass * maxSpeed; return l > m ? mul(impulse, m / l) : impulse; }
// The front starts faster than sound and slows down to it. The late thump is what makes a far explosion big:
// use the same time for damage, sound, dust and camera shake.
export const SOUND = 340;
export const frontRadius = (t, extra = 600, tau = 0.012) => SOUND * t + extra * tau * (1 - Math.exp(-t / tau)); // extra = speed above sound at t = 0
export function frontArrival(dist, extra = 600, tau = 0.012) {
  let lo = 0, hi = dist / SOUND;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2; if (frontRadius(m, extra, tau) < dist) lo = m; else hi = m; }
  return hi;
}
// Push at one place, t seconds after the front arrived: hard hit, then weak suction. For leaves, cloth, dust, shake.
export const pressurePulse = (t, lasts = 0.05) => (t < 0 || t > lasts * 6 ? 0 : (1 - t / lasts) * Math.exp(-t / lasts));
// Chain reaction. Never explode inside the damage call of another explosion: 30 barrels would call each other
// 30 deep, all in one frame. Put them in a list with a time; each barrel can get in only once.
// items: [{ p, hp, blast }]. Returns [{ i, t }] in order of time. fuse = seconds from "enough damage" to its bang.
export function chainReaction(items, first, lets, rng, fuse = 0.06) {
  const hp = items.map((b) => b.hp), queued = items.map(() => false), queue = [{ i: first, t: 0 }], events = [];
  queued[first] = true;
  while (queue.length) {
    let k = 0;
    for (let j = 1; j < queue.length; j++) if (queue[j].t < queue[k].t) k = j;
    const now = queue.splice(k, 1)[0], src = items[now.i];
    events.push(now);
    items.forEach((b, j) => {
      if (queued[j]) return;
      const d = len(sub(b.p, src.p)), dmg = src.blast.damage * falloff(d, src.blast.inner, src.blast.outer, src.blast.power) * (d < src.blast.outer ? lets(src.p, b.p) : 0);
      if (dmg <= 0) return;
      hp[j] -= dmg;
      if (hp[j] <= 0) { queued[j] = true; queue.push({ i: j, t: now.t + frontArrival(d) + fuse * (0.5 + (rng ? rnd(rng) : 0.5)) }); }
    });
  }
  return events;
}
// Splinter directions spread evenly over the ball: pure random ones leave holes and clumps that look like a bug.
export function splinterDir(i, count, turn = 0) {
  const y = 1 - 2 * (i + 0.5) / count, r = Math.sqrt(1 - y * y), f = i * 2.399963229728653 + turn;
  return [r * Math.cos(f), y, r * Math.sin(f)];
}
// Far targets need no rays: how many of count splinters hit an area at this distance, on average.
export const splintersOn = (count, area, dist) => count * Math.min(0.5, area / (4 * Math.PI * dist * dist));

// ------------------------------------------------------------------ 9 rigid bodies
// WHERE TO STOP: this world is for a hundred crates and splinters in a self-made engine, a server without an
// engine, or to understand what an engine does. With joints, meshes, ragdolls, characters, vehicles to win races
// with, or some hundred bodies: use Jolt, PhysX, Chaos, Rapier or Havok. They are years of work ahead.
export function makeBody({ box = null, ball = 0, mass = 0, p = [0, 0, 0], q = [0, 0, 0, 1], v = [0, 0, 0], w = [0, 0, 0], friction = 0.5, bounce = 0.1, tag = null }) {
  const im = mass > 0 ? 1 / mass : 0; // mass 0 = part of the world
  const I = box ? [box[1] ** 2 + box[2] ** 2, box[0] ** 2 + box[2] ** 2, box[0] ** 2 + box[1] ** 2].map((s) => s * mass / 3) : [1, 1, 1].map(() => 0.4 * mass * ball * ball);
  return { box, ball, mass, im, ii: I.map((s) => (s > 0 ? 1 / s : 0)), p, q, v, w, friction, bounce, tag, id: 0, asleep: false, calm: 0,
    size: box ? Math.min(...box) : ball, reach: box ? len(box) : ball };
}
export const makeWorld = (g = 9.81) => ({ g, bodies: [], contacts: [], rounds: 10, maxSpeed: 200, rolling: 0.05, calming: 0.1, nextId: 1 });
// Always remove bodies this way: whatever leaned on it must wake, or a sleeping crate stays hanging in the air.
export function removeBody(world, body) {
  world.bodies = world.bodies.filter((b) => b !== body);
  for (const c of world.contacts) for (const b of [c.A, c.B]) if (c.A === body || c.B === body) { b.calm = 0; b.asleep = false; }
  world.contacts = world.contacts.filter((c) => c.A !== body && c.B !== body);
}
const turnBy = (b, x) => { const l = qUnrot(b.q, x); return qRot(b.q, [l[0] * b.ii[0], l[1] * b.ii[1], l[2] * b.ii[2]]); }; // inverse inertia times x
export const velAt = (b, point) => add(b.v, cross(b.w, sub(point, b.p)));
export function pushAt(b, impulse, point) { // changes b
  if (!b.im) return;
  b.v = addMul(b.v, impulse, b.im); b.w = add(b.w, turnBy(b, cross(sub(point, b.p), impulse))); b.asleep = false; b.calm = 0;
}
export function rayWorld(world, a, b, skip = null) {
  let best = null;
  for (const o of world.bodies) {
    if (o === skip) continue;
    const h = o.box ? segObb(a, b, o.p, o.box, o.q) : segSphere(a, b, o.p, o.ball);
    if (h && (!best || h.t < best.t)) best = { t: h.t, n: h.n, body: o };
  }
  return best;
}
export function worldEnergy(world) { // moving + turning + height above y = 0
  let e = 0;
  for (const b of world.bodies) if (b.im) {
    const l = qUnrot(b.q, b.w);
    e += 0.5 * b.mass * dot(b.v, b.v) + 0.5 * (l[0] ** 2 / b.ii[0] + l[1] ** 2 / b.ii[1] + l[2] ** 2 / b.ii[2]) + b.mass * world.g * b.p[1];
  }
  return e;
}

// Contacts: { n: from A to B, points: [{ p, gap }] }, gap < 0 = overlap. A contact begins NEAR before it
// touches: otherwise resting boxes lose and regain their contacts every step and tremble. For fast pairs
// "near" grows with their speed, so that they are stopped at the surface instead of being pulled out of it.
const NEAR = 0.01;
function ballBall(A, B, near) {
  const d = sub(B.p, A.p), l = len(d), gap = l - A.ball - B.ball;
  if (gap > near) return null;
  const n = l > 1e-9 ? mul(d, 1 / l) : [0, 1, 0];
  return { n, points: [{ p: addMul(A.p, n, A.ball + gap / 2), gap }] };
}
function boxBall(A, B, near) {
  const c = qUnrot(A.q, sub(B.p, A.p)), h = A.box, k = [0, 1, 2].map((i) => clamp(c[i], -h[i], h[i]));
  let d = sub(c, k), l = len(d), n, gap;
  if (l > 1e-9) { gap = l - B.ball; n = mul(d, 1 / l); if (gap > near) return null; }
  else { // centre inside the box: leave through the nearest face
    let ax = 0, m = Infinity;
    for (let i = 0; i < 3; i++) if (h[i] - Math.abs(c[i]) < m) { m = h[i] - Math.abs(c[i]); ax = i; }
    n = [0, 0, 0]; n[ax] = c[ax] < 0 ? -1 : 1; gap = -m - B.ball;
  }
  const N = qRot(A.q, n);
  return { n: N, points: [{ p: addMul(B.p, N, -B.ball - gap / 2), gap }] };
}
// Two boxes: look along 15 directions for a gap (3 faces each, 9 pairs of edges). The direction with the
// smallest overlap is the contact normal; then cut the touching face of one box with the sides of the other.
function boxBox(A, B, near) {
  const X = [0, 1, 2].map((i) => { const e = [0, 0, 0]; e[i] = 1; return e; }), a = X.map((e) => qRot(A.q, e)), b = X.map((e) => qRot(B.q, e));
  const d = sub(B.p, A.p), width = (box, ax, n) => box[0] * Math.abs(dot(ax[0], n)) + box[1] * Math.abs(dot(ax[1], n)) + box[2] * Math.abs(dot(ax[2], n));
  let best = -Infinity, kind = 0, n = null, ei = 0, ej = 0;
  const look = (axis, k, handicap) => {
    const s = Math.abs(dot(d, axis)) - width(A.box, a, axis) - width(B.box, b, axis);
    if (s > near) return false;
    if (s > best + handicap) { best = s; kind = k; n = dot(d, axis) < 0 ? mul(axis, -1) : axis; return true; }
    return true;
  };
  // Handicaps: near ties must not flip between frames, so A's faces win over B's and faces over edges.
  for (const x of a) if (!look(x, 1, 0)) return null;
  for (const x of b) if (!look(x, 2, 0.001)) return null;
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) {
    const c = cross(a[i], b[j]), l = len(c);
    if (l < 1e-3) continue; // edges side by side: a face says the same
    const before = best;
    if (!look(mul(c, 1 / l), 3, 0.003)) return null;
    if (best !== before) { ei = i; ej = j; }
  }
  if (kind === 3) { // edge on edge: one point, where the two edges are nearest
    let pa = A.p, pb = B.p;
    for (let k = 0; k < 3; k++) {
      if (k !== ei) pa = addMul(pa, a[k], dot(a[k], n) > 0 ? A.box[k] : -A.box[k]);
      if (k !== ej) pb = addMul(pb, b[k], dot(b[k], n) < 0 ? B.box[k] : -B.box[k]);
    }
    const u = a[ei], v = b[ej], r = sub(pb, pa), uv = dot(u, v), s = (dot(u, r) - uv * dot(v, r)) / (1 - uv * uv), t = (uv * dot(u, r) - dot(v, r)) / (1 - uv * uv);
    return { n, points: [{ p: mix(addMul(pa, u, s), addMul(pb, v, t), 0.5), gap: best }] };
  }
  const flip = kind === 2, [R, ra, S, sa] = flip ? [B, b, A, a] : [A, a, B, b], out = flip ? mul(n, -1) : n; // out: from the cutting box R towards S
  let f = 0, g = 0;
  for (let i = 1; i < 3; i++) { if (Math.abs(dot(ra[i], out)) > Math.abs(dot(ra[f], out))) f = i; if (Math.abs(dot(sa[i], out)) > Math.abs(dot(sa[g], out))) g = i; }
  const g1 = (g + 1) % 3, g2 = (g + 2) % 3, mid = addMul(S.p, sa[g], dot(sa[g], out) > 0 ? -S.box[g] : S.box[g]);
  let poly = [[1, 1], [-1, 1], [-1, -1], [1, -1]].map(([x, y]) => addMul(addMul(mid, sa[g1], x * S.box[g1]), sa[g2], y * S.box[g2]));
  for (const k of [(f + 1) % 3, (f + 2) % 3]) for (const side of [1, -1]) {
    const next = [], dist = (x) => side * dot(sub(x, R.p), ra[k]) - R.box[k];
    for (let i = 0; i < poly.length; i++) {
      const p = poly[i], q = poly[(i + 1) % poly.length], dp = dist(p), dq = dist(q);
      if (dp <= 0) next.push(p);
      if ((dp < 0 && dq > 0) || (dp > 0 && dq < 0)) next.push(mix(p, q, dp / (dp - dq)));
    }
    poly = next;
  }
  const points = [];
  for (const p of poly) { const gap = dot(sub(p, R.p), out) - R.box[f], at = addMul(p, out, -gap / 2); if (gap <= near && !points.some((o) => len(sub(o.p, at)) < 0.02 * S.size)) points.push({ p: at, gap }); }
  return points.length ? { n, points } : null;
}
export function collide(A, B, near = NEAR) {
  if (A.box && B.box) return boxBox(A, B, near);
  if (A.box) return boxBall(A, B, near);
  if (B.box) { const c = boxBall(B, A, near); return c && { n: mul(c.n, -1), points: c.points }; }
  return ballBall(A, B, near);
}

// One step of the world. Changes world. Contacts are solved one after the other, several rounds ("sequential
// impulses"); last step's impulses are the first guess, and that is what lets a stack stand. Ten crates high is safe
// at 60 steps a second, twenty is not.
export function worldStep(world, dt) {
  const B = world.bodies;
  // 1. pairs that may touch: sorted along x, so that far ones never meet
  // Contacts are remembered by a number that a body keeps for life. By its place in the list, removing one barrel
  // hands every later pair the impulses of another pair, and heaps nearby twitch and wake up.
  for (const b of B) if (!b.id) b.id = world.nextId++;
  const order = B.map((b) => ({ b, i: b.id, lo: b.p[0] - b.reach * 1.5 - NEAR, hi: b.p[0] + b.reach * 1.5 + NEAR })).sort((x, y) => x.lo - y.lo || x.i - y.i);
  const old = new Map(world.contacts.map((c) => [c.key, c])), contacts = [];
  for (let i = 0; i < order.length; i++) for (let j = i + 1; j < order.length && order[j].lo <= order[i].hi; j++) {
    const [x, y] = order[i].i < order[j].i ? [order[i], order[j]] : [order[j], order[i]], P = x.b, Q = y.b;
    if (!P.im && !Q.im) continue;
    if ((P.asleep || !P.im) && (Q.asleep || !Q.im)) { const o = old.get(x.i * 65536 + y.i); if (o) contacts.push(o); continue; }
    const near = clamp(len(sub(P.v, Q.v)) * dt, NEAR, 0.5 * Math.min(P.im ? P.size : 1, Q.im ? Q.size : 1) + NEAR);
    if (len(sub(P.p, Q.p)) > P.reach + Q.reach + near) continue;
    const c = collide(P, Q, near);
    if (!c) continue;
    const key = x.i * 65536 + y.i, was = old.get(key), t = basis(c.n);
    const points = c.points.map((k) => {
      const at = qUnrot(P.q, sub(k.p, P.p)), close = 0.1 * Math.min(P.im ? P.size : 1, Q.im ? Q.size : 1) + 0.005;
      const twin = was && was.points.find((o) => !o.used && len(sub(o.at, at)) < close);
      if (twin) twin.used = true; // one old impulse must not count for two points
      return { p: k.p, gap: k.gap, at, j0: twin ? twin.j0 : 0 }; // same place as last step? start from last step's impulse
    });
    const mid = mul(points.reduce((m, k) => add(m, k.p), [0, 0, 0]), 1 / points.length), f = was ? add(mul(was.t[0], was.f1), mul(was.t[1], was.f2)) : [0, 0, 0];
    contacts.push({ key, A: P, B: Q, n: c.n, t, points, p: mid, f1: dot(f, t[0]), f2: dot(f, t[1]), ft: was ? was.ft : 0, wide: points.reduce((m, k) => m + len(sub(k.p, mid)), 0) / points.length, mu: Math.sqrt(P.friction * Q.friction), bounce: Math.max(P.bounce, Q.bounce) });
  }
  contacts.sort((x, y) => x.key - y.key); // always the same order = always the same result
  world.contacts = contacts;
  // 2. waking spreads along contacts, sleeping only as a whole heap: a sleeping crate on a moving one hangs in the air
  const root = new Map(B.map((b) => [b, b])), find = (b) => { while (root.get(b) !== b) b = root.get(b); return b; };
  for (const c of contacts) if (c.A.im && c.B.im) root.set(find(c.A), find(c.B));
  const heap = new Map();
  for (const b of B) if (b.im) { const r = find(b); heap.set(r, Math.min(heap.has(r) ? heap.get(r) : Infinity, b.calm)); }
  for (const b of B) if (b.im) { const s = heap.get(find(b)) > 0.5; if (s && !b.asleep) { b.v = [0, 0, 0]; b.w = [0, 0, 0]; } b.asleep = s; }
  // 3. gravity, then contacts
  const awake = B.filter((b) => b.im && !b.asleep), live = contacts.filter((c) => (c.A.im && !c.A.asleep) || (c.B.im && !c.B.asleep));
  for (const b of awake) b.v = [b.v[0], b.v[1] - world.g * dt, b.v[2]];
  const push = (c, k, j) => { // k.ra, k.rb: arms from the centres to the point
    if (c.A.im) { c.A.v = addMul(c.A.v, j, -c.A.im); c.A.w = sub(c.A.w, turnBy(c.A, cross(k.ra, j))); }
    if (c.B.im) { c.B.v = addMul(c.B.v, j, c.B.im); c.B.w = add(c.B.w, turnBy(c.B, cross(k.rb, j))); }
  };
  const speed = (c, k) => sub(add(c.B.v, cross(c.B.w, k.rb)), add(c.A.v, cross(c.A.w, k.ra)));
  const heavy = (c, k, dir) => { // how much mass the contact feels in this direction
    const x = cross(k.ra, dir), y = cross(k.rb, dir);
    return 1 / (c.A.im + c.B.im + dot(x, turnBy(c.A, x)) + dot(y, turnBy(c.B, y)));
  };
  const twist = (c, j) => { if (c.A.im) c.A.w = sub(c.A.w, turnBy(c.A, mul(c.n, j))); if (c.B.im) c.B.w = add(c.B.w, turnBy(c.B, mul(c.n, j))); };
  for (const c of live) {
    for (const k of c.points) {
      k.ra = sub(k.p, c.A.p); k.rb = sub(k.p, c.B.p);
      k.m0 = heavy(c, k, c.n); k.came = dot(speed(c, k), c.n); k.most = 0;
    }
    c.ra = sub(c.p, c.A.p); c.rb = sub(c.p, c.B.p);
    c.m1 = heavy(c, c, c.t[0]); c.m2 = heavy(c, c, c.t[1]); c.mt = 1 / (dot(c.n, turnBy(c.A, c.n)) + dot(c.n, turnBy(c.B, c.n)));
  }
  for (const c of live) {
    for (const k of c.points) push(c, k, mul(c.n, k.j0));
    push(c, c, add(mul(c.t[0], c.f1), mul(c.t[1], c.f2))); twist(c, c.ft);
  }
  const solve = (repair, back) => { // forwards and backwards in turn: always the same way round lets some high towers sway and fall
    for (let z = 0; z < live.length; z++) {
      const c = back ? live[live.length - 1 - z] : live[z];
      // Friction once per touching face, in its middle, limited by the whole load, plus a limit against turning on
      // the spot. (Friction at every corner by itself pulls against its neighbours: boxes slid 65 % too far.)
      let load = 0; for (const k of c.points) load += k.j0;
      const s = speed(c, c); let a = c.f1 - dot(s, c.t[0]) * c.m1, b = c.f2 - dot(s, c.t[1]) * c.m2;
      const l = Math.hypot(a, b), max = c.mu * load;
      if (l > max) { a *= max / l; b *= max / l; } // one vector, not two limits: those would grip 41 % better along diagonals
      push(c, c, add(mul(c.t[0], a - c.f1), mul(c.t[1], b - c.f2))); c.f1 = a; c.f2 = b;
      const tw = clamp(c.ft - dot(sub(c.B.w, c.A.w), c.n) * c.mt, -max * c.wide, max * c.wide);
      twist(c, tw - c.ft); c.ft = tw;
      for (const k of c.points) {
        // still apart: may close the gap exactly. Overlapping: push out gently, a part per step, with a speed limit.
        const want = k.gap > 0 ? -k.gap / dt : repair ? Math.min(-Math.min(0, k.gap + 0.002) * 0.2 / dt, 2) : 0;
        const j = Math.max(0, k.j0 - (dot(speed(c, k), c.n) - want) * k.m0);
        push(c, k, mul(c.n, j - k.j0)); k.j0 = j; k.most = Math.max(k.most, j);
      }
    }
  };
  for (let i = 0; i < world.rounds; i++) solve(true, i % 2 === 1);
  for (const c of live) for (const k of c.points) k.gap += dot(speed(c, k), c.n) * dt; // the gap after this move: step 5 must not use the old one
  // 4. move. Something small and fast looks ahead for walls (only walls: crates may miss each other)
  for (const b of awake) {
    const s = len(b.v); if (s > world.maxSpeed) b.v = mul(b.v, world.maxSpeed / s);
    let to = addMul(b.p, b.v, dt);
    if (s * dt > b.size) for (const o of B) if (!o.im) {
      const h = o.box ? segObb(b.p, to, o.p, o.box, o.q) : segSphere(b.p, to, o.p, o.ball);
      if (h && h.t > 0) to = mix(b.p, to, Math.max(0, h.t - 0.9 * b.size / len(sub(to, b.p))));
    }
    b.p = to;
    // Turning keeps the angular momentum L, not the angular speed: a thrown plank then tumbles as it should
    // and cannot gain energy from nothing.
    const l = qUnrot(b.q, b.w), L = qRot(b.q, [0, 1, 2].map((i) => (b.ii[i] ? l[i] / b.ii[i] : 0))), spin = (q) => turnBy({ q, ii: b.ii }, L);
    b.q = qStep(b.q, spin(qStep(b.q, b.w, dt / 2)), dt); b.w = spin(b.q);
  }
  // 5. take back the speed that pushing-out added (else overlapping things shoot apart out of nothing), then bounce
  for (let i = 0; i < 3; i++) solve(false, i % 2 === 1);
  for (const c of live) if (c.bounce > 0) for (const k of c.points) if (k.came < -1 && k.most > 0) { // slow contacts do not bounce, or nothing ever lies still
    const j = Math.max(0, k.j0 - (dot(speed(c, k), c.n) + c.bounce * k.came) * k.m0);
    push(c, k, mul(c.n, j - k.j0)); k.j0 = j;
  }
  // 6. a ball rolls for ever unless told not to; then: who has been calm for how long
  for (const c of live) for (const b of [c.A, c.B]) if (b.ball && b.im && !b.asleep) { const w = len(b.w); b.w = mul(b.w, w > 1e-9 ? Math.max(0, 1 - world.rolling * world.g / b.ball * dt / w) : 1); }
  for (const b of awake) {
    b.w = mul(b.w, 1 / (1 + world.calming * dt)); // a trace of damping on turning, as every engine has
    b.calm = dot(b.v, b.v) < 0.01 && dot(b.w, b.w) < 0.02 ? b.calm + dt : 0;
  }
}
// The force of a spring with damper between two points (a pulls towards b). For stiff ones mind maxSpringDt.
export function springForce(pa, pb, va, vb, rest, k, c) {
  const d = sub(pb, pa), l = len(d), n = l > 1e-9 ? mul(d, 1 / l) : [0, 1, 0];
  return mul(n, k * (l - rest) + c * dot(sub(vb, va), n));
}

// ------------------------------------------------------------------ 10 ropes and cloth
// Points and links. Many small steps with ONE pass beat one step with many passes: same cost, much stiffer.
// The stretch falls with the square of `parts`: 40 kg on a 6 kg rope: 5 parts 3.7 %, 10 parts 0.9 %, 20 parts 0.2 %.
// give = metres per newton a link yields (0 = steel wire). Unlike "stiffness 0..1" it means the same at any frame rate.
export const makeSoft = () => ({ p: [], v: [], im: [], links: [], load: [] });
export function makeRope(a, b, parts, mass, { give = 0, pinA = true, pinB = false, slack = 1 } = {}) {
  const s = makeSoft(), l = len(sub(b, a)) / parts * slack;
  for (let i = 0; i <= parts; i++) {
    s.p.push(mix(a, b, i / parts)); s.v.push([0, 0, 0]); s.im.push((i === 0 && pinA) || (i === parts && pinB) ? 0 : (parts + 1) / mass);
    if (i) s.links.push([i - 1, i, l, give]);
  }
  return s;
}
export function makeCloth(corner, right, down, nx, ny, mass, give = 1e-6) { // hangs from its whole upper edge
  const s = makeSoft(), at = (x, y) => y * (nx + 1) + x, r = len(right) / nx, d = len(down) / ny;
  for (let y = 0; y <= ny; y++) for (let x = 0; x <= nx; x++) {
    s.p.push(addMul(addMul(corner, right, x / nx), down, y / ny)); s.v.push([0, 0, 0]); s.im.push(y === 0 ? 0 : (nx + 1) * (ny + 1) / mass);
    if (x) s.links.push([at(x - 1, y), at(x, y), r, give]);
    if (y) s.links.push([at(x, y - 1), at(x, y), d, give]);
    if (x && y) { s.links.push([at(x - 1, y - 1), at(x, y), Math.hypot(r, d), give * 50]); s.links.push([at(x, y - 1), at(x - 1, y), Math.hypot(r, d), give * 50]); } // against shearing
  }
  return s;
}
// Changes s. s.load[i] is the pull in link i in newtons: compare it with a limit and remove the link = a rope that tears.
export function softStep(s, dt, { g = 9.81, parts = 10, drag = 0.2, wind = [0, 0, 0], floor = -Infinity, balls = [] } = {}) {
  const h = dt / parts;
  s.load.length = s.links.length;
  for (let n = 0; n < parts; n++) {
    const before = s.p.slice();
    for (let i = 0; i < s.p.length; i++) if (s.im[i]) {
      const v = addMul(wind, sub(s.v[i], wind), Math.exp(-drag * h));
      s.p[i] = addMul(s.p[i], [v[0], v[1] - g * h, v[2]], h);
    }
    for (let k = 0; k < s.links.length; k++) {
      const [a, b, rest, give] = s.links[k], d = sub(s.p[b], s.p[a]), l = len(d), w = s.im[a] + s.im[b];
      if (!w || l < 1e-9) { s.load[k] = 0; continue; }
      const f = (l - rest) / (w + give / (h * h));
      s.p[a] = addMul(s.p[a], d, f * s.im[a] / l); s.p[b] = addMul(s.p[b], d, -f * s.im[b] / l);
      s.load[k] = f / (h * h);
    }
    for (let i = 0; i < s.p.length; i++) if (s.im[i]) {
      for (const c of balls) { const d = sub(s.p[i], c.p), l = len(d); if (l < c.r) s.p[i] = addMul(c.p, l > 1e-9 ? d : [0, 1, 0], c.r / (l > 1e-9 ? l : 1)); }
      if (s.p[i][1] < floor) s.p[i] = [lerp(s.p[i][0], before[i][0], 0.5), floor, lerp(s.p[i][2], before[i][2], 0.5)]; // half the slide is lost = friction
      s.v[i] = mul(sub(s.p[i], before[i]), 1 / h);
    }
  }
}

// ------------------------------------------------------------------ 11 vehicles, water
// Choose a spring by how it shall feel: hz 1.2 = limousine, 2 = sports car, 3 = race car; ratio about 0.4 to 0.7.
export function springFor(massOnWheel, hz, ratio) { const w = 2 * Math.PI * hz; return { k: massOnWheel * w * w, c: 2 * ratio * massOnWheel * w }; }
export const sag = (hz, g = 9.81) => g / Math.pow(2 * Math.PI * hz, 2); // how deep it stands at rest, in metres
// A wheel can push the car up but never pull it down: without the 0 the car sticks to crests.
export const suspension = (squeeze, squeezeSpeed, k, c) => (squeeze <= 0 ? 0 : Math.max(0, k * squeeze + c * squeezeSpeed));
// Grip over slip: up to the peak, then less. The fall behind the peak IS the drift; peak = slide makes a car on rails.
export function tyreGrip(slip, peakSlip = 0.14, peak = 1.1, slide = 0.8) {
  const x = Math.abs(slip) / peakSlip;
  return Math.sign(slip) * (x <= 1 ? peak * (2 * x - x * x) : slide + (peak - slide) / (1 + (x - 1) * (x - 1)));
}
export function makeCar({ mass = 1200, half = [0.9, 0.35, 2.1], p = [0, 1, 0], hz = 1.8, ratio = 0.5, power = 9000, brake = 14000, peak = 1.1, slide = 0.85, antiRoll = 0.6 } = {}) {
  const wheels = [];
  for (const z of [1.35, -1.35]) for (const x of [-0.8, 0.8]) wheels.push({ at: [x, -0.1, z], steer: z > 0, drive: z < 0, radius: 0.33, rest: 0.35, squeeze: 0, onGround: false });
  return { body: makeBody({ box: half, mass, p }), wheels, ...springFor(mass / 4, hz, ratio), power, brake, peak, slide, antiRoll, steerAngle: 0 };
}
// Changes car. input = { gas -1..1, brake 0..1, steer -1..1 (+ = left) }. ray(from, dir, length) -> { dist, n } or null: the engine's own ray.
export function carStep(car, input, ray, dt, g = 9.81) {
  const b = car.body, up = qRot(b.q, [0, 1, 0]), fwd0 = qRot(b.q, [0, 0, 1]), speed = Math.abs(dot(b.v, fwd0));
  const want = input.steer * 0.6 / (1 + speed / 12); // less lock at speed, or every touch of a key is a spin
  car.steerAngle += clamp(want - car.steerAngle, -3 * dt, 3 * dt);
  const pushes = [];
  for (const w of car.wheels) {
    const top = add(b.p, qRot(b.q, w.at)), hit = ray(top, mul(up, -1), w.rest + w.radius);
    w.onGround = !!hit; w.squeeze = hit ? w.rest + w.radius - hit.dist : 0;
    if (!hit) continue;
    const at = addMul(top, up, -hit.dist), v = velAt(b, at), load = suspension(w.squeeze, -dot(v, hit.n), car.k, car.c), u = [v[0], v[1] - g * dt, v[2]];
    const f0 = w.steer ? qRot(qAxis(up, car.steerAngle), fwd0) : fwd0, fwd = norm(addMul(f0, hit.n, -dot(f0, hit.n))), side = cross(hit.n, fwd);
    // Tyres and brakes already know this step's gravity (u), or a parked car creeps downhill. The damper must not
    // (v), or the car stands too high.
    const vf = dot(u, fwd), vs = dot(u, side), stop = b.mass / 4 / dt; // the force that would stop this quarter of the car within one step
    let fs = -tyreGrip(Math.atan2(vs, Math.abs(vf) + 0.5), 0.14, car.peak, car.slide) * load;
    fs = clamp(fs, -Math.abs(vs) * stop, Math.abs(vs) * stop); // never more than stopping: else a parked car trembles
    let ff = w.drive ? input.gas * car.power / 2 : 0;
    if (input.brake) ff -= Math.sign(vf) * Math.min(input.brake * car.brake / 4, Math.abs(vf) * stop);
    const f = Math.hypot(ff, fs), max = car.peak * load; // one budget of grip for both: braking hard in a bend pushes wide
    if (f > max && f > 0) { ff *= max / f; fs *= max / f; }
    pushes.push([mul(hit.n, load * dt), at], [add(mul(fwd, ff * dt), mul(side, fs * dt)), addMul(at, up, car.antiRoll * dot(sub(b.p, at), up))]); // tyre forces act higher than in truth: cars that do not roll over
  }
  for (const [j, at] of pushes) pushAt(b, j, at); // all wheels see the same car, then all push
  b.v = addMul(b.v, [0, -g, 0], dt); b.p = addMul(b.p, b.v, dt); b.q = qStep(b.q, b.w, dt);
}
export const heightRay = (height) => (from, dir, length) => { // a ray for a height map: a few steps of Newton
  let t = 0;
  for (let i = 0; i < 6; i++) { const x = addMul(from, dir, t); t += (x[1] - height(x[0], x[2])) / Math.max(0.2, -dir[1]); }
  if (t < 0 || t > length) return null;
  const x = addMul(from, dir, t), e = 0.05;
  return { dist: t, n: norm([height(x[0] - e, x[2]) - height(x[0] + e, x[2]), 2 * e, height(x[0], x[2] - e) - height(x[0], x[2] + e)]) };
};
// Tank steering: two tracks. Changes s = { x, z, heading, left, right }; heading 0 looks to +z, + turns left (to +x).
// wantLeft, wantRight in m/s. Moves along the exact arc, so the circle is the same at any dt.
export function tankStep(s, wantLeft, wantRight, dt, { gauge = 2.6, accel = 4, grip = 0.8 } = {}) {
  s.left += clamp(wantLeft - s.left, -accel * dt, accel * dt); s.right += clamp(wantRight - s.right, -accel * dt, accel * dt);
  const v = (s.left + s.right) / 2, turn = grip * (s.right - s.left) / gauge, a = turn * dt; // grip < 1: tracks scrub sideways while turning
  const k = Math.abs(a) < 1e-6 ? 1 : Math.sin(a / 2) / (a / 2), mid = s.heading + a / 2;
  s.x += Math.sin(mid) * v * dt * k; s.z += Math.cos(mid) * v * dt * k; s.heading += a;
}
// Floating: some points of the hull ask how deep they are. Changes body. points in body space, each stands for
// volume / points.length. Four corners are enough for a crate or a boat; one point alone never tilts.
export function floatStep(body, points, volume, water, dt, { density = 1000, g = 9.81, height = 0.5, drag = 1.5 } = {}) {
  let wet = 0; const pushes = [];
  for (const l of points) {
    const p = add(body.p, qRot(body.q, l)), under = clamp((water(p[0], p[2]) - p[1]) / height + 0.5, 0, 1); // height: of the piece this point stands for
    if (!under) continue;
    wet += under / points.length;
    const lift = density * g * volume / points.length * under * dt, v = velAt(body, p), d = Math.min(1, drag * under * dt) * body.mass / points.length;
    pushes.push([[-v[0] * d * 0.5, lift - v[1] * d, -v[2] * d * 0.5], p]); // water brakes: without it a boat bobs forever
  }
  for (const [j, p] of pushes) pushAt(body, j, p); // together: one by one, each sees the last one's push, and a crate at rest slowly turns for ever
  return wet;
}

// ------------------------------------------------------------------ 12 particles
// One array per property and a fixed size: nothing is created while the game runs, so no collector pauses.
// Living ones are 0..count-1. A dead one is overwritten by the last: order changes, holes never appear.
export function makePool(max) {
  const f = () => new Float32Array(max);
  return { max, count: 0, refused: 0, x: f(), y: f(), z: f(), vx: f(), vy: f(), vz: f(), age: f(), life: f(), size: f(), look: new Uint8Array(max) };
}
export function spawn(s, x, y, z, vx, vy, vz, life, size, look) { // changes s; returns the place or -1 when full
  if (s.count >= s.max) { s.refused++; return -1; }
  const i = s.count++;
  s.x[i] = x; s.y[i] = y; s.z[i] = z; s.vx[i] = vx; s.vy[i] = vy; s.vz[i] = vz; s.age[i] = 0; s.life[i] = life; s.size[i] = size; s.look[i] = look;
  return i;
}
// How many to make now. Keeps the fraction, otherwise 40 per second at 60 Hz gives none at all. Changes e = { carry }.
export function emitCount(e, perSecond, dt) { e.carry += perSecond * dt; const n = Math.floor(e.carry); e.carry -= n; return n; }
// A curve as a flat list t0, v0, t1, v1, ... For size, alpha, rate over life.
export function curveAt(keys, t) {
  const n = keys.length;
  if (t <= keys[0]) return keys[1];
  for (let i = 2; i < n; i += 2) if (t <= keys[i]) return keys[i - 1] + (keys[i + 1] - keys[i - 1]) * (t - keys[i - 2]) / (keys[i] - keys[i - 2]);
  return keys[n - 1];
}
// Smooth noise WITH its slope (value noise, quintic) at p. Writes value, d/dx, d/dy, d/dz into out[0..3].
// p and out are arrays that you keep: numbers handed over one by one cost JavaScript 190 bytes per particle and frame, this way 48.
const corner = (x, y, z) => { let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(z, 1274126177); h = Math.imul(h ^ (h >>> 13), 1103515245); return ((h ^ (h >>> 16)) >>> 0) / 2147483648 - 1; };
export function noiseSlope(p, out) {
  const x = p[0], y = p[1], z = p[2], X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), u = x - X, v = y - Y, w = z - Z;
  const U = u * u * u * (u * (u * 6 - 15) + 10), W = w * w * w * (w * (w * 6 - 15) + 10), Q = v * v * v * (v * (v * 6 - 15) + 10);
  const dU = 30 * u * u * (u * (u - 2) + 1), dQ = 30 * v * v * (v * (v - 2) + 1), dW = 30 * w * w * (w * (w - 2) + 1);
  const a = corner(X, Y, Z), b = corner(X + 1, Y, Z), c = corner(X, Y + 1, Z), d = corner(X + 1, Y + 1, Z);
  const e = corner(X, Y, Z + 1), f = corner(X + 1, Y, Z + 1), g = corner(X, Y + 1, Z + 1), h = corner(X + 1, Y + 1, Z + 1);
  const k1 = b - a, k2 = c - a, k3 = e - a, k4 = a - b - c + d, k5 = a - c - e + g, k6 = a - b - e + f, k7 = -a + b + c - d + e - f - g + h;
  out[0] = a + k1 * U + k2 * Q + k3 * W + k4 * U * Q + k5 * Q * W + k6 * W * U + k7 * U * Q * W;
  out[1] = dU * (k1 + k4 * Q + k6 * W + k7 * Q * W);
  out[2] = dQ * (k2 + k5 * W + k4 * U + k7 * W * U);
  out[3] = dW * (k3 + k6 * U + k5 * Q + k7 * U * Q);
}
// Curl noise: a flow without sources or drains, so smoke swirls and never bunches up into lines.
const n1 = new Float64Array(4), n2 = new Float64Array(4), n3 = new Float64Array(4), flow = new Float64Array(3), here = new Float64Array(3), away = new Float64Array(3);
export function curlNoise(p, out) { // three noises far apart make a vector field; this is its curl
  noiseSlope(p, n1);
  away[0] = p[0] + 31.4; away[1] = p[1] - 17.7; away[2] = p[2] + 5.3; noiseSlope(away, n2);
  away[0] = p[0] - 8.1; away[1] = p[1] + 47.2; away[2] = p[2] - 26.9; noiseSlope(away, n3);
  out[0] = n3[2] - n2[3]; out[1] = n1[3] - n3[1]; out[2] = n2[1] - n1[2];
}
// Changes s. o = { gravity (negative rises), drag 1/s, swirl m/s, swirlSize m, wind [x,y,z], bounce, height(x, z) or null }.
export function stepPool(s, dt, o) {
  const keep = Math.exp(-o.drag * dt), wx = o.wind[0], wy = o.wind[1], wz = o.wind[2], sc = 1 / (o.swirlSize || 1); // exp: the same drag at any frame rate
  for (let i = 0; i < s.count;) {
    s.age[i] += dt;
    if (s.age[i] >= s.life[i]) { // the last one moves in here and has its turn now
      const l = --s.count;
      s.x[i] = s.x[l]; s.y[i] = s.y[l]; s.z[i] = s.z[l]; s.vx[i] = s.vx[l]; s.vy[i] = s.vy[l]; s.vz[i] = s.vz[l];
      s.age[i] = s.age[l]; s.life[i] = s.life[l]; s.size[i] = s.size[l]; s.look[i] = s.look[l];
      continue;
    }
    let ax = wx, ay = wy, az = wz; // the air here: wind plus swirl. Drag pulls the particle towards IT, not towards rest.
    if (o.swirl) { here[0] = s.x[i] * sc; here[1] = s.y[i] * sc; here[2] = s.z[i] * sc; curlNoise(here, flow); ax += flow[0] * o.swirl; ay += flow[1] * o.swirl; az += flow[2] * o.swirl; }
    s.vx[i] = ax + (s.vx[i] - ax) * keep; s.vy[i] = ay + (s.vy[i] - ay) * keep - o.gravity * dt; s.vz[i] = az + (s.vz[i] - az) * keep;
    s.x[i] += s.vx[i] * dt; s.y[i] += s.vy[i] * dt; s.z[i] += s.vz[i] * dt;
    if (o.height) {
      const h = o.height(s.x[i], s.z[i]);
      if (s.y[i] < h) { s.y[i] = h; if (s.vy[i] < 0) s.vy[i] *= -o.bounce; s.vx[i] *= 0.7; s.vz[i] *= 0.7; }
    }
    i++;
  }
}
// What an explosion is made of, in the order the eye gets it. Not one big puff: a flash far too bright for two
// frames, fast sparks, a ball that brakes hard, dust that runs along the ground, smoke that stays.
export const BLAST_LAYERS = [
  { name: 'flash',  count: 1,  delay: 0,    speed: [0, 0],   life: [0.06, 0.09], size: [3, 3],      up: 0,   flat: 0,   gravity: 0,    drag: 0,   swirl: 0,   grow: [0, 1, 1, 1.6] },
  { name: 'fire',   count: 45, delay: 0,    speed: [6, 16],  life: [0.25, 0.6],  size: [0.5, 1.1],  up: 0.3, flat: 0,   gravity: -3,   drag: 7,   swirl: 2,   grow: [0, 0.4, 0.2, 1, 1, 0.2] },
  { name: 'sparks', count: 70, delay: 0,    speed: [14, 38], life: [0.4, 1.2],   size: [0.04, 0.09], up: 0.4, flat: 0,  gravity: 9.81, drag: 1.2, swirl: 0,   grow: [0, 1, 1, 0.3] },
  { name: 'dust',   count: 50, delay: 0.03, speed: [8, 18],  life: [0.7, 1.6],   size: [0.5, 1],    up: 0,   flat: 1,   gravity: -0.3, drag: 4,   swirl: 0.8, grow: [0, 0.4, 0.5, 1.3, 1, 1.8] },
  { name: 'smoke',  count: 40, delay: 0.08, speed: [2, 6],   life: [1.5, 3.5],   size: [0.8, 1.6],  up: 0.6, flat: 0,   gravity: -1.2, drag: 2,   swirl: 1.5, grow: [0, 0.5, 0.3, 1.2, 1, 2.2] },
];
export function burst(pool, layer, x, y, z, rng, look, scale = 1) { // changes pool, rng
  for (let i = 0; i < layer.count; i++) {
    const h = layer.flat ? 0.08 * rnd(rng) : 2 * rnd(rng) - 1, r = Math.sqrt(1 - h * h), f = 2 * Math.PI * rnd(rng);
    const sp = lerp(layer.speed[0], layer.speed[1], rnd(rng)) * scale, up = layer.up * sp;
    spawn(pool, x, y, z, r * Math.cos(f) * sp, Math.abs(h) * sp + up, r * Math.sin(f) * sp, lerp(layer.life[0], layer.life[1], rnd(rng)), lerp(layer.size[0], layer.size[1], rnd(rng)) * scale, look);
  }
}
