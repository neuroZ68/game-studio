// SimKit.cs - game rules ported from sim_kit.mjs: chance, springs, shots, armour, walls, blasts, tyres, water.
// Plain C# 9 without engine calls: you cast the rays, this decides what they mean. Names are those of the
// original, so that both files can be read side by side (hence the small letters).
//
// Metres, seconds, kilograms, radians, y up. Armour alone: millimetres and degrees (names end in Deg), counted
// from the plate's normal: 0 = straight on, 90 = grazing.
// Inside Unity the vectors are UnityEngine.Vector3; elsewhere (server, tests) a small one with doubles.
// Vector3 has floats: about 7 digits. Results then agree to about 1e-4, not to the last digit.
using System;
using System.Collections.Generic;
#if UNITY_5_3_OR_NEWER
using Vec = UnityEngine.Vector3;
using Quat = UnityEngine.Quaternion;
#else
using Vec = SimKit.Vec3;
using Quat = SimKit.Quat4;
#endif

public static class SimKit
{
    // ------------------------------------------------------------------ vectors
    public struct Vec3 { public double x, y, z; public Vec3(double x, double y, double z) { this.x = x; this.y = y; this.z = z; } }
    public struct Quat4 { public double x, y, z, w; public Quat4(double x, double y, double z, double w) { this.x = x; this.y = y; this.z = z; this.w = w; } }
#if UNITY_5_3_OR_NEWER
    public static Vec V(double x, double y, double z) => new Vec((float)x, (float)y, (float)z);
#else
    public static Vec V(double x, double y, double z) => new Vec(x, y, z);
#endif
    public const double DEG = Math.PI / 180;
    public static Vec add(Vec a, Vec b) => V((double)a.x + b.x, (double)a.y + b.y, (double)a.z + b.z);
    public static Vec sub(Vec a, Vec b) => V((double)a.x - b.x, (double)a.y - b.y, (double)a.z - b.z);
    public static Vec mul(Vec a, double s) => V(a.x * s, a.y * s, a.z * s);
    public static Vec addMul(Vec a, Vec b, double s) => V(a.x + b.x * s, a.y + b.y * s, a.z + b.z * s);
    public static double dot(Vec a, Vec b) => (double)a.x * b.x + (double)a.y * b.y + (double)a.z * b.z;
    public static Vec cross(Vec a, Vec b) => V((double)a.y * b.z - (double)a.z * b.y, (double)a.z * b.x - (double)a.x * b.z, (double)a.x * b.y - (double)a.y * b.x);
    public static double len(Vec a) => Math.Sqrt(dot(a, a));
    public static Vec norm(Vec a) { double l = len(a); return l > 1e-12 ? mul(a, 1 / l) : V(0, 0, 0); }
    public static Vec mix(Vec a, Vec b, double t) => addMul(a, sub(b, a), t);
    public static double lerp(double a, double b, double t) => a + (b - a) * t;
    public static double clamp(double x, double lo, double hi) => Math.Min(hi, Math.Max(lo, x));
    public static double smooth(double x) { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); }
    // Two directions at right angles to unit vector d and to each other; also right when d points straight up.
    public static (Vec, Vec) basis(Vec d)
    {
        double s = d.z >= 0 ? 1 : -1, a = -1 / (s + d.z), b = d.x * d.y * a;
        return (V(1 + s * d.x * d.x * a, s * b, -s * d.x), V(b, s + d.y * d.y * a, -d.y));
    }
    public static Vec qRot(Quat q, Vec v) { Vec u = V(q.x, q.y, q.z), t = addMul(cross(u, v), v, q.w); return addMul(v, cross(u, t), 2); }

    // ------------------------------------------------------------------ chance
    // One 32-bit number of state: fits in a save game, the same on every machine. Not System.Random, whose numbers
    // differ between runtimes, nor UnityEngine.Random, which everybody shares.
    public sealed class Rng { public uint s; public Rng(uint seed) { s = seed; } }
    public static Rng makeRng(uint seed) => new Rng(seed);
    public static double rnd(Rng r) // 0 <= result < 1. Keep it a double: rounded to float it can become exactly 1
    {
        unchecked
        {
            r.s += 0x6D2B79F5u;
            uint t = r.s;
            t = (t ^ (t >> 15)) * (t | 1);
            t ^= t + (t ^ (t >> 7)) * (t | 61);
            return (t ^ (t >> 14)) / 4294967296.0;
        }
    }
    // One seed from several numbers, e.g. seedOf(match, player, shot): server and client then roll the same spread.
    public static uint seedOf(params uint[] parts)
    {
        unchecked
        {
            uint h = 2166136261;
            foreach (uint p in parts) { h = (h ^ p) * 16777619; h ^= h >> 13; }
            return h;
        }
    }

    // ------------------------------------------------------------------ springs, recoil
    public static double maxSpringDt(double stiffness, double mass) => 2 / Math.Sqrt(stiffness / mass);
    // Exact solution, stable at any dt, the same at any frame rate. hz = swings per second; ratio 1 = no overshoot, 0.3 = wobbly.
    public static (double x, double v) springStep(double x, double v, double target, double hz, double ratio, double dt)
    {
        double w = 2 * Math.PI * hz, d = x - target;
        if (Math.Abs(ratio - 1) < 1e-4)
        {
            double e = Math.Exp(-w * dt), j = (v + w * d) * dt;
            return (target + e * (d + j), e * (v - w * j));
        }
        if (ratio < 1)
        {
            double wd = w * Math.Sqrt(1 - ratio * ratio), e = Math.Exp(-ratio * w * dt), c = Math.Cos(wd * dt), s = Math.Sin(wd * dt);
            return (target + e * (d * c + (v + ratio * w * d) / wd * s), e * (v * c - (w * w * d + ratio * w * v) / wd * s));
        }
        double q = Math.Sqrt(ratio * ratio - 1), r1 = -w * (ratio - q), r2 = -w * (ratio + q);
        double c2 = (v - r1 * d) / (r2 - r1), c1 = d - c2, e1 = Math.Exp(r1 * dt), e2 = Math.Exp(r2 * dt);
        return (target + c1 * e1 + c2 * e2, c1 * r1 * e1 + c2 * r2 * e2);
    }
    // Recoil = a spring that each shot kicks: r.v += kickFor(1.2, 4) climbs exactly 1.2 and comes back at 4 Hz.
    public sealed class Recoil { public double x, v, xSide, vSide; }
    public static double kickFor(double climb, double hz) => climb * 2 * Math.PI * hz * Math.E;
    public static void recoilStep(Recoil r, double hz, double dt)
    {
        (r.x, r.v) = springStep(r.x, r.v, 0, hz, 1, dt);
        (r.xSide, r.vSide) = springStep(r.xSide, r.vSide, 0, hz, 1, dt);
    }

    // ------------------------------------------------------------------ shots
    // k (1/m) is all the drag a game needs: the shot loses about k * 100 % of its speed per metre.
    public sealed class Env { public double g = 9.81, k = 0; public Vec wind = V(0, 0, 0); }
    public static double dragK(double cd, double area, double mass, double airDensity = 1.225) => 0.5 * airDensity * cd * area / mass;
    public static double terminalSpeed(double k, double g = 9.81) => Math.Sqrt(g / k);
    public static double flatRange(double speed, double pitch, double g = 9.81) => speed * speed * Math.Sin(2 * pitch) / g;
    public static Vec shotAccel(Vec v, Env env)
    {
        Vec r = sub(v, env.wind); double s = -env.k * len(r); // drag works against the AIR, so wind is free
        return V(r.x * s, r.y * s - env.g, r.z * s);
    }
    // One physics step. Then cast a ray (or sphere) from the old p to the new p: never test only the end point.
    public static (Vec p, Vec v) shotStep(Vec p, Vec v, Env env, double dt)
    {
        Vec v2 = addMul(v, shotAccel(addMul(v, shotAccel(v, env), dt / 2), env), dt);
        return (addMul(p, add(v, v2), dt / 2), v2);
    }
    public struct Moment { public double t; public Vec p, v; }
    // Whole flight until the ground, for aiming lines. path may be null; land = null: still flying after maxTime.
    public static Moment? flyShot(Vec p, Vec v, Env env, double dt = 1.0 / 120, double maxTime = 60, double groundY = 0, List<Moment> path = null)
    {
        path?.Add(new Moment { t = 0, p = p, v = v });
        for (int i = 1; i * dt <= maxTime; i++)
        {
            var n = shotStep(p, v, env, dt);
            if (n.p.y <= groundY && n.p.y < p.y)
            {
                double f = clamp((p.y - groundY) / ((double)p.y - n.p.y), 0, 1);
                var land = new Moment { t = (i - 1 + f) * dt, p = mix(p, n.p, f), v = mix(v, n.v, f) };
                path?.Add(land);
                return land;
            }
            p = n.p; v = n.v; path?.Add(new Moment { t = i * dt, p = p, v = v });
        }
        return null;
    }
    // The bullet starts at the eye, the player sees a gun: shift the drawn line to the muzzle, let the shift fade.
    public static Vec tracerOffset(Vec muzzleMinusEye, double travelled, double fadeOver = 25) => mul(muzzleMinusEye, 1 - smooth(travelled / fadeOver));
    public static Vec tracerTail(Vec p, Vec v, double length, double travelled) => addMul(p, norm(v), -Math.Min(length, travelled));

    // ------------------------------------------------------------------ aiming, spread
    // When does a straight shot of this speed meet a target at rel (seen from the gun) moving with vel? null = never.
    public static double? leadTime(Vec rel, Vec vel, double speed)
    {
        double A = dot(vel, vel) - speed * speed, B = dot(rel, vel), C = dot(rel, rel);
        if (Math.Abs(A) < 1e-9) return B < 0 ? -C / (2 * B) : (double?)null;
        double D = B * B - A * C;
        if (D < 0) return null;
        double s = Math.Sqrt(D), t1 = (-B - s) / A, t2 = (-B + s) / A, lo = Math.Min(t1, t2), hi = Math.Max(t1, t2);
        return lo > 0 ? lo : hi > 0 ? hi : (double?)null;
    }
    // Pitch for a target `dist` away and `height` above, without drag. low = direct, high = mortar. null = out of reach.
    public static (double low, double high)? aimPitch(double dist, double height, double speed, double g = 9.81)
    {
        double s2 = speed * speed, D = s2 * s2 - g * (g * dist * dist + 2 * height * s2);
        if (D < 0) return null;
        return (Math.Atan2(s2 - Math.Sqrt(D), g * dist), Math.Atan2(s2 + Math.Sqrt(D), g * dist));
    }
    static Vec closestToZero(Vec p, Vec q) { Vec d = sub(q, p); double l = dot(d, d); return l < 1e-18 ? p : addMul(p, d, clamp(-dot(p, d) / l, 0, 1)); }
    // Moving target, drop, drag, wind: shoot in the head, move the aim by the miss, repeat. Up to some thousand steps:
    // call it a few times a second per gun, not every frame for every bot. ok = false: out of reach.
    public static (bool ok, Vec dir, double time, double miss) solveAim(Vec from, Vec target, Vec targetVel, double speed, Env env, int tries = 10, double dt = 1.0 / 120, double close = 0.02, double maxTime = 20)
    {
        double? t0 = leadTime(sub(target, from), targetVel, speed);
        if (t0 == null) return (false, norm(sub(target, from)), 0, double.PositiveInfinity);
        Vec aim = addMul(target, targetVel, t0.Value);
        var best = (ok: false, dir: V(0, 0, 0), time: 0.0, miss: double.PositiveInfinity);
        for (int k = 0; k < tries; k++)
        {
            Vec dir = norm(sub(aim, from)), p = from, v = mul(dir, speed), gap = V(0, 0, 0);
            double t = 0, least = double.PositiveInfinity, leastT = 0;
            while (t < maxTime)
            {
                var n = shotStep(p, v, env, dt);
                Vec r0 = sub(addMul(target, targetVel, t), p), r1 = sub(addMul(target, targetVel, t + dt), n.p), c = closestToZero(r0, r1);
                double l = len(c), way = len(sub(r1, r0));
                if (l < least) { least = l; gap = c; leastT = t + dt * (way > 1e-9 ? len(sub(c, r0)) / way : 0); }
                else if (l > least + speed * dt * 2) break; // flying away again
                p = n.p; v = n.v; t += dt;
            }
            if (least < best.miss) best = (least <= close, dir, leastT, least);
            if (least <= close) break;
            aim = add(aim, gap);
        }
        return best;
    }
    // A direction inside a cone; u1, u2 random 0..1. tight 0 = even (shotgun), 0.4 = denser in the middle, never outside the ring.
    public static Vec coneDir(Vec dir, double halfAngle, double u1, double u2, double tight = 0)
    {
        double r = Math.Sqrt(u1);
        if (tight > 0) r = tight * Math.Sqrt(-2 * Math.Log(1 - u1 * (1 - Math.Exp(-1 / (2 * tight * tight)))));
        var (e1, e2) = basis(dir);
        double a = r * halfAngle, f = 2 * Math.PI * u2, s = Math.Sin(a);
        return norm(add(mul(dir, Math.Cos(a)), add(mul(e1, s * Math.Cos(f)), mul(e2, s * Math.Sin(f)))));
    }

    // ------------------------------------------------------------------ tank armour (all numbers invented for play)
    // pen: mm at the muzzle. bite: degrees the shell turns into the plate. skipDeg: bounces from here on.
    // spread 0.1 = 10 % luck. gapLoss: share of a jet lost per metre of air behind the first layer.
    public sealed class Shell { public string name = "", kind = "solid"; public double calibre, speed, pen, lossPerKm, bite, skipDeg, spread, gapLoss, damage, slope = 1; }
    public static readonly Dictionary<string, Shell> SHELLS = new Dictionary<string, Shell>
    {
        ["ram"] = new Shell { name = "Ram 85", kind = "solid", calibre = 85, speed = 780, pen = 150, lossPerKm = 0.18, bite = 5, skipDeg = 70, spread = 0.1, gapLoss = 0, damage = 180 },
        ["needle"] = new Shell { name = "Needle 50", kind = "solid", calibre = 50, speed = 1150, pen = 205, lossPerKm = 0.32, bite = 2, skipDeg = 68, spread = 0.1, gapLoss = 0, damage = 110 },
        ["torch"] = new Shell { name = "Torch 90", kind = "jet", calibre = 90, speed = 520, pen = 240, lossPerKm = 0, bite = 0, skipDeg = 82, spread = 0.1, gapLoss = 0.6, damage = 150 },
    };
    public static double penAtDistance(double pen, double lossPerKm, double metres) => pen * Math.Pow(1 - lossPerKm, metres / 1000);
    public static double penAtSpeed(double pen, double speed, double muzzleSpeed) => pen * Math.Pow(speed / muzzleSpeed, 1.4);
    public static double impactDeg(Vec dir, Vec normal) => Math.Acos(clamp(Math.Abs(dot(norm(dir), norm(normal))), 0, 1)) / DEG;
    // From calibre = plate on the bounce angle rises; from calibre = 3 x plate it never bounces. A ramp, not a cliff.
    public static double skipAngle(Shell shell, double mm) => shell.kind == "jet" ? shell.skipDeg : shell.skipDeg + (90 - shell.skipDeg) * clamp((shell.calibre / mm - 1) / 2, 0, 1);
    public static double angleAfterBite(Shell shell, double mm, double angleDeg) => Math.Max(0, angleDeg - (shell.kind == "jet" ? 0 : shell.bite * clamp(shell.calibre / mm, 1, 2)));
    public static double effectiveMm(double mm, double angleDeg, double slope = 1) => mm / Math.Pow(Math.Max(0.01, Math.Cos(angleDeg * DEG)), slope);
    // roll -1..1 for the spread, middle values more often. on = false: the shot is pure arithmetic.
    public static double penRoll(Rng rng, bool on = true) { if (!on) return 0; double a = rnd(rng); return a + rnd(rng) - 1; }
    public static double rollChance(double r) => r <= -1 ? 1 : r >= 1 ? 0 : r < 0 ? 1 - (1 + r) * (1 + r) / 2 : (1 - r) * (1 - r) / 2;
    public static double passChance(Shell shell, double mm, double angleDeg, double metres = 0)
    {
        if (angleDeg >= skipAngle(shell, mm)) return 0;
        double pen = penAtDistance(shell.pen, shell.lossPerKm, metres), need = effectiveMm(mm, angleAfterBite(shell, mm, angleDeg), shell.slope);
        return shell.spread > 0 ? rollChance((need / pen - 1) / shell.spread) : pen >= need ? 1 : 0;
    }

    static int R(double x) => (int)Math.Floor(x + 0.5); // Math.Round would turn 2.5 into 2: the bank's way, not the player's
    public sealed class PlateHit { public string name = "", result = "stopped", text = ""; public double mm, angleDeg, used, limit, need, pen, left; }
    // One plate. pen = what the shell can do right now. text is made to be shown to the player as it is.
    public static PlateHit hitPlate(Shell shell, double mm, double angleDeg, double pen, string name = "")
    {
        double limit = skipAngle(shell, mm), used = angleAfterBite(shell, mm, angleDeg), need = effectiveMm(mm, used, shell.slope);
        string bent = R(used) != R(angleDeg) ? $" (bites in to {R(used)})" : "", what = $"{(name != "" ? name + ": " : "")}{R(mm)} mm at {R(angleDeg)} degrees";
        var rec = new PlateHit { name = name, mm = mm, angleDeg = angleDeg, used = used, limit = limit, need = need, pen = pen };
        if (angleDeg >= limit) { rec.result = "bounced"; rec.text = $"{what}, bounces from {R(limit)} on: bounced"; return rec; }
        if (pen >= need) { rec.result = "through"; rec.left = pen - need; }
        rec.text = $"{what}{bent} = {R(need)} mm, shell {R(pen)} mm: {rec.result}";
        if (rec.result == "stopped" && R(pen) >= R(need)) rec.text += " (by less than 1 mm)";
        return rec;
    }
    public struct Layer { public double mm, angleDeg, gap; public string name; }
    public sealed class LayersHit { public string result = "", text = ""; public List<PlateHit> steps = new List<PlateHit>(); public double left; }
    // Layers one behind the other; gap = metres of air before a layer. Air costs a solid shot nothing and a jet gapLoss per metre.
    public static LayersHit hitLayers(Shell shell, IReadOnlyList<Layer> layers, double metres = 0, double roll = 0)
    {
        double pen = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1 + shell.spread * roll);
        var all = new LayersHit();
        for (int i = 0; i < layers.Count; i++)
        {
            Layer L = layers[i];
            if (i > 0 && shell.kind == "jet") pen *= Math.Max(0, 1 - shell.gapLoss * L.gap);
            PlateHit s = hitPlate(shell, L.mm, L.angleDeg, pen, !string.IsNullOrEmpty(L.name) ? L.name : layers.Count > 1 ? $"layer {i + 1}" : "");
            all.steps.Add(s); pen = s.left; all.result = s.result; all.left = s.left; all.text += (i > 0 ? "\n" : "") + s.text;
            if (s.result != "through") break;
        }
        return all;
    }
    // A bounced shell keeps most speed along the plate and little across: it leaves flatter than it came.
    public static (Vec dir, double speed) bounceDir(Vec dir, Vec normal, double keepAcross = 0.35, double keepAlong = 0.95)
    {
        Vec n = norm(normal); double across = dot(dir, n);
        Vec v = add(mul(addMul(dir, n, -across), keepAlong), mul(n, -across * keepAcross));
        return (norm(v), len(v));
    }
    // What your ray cast says about the nearest plate. dist from the start of that ray; n = surface normal.
    // spaced = skirt or track: the shell goes on to what lies behind.
    public sealed class PlateRay { public double dist, mm; public Vec n; public string name = ""; public bool spaced; }
    public delegate PlateRay CastPlate(Vec from, Vec dir, double reach); // null = nothing there
    public sealed class Shot { public string result = "", text = ""; public List<PlateHit> steps = new List<PlateHit>(); public List<Vec> path = new List<Vec>(); public Vec point, dir, normal; public double left, thick; }
    // A whole shot: through, stopped, bounced, passed (only skirts or tracks) or miss. One bounce is followed: the "shot trap".
    // The original takes a list of flat plates; here you hand in a ray cast against your armour colliders.
    public static Shot shootPlates(CastPlate cast, Vec from, Vec dir, Shell shell, double metres = 0, double roll = 0, double reach = 40, int bounces = 1)
    {
        double pen = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1 + shell.spread * roll);
        Vec p = from, d = norm(dir); Vec? lastSpaced = null;
        var S = new Shot(); S.path.Add(from);
        Shot done(string result, double thick, Vec normal)
        {
            S.result = result; S.thick = thick; S.normal = normal; S.point = S.path[S.path.Count - 1]; S.dir = d; S.left = pen;
            S.text = S.steps.Count > 0 ? string.Join("\n", S.steps.ConvertAll(s => s.text)) : "missed";
            return S;
        }
        for (int guard = 0; guard < 12; guard++)
        {
            Vec start = addMul(p, d, 1e-4); // a hair further, or the ray finds the plate it just left
            PlateRay hit = cast(start, d, reach);
            if (hit == null)
            {
                S.path.Add(addMul(p, d, 3));
                return done(S.steps.Count == 0 ? "miss" : S.steps[S.steps.Count - 1].result == "bounced" ? "bounced" : "passed", 0, V(0, 0, 0));
            }
            p = addMul(start, d, hit.dist); S.path.Add(p);
            if (lastSpaced != null && shell.kind == "jet") pen *= Math.Max(0, 1 - shell.gapLoss * len(sub(p, lastSpaced.Value)));
            PlateHit s = hitPlate(shell, hit.mm, impactDeg(d, hit.n), pen, hit.name);
            S.steps.Add(s);
            if (s.result == "stopped") { pen = 0; return done("stopped", hit.mm, hit.n); }
            if (s.result == "bounced")
            {
                var b = bounceDir(d, hit.n); d = b.dir; pen = penAtSpeed(pen, b.speed, 1);
                if (shell.kind == "jet" || bounces-- <= 0) { S.path.Add(addMul(p, d, 2)); return done("bounced", hit.mm, hit.n); }
                continue;
            }
            pen = s.left; lastSpaced = p;
            if (!hit.spaced) return done("through", hit.mm, hit.n);
        }
        return done("stopped", 0, V(0, 0, 0));
    }

    // Box from corner lo to corner hi against the line a to b. t = 0..1 where it enters, tOut where it leaves. null = missed.
    public static (double t, double tOut, Vec n)? segBox(Vec a, Vec b, Vec lo, Vec hi)
    {
        double t = 0, tOut = double.PositiveInfinity, sign = 0; int axis = -1;
        for (int i = 0; i < 3; i++)
        {
            double ai = i == 0 ? a.x : i == 1 ? a.y : a.z, bi = i == 0 ? b.x : i == 1 ? b.y : b.z, l = i == 0 ? lo.x : i == 1 ? lo.y : lo.z, h = i == 0 ? hi.x : i == 1 ? hi.y : hi.z, d = bi - ai;
            if (Math.Abs(d) < 1e-12) { if (ai < l || ai > h) return null; continue; }
            double t0 = (l - ai) / d, t1 = (h - ai) / d, s = -1;
            if (t0 > t1) { double q = t0; t0 = t1; t1 = q; s = 1; }
            if (t0 > t) { t = t0; axis = i; sign = s; }
            if (t1 < tOut) tOut = t1;
            if (t > tOut) return null;
        }
        if (t > 1 || tOut < 0) return null;
        return (t, tOut, axis < 0 ? norm(sub(a, b)) : V(axis == 0 ? sign : 0, axis == 1 ? sign : 0, axis == 2 ? sign : 0));
    }
    // Behind the plate: how many splinters, how wide. A shot that barely made it throws them wide and weak.
    public static (int count, double coneDeg, double share) splinterPlan(Shell shell, double mm, double left)
    {
        double ease = clamp(left / (shell.pen * 0.5), 0, 1);
        if (shell.kind == "jet") return (R(clamp(shell.calibre / 8, 4, 30)), lerp(16, 10, ease), 0.4);
        return (R(clamp(shell.calibre / 8 + mm / 8, 6, 40)), lerp(45, 22, ease), lerp(0.4, 0.6, ease));
    }
    // Crew and modules as plain boxes in the tank's own space: turn point and dir into that space first (InverseTransformPoint,
    // InverseTransformDirection). No colliders needed. stops 0..1 = share of a splinter's force that ends in this box.
    public sealed class InnerBox { public string name = ""; public Vec lo, hi; public double hp, stops; public bool crew; }
    public sealed class Hurt { public string name = ""; public bool crew, isOut; public double damage, hp; }
    public sealed class Inside { public List<Hurt> hurt = new List<Hurt>(); public List<(Vec to, bool main)> rays = new List<(Vec, bool)>(); public double total; public string text = ""; }
    public static Inside behindPlate(IReadOnlyList<InnerBox> boxes, Vec point, Vec dir, Shell shell, (int count, double coneDeg, double share) plan, Rng rng, double reach = 5)
    {
        var taken = new double[boxes.Count]; var res = new Inside(); var hits = new List<(double t, int k)>(); Vec d0 = norm(dir);
        for (int i = 0; i <= plan.count; i++)
        {
            Vec d = d0;
            if (i > 0) { double u1 = rnd(rng), u2 = rnd(rng); d = coneDir(d0, plan.coneDeg * DEG, u1, u2); }
            double worth = shell.damage * (i == 0 ? 1 - plan.share : plan.share / plan.count), force = 1, stop = 1;
            Vec end = addMul(point, d, reach);
            hits.Clear();
            for (int k = 0; k < boxes.Count; k++) { var h = segBox(point, end, boxes[k].lo, boxes[k].hi); if (h != null) hits.Add((h.Value.t, k)); }
            hits.Sort((x, y) => x.t != y.t ? x.t.CompareTo(y.t) : x.k.CompareTo(y.k));
            foreach (var h in hits)
            {
                double s = force * boxes[h.k].stops; taken[h.k] += worth * s; force -= s;
                if (force < 0.05) { stop = h.t; break; }
            }
            res.rays.Add((mix(point, end, stop), i == 0));
        }
        for (int k = 0; k < boxes.Count; k++)
        {
            res.total += taken[k];
            if (taken[k] <= 0.5) continue;
            var h = new Hurt { name = boxes[k].name, crew = boxes[k].crew, damage = taken[k], hp = boxes[k].hp, isOut = taken[k] >= boxes[k].hp };
            int at = res.hurt.Count; while (at > 0 && res.hurt[at - 1].damage < h.damage) at--; // List.Sort does not keep the order of equals
            res.hurt.Insert(at, h);
        }
        res.text = res.hurt.Count > 0 ? string.Join(", ", res.hurt.ConvertAll(b => $"{b.name} {(b.isOut ? "out" : $"{R(b.damage)} of {b.hp}")}")) : "nothing important hit";
        return res;
    }

    // ------------------------------------------------------------------ bullets in walls
    // Joules per centimetre, so that a wall has a thickness that stops a round for certain. bend: degrees at full loss.
    public sealed class Material { public double perCm, skipDeg, bend; }
    public static readonly Dictionary<string, Material> MATERIALS = new Dictionary<string, Material>
    {
        ["plaster"] = new Material { perCm = 12, skipDeg = 90, bend = 2 }, ["wood"] = new Material { perCm = 45, skipDeg = 90, bend = 6 },
        ["glass"] = new Material { perCm = 60, skipDeg = 85, bend = 4 }, ["flesh"] = new Material { perCm = 28, skipDeg = 90, bend = 8 },
        ["brick"] = new Material { perCm = 120, skipDeg = 80, bend = 14 }, ["concrete"] = new Material { perCm = 230, skipDeg = 78, bend = 14 },
        ["steel"] = new Material { perCm = 2400, skipDeg = 65, bend = 20 },
    };
    public sealed class Round { public string name = ""; public double energy, damage, pierce = 1; }
    public static readonly Dictionary<string, Round> ROUNDS = new Dictionary<string, Round>
    {
        ["pistol"] = new Round { name = "pistol", energy = 500, damage = 28 }, ["rifle"] = new Round { name = "rifle", energy = 1800, damage = 34 },
        ["heavy"] = new Round { name = "heavy", energy = 3600, damage = 60, pierce = 0.8 },
    };
    public static double damageLeft(double damage, double energy, double fullEnergy) => damage * Math.Sqrt(clamp(energy / fullEnergy, 0, 1));
    public static (bool through, double energy, double depthCm) throughWall(double energy, Material material, double cm, double pierce = 1)
    {
        double cost = material.perCm * cm * pierce;
        return cost < energy ? (true, energy - cost, cm) : (false, 0, energy / (material.perCm * pierce));
    }
    // What your ray cast says about the nearest wall. distOut = where the line LEAVES it. Engines do not give that:
    // cast back from beyond, Collider.Raycast(new Ray(point + dir * 2, -dir), out h, 2), then distOut = dist + 2 - h.distance.
    public sealed class WallRay { public double dist, distOut; public Vec n; public string material = "", name = ""; public bool target; public object id; }
    public delegate WallRay CastWall(Vec from, Vec dir, double reach, object skip); // skip = id of the wall just left
    public sealed class WallHit { public string name = "", material = "", result = "stopped", text = ""; public double angleDeg, cm, before, after, damage; public Vec enter; public Vec? exit; public bool target; public object id; }
    public sealed class Trace { public List<WallHit> steps = new List<WallHit>(); public List<(Vec p, double energy)> path = new List<(Vec, double)>(); public double energy, damage; public string text = ""; }
    static string F1(double x) => (Math.Floor(x * 10 + 0.5) / 10).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture); // else "2,5" on some computers
    // rng = null: no bending, no luck.
    public static Trace traceBullet(CastWall cast, Vec from, Vec dir, Round round, Rng rng = null, double reach = 200, int maxHits = 16)
    {
        Vec p = from, d = norm(dir); double E = round.energy, gone = 0; object inside = null;
        var T = new Trace(); T.path.Add((p, E));
        for (int k = 0; k < maxHits && gone < reach; k++)
        {
            WallRay hit = cast(p, d, reach - gone, inside);
            if (hit == null) { T.path.Add((addMul(p, d, reach - gone), E)); break; }
            Material m = MATERIALS[hit.material]; Vec at = addMul(p, d, hit.dist); double angle = impactDeg(d, hit.n);
            gone += hit.dist;
            var s = new WallHit { name = hit.name != "" ? hit.name : hit.material, material = hit.material, angleDeg = angle, enter = at, before = E, damage = hit.target ? damageLeft(round.damage, E, round.energy) : 0, target = hit.target, id = hit.id };
            T.steps.Add(s); T.path.Add((at, E)); inside = hit.id;
            if (angle >= m.skipDeg)
            {
                var b = bounceDir(d, hit.n, 0.4, 0.85); d = b.dir; E *= b.speed * b.speed; p = addMul(at, hit.n, 1e-4);
                s.result = "bounced"; s.after = E; s.text = $"{s.name}: glances off at {R(angle)} degrees, {R(s.before)} -> {R(E)} J";
                continue;
            }
            s.cm = (hit.distOut - hit.dist) * 100;
            var w = throughWall(E, m, s.cm, round.pierce);
            Vec leaves = addMul(at, d, w.depthCm / 100); s.exit = leaves; E = w.energy; s.after = E; T.path.Add((leaves, E));
            if (!w.through) { s.text = $"{s.name}: {F1(s.cm)} cm of {s.material}, stuck after {F1(w.depthCm)} cm"; break; }
            s.result = "through"; s.text = $"{s.name}: {F1(s.cm)} cm of {s.material}, {R(s.before)} -> {R(E)} J";
            gone += s.cm / 100; p = leaves;
            if (rng != null) { double u1 = rnd(rng), u2 = rnd(rng); d = coneDir(d, m.bend * DEG * (1 - E / s.before), u1, u2); }
        }
        T.energy = E; T.damage = damageLeft(round.damage, E, round.energy);
        T.text = T.steps.Count > 0 ? string.Join("\n", T.steps.ConvertAll(s => s.text)) : "nothing hit";
        return T;
    }

    // ------------------------------------------------------------------ explosions
    // Full effect up to inner, nothing from outer on. power 1 = straight line (fair, readable), 2 = steep.
    public sealed class Blast { public Vec p; public double damage, impulse, inner, outer, power = 1; }
    public static double falloff(double dist, double inner, double outer, double power = 1) => dist <= inner ? 1 : dist >= outer ? 0 : Math.Pow((outer - dist) / (outer - inner), power);
    // Seven points of a body. One ray to the centre makes cover all or nothing.
    public static Vec[] bodyPoints(Vec centre, Vec half, Quat q)
    {
        const double f = 0.8;
        Vec at(double x, double y, double z) => add(centre, qRot(q, V(x * half.x, y * half.y, z * half.z)));
        return new[] { at(0, 0, 0), at(f, 0, 0), at(-f, 0, 0), at(0, f, 0), at(0, -f, 0), at(0, 0, f), at(0, 0, -f) };
    }
    // lets(a, b): your line cast, without the target's own collider. 1 = free, 0 = solid cover, between = thin cover.
    public static (double damage, double seen, Vec impulse, string text) blastAt(Blast blast, IReadOnlyList<Vec> points, Func<Vec, Vec, double> lets)
    {
        double share = 0, seen = 0; Vec push = V(0, 0, 0);
        foreach (Vec x in points)
        {
            Vec d = sub(x, blast.p); double r = len(d), f = falloff(r, blast.inner, blast.outer, blast.power), l = f > 0 ? lets(blast.p, x) : 0;
            seen += l / points.Count; share += f * l / points.Count;
            push = addMul(push, r > 1e-6 ? mul(d, 1 / r) : V(0, 1, 0), f * l / points.Count);
        }
        return (blast.damage * share, seen, mul(push, blast.impulse), $"sees {R(seen * 100)} % of the body: {R(blast.damage * share)} damage");
    }
    // Limit the change of speed, not the impulse, or light things leave for orbit.
    public static Vec capImpulse(Vec impulse, double mass, double maxSpeed) { double l = len(impulse), m = mass * maxSpeed; return l > m ? mul(impulse, m / l) : impulse; }
    public const double SOUND = 340;
    public static double frontRadius(double t, double extra = 600, double tau = 0.012) => SOUND * t + extra * tau * (1 - Math.Exp(-t / tau));
    // Seconds until damage, sound, dust and camera shake reach this distance.
    public static double frontArrival(double dist, double extra = 600, double tau = 0.012)
    {
        double lo = 0, hi = dist / SOUND;
        for (int i = 0; i < 40; i++) { double m = (lo + hi) / 2; if (frontRadius(m, extra, tau) < dist) lo = m; else hi = m; }
        return hi;
    }
    public static double pressurePulse(double t, double lasts = 0.05) => t < 0 || t > lasts * 6 ? 0 : (1 - t / lasts) * Math.Exp(-t / lasts);
    // Chain reaction as a list in order of time; every barrel once; no explosion inside another one's damage call.
    public sealed class Barrel { public Vec p; public double hp; public Blast blast; }
    public static List<(int i, double t)> chainReaction(IReadOnlyList<Barrel> items, int first, Func<Vec, Vec, double> lets, Rng rng = null, double fuse = 0.06)
    {
        var hp = new double[items.Count]; var queued = new bool[items.Count]; var queue = new List<(int i, double t)> { (first, 0) }; var events = new List<(int i, double t)>();
        for (int j = 0; j < hp.Length; j++) hp[j] = items[j].hp;
        queued[first] = true;
        while (queue.Count > 0)
        {
            int k = 0;
            for (int j = 1; j < queue.Count; j++) if (queue[j].t < queue[k].t) k = j;
            var now = queue[k]; queue.RemoveAt(k); events.Add(now);
            Barrel src = items[now.i]; Blast s = src.blast;
            for (int j = 0; j < items.Count; j++)
            {
                if (queued[j]) continue;
                double d = len(sub(items[j].p, src.p)), dmg = s.damage * falloff(d, s.inner, s.outer, s.power) * (d < s.outer ? lets(src.p, items[j].p) : 0);
                if (dmg <= 0) continue;
                hp[j] -= dmg;
                if (hp[j] <= 0) { queued[j] = true; queue.Add((j, now.t + frontArrival(d) + fuse * (0.5 + (rng != null ? rnd(rng) : 0.5)))); }
            }
        }
        return events;
    }
    // Splinters spread evenly over the ball; and how many of them hit an area far away, without rays.
    public static Vec splinterDir(int i, int count, double turn = 0) { double y = 1 - 2 * (i + 0.5) / count, r = Math.Sqrt(1 - y * y), f = i * 2.399963229728653 + turn; return V(r * Math.Cos(f), y, r * Math.Sin(f)); }
    public static double splintersOn(double count, double area, double dist) => count * Math.Min(0.5, area / (4 * Math.PI * dist * dist));

    // ------------------------------------------------------------------ vehicles, water
    // hz 1.2 = soft, 2 = sporty, 3 = race car; ratio 0.4 to 0.7.
    public static (double k, double c) springFor(double massOnWheel, double hz, double ratio) { double w = 2 * Math.PI * hz; return (massOnWheel * w * w, 2 * ratio * massOnWheel * w); }
    public static double sag(double hz, double g = 9.81) => g / Math.Pow(2 * Math.PI * hz, 2);
    public static double suspension(double squeeze, double squeezeSpeed, double k, double c) => squeeze <= 0 ? 0 : Math.Max(0, k * squeeze + c * squeezeSpeed); // pushes, never pulls
    // Grip over slip: up to the peak, then less. The fall behind the peak IS the drift.
    public static double tyreGrip(double slip, double peakSlip = 0.14, double peak = 1.1, double slide = 0.8)
    {
        double x = Math.Abs(slip) / peakSlip;
        return Math.Sign(slip) * (x <= 1 ? peak * (2 * x - x * x) : slide + (peak - slide) / (1 + (x - 1) * (x - 1)));
    }
    // Floating, one of `points` sample points of the hull: p and v = place and speed of that point, waterY = surface there.
    // Returns the impulse for this step. Read p and v of ALL points first, then apply all, or a boat at rest slowly turns.
    public static Vec floatPush(Vec p, Vec v, double waterY, double volume, double mass, int points, double dt, double density = 1000, double g = 9.81, double height = 0.5, double drag = 1.5)
    {
        double under = clamp((waterY - p.y) / height + 0.5, 0, 1);
        if (under <= 0) return V(0, 0, 0);
        double lift = density * g * volume / points * under * dt, d = Math.Min(1, drag * under * dt) * mass / points;
        return V(-v.x * d * 0.5, lift - v.y * d, -v.z * d * 0.5);
    }
}
