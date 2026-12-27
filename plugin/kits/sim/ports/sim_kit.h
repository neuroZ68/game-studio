// sim_kit.h - game rules ported from sim_kit.mjs: chance, springs, shots, armour, walls, blasts, tyres, water.
// Compiled and checked with Visual Studio 2022 and clang 17; never compiled inside Unreal.
// C++17, header only, no engine calls, no exceptions, no RTTI: you cast the rays, this decides what they mean.
// Names are those of the original, so that both files can be read side by side.
//
// Metres, seconds, kilograms, radians. Armour alone: millimetres and degrees (names end in Deg), counted from the
// plate's normal: 0 = straight on, 90 = grazing.
//
// OWN ENGINE: just include it. y is up; define SIMKIT_Z_UP before the include if z is.
// UNREAL: #define SIMKIT_UNREAL before the include. Then Vec = FVector (doubles since 5.0), Quat = FQuat and z is up.
//   Unreal counts in CENTIMETRES, these rules in metres. Convert at the border and nowhere else: positions, speeds and
//   sizes / 100 on the way in (simkit::fromCm), * 100 on the way out (simkit::toCm). Directions and normals need nothing.
//   Do not try to feed centimetres and "adjust" the numbers: drag, sound, gap losses and falloffs all hide a metre.
//   An impulse in N s (kg m/s) has to be * 100 for AddImpulse (kg cm/s).
//   Text: FString(UTF8_TO_TCHAR(hit.text.c_str())). For an actor's hot loop replace std::function by a template.
// Unreal is left-handed; nothing here minds: only the pattern inside a cone is mirrored.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <limits>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace simkit {

// -------------------------------------------------------------------- vectors
#ifdef SIMKIT_UNREAL
#ifndef SIMKIT_Z_UP
#define SIMKIT_Z_UP
#endif
using Vec = FVector;
using Quat = FQuat;
inline double X(const Vec& a) { return a.X; }
inline double Y(const Vec& a) { return a.Y; }
inline double Z(const Vec& a) { return a.Z; }
inline double qx(const Quat& q) { return q.X; }
inline double qy(const Quat& q) { return q.Y; }
inline double qz(const Quat& q) { return q.Z; }
inline double qw(const Quat& q) { return q.W; }
inline Vec fromCm(const Vec& a) { return Vec(a.X / 100, a.Y / 100, a.Z / 100); }
inline Vec toCm(const Vec& a) { return Vec(a.X * 100, a.Y * 100, a.Z * 100); }
#else
struct Vec { double x = 0, y = 0, z = 0; Vec() = default; Vec(double ax, double ay, double az) : x(ax), y(ay), z(az) {} };
struct Quat { double x = 0, y = 0, z = 0, w = 1; Quat() = default; Quat(double ax, double ay, double az, double aw) : x(ax), y(ay), z(az), w(aw) {} };
inline double X(const Vec& a) { return a.x; }
inline double Y(const Vec& a) { return a.y; }
inline double Z(const Vec& a) { return a.z; }
inline double qx(const Quat& q) { return q.x; }
inline double qy(const Quat& q) { return q.y; }
inline double qz(const Quat& q) { return q.z; }
inline double qw(const Quat& q) { return q.w; }
#endif
#ifdef SIMKIT_Z_UP
inline Vec up() { return Vec(0, 0, 1); }
#else
inline Vec up() { return Vec(0, 1, 0); }
#endif
constexpr double PI_ = 3.14159265358979323846, E_ = 2.71828182845904523536, DEG = PI_ / 180, INF = std::numeric_limits<double>::infinity();
inline Vec add(const Vec& a, const Vec& b) { return Vec(X(a) + X(b), Y(a) + Y(b), Z(a) + Z(b)); }
inline Vec sub(const Vec& a, const Vec& b) { return Vec(X(a) - X(b), Y(a) - Y(b), Z(a) - Z(b)); }
inline Vec mul(const Vec& a, double s) { return Vec(X(a) * s, Y(a) * s, Z(a) * s); }
inline Vec addMul(const Vec& a, const Vec& b, double s) { return Vec(X(a) + X(b) * s, Y(a) + Y(b) * s, Z(a) + Z(b) * s); }
inline double dot(const Vec& a, const Vec& b) { return X(a) * X(b) + Y(a) * Y(b) + Z(a) * Z(b); }
inline Vec cross(const Vec& a, const Vec& b) { return Vec(Y(a) * Z(b) - Z(a) * Y(b), Z(a) * X(b) - X(a) * Z(b), X(a) * Y(b) - Y(a) * X(b)); }
inline double len(const Vec& a) { return std::sqrt(dot(a, a)); }
inline Vec norm(const Vec& a) { const double l = len(a); return l > 1e-12 ? mul(a, 1 / l) : Vec(0, 0, 0); }
inline Vec mix(const Vec& a, const Vec& b, double t) { return addMul(a, sub(b, a), t); }
inline double height(const Vec& a) { return dot(a, up()); }
inline double lerp(double a, double b, double t) { return a + (b - a) * t; }
inline double clamp(double x, double lo, double hi) { return (std::min)(hi, (std::max)(lo, x)); } // brackets: windows.h has macros of that name
inline double smooth(double x) { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }
// Two directions at right angles to unit vector d and to each other; also right when d points straight up.
inline std::pair<Vec, Vec> basis(const Vec& d) {
  const double s = Z(d) >= 0 ? 1 : -1, a = -1 / (s + Z(d)), b = X(d) * Y(d) * a;
  return {Vec(1 + s * X(d) * X(d) * a, s * b, -s * X(d)), Vec(b, s + Y(d) * Y(d) * a, -Y(d))};
}
inline Vec qRot(const Quat& q, const Vec& v) { const Vec u(qx(q), qy(q), qz(q)), t = addMul(cross(u, v), v, qw(q)); return addMul(v, cross(u, t), 2); }

// -------------------------------------------------------------------- chance
// One 32-bit number of state: fits in a save game, the same on every machine (std::uniform_real_distribution is not).
struct Rng { uint32_t s = 0; };
inline Rng makeRng(uint32_t seed) { return Rng{seed}; }
inline double rnd(Rng& r) { // 0 <= result < 1. Keep it a double: rounded to float it can become exactly 1
  r.s += 0x6D2B79F5u;
  uint32_t t = r.s;
  t = (t ^ (t >> 15)) * (t | 1u);
  t ^= t + (t ^ (t >> 7)) * (t | 61u);
  return (t ^ (t >> 14)) / 4294967296.0;
}
// One seed from several numbers, e.g. seedOf({match, player, shot}): server and client then roll the same spread.
inline uint32_t seedOf(std::initializer_list<uint32_t> parts) {
  uint32_t h = 2166136261u;
  for (uint32_t p : parts) { h = (h ^ p) * 16777619u; h ^= h >> 13; }
  return h;
}

// -------------------------------------------------------------------- springs, recoil
inline double maxSpringDt(double stiffness, double mass) { return 2 / std::sqrt(stiffness / mass); }
struct Spring { double x = 0, v = 0; };
// Exact solution, stable at any dt, the same at any frame rate. hz = swings per second; ratio 1 = no overshoot, 0.3 = wobbly.
inline Spring springStep(double x, double v, double target, double hz, double ratio, double dt) {
  const double w = 2 * PI_ * hz, d = x - target;
  if (std::fabs(ratio - 1) < 1e-4) {
    const double e = std::exp(-w * dt), j = (v + w * d) * dt;
    return {target + e * (d + j), e * (v - w * j)};
  }
  if (ratio < 1) {
    const double wd = w * std::sqrt(1 - ratio * ratio), e = std::exp(-ratio * w * dt), c = std::cos(wd * dt), s = std::sin(wd * dt);
    return {target + e * (d * c + (v + ratio * w * d) / wd * s), e * (v * c - (w * w * d + ratio * w * v) / wd * s)};
  }
  const double q = std::sqrt(ratio * ratio - 1), r1 = -w * (ratio - q), r2 = -w * (ratio + q);
  const double c2 = (v - r1 * d) / (r2 - r1), c1 = d - c2, e1 = std::exp(r1 * dt), e2 = std::exp(r2 * dt);
  return {target + c1 * e1 + c2 * e2, c1 * r1 * e1 + c2 * r2 * e2};
}
// Recoil = a spring that each shot kicks: r.v += kickFor(1.2, 4) climbs exactly 1.2 and comes back at 4 Hz.
struct Recoil { double x = 0, v = 0, xSide = 0, vSide = 0; };
inline double kickFor(double climb, double hz) { return climb * 2 * PI_ * hz * E_; }
inline void recoilStep(Recoil& r, double hz, double dt) {
  const Spring a = springStep(r.x, r.v, 0, hz, 1, dt), b = springStep(r.xSide, r.vSide, 0, hz, 1, dt);
  r.x = a.x; r.v = a.v; r.xSide = b.x; r.vSide = b.v;
}

// -------------------------------------------------------------------- shots
// k (1/m) is all the drag a game needs: the shot loses about k * 100 % of its speed per metre.
struct Env { double g = 9.81, k = 0; Vec wind = Vec(0, 0, 0); };
inline double dragK(double cd, double area, double mass, double airDensity = 1.225) { return 0.5 * airDensity * cd * area / mass; }
inline double terminalSpeed(double k, double g = 9.81) { return std::sqrt(g / k); }
inline double flatRange(double speed, double pitch, double g = 9.81) { return speed * speed * std::sin(2 * pitch) / g; }
inline Vec shotAccel(const Vec& v, const Env& env) {
  const Vec r = sub(v, env.wind); // drag works against the AIR, so wind is free
  return addMul(mul(r, -env.k * len(r)), up(), -env.g);
}
struct PosVel { Vec p, v; };
// One physics step. Then cast a ray (or sphere) from the old p to the new p: never test only the end point.
inline PosVel shotStep(const Vec& p, const Vec& v, const Env& env, double dt) {
  const Vec v2 = addMul(v, shotAccel(addMul(v, shotAccel(v, env), dt / 2), env), dt);
  return {addMul(p, add(v, v2), dt / 2), v2};
}
struct Moment { double t = 0; Vec p, v; };
// Whole flight until the ground, for aiming lines. path may be null; no value: still flying after maxTime.
inline std::optional<Moment> flyShot(Vec p, Vec v, const Env& env, double dt = 1.0 / 120, double maxTime = 60, double groundY = 0, std::vector<Moment>* path = nullptr) {
  if (path) path->push_back({0, p, v});
  for (int i = 1; i * dt <= maxTime; i++) {
    const PosVel n = shotStep(p, v, env, dt);
    if (height(n.p) <= groundY && height(n.p) < height(p)) {
      const double f = clamp((height(p) - groundY) / (height(p) - height(n.p)), 0, 1);
      const Moment land{(i - 1 + f) * dt, mix(p, n.p, f), mix(v, n.v, f)};
      if (path) path->push_back(land);
      return land;
    }
    p = n.p; v = n.v;
    if (path) path->push_back({i * dt, p, v});
  }
  return std::nullopt;
}
// The bullet starts at the eye, the player sees a gun: shift the drawn line to the muzzle, let the shift fade.
inline Vec tracerOffset(const Vec& muzzleMinusEye, double travelled, double fadeOver = 25) { return mul(muzzleMinusEye, 1 - smooth(travelled / fadeOver)); }
inline Vec tracerTail(const Vec& p, const Vec& v, double length, double travelled) { return addMul(p, norm(v), -(std::min)(length, travelled)); }

// -------------------------------------------------------------------- aiming, spread
// When does a straight shot of this speed meet a target at rel (seen from the gun) moving with vel? No value = never.
inline std::optional<double> leadTime(const Vec& rel, const Vec& vel, double speed) {
  const double A = dot(vel, vel) - speed * speed, B = dot(rel, vel), C = dot(rel, rel);
  if (std::fabs(A) < 1e-9) { if (B < 0) return -C / (2 * B); return std::nullopt; }
  const double D = B * B - A * C;
  if (D < 0) return std::nullopt;
  const double s = std::sqrt(D), t1 = (-B - s) / A, t2 = (-B + s) / A, lo = (std::min)(t1, t2), hi = (std::max)(t1, t2);
  if (lo > 0) return lo;
  if (hi > 0) return hi;
  return std::nullopt;
}
struct Pitch { double low = 0, high = 0; };
// Pitch for a target `dist` away and `rise` above, without drag. low = direct, high = mortar. No value = out of reach.
inline std::optional<Pitch> aimPitch(double dist, double rise, double speed, double g = 9.81) {
  const double s2 = speed * speed, D = s2 * s2 - g * (g * dist * dist + 2 * rise * s2);
  if (D < 0) return std::nullopt;
  return Pitch{std::atan2(s2 - std::sqrt(D), g * dist), std::atan2(s2 + std::sqrt(D), g * dist)};
}
inline Vec closestToZero(const Vec& p, const Vec& q) { const Vec d = sub(q, p); const double l = dot(d, d); return l < 1e-18 ? p : addMul(p, d, clamp(-dot(p, d) / l, 0, 1)); }
struct Aim { bool ok = false; Vec dir = Vec(0, 0, 0); double time = 0, miss = INF; };
// Moving target, drop, drag, wind: shoot in the head, move the aim by the miss, repeat. Up to some thousand steps:
// call it a few times a second per gun, not every frame for every bot. ok = false: out of reach.
inline Aim solveAim(const Vec& from, const Vec& target, const Vec& targetVel, double speed, const Env& env, int tries = 10, double dt = 1.0 / 120, double closeTo = 0.02, double maxTime = 20) {
  Aim best;
  const std::optional<double> t0 = leadTime(sub(target, from), targetVel, speed);
  if (!t0) { best.dir = norm(sub(target, from)); return best; }
  Vec aim = addMul(target, targetVel, *t0);
  for (int k = 0; k < tries; k++) {
    const Vec dir = norm(sub(aim, from));
    Vec p = from, v = mul(dir, speed), gap(0, 0, 0);
    double t = 0, least = INF, leastT = 0;
    while (t < maxTime) {
      const PosVel n = shotStep(p, v, env, dt);
      const Vec r0 = sub(addMul(target, targetVel, t), p), r1 = sub(addMul(target, targetVel, t + dt), n.p), c = closestToZero(r0, r1);
      const double l = len(c), way = len(sub(r1, r0));
      if (l < least) { least = l; gap = c; leastT = t + dt * (way > 1e-9 ? len(sub(c, r0)) / way : 0); }
      else if (l > least + speed * dt * 2) break; // flying away again
      p = n.p; v = n.v; t += dt;
    }
    if (least < best.miss) { best.ok = least <= closeTo; best.dir = dir; best.time = leastT; best.miss = least; }
    if (least <= closeTo) break;
    aim = add(aim, gap);
  }
  return best;
}
// A direction inside a cone; u1, u2 random 0..1. tight 0 = even (shotgun), 0.4 = denser in the middle, never outside the ring.
// Draw u1 and u2 into variables first: C++ does not say which of two rnd() among the arguments runs first.
inline Vec coneDir(const Vec& dir, double halfAngle, double u1, double u2, double tight = 0) {
  double r = std::sqrt(u1);
  if (tight > 0) r = tight * std::sqrt(-2 * std::log(1 - u1 * (1 - std::exp(-1 / (2 * tight * tight)))));
  const auto [e1, e2] = basis(dir);
  const double a = r * halfAngle, f = 2 * PI_ * u2, s = std::sin(a);
  return norm(add(mul(dir, std::cos(a)), add(mul(e1, s * std::cos(f)), mul(e2, s * std::sin(f)))));
}

// -------------------------------------------------------------------- tank armour (all numbers invented for play)
// pen: mm at the muzzle. bite: degrees the shell turns into the plate. skipDeg: bounces from here on.
// spread 0.1 = 10 % luck. gapLoss: share of a jet lost per metre of air behind the first layer.
struct Shell { std::string name; bool jet = false; double calibre = 0, speed = 0, pen = 0, lossPerKm = 0, bite = 0, skipDeg = 90, spread = 0, gapLoss = 0, damage = 0, slope = 1; };
inline const Shell& ram() { static const Shell s{"Ram 85", false, 85, 780, 150, 0.18, 5, 70, 0.1, 0, 180, 1}; return s; }
inline const Shell& needle() { static const Shell s{"Needle 50", false, 50, 1150, 205, 0.32, 2, 68, 0.1, 0, 110, 1}; return s; }
inline const Shell& torch() { static const Shell s{"Torch 90", true, 90, 520, 240, 0, 0, 82, 0.1, 0.6, 150, 1}; return s; }
inline double penAtDistance(double pen, double lossPerKm, double metres) { return pen * std::pow(1 - lossPerKm, metres / 1000); }
inline double penAtSpeed(double pen, double speed, double muzzleSpeed) { return pen * std::pow(speed / muzzleSpeed, 1.4); }
inline double impactDeg(const Vec& dir, const Vec& normal) { return std::acos(clamp(std::fabs(dot(norm(dir), norm(normal))), 0, 1)) / DEG; }
// From calibre = plate on the bounce angle rises; from calibre = 3 x plate it never bounces. A ramp, not a cliff.
inline double skipAngle(const Shell& shell, double mm) { return shell.jet ? shell.skipDeg : shell.skipDeg + (90 - shell.skipDeg) * clamp((shell.calibre / mm - 1) / 2, 0, 1); }
inline double angleAfterBite(const Shell& shell, double mm, double angleDeg) { return (std::max)(0.0, angleDeg - (shell.jet ? 0 : shell.bite * clamp(shell.calibre / mm, 1, 2))); }
inline double effectiveMm(double mm, double angleDeg, double slope = 1) { return mm / std::pow((std::max)(0.01, std::cos(angleDeg * DEG)), slope); }
// roll -1..1 for the spread, middle values more often. on = false: the shot is pure arithmetic.
inline double penRoll(Rng& rng, bool on = true) { if (!on) return 0; const double a = rnd(rng); return a + rnd(rng) - 1; }
inline double rollChance(double r) { return r <= -1 ? 1 : r >= 1 ? 0 : r < 0 ? 1 - (1 + r) * (1 + r) / 2 : (1 - r) * (1 - r) / 2; }
inline double passChance(const Shell& shell, double mm, double angleDeg, double metres = 0) {
  if (angleDeg >= skipAngle(shell, mm)) return 0;
  const double pen = penAtDistance(shell.pen, shell.lossPerKm, metres), need = effectiveMm(mm, angleAfterBite(shell, mm, angleDeg), shell.slope);
  return shell.spread > 0 ? rollChance((need / pen - 1) / shell.spread) : pen >= need ? 1 : 0;
}

enum class Result { stopped, through, bounced, passed, miss };
inline const char* word(Result r) { static const char* const w[] = {"stopped", "through", "bounced", "passed", "miss"}; return w[static_cast<int>(r)]; }
inline int whole(double x) { return static_cast<int>(std::floor(x + 0.5)); }
inline std::string W(double x) { return std::to_string(whole(x)); }
inline std::string F1(double x) { char b[40]; std::snprintf(b, sizeof b, "%.1f", std::floor(x * 10 + 0.5) / 10); return b; }

struct PlateHit { std::string name; Result result = Result::stopped; std::string text; double mm = 0, angleDeg = 0, used = 0, limit = 0, need = 0, pen = 0, left = 0; };
// One plate. pen = what the shell can do right now. text is made to be shown to the player as it is.
inline PlateHit hitPlate(const Shell& shell, double mm, double angleDeg, double pen, const std::string& name = "") {
  PlateHit rec;
  rec.name = name; rec.mm = mm; rec.angleDeg = angleDeg; rec.pen = pen;
  rec.limit = skipAngle(shell, mm); rec.used = angleAfterBite(shell, mm, angleDeg); rec.need = effectiveMm(mm, rec.used, shell.slope);
  const std::string what = (name.empty() ? "" : name + ": ") + W(mm) + " mm at " + W(angleDeg) + " degrees";
  if (angleDeg >= rec.limit) { rec.result = Result::bounced; rec.text = what + ", bounces from " + W(rec.limit) + " on: bounced"; return rec; }
  if (pen >= rec.need) { rec.result = Result::through; rec.left = pen - rec.need; }
  rec.text = what + (whole(rec.used) != whole(angleDeg) ? " (bites in to " + W(rec.used) + ")" : "") + " = " + W(rec.need) + " mm, shell " + W(pen) + " mm: " + word(rec.result);
  if (rec.result == Result::stopped && whole(pen) >= whole(rec.need)) rec.text += " (by less than 1 mm)";
  return rec;
}
struct Layer { double mm = 0, angleDeg = 0, gap = 0; std::string name; };
struct LayersHit { Result result = Result::miss; std::string text; std::vector<PlateHit> steps; double left = 0; };
// Layers one behind the other; gap = metres of air before a layer. Air costs a solid shot nothing and a jet gapLoss per metre.
inline LayersHit hitLayers(const Shell& shell, const std::vector<Layer>& layers, double metres = 0, double roll = 0) {
  double pen = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1 + shell.spread * roll);
  LayersHit all;
  for (size_t i = 0; i < layers.size(); i++) {
    const Layer& L = layers[i];
    if (i > 0 && shell.jet) pen *= (std::max)(0.0, 1 - shell.gapLoss * L.gap);
    const PlateHit s = hitPlate(shell, L.mm, L.angleDeg, pen, !L.name.empty() ? L.name : layers.size() > 1 ? "layer " + std::to_string(i + 1) : "");
    pen = s.left; all.result = s.result; all.left = s.left; all.text += (i > 0 ? "\n" : "") + s.text; all.steps.push_back(s);
    if (s.result != Result::through) break;
  }
  return all;
}
struct Bounce { Vec dir; double speed = 0; };
// A bounced shell keeps most speed along the plate and little across: it leaves flatter than it came.
inline Bounce bounceDir(const Vec& dir, const Vec& normal, double keepAcross = 0.35, double keepAlong = 0.95) {
  const Vec n = norm(normal); const double across = dot(dir, n);
  const Vec v = add(mul(addMul(dir, n, -across), keepAlong), mul(n, -across * keepAcross));
  return {norm(v), len(v)};
}
// What your ray cast says about the nearest plate. dist from the start of that ray; n = surface normal.
// spaced = skirt or track: the shell goes on to what lies behind.
struct PlateRay { double dist = 0; Vec n; double mm = 0; std::string name; bool spaced = false; };
using CastPlate = std::function<std::optional<PlateRay>(const Vec& from, const Vec& dir, double reach)>; // no value = nothing there
struct Shot { Result result = Result::miss; std::string text; std::vector<PlateHit> steps; std::vector<Vec> path; Vec point, dir, normal; double left = 0, thick = 0; };
// A whole shot: through, stopped, bounced, passed (only skirts or tracks) or miss. One bounce is followed: the "shot trap".
// The original takes a list of flat plates; here you hand in a ray cast against your armour bodies.
inline Shot shootPlates(const CastPlate& cast, const Vec& from, const Vec& dir, const Shell& shell, double metres = 0, double roll = 0, double reach = 40, int bounces = 1) {
  double pen = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1 + shell.spread * roll);
  Vec p = from, d = norm(dir); std::optional<Vec> lastSpaced;
  Shot S; S.path.push_back(from);
  const auto done = [&](Result result, double thick, const Vec& normal) {
    S.result = result; S.thick = thick; S.normal = normal; S.point = S.path.back(); S.dir = d; S.left = pen;
    for (size_t i = 0; i < S.steps.size(); i++) S.text += (i ? "\n" : "") + S.steps[i].text;
    if (S.steps.empty()) S.text = "missed";
    return S;
  };
  for (int guard = 0; guard < 12; guard++) {
    const Vec start = addMul(p, d, 1e-4); // a hair further, or the ray finds the plate it just left
    const std::optional<PlateRay> hit = cast(start, d, reach);
    if (!hit) {
      S.path.push_back(addMul(p, d, 3));
      return done(S.steps.empty() ? Result::miss : S.steps.back().result == Result::bounced ? Result::bounced : Result::passed, 0, Vec(0, 0, 0));
    }
    p = addMul(start, d, hit->dist); S.path.push_back(p);
    if (lastSpaced && shell.jet) pen *= (std::max)(0.0, 1 - shell.gapLoss * len(sub(p, *lastSpaced)));
    const PlateHit s = hitPlate(shell, hit->mm, impactDeg(d, hit->n), pen, hit->name);
    S.steps.push_back(s);
    if (s.result == Result::stopped) { pen = 0; return done(Result::stopped, hit->mm, hit->n); }
    if (s.result == Result::bounced) {
      const Bounce b = bounceDir(d, hit->n); d = b.dir; pen = penAtSpeed(pen, b.speed, 1);
      if (shell.jet || bounces-- <= 0) { S.path.push_back(addMul(p, d, 2)); return done(Result::bounced, hit->mm, hit->n); }
      continue;
    }
    pen = s.left; lastSpaced = p;
    if (!hit->spaced) return done(Result::through, hit->mm, hit->n);
  }
  return done(Result::stopped, 0, Vec(0, 0, 0));
}

struct BoxHit { double t = 0, tOut = 0; Vec n; };
// Box from corner lo to corner hi against the line a to b. t = 0..1 where it enters, tOut where it leaves.
inline std::optional<BoxHit> segBox(const Vec& a, const Vec& b, const Vec& lo, const Vec& hi) {
  const double A[3] = {X(a), Y(a), Z(a)}, B[3] = {X(b), Y(b), Z(b)}, L[3] = {X(lo), Y(lo), Z(lo)}, H[3] = {X(hi), Y(hi), Z(hi)};
  double t = 0, tOut = INF, sign = 0; int axis = -1;
  for (int i = 0; i < 3; i++) {
    const double d = B[i] - A[i];
    if (std::fabs(d) < 1e-12) { if (A[i] < L[i] || A[i] > H[i]) return std::nullopt; continue; }
    double t0 = (L[i] - A[i]) / d, t1 = (H[i] - A[i]) / d, s = -1;
    if (t0 > t1) { std::swap(t0, t1); s = 1; }
    if (t0 > t) { t = t0; axis = i; sign = s; }
    if (t1 < tOut) tOut = t1;
    if (t > tOut) return std::nullopt;
  }
  if (t > 1 || tOut < 0) return std::nullopt;
  return BoxHit{t, tOut, axis < 0 ? norm(sub(a, b)) : Vec(axis == 0 ? sign : 0, axis == 1 ? sign : 0, axis == 2 ? sign : 0)};
}
struct SplinterPlan { int count = 0; double coneDeg = 0, share = 0; };
// Behind the plate: how many splinters, how wide. A shot that barely made it throws them wide and weak.
inline SplinterPlan splinterPlan(const Shell& shell, double mm, double left) {
  const double ease = clamp(left / (shell.pen * 0.5), 0, 1);
  if (shell.jet) return {whole(clamp(shell.calibre / 8, 4, 30)), lerp(16, 10, ease), 0.4};
  return {whole(clamp(shell.calibre / 8 + mm / 8, 6, 40)), lerp(45, 22, ease), lerp(0.4, 0.6, ease)};
}
// Crew and modules as plain boxes in the tank's own space: turn point and dir into that space first
// (Unreal: InverseTransformPosition, InverseTransformVectorNoScale). stops 0..1 = share of a splinter's force that ends here.
struct InnerBox { std::string name; Vec lo, hi; double hp = 0, stops = 0; bool crew = false; };
struct Hurt { std::string name; bool crew = false, out = false; double damage = 0, hp = 0; };
struct SplinterRay { Vec to; bool main = false; };
struct Inside { std::vector<Hurt> hurt; std::vector<SplinterRay> rays; double total = 0; std::string text; };
inline Inside behindPlate(const std::vector<InnerBox>& boxes, const Vec& point, const Vec& dir, const Shell& shell, const SplinterPlan& plan, Rng& rng, double reach = 5) {
  std::vector<double> taken(boxes.size(), 0.0); std::vector<std::pair<double, size_t>> hits;
  Inside res; const Vec d0 = norm(dir);
  for (int i = 0; i <= plan.count; i++) {
    Vec d = d0;
    if (i > 0) { const double u1 = rnd(rng), u2 = rnd(rng); d = coneDir(d0, plan.coneDeg * DEG, u1, u2); }
    const double worth = shell.damage * (i == 0 ? 1 - plan.share : plan.share / plan.count);
    const Vec end = addMul(point, d, reach);
    double force = 1, stop = 1;
    hits.clear();
    for (size_t k = 0; k < boxes.size(); k++) if (const auto h = segBox(point, end, boxes[k].lo, boxes[k].hi)) hits.push_back({h->t, k});
    std::sort(hits.begin(), hits.end());
    for (const auto& h : hits) {
      const double s = force * boxes[h.second].stops; taken[h.second] += worth * s; force -= s;
      if (force < 0.05) { stop = h.first; break; }
    }
    res.rays.push_back({mix(point, end, stop), i == 0});
  }
  for (size_t k = 0; k < boxes.size(); k++) {
    res.total += taken[k];
    if (taken[k] > 0.5) res.hurt.push_back({boxes[k].name, boxes[k].crew, taken[k] >= boxes[k].hp, taken[k], boxes[k].hp});
  }
  std::stable_sort(res.hurt.begin(), res.hurt.end(), [](const Hurt& a, const Hurt& b) { return a.damage > b.damage; });
  for (const Hurt& b : res.hurt) res.text += (res.text.empty() ? "" : ", ") + b.name + (b.out ? " out" : " " + W(b.damage) + " of " + W(b.hp));
  if (res.hurt.empty()) res.text = "nothing important hit";
  return res;
}

// -------------------------------------------------------------------- bullets in walls
// Joules per centimetre, so that a wall has a thickness that stops a round for certain. bend: degrees at full loss.
struct Material { const char* name = ""; double perCm = 0, skipDeg = 90, bend = 0; };
inline const Material& material(const std::string& name) { // Unreal: choose by EPhysicalSurface instead
  static const Material all[] = {{"plaster", 12, 90, 2}, {"wood", 45, 90, 6}, {"glass", 60, 85, 4}, {"flesh", 28, 90, 8}, {"brick", 120, 80, 14}, {"concrete", 230, 78, 14}, {"steel", 2400, 65, 20}};
  for (const Material& m : all) if (name == m.name) return m;
  return all[1]; // unknown: wood
}
struct Round { std::string name; double energy = 0, damage = 0, pierce = 1; };
inline const Round& pistol() { static const Round r{"pistol", 500, 28, 1}; return r; }
inline const Round& rifle() { static const Round r{"rifle", 1800, 34, 1}; return r; }
inline const Round& heavy() { static const Round r{"heavy", 3600, 60, 0.8}; return r; }
inline double damageLeft(double damage, double energy, double fullEnergy) { return damage * std::sqrt(clamp(energy / fullEnergy, 0, 1)); }
struct WallPass { bool through = false; double energy = 0, depthCm = 0; };
inline WallPass throughWall(double energy, const Material& m, double cm, double pierce = 1) {
  const double cost = m.perCm * cm * pierce;
  if (cost < energy) return {true, energy - cost, cm};
  return {false, 0, energy / (m.perCm * pierce)};
}
// What your ray cast says about the nearest wall. distOut = where the line LEAVES it. Engines do not give that:
// cast the same line back from beyond the wall against this one body. id: anything that names the body, -1 = none.
struct WallRay { double dist = 0, distOut = 0; Vec n; std::string material, name; bool target = false; int64_t id = -1; };
using CastWall = std::function<std::optional<WallRay>(const Vec& from, const Vec& dir, double reach, int64_t skip)>; // skip = the wall just left
struct WallHit { std::string name, material; Result result = Result::stopped; std::string text; double angleDeg = 0, cm = 0, before = 0, after = 0, damage = 0; Vec enter; std::optional<Vec> exit; bool target = false; int64_t id = -1; };
struct TracePoint { Vec p; double energy = 0; };
struct Trace { std::vector<WallHit> steps; std::vector<TracePoint> path; double energy = 0, damage = 0; std::string text; };
// rng = nullptr: no bending, no luck.
inline Trace traceBullet(const CastWall& cast, const Vec& from, const Vec& dir, const Round& round, Rng* rng = nullptr, double reach = 200, int maxHits = 16) {
  Vec p = from, d = norm(dir); double E = round.energy, gone = 0; int64_t inside = -1;
  Trace T; T.path.push_back({p, E});
  for (int k = 0; k < maxHits && gone < reach; k++) {
    const std::optional<WallRay> hit = cast(p, d, reach - gone, inside);
    if (!hit) { T.path.push_back({addMul(p, d, reach - gone), E}); break; }
    const Material& m = material(hit->material); const Vec at = addMul(p, d, hit->dist); const double angle = impactDeg(d, hit->n);
    gone += hit->dist; inside = hit->id;
    WallHit s; s.name = hit->name.empty() ? hit->material : hit->name; s.material = hit->material; s.angleDeg = angle; s.enter = at; s.before = E; s.target = hit->target; s.id = hit->id;
    s.damage = hit->target ? damageLeft(round.damage, E, round.energy) : 0;
    T.path.push_back({at, E});
    if (angle >= m.skipDeg) {
      const Bounce b = bounceDir(d, hit->n, 0.4, 0.85); d = b.dir; E *= b.speed * b.speed; p = addMul(at, hit->n, 1e-4);
      s.result = Result::bounced; s.after = E; s.text = s.name + ": glances off at " + W(angle) + " degrees, " + W(s.before) + " -> " + W(E) + " J";
      T.steps.push_back(s);
      continue;
    }
    s.cm = (hit->distOut - hit->dist) * 100;
    const WallPass w = throughWall(E, m, s.cm, round.pierce);
    const Vec leaves = addMul(at, d, w.depthCm / 100); s.exit = leaves; E = w.energy; s.after = E; T.path.push_back({leaves, E});
    s.text = s.name + ": " + F1(s.cm) + " cm of " + s.material + ", " + (w.through ? W(s.before) + " -> " + W(E) + " J" : "stuck after " + F1(w.depthCm) + " cm");
    if (w.through) s.result = Result::through;
    T.steps.push_back(s);
    if (!w.through) break;
    gone += s.cm / 100; p = leaves;
    if (rng) { const double u1 = rnd(*rng), u2 = rnd(*rng); d = coneDir(d, m.bend * DEG * (1 - E / s.before), u1, u2); }
  }
  T.energy = E; T.damage = damageLeft(round.damage, E, round.energy);
  for (size_t i = 0; i < T.steps.size(); i++) T.text += (i ? "\n" : "") + T.steps[i].text;
  if (T.steps.empty()) T.text = "nothing hit";
  return T;
}

// -------------------------------------------------------------------- explosions
// Full effect up to inner, nothing from outer on. power 1 = straight line (fair, readable), 2 = steep.
struct Blast { Vec p; double damage = 0, impulse = 0, inner = 0, outer = 1, power = 1; };
using Lets = std::function<double(const Vec& a, const Vec& b)>; // your line cast without the target's own body: 1 = free, 0 = solid cover, between = thin cover
inline double falloff(double dist, double inner, double outer, double power = 1) { return dist <= inner ? 1 : dist >= outer ? 0 : std::pow((outer - dist) / (outer - inner), power); }
// Seven points of a body. One ray to the centre makes cover all or nothing.
inline std::vector<Vec> bodyPoints(const Vec& centre, const Vec& half, const Quat& q) {
  const double f = 0.8, L[7][3] = {{0, 0, 0}, {f, 0, 0}, {-f, 0, 0}, {0, f, 0}, {0, -f, 0}, {0, 0, f}, {0, 0, -f}};
  std::vector<Vec> out;
  for (const auto& l : L) out.push_back(add(centre, qRot(q, Vec(l[0] * X(half), l[1] * Y(half), l[2] * Z(half)))));
  return out;
}
struct BlastHit { double damage = 0, seen = 0; Vec impulse; std::string text; };
inline BlastHit blastAt(const Blast& blast, const std::vector<Vec>& points, const Lets& lets) {
  double share = 0, seen = 0; Vec push(0, 0, 0); const double n = static_cast<double>(points.size());
  for (const Vec& x : points) {
    const Vec d = sub(x, blast.p); const double r = len(d), f = falloff(r, blast.inner, blast.outer, blast.power), l = f > 0 ? lets(blast.p, x) : 0;
    seen += l / n; share += f * l / n;
    push = addMul(push, r > 1e-6 ? mul(d, 1 / r) : up(), f * l / n);
  }
  return {blast.damage * share, seen, mul(push, blast.impulse), "sees " + W(seen * 100) + " % of the body: " + W(blast.damage * share) + " damage"};
}
// Limit the change of speed, not the impulse, or light things leave for orbit.
inline Vec capImpulse(const Vec& impulse, double mass, double maxSpeed) { const double l = len(impulse), m = mass * maxSpeed; return l > m ? mul(impulse, m / l) : impulse; }
constexpr double SOUND = 340;
inline double frontRadius(double t, double extra = 600, double tau = 0.012) { return SOUND * t + extra * tau * (1 - std::exp(-t / tau)); }
// Seconds until damage, sound, dust and camera shake reach this distance.
inline double frontArrival(double dist, double extra = 600, double tau = 0.012) {
  double lo = 0, hi = dist / SOUND;
  for (int i = 0; i < 40; i++) { const double m = (lo + hi) / 2; if (frontRadius(m, extra, tau) < dist) lo = m; else hi = m; }
  return hi;
}
inline double pressurePulse(double t, double lasts = 0.05) { return t < 0 || t > lasts * 6 ? 0 : (1 - t / lasts) * std::exp(-t / lasts); }
struct Barrel { Vec p; double hp = 0; Blast blast; };
struct Bang { int i = 0; double t = 0; };
// Chain reaction as a list in order of time; every barrel once; no explosion inside another one's damage call.
inline std::vector<Bang> chainReaction(const std::vector<Barrel>& items, int first, const Lets& lets, Rng* rng = nullptr, double fuse = 0.06) {
  std::vector<double> hp; std::vector<bool> queued(items.size(), false); std::vector<Bang> queue{{first, 0}}, events;
  for (const Barrel& b : items) hp.push_back(b.hp);
  queued[static_cast<size_t>(first)] = true;
  while (!queue.empty()) {
    size_t k = 0;
    for (size_t j = 1; j < queue.size(); j++) if (queue[j].t < queue[k].t) k = j;
    const Bang now = queue[k]; queue.erase(queue.begin() + static_cast<std::ptrdiff_t>(k)); events.push_back(now);
    const Barrel& src = items[static_cast<size_t>(now.i)]; const Blast& s = src.blast;
    for (size_t j = 0; j < items.size(); j++) {
      if (queued[j]) continue;
      const double d = len(sub(items[j].p, src.p)), dmg = s.damage * falloff(d, s.inner, s.outer, s.power) * (d < s.outer ? lets(src.p, items[j].p) : 0);
      if (dmg <= 0) continue;
      hp[j] -= dmg;
      if (hp[j] <= 0) { queued[j] = true; queue.push_back({static_cast<int>(j), now.t + frontArrival(d) + fuse * (0.5 + (rng ? rnd(*rng) : 0.5))}); }
    }
  }
  return events;
}
// Splinters spread evenly over the ball; and how many of them hit an area far away, without rays.
inline Vec splinterDir(int i, int count, double turn = 0) { const double y = 1 - 2 * (i + 0.5) / count, r = std::sqrt(1 - y * y), f = i * 2.399963229728653 + turn; return Vec(r * std::cos(f), y, r * std::sin(f)); }
inline double splintersOn(double count, double area, double dist) { return count * (std::min)(0.5, area / (4 * PI_ * dist * dist)); }

// -------------------------------------------------------------------- vehicles, water
struct SpringDamper { double k = 0, c = 0; };
// hz 1.2 = soft, 2 = sporty, 3 = race car; ratio 0.4 to 0.7.
inline SpringDamper springFor(double massOnWheel, double hz, double ratio) { const double w = 2 * PI_ * hz; return {massOnWheel * w * w, 2 * ratio * massOnWheel * w}; }
inline double sag(double hz, double g = 9.81) { return g / std::pow(2 * PI_ * hz, 2); }
inline double suspension(double squeeze, double squeezeSpeed, double k, double c) { return squeeze <= 0 ? 0 : (std::max)(0.0, k * squeeze + c * squeezeSpeed); } // pushes, never pulls
// Grip over slip: up to the peak, then less. The fall behind the peak IS the drift.
inline double tyreGrip(double slip, double peakSlip = 0.14, double peak = 1.1, double slide = 0.8) {
  const double x = std::fabs(slip) / peakSlip, m = x <= 1 ? peak * (2 * x - x * x) : slide + (peak - slide) / (1 + (x - 1) * (x - 1));
  return slip > 0 ? m : slip < 0 ? -m : 0;
}
// Floating, one of `points` sample points of the hull: p and v = place and speed of that point, waterY = height of the surface there.
// Returns the impulse for this step. Read p and v of ALL points first, then apply all, or a boat at rest slowly turns.
inline Vec floatPush(const Vec& p, const Vec& v, double waterY, double volume, double mass, int points, double dt, double density = 1000, double g = 9.81, double tall = 0.5, double drag = 1.5) {
  const double under = clamp((waterY - height(p)) / tall + 0.5, 0, 1);
  if (under <= 0) return Vec(0, 0, 0);
  const double lift = density * g * volume / points * under * dt, d = (std::min)(1.0, drag * under * dt) * mass / points;
  return addMul(mul(v, -d * 0.5), up(), lift - height(v) * d * 0.5); // half the drag sideways, all of it up and down
}

} // namespace simkit
