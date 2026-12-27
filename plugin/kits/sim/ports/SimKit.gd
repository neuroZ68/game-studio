class_name SimKit
extends RefCounted
## Game rules ported from sim_kit.mjs: chance, springs, shots, armour, walls, blasts, tyres, water.
## Godot 4, no nodes and no engine calls: you cast the rays, this decides what they mean.
## Names are those of the original, so that both files can be read side by side.
##
## Metres, seconds, kilograms, radians, y up. Armour alone: millimetres and degrees (names end in Deg),
## counted from the plate's normal: 0 = straight on, 90 = grazing.
## Several values come back as a Dictionary; "nothing" is null. Numbers are 64 bits wide, but Vector3 holds
## 32-bit floats: results agree with the original to about 1e-4.

# ---------------------------------------------------------------- helpers
static func smooth(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return x * x * (3.0 - 2.0 * x)

## Two directions at right angles to unit vector d and to each other; also right when d points straight up.
static func basis(d: Vector3) -> Array[Vector3]:
	var s := 1.0 if d.z >= 0.0 else -1.0
	var a := -1.0 / (s + d.z)
	var b := d.x * d.y * a
	return [Vector3(1.0 + s * d.x * d.x * a, s * b, -s * d.x), Vector3(b, s + d.y * d.y * a, -d.y)]

static func whole(x: float) -> int:
	return int(floor(x + 0.5))

# ---------------------------------------------------------------- chance
## The state is one 32-bit number in a Dictionary: fits in a save game, the same in every port and on every machine.
static func makeRng(seed_: int) -> Dictionary:
	return {"s": seed_ & 0xFFFFFFFF}

## 0 <= result < 1. Godot's integers have 64 bits: every sum and product must be cut to 32 by hand.
static func rnd(r: Dictionary) -> float:
	r.s = (int(r.s) + 0x6D2B79F5) & 0xFFFFFFFF
	var t: int = r.s
	t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
	t = (t ^ (t + ((t ^ (t >> 7)) * (t | 61)))) & 0xFFFFFFFF
	return float((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

## One seed from several numbers, e.g. seedOf([match, player, shot]): server and client then roll the same spread.
static func seedOf(parts: Array) -> int:
	var h := 2166136261
	for p in parts:
		h = ((h ^ (int(p) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
		h ^= h >> 13
	return h

# ---------------------------------------------------------------- springs, recoil
static func maxSpringDt(stiffness: float, mass: float) -> float:
	return 2.0 / sqrt(stiffness / mass)

## Exact solution, stable at any dt, the same at any frame rate. Returns { x, v }.
## hz = swings per second; ratio 1 = no overshoot, 0.3 = wobbly.
static func springStep(x: float, v: float, target: float, hz: float, ratio: float, dt: float) -> Dictionary:
	var w := TAU * hz
	var d := x - target
	if absf(ratio - 1.0) < 1e-4:
		var e := exp(-w * dt)
		var j := (v + w * d) * dt
		return {"x": target + e * (d + j), "v": e * (v - w * j)}
	if ratio < 1.0:
		var wd := w * sqrt(1.0 - ratio * ratio)
		var e := exp(-ratio * w * dt)
		var c := cos(wd * dt)
		var s := sin(wd * dt)
		return {"x": target + e * (d * c + (v + ratio * w * d) / wd * s), "v": e * (v * c - (w * w * d + ratio * w * v) / wd * s)}
	var q := sqrt(ratio * ratio - 1.0)
	var r1 := -w * (ratio - q)
	var r2 := -w * (ratio + q)
	var c2 := (v - r1 * d) / (r2 - r1)
	var c1 := d - c2
	var e1 := exp(r1 * dt)
	var e2 := exp(r2 * dt)
	return {"x": target + c1 * e1 + c2 * e2, "v": c1 * r1 * e1 + c2 * r2 * e2}

## Recoil = a spring that each shot kicks: r.v += kickFor(1.2, 4) climbs exactly 1.2 and comes back at 4 Hz.
static func kickFor(climb: float, hz: float) -> float:
	return climb * TAU * hz * exp(1.0)

## Changes r = { x, v, xSide, vSide }.
static func recoilStep(r: Dictionary, hz: float, dt: float) -> void:
	var a := springStep(r.x, r.v, 0.0, hz, 1.0, dt)
	var b := springStep(r.xSide, r.vSide, 0.0, hz, 1.0, dt)
	r.x = a.x
	r.v = a.v
	r.xSide = b.x
	r.vSide = b.v

# ---------------------------------------------------------------- shots
## env = { g, k, wind }, each may be left out. k (1/m) is all the drag a game needs: the shot loses about
## k * 100 % of its speed per metre.
static func dragK(cd: float, area: float, mass: float, airDensity := 1.225) -> float:
	return 0.5 * airDensity * cd * area / mass

static func terminalSpeed(k: float, g := 9.81) -> float:
	return sqrt(g / k)

static func flatRange(speed: float, pitch: float, g := 9.81) -> float:
	return speed * speed * sin(2.0 * pitch) / g

static func shotAccel(v: Vector3, env: Dictionary) -> Vector3:
	var r: Vector3 = v - env.get("wind", Vector3.ZERO) # drag works against the AIR, so wind is free
	return r * (-float(env.get("k", 0.0)) * r.length()) + Vector3(0, -float(env.get("g", 9.81)), 0)

## One physics step, returns { p, v }. Then cast a ray (or shape) from the old p to the new p: never test only the end point.
static func shotStep(p: Vector3, v: Vector3, env: Dictionary, dt: float) -> Dictionary:
	var v2 := v + shotAccel(v + shotAccel(v, env) * (dt / 2.0), env) * dt
	return {"p": p + (v + v2) * (dt / 2.0), "v": v2}

## Whole flight until the ground, for aiming lines. Returns { path: [{ t, p, v }], land: { t, p, v } or null }.
static func flyShot(p: Vector3, v: Vector3, env: Dictionary, dt := 1.0 / 120.0, maxTime := 60.0, groundY := 0.0) -> Dictionary:
	var path := [{"t": 0.0, "p": p, "v": v}]
	var i := 1
	while i * dt <= maxTime:
		var n := shotStep(p, v, env, dt)
		if n.p.y <= groundY and n.p.y < p.y:
			var f := clampf((p.y - groundY) / (p.y - n.p.y), 0.0, 1.0)
			var land := {"t": (i - 1 + f) * dt, "p": p.lerp(n.p, f), "v": v.lerp(n.v, f)}
			path.append(land)
			return {"path": path, "land": land}
		p = n.p
		v = n.v
		path.append({"t": i * dt, "p": p, "v": v})
		i += 1
	return {"path": path, "land": null}

## The bullet starts at the eye, the player sees a gun: shift the drawn line to the muzzle, let the shift fade.
static func tracerOffset(muzzleMinusEye: Vector3, travelled: float, fadeOver := 25.0) -> Vector3:
	return muzzleMinusEye * (1.0 - smooth(travelled / fadeOver))

static func tracerTail(p: Vector3, v: Vector3, length: float, travelled: float) -> Vector3:
	return p - v.normalized() * minf(length, travelled)

# ---------------------------------------------------------------- aiming, spread
## When does a straight shot of this speed meet a target at rel (seen from the gun) moving with vel? null = never.
static func leadTime(rel: Vector3, vel: Vector3, speed: float) -> Variant:
	var A := vel.dot(vel) - speed * speed
	var B := rel.dot(vel)
	var C := rel.dot(rel)
	if absf(A) < 1e-9:
		return -C / (2.0 * B) if B < 0.0 else null
	var D := B * B - A * C
	if D < 0.0:
		return null
	var s := sqrt(D)
	var t1 := (-B - s) / A
	var t2 := (-B + s) / A
	var lo := minf(t1, t2)
	var hi := maxf(t1, t2)
	return lo if lo > 0.0 else (hi if hi > 0.0 else null)

## Pitch for a target `dist` away and `height` above, without drag: { low = direct, high = mortar }. null = out of reach.
static func aimPitch(dist: float, height: float, speed: float, g := 9.81) -> Variant:
	var s2 := speed * speed
	var D := s2 * s2 - g * (g * dist * dist + 2.0 * height * s2)
	if D < 0.0:
		return null
	return {"low": atan2(s2 - sqrt(D), g * dist), "high": atan2(s2 + sqrt(D), g * dist)}

static func closestToZero(p: Vector3, q: Vector3) -> Vector3:
	var d := q - p
	var l := d.dot(d)
	return p if l < 1e-18 else p + d * clampf(-p.dot(d) / l, 0.0, 1.0)

## Moving target, drop, drag, wind: shoot in the head, move the aim by the miss, repeat. Returns { ok, dir, time, miss }.
## Some hundred to some thousand steps: a few times a second per gun, not every frame for every bot. ok = false: out of reach.
static func solveAim(from: Vector3, target: Vector3, targetVel: Vector3, speed: float, env: Dictionary, tries := 10, dt := 1.0 / 120.0, close := 0.02, maxTime := 20.0) -> Dictionary:
	var t0: Variant = leadTime(target - from, targetVel, speed)
	if t0 == null:
		return {"ok": false, "dir": (target - from).normalized(), "time": 0.0, "miss": INF}
	var aim: Vector3 = target + targetVel * float(t0)
	var best := {"ok": false, "dir": Vector3.ZERO, "time": 0.0, "miss": INF}
	for k in tries:
		var dir := (aim - from).normalized()
		var p := from
		var v := dir * speed
		var gap := Vector3.ZERO
		var t := 0.0
		var least := INF
		var leastT := 0.0
		while t < maxTime:
			var n := shotStep(p, v, env, dt)
			var r0 := target + targetVel * t - p
			var r1: Vector3 = target + targetVel * (t + dt) - n.p
			var c := closestToZero(r0, r1)
			var l := c.length()
			if l < least:
				var way := (r1 - r0).length()
				least = l
				gap = c
				leastT = t + dt * ((c - r0).length() / way if way > 1e-9 else 0.0)
			elif l > least + speed * dt * 2.0:
				break # flying away again
			p = n.p
			v = n.v
			t += dt
		if least < best.miss:
			best = {"ok": least <= close, "dir": dir, "time": leastT, "miss": least}
		if least <= close:
			break
		aim += gap
	return best

## A direction inside a cone; u1, u2 random 0..1. tight 0 = even (shotgun), 0.4 = denser in the middle, never outside the ring.
static func coneDir(dir: Vector3, halfAngle: float, u1: float, u2: float, tight := 0.0) -> Vector3:
	var r := sqrt(u1)
	if tight > 0.0:
		r = tight * sqrt(-2.0 * log(1.0 - u1 * (1.0 - exp(-1.0 / (2.0 * tight * tight)))))
	var e := basis(dir)
	var a := r * halfAngle
	var f := TAU * u2
	return (dir * cos(a) + e[0] * (sin(a) * cos(f)) + e[1] * (sin(a) * sin(f))).normalized()

# ---------------------------------------------------------------- tank armour (all numbers invented for play)
## pen: mm at the muzzle. bite: degrees the shell turns into the plate. skipDeg: bounces from here on.
## spread 0.1 = 10 % luck. gapLoss: share of a jet lost per metre of air behind the first layer.
const SHELLS := {
	"ram": {"name": "Ram 85", "kind": "solid", "calibre": 85.0, "speed": 780.0, "pen": 150.0, "lossPerKm": 0.18, "bite": 5.0, "skipDeg": 70.0, "spread": 0.1, "gapLoss": 0.0, "damage": 180.0},
	"needle": {"name": "Needle 50", "kind": "solid", "calibre": 50.0, "speed": 1150.0, "pen": 205.0, "lossPerKm": 0.32, "bite": 2.0, "skipDeg": 68.0, "spread": 0.1, "gapLoss": 0.0, "damage": 110.0},
	"torch": {"name": "Torch 90", "kind": "jet", "calibre": 90.0, "speed": 520.0, "pen": 240.0, "lossPerKm": 0.0, "bite": 0.0, "skipDeg": 82.0, "spread": 0.1, "gapLoss": 0.6, "damage": 150.0},
}

static func penAtDistance(pen: float, lossPerKm: float, metres: float) -> float:
	return pen * pow(1.0 - lossPerKm, metres / 1000.0)

static func penAtSpeed(pen: float, speed: float, muzzleSpeed: float) -> float:
	return pen * pow(speed / muzzleSpeed, 1.4)

static func impactDeg(dir: Vector3, normal: Vector3) -> float:
	return rad_to_deg(acos(clampf(absf(dir.normalized().dot(normal.normalized())), 0.0, 1.0)))

## From calibre = plate on the bounce angle rises; from calibre = 3 x plate it never bounces. A ramp, not a cliff.
static func skipAngle(shell: Dictionary, mm: float) -> float:
	if shell.kind == "jet":
		return shell.skipDeg
	return shell.skipDeg + (90.0 - shell.skipDeg) * clampf((shell.calibre / mm - 1.0) / 2.0, 0.0, 1.0)

static func angleAfterBite(shell: Dictionary, mm: float, angleDeg: float) -> float:
	return maxf(0.0, angleDeg - (0.0 if shell.kind == "jet" else shell.bite * clampf(shell.calibre / mm, 1.0, 2.0)))

static func effectiveMm(mm: float, angleDeg: float, slope := 1.0) -> float:
	return mm / pow(maxf(0.01, cos(deg_to_rad(angleDeg))), slope)

## roll -1..1 for the spread, middle values more often. on = false: the shot is pure arithmetic.
static func penRoll(rng: Dictionary, on := true) -> float:
	if not on:
		return 0.0
	var a := rnd(rng)
	return a + rnd(rng) - 1.0

static func rollChance(r: float) -> float:
	if r <= -1.0:
		return 1.0
	if r >= 1.0:
		return 0.0
	return 1.0 - (1.0 + r) * (1.0 + r) / 2.0 if r < 0.0 else (1.0 - r) * (1.0 - r) / 2.0

static func passChance(shell: Dictionary, mm: float, angleDeg: float, metres := 0.0) -> float:
	if angleDeg >= skipAngle(shell, mm):
		return 0.0
	var pen := penAtDistance(shell.pen, shell.lossPerKm, metres)
	var need := effectiveMm(mm, angleAfterBite(shell, mm, angleDeg), shell.get("slope", 1.0))
	if shell.spread > 0.0:
		return rollChance((need / pen - 1.0) / shell.spread)
	return 1.0 if pen >= need else 0.0

## One plate. pen = what the shell can do right now. Returns { name, mm, angleDeg, used, limit, need, pen, left,
## result = "through" / "stopped" / "bounced", text }. text is made to be shown to the player as it is.
static func hitPlate(shell: Dictionary, mm: float, angleDeg: float, pen: float, name := "") -> Dictionary:
	var limit := skipAngle(shell, mm)
	var used := angleAfterBite(shell, mm, angleDeg)
	var need := effectiveMm(mm, used, shell.get("slope", 1.0))
	var bent := " (bites in to %d)" % whole(used) if whole(used) != whole(angleDeg) else ""
	var what := "%s%d mm at %d degrees" % [name + ": " if name else "", whole(mm), whole(angleDeg)]
	var rec := {"name": name, "mm": mm, "angleDeg": angleDeg, "used": used, "limit": limit, "need": need, "pen": pen, "left": 0.0, "result": "stopped", "text": ""}
	if angleDeg >= limit:
		rec.result = "bounced"
		rec.text = "%s, bounces from %d on: bounced" % [what, whole(limit)]
		return rec
	if pen >= need:
		rec.result = "through"
		rec.left = pen - need
	rec.text = "%s%s = %d mm, shell %d mm: %s" % [what, bent, whole(need), whole(pen), rec.result]
	if rec.result == "stopped" and whole(pen) >= whole(need):
		rec.text += " (by less than 1 mm)"
	return rec

## layers = [{ mm, angleDeg, gap, name }], gap = metres of air before a layer. Air costs a solid shot nothing and a jet
## gapLoss per metre. Returns { result, steps, left, text }.
static func hitLayers(shell: Dictionary, layers: Array, metres := 0.0, roll := 0.0) -> Dictionary:
	var pen: float = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1.0 + shell.spread * roll)
	var steps := []
	for i in layers.size():
		var L: Dictionary = layers[i]
		if i > 0 and shell.kind == "jet":
			pen *= maxf(0.0, 1.0 - shell.gapLoss * L.get("gap", 0.0))
		var name: String = L.get("name", "")
		if name == "" and layers.size() > 1:
			name = "layer %d" % (i + 1)
		var s := hitPlate(shell, L.mm, L.angleDeg, pen, name)
		steps.append(s)
		pen = s.left
		if s.result != "through":
			break
	return {"result": steps[-1].result, "steps": steps, "left": steps[-1].left, "text": texts(steps)}

static func texts(steps: Array) -> String:
	return "\n".join(steps.map(func(s: Dictionary) -> String: return s.text))

## A bounced shell keeps most speed along the plate and little across: it leaves flatter than it came. { dir, speed }
static func bounceDir(dir: Vector3, normal: Vector3, keepAcross := 0.35, keepAlong := 0.95) -> Dictionary:
	var n := normal.normalized()
	var across := dir.dot(n)
	var v := (dir - n * across) * keepAlong - n * (across * keepAcross)
	return {"dir": v.normalized(), "speed": v.length()}

## A whole shot at your armour colliders. cast(from, dir, reach) is your ray cast; it returns null or {} for nothing, else
## { dist, n, mm, name, spaced }: dist from the start of that ray, n = surface normal, spaced = skirt or track, the shell
## goes on to what lies behind. (The original takes a list of flat plates instead.)
## result: through, stopped, bounced, passed (only skirts or tracks) or miss. One bounce is followed: the "shot trap".
static func shootPlates(cast: Callable, from: Vector3, dir: Vector3, shell: Dictionary, metres := 0.0, roll := 0.0, reach := 40.0, bounces := 1) -> Dictionary:
	var pen: float = penAtDistance(shell.pen, shell.lossPerKm, metres) * (1.0 + shell.spread * roll)
	var p := from
	var d := dir.normalized()
	var lastSpaced: Variant = null
	var steps := []
	var path := PackedVector3Array([from])
	var result := "stopped"
	var thick := 0.0
	var normal := Vector3.ZERO
	for guard in 12:
		var start := p + d * 1e-4 # a hair further, or the ray finds the plate it just left
		var hit: Variant = cast.call(start, d, reach)
		if not hit:
			path.append(p + d * 3.0)
			result = "miss" if steps.is_empty() else ("bounced" if steps[-1].result == "bounced" else "passed")
			break
		p = start + d * float(hit.dist)
		path.append(p)
		if lastSpaced != null and shell.kind == "jet":
			pen *= maxf(0.0, 1.0 - shell.gapLoss * p.distance_to(lastSpaced))
		var s := hitPlate(shell, hit.mm, impactDeg(d, hit.n), pen, hit.get("name", ""))
		steps.append(s)
		if s.result == "bounced":
			var b := bounceDir(d, hit.n)
			d = b.dir
			pen = penAtSpeed(pen, b.speed, 1.0)
			if shell.kind != "jet" and bounces > 0:
				bounces -= 1
				continue
			path.append(p + d * 2.0)
		else:
			pen = s.left
			lastSpaced = p
			if s.result == "through" and hit.get("spaced", false):
				continue
		result = s.result
		thick = hit.mm
		normal = hit.n
		break
	return {"result": result, "steps": steps, "path": path, "point": path[-1], "dir": d, "normal": normal, "left": pen, "thick": thick,
		"text": texts(steps) if steps else "missed"}

## Box from corner lo to corner hi against the line a to b: { t, tOut, n }, t = 0..1 where it enters, tOut where it leaves. null = missed.
static func segBox(a: Vector3, b: Vector3, lo: Vector3, hi: Vector3) -> Variant:
	var t := 0.0
	var tOut := INF
	var axis := -1
	var side := 0.0
	for i in 3:
		var d := b[i] - a[i]
		if absf(d) < 1e-12:
			if a[i] < lo[i] or a[i] > hi[i]:
				return null
			continue
		var t0 := (lo[i] - a[i]) / d
		var t1 := (hi[i] - a[i]) / d
		var s := -1.0
		if t0 > t1:
			var h := t0
			t0 = t1
			t1 = h
			s = 1.0
		if t0 > t:
			t = t0
			axis = i
			side = s
		tOut = minf(tOut, t1)
		if t > tOut:
			return null
	if t > 1.0 or tOut < 0.0:
		return null
	var n := (a - b).normalized()
	if axis >= 0:
		n = Vector3.ZERO
		n[axis] = side
	return {"t": t, "tOut": tOut, "n": n}

## Behind the plate: { count, coneDeg, share }. A shot that barely made it throws its splinters wide and weak.
static func splinterPlan(shell: Dictionary, mm: float, left: float) -> Dictionary:
	var ease_ := clampf(left / (shell.pen * 0.5), 0.0, 1.0)
	if shell.kind == "jet":
		return {"count": whole(clampf(shell.calibre / 8.0, 4.0, 30.0)), "coneDeg": lerpf(16.0, 10.0, ease_), "share": 0.4}
	return {"count": whole(clampf(shell.calibre / 8.0 + mm / 8.0, 6.0, 40.0)), "coneDeg": lerpf(45.0, 22.0, ease_), "share": lerpf(0.4, 0.6, ease_)}

## Crew and modules as plain boxes in the tank's own space: boxes = [{ name, lo, hi, hp, stops, crew }]. Turn point and
## dir into that space first (to_local(point), global_basis.inverse() * dir). No colliders needed.
## stops 0..1 = share of a splinter's force that ends in this box. Returns { hurt, rays, total, text }.
static func behindPlate(boxes: Array, point: Vector3, dir: Vector3, shell: Dictionary, plan: Dictionary, rng: Dictionary, reach := 5.0) -> Dictionary:
	var taken := PackedFloat64Array()
	taken.resize(boxes.size())
	var rays := []
	var d0 := dir.normalized()
	for i in int(plan.count) + 1:
		var d := d0
		if i > 0:
			var u1 := rnd(rng)
			var u2 := rnd(rng)
			d = coneDir(d0, deg_to_rad(plan.coneDeg), u1, u2)
		var worth: float = shell.damage * (1.0 - plan.share if i == 0 else plan.share / plan.count)
		var end := point + d * reach
		var hits := []
		for k in boxes.size():
			var h: Variant = segBox(point, end, boxes[k].lo, boxes[k].hi)
			if h != null:
				hits.append([h.t, k])
		hits.sort() # by distance, then by place in the list
		var force := 1.0
		var stop := 1.0
		for h in hits:
			var s: float = force * boxes[h[1]].stops
			taken[h[1]] += worth * s
			force -= s
			if force < 0.05:
				stop = h[0]
				break
		rays.append({"to": point.lerp(end, stop), "main": i == 0})
	var hurt := []
	var total := 0.0
	for k in boxes.size():
		total += taken[k]
		if taken[k] <= 0.5:
			continue
		var at := hurt.size() # by damage; sort_custom does not keep the order of equals
		while at > 0 and hurt[at - 1].damage < taken[k]:
			at -= 1
		hurt.insert(at, {"name": boxes[k].name, "crew": boxes[k].get("crew", false), "damage": taken[k], "hp": boxes[k].hp, "out": taken[k] >= boxes[k].hp})
	var words := hurt.map(func(b: Dictionary) -> String: return b.name + (" out" if b.out else " %d of %d" % [whole(b.damage), whole(b.hp)]))
	return {"hurt": hurt, "rays": rays, "total": total, "text": ", ".join(words) if hurt else "nothing important hit"}

# ---------------------------------------------------------------- bullets in walls
## Joules per centimetre, so that a wall has a thickness that stops a round for certain. bend: degrees at full loss.
const MATERIALS := {
	"plaster": {"perCm": 12.0, "skipDeg": 90.0, "bend": 2.0}, "wood": {"perCm": 45.0, "skipDeg": 90.0, "bend": 6.0},
	"glass": {"perCm": 60.0, "skipDeg": 85.0, "bend": 4.0}, "flesh": {"perCm": 28.0, "skipDeg": 90.0, "bend": 8.0},
	"brick": {"perCm": 120.0, "skipDeg": 80.0, "bend": 14.0}, "concrete": {"perCm": 230.0, "skipDeg": 78.0, "bend": 14.0},
	"steel": {"perCm": 2400.0, "skipDeg": 65.0, "bend": 20.0},
}
const ROUNDS := {
	"pistol": {"name": "pistol", "energy": 500.0, "damage": 28.0, "pierce": 1.0}, "rifle": {"name": "rifle", "energy": 1800.0, "damage": 34.0, "pierce": 1.0},
	"heavy": {"name": "heavy", "energy": 3600.0, "damage": 60.0, "pierce": 0.8},
}

static func damageLeft(damage: float, energy: float, fullEnergy: float) -> float:
	return damage * sqrt(clampf(energy / fullEnergy, 0.0, 1.0))

static func throughWall(energy: float, material: Dictionary, cm: float, pierce := 1.0) -> Dictionary:
	var cost: float = material.perCm * cm * pierce
	if cost < energy:
		return {"through": true, "energy": energy - cost, "depthCm": cm}
	return {"through": false, "energy": 0.0, "depthCm": energy / (material.perCm * pierce)}

## cast(from, dir, reach, skip) is your ray cast; null or {} = nothing, else { dist, distOut, n, material, name, target, id }.
## distOut = where the line LEAVES the wall. Engines do not give that: cast back from beyond it against this one collider.
## skip = id of the wall just left (null at first). rng = {} means no bending, no luck.
## Returns { steps, path: [{ p, energy }], energy, damage, text }.
static func traceBullet(cast: Callable, from: Vector3, dir: Vector3, round_: Dictionary, rng := {}, reach := 200.0, maxHits := 16) -> Dictionary:
	var p := from
	var d := dir.normalized()
	var E: float = round_.energy
	var gone := 0.0
	var inside: Variant = null
	var steps := []
	var path := [{"p": p, "energy": E}]
	for k in maxHits:
		if gone >= reach:
			break
		var hit: Variant = cast.call(p, d, reach - gone, inside)
		if not hit:
			path.append({"p": p + d * (reach - gone), "energy": E})
			break
		var m: Dictionary = MATERIALS[hit.material]
		var at: Vector3 = p + d * float(hit.dist)
		var angle := impactDeg(d, hit.n)
		var target: bool = hit.get("target", false)
		gone += hit.dist
		inside = hit.get("id")
		var s := {"name": hit.get("name", hit.material), "material": hit.material, "angleDeg": angle, "enter": at, "exit": null, "cm": 0.0, "before": E, "after": 0.0,
			"damage": damageLeft(round_.damage, E, round_.energy) if target else 0.0, "target": target, "id": inside, "result": "stopped", "text": ""}
		steps.append(s)
		path.append({"p": at, "energy": E})
		if angle >= m.skipDeg:
			var b := bounceDir(d, hit.n, 0.4, 0.85)
			d = b.dir
			E *= b.speed * b.speed
			p = at + hit.n * 1e-4
			s.result = "bounced"
			s.after = E
			s.text = "%s: glances off at %d degrees, %d -> %d J" % [s.name, whole(angle), whole(s.before), whole(E)]
			continue
		s.cm = (hit.distOut - hit.dist) * 100.0
		var w := throughWall(E, m, s.cm, round_.pierce)
		s.exit = at + d * (w.depthCm / 100.0)
		E = w.energy
		s.after = E
		path.append({"p": s.exit, "energy": E})
		if not w.through:
			s.text = "%s: %.1f cm of %s, stuck after %.1f cm" % [s.name, s.cm, s.material, w.depthCm]
			break
		s.result = "through"
		s.text = "%s: %.1f cm of %s, %d -> %d J" % [s.name, s.cm, s.material, whole(s.before), whole(E)]
		gone += s.cm / 100.0
		p = s.exit
		if rng:
			var u1 := rnd(rng)
			var u2 := rnd(rng)
			d = coneDir(d, deg_to_rad(m.bend) * (1.0 - E / s.before), u1, u2)
	return {"steps": steps, "path": path, "energy": E, "damage": damageLeft(round_.damage, E, round_.energy), "text": texts(steps) if steps else "nothing hit"}

# ---------------------------------------------------------------- explosions
## Full effect up to inner, nothing from outer on. power 1 = straight line (fair, readable), 2 = steep.
static func falloff(dist: float, inner: float, outer: float, power := 1.0) -> float:
	if dist <= inner:
		return 1.0
	return 0.0 if dist >= outer else pow((outer - dist) / (outer - inner), power)

## Seven points of a body. One ray to the centre makes cover all or nothing.
static func bodyPoints(centre: Vector3, half: Vector3, q := Quaternion.IDENTITY) -> PackedVector3Array:
	var out := PackedVector3Array()
	for l: Vector3 in [Vector3.ZERO, Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		out.append(centre + q * (l * 0.8 * half))
	return out

## blast = { p, damage, impulse, inner, outer, power }. lets(a, b) = your ray cast without the target's own collider:
## 1 = free, 0 = solid cover, between = thin cover. Returns { damage, seen, impulse, text }.
static func blastAt(blast: Dictionary, points: PackedVector3Array, lets: Callable) -> Dictionary:
	var share := 0.0
	var seen := 0.0
	var push := Vector3.ZERO
	for x in points:
		var d: Vector3 = x - blast.p
		var r := d.length()
		var f := falloff(r, blast.inner, blast.outer, blast.power)
		var l: float = lets.call(blast.p, x) if f > 0.0 else 0.0
		seen += l / points.size()
		share += f * l / points.size()
		push += (d / r if r > 1e-6 else Vector3.UP) * (f * l / points.size())
	return {"damage": blast.damage * share, "seen": seen, "impulse": push * blast.impulse,
		"text": "sees %d %% of the body: %d damage" % [whole(seen * 100.0), whole(blast.damage * share)]}

## Limit the change of speed, not the impulse, or light things leave for orbit.
static func capImpulse(impulse: Vector3, mass: float, maxSpeed: float) -> Vector3:
	return impulse.limit_length(mass * maxSpeed)

const SOUND := 340.0

static func frontRadius(t: float, extra := 600.0, tau_ := 0.012) -> float:
	return SOUND * t + extra * tau_ * (1.0 - exp(-t / tau_))

## Seconds until damage, sound, dust and camera shake reach this distance.
static func frontArrival(dist: float, extra := 600.0, tau_ := 0.012) -> float:
	var lo := 0.0
	var hi := dist / SOUND
	for i in 40:
		var m := (lo + hi) / 2.0
		if frontRadius(m, extra, tau_) < dist:
			lo = m
		else:
			hi = m
	return hi

static func pressurePulse(t: float, lasts := 0.05) -> float:
	return 0.0 if t < 0.0 or t > lasts * 6.0 else (1.0 - t / lasts) * exp(-t / lasts)

## Chain reaction as a list [{ i, t }] in order of time; every barrel once; no explosion inside another one's damage call.
## items = [{ p, hp, blast }]. rng = {}: every fuse the same.
static func chainReaction(items: Array, first: int, lets: Callable, rng := {}, fuse := 0.06) -> Array:
	var hp := items.map(func(b: Dictionary) -> float: return b.hp)
	var queued := {first: true}
	var queue := [{"i": first, "t": 0.0}]
	var events := []
	while queue:
		var k := 0
		for j in range(1, queue.size()):
			if queue[j].t < queue[k].t:
				k = j
		var now: Dictionary = queue.pop_at(k)
		events.append(now)
		var src: Dictionary = items[now.i]
		var s: Dictionary = src.blast
		for j in items.size():
			if queued.has(j):
				continue
			var d: float = (items[j].p - src.p).length()
			var dmg: float = s.damage * falloff(d, s.inner, s.outer, s.power) * (lets.call(src.p, items[j].p) if d < s.outer else 0.0)
			if dmg <= 0.0:
				continue
			hp[j] -= dmg
			if hp[j] <= 0.0:
				queued[j] = true
				queue.append({"i": j, "t": now.t + frontArrival(d) + fuse * (0.5 + (rnd(rng) if rng else 0.5))})
	return events

## Splinters spread evenly over the ball; and how many of them hit an area far away, without rays.
static func splinterDir(i: int, count: int, turn := 0.0) -> Vector3:
	var y := 1.0 - 2.0 * (i + 0.5) / count
	var r := sqrt(1.0 - y * y)
	var f := i * 2.399963229728653 + turn
	return Vector3(r * cos(f), y, r * sin(f))

static func splintersOn(count: float, area: float, dist: float) -> float:
	return count * minf(0.5, area / (4.0 * PI * dist * dist))

# ---------------------------------------------------------------- vehicles, water
## { k, c } for one wheel. hz 1.2 = soft, 2 = sporty, 3 = race car; ratio 0.4 to 0.7.
static func springFor(massOnWheel: float, hz: float, ratio: float) -> Dictionary:
	var w := TAU * hz
	return {"k": massOnWheel * w * w, "c": 2.0 * ratio * massOnWheel * w}

static func sag(hz: float, g := 9.81) -> float:
	return g / pow(TAU * hz, 2.0)

## Pushes the car up, never pulls it down.
static func suspension(squeeze: float, squeezeSpeed: float, k: float, c: float) -> float:
	return 0.0 if squeeze <= 0.0 else maxf(0.0, k * squeeze + c * squeezeSpeed)

## Grip over slip: up to the peak, then less. The fall behind the peak IS the drift.
static func tyreGrip(slip: float, peakSlip := 0.14, peak := 1.1, slide := 0.8) -> float:
	var x := absf(slip) / peakSlip
	return signf(slip) * (peak * (2.0 * x - x * x) if x <= 1.0 else slide + (peak - slide) / (1.0 + (x - 1.0) * (x - 1.0)))

## Floating, one of `points` sample points of the hull: p and v = place and speed of that point, waterY = surface there.
## Returns the impulse for this step. Read p and v of ALL points first, then apply all, or a boat at rest slowly turns.
static func floatPush(p: Vector3, v: Vector3, waterY: float, volume: float, mass: float, points: int, dt: float, density := 1000.0, g := 9.81, height := 0.5, drag := 1.5) -> Vector3:
	var under := clampf((waterY - p.y) / height + 0.5, 0.0, 1.0)
	if under <= 0.0:
		return Vector3.ZERO
	var lift := density * g * volume / points * under * dt
	var d := minf(1.0, drag * under * dt) * mass / points
	return Vector3(-v.x * d * 0.5, lift - v.y * d, -v.z * d * 0.5)
