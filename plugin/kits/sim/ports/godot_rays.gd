class_name GodotRays
extends RefCounted
## The bridge between Godot's rays and SimKit.gd. Call it from _physics_process only: the space may be locked elsewhere.
##   var space := get_world_3d().direct_space_state
##   var hit := SimKit.traceBullet(GodotRays.walls(space, 1), muzzle, dir, SimKit.ROUNDS.rifle, rng)
##   var shot := SimKit.shootPlates(GodotRays.plates(space, 2), muzzle, dir, SimKit.SHELLS.ram, metres, SimKit.penRoll(rng))
## Say what a collider is made of with metadata: set_meta("material", "brick"), "name", "target"; plates: "mm", "name", "spaced".
## Each plate is a body or area of its own (a child of the tank, so that it moves along).

## For SimKit.traceBullet. thickest: walls are searched for their far side up to this many metres.
static func walls(space: PhysicsDirectSpaceState3D, mask := 0xFFFFFFFF, thickest := 2.0) -> Callable:
	return func(from: Vector3, dir: Vector3, reach: float, skip: Variant) -> Dictionary:
		var q := PhysicsRayQueryParameters3D.create(from, from + dir * reach, mask)
		if skip != null:
			q.exclude = [skip]
		var h := space.intersect_ray(q)
		if not h:
			return {}
		var dist := from.distance_to(h.position)
		return {"dist": dist, "distOut": dist + thickness(space, h, dir, mask, thickest), "n": h.normal, "id": h.rid, "collider": h.collider,
			"material": h.collider.get_meta("material", "wood"), "name": h.collider.get_meta("name", h.collider.name), "target": h.collider.get_meta("target", false)}

## The engine does not say where a ray leaves: cast it back from behind, past everything else that stands there.
static func thickness(space: PhysicsDirectSpaceState3D, hit: Dictionary, dir: Vector3, mask: int, thickest: float) -> float:
	var q := PhysicsRayQueryParameters3D.create(hit.position + dir * thickest, hit.position, mask)
	var others: Array[RID] = []
	for i in 16:
		q.exclude = others
		var b := space.intersect_ray(q)
		if not b:
			break
		if b.rid == hit.rid:
			return hit.position.distance_to(b.position)
		others.append(b.rid)
	return thickest # thicker than we looked

## For SimKit.shootPlates. Areas count too, so armour does not have to take part in collisions.
static func plates(space: PhysicsDirectSpaceState3D, mask := 0xFFFFFFFF) -> Callable:
	return func(from: Vector3, dir: Vector3, reach: float) -> Dictionary:
		var q := PhysicsRayQueryParameters3D.create(from, from + dir * reach, mask)
		q.collide_with_areas = true
		var h := space.intersect_ray(q)
		if not h:
			return {}
		return {"dist": from.distance_to(h.position), "n": h.normal, "mm": h.collider.get_meta("mm", 10.0), "name": h.collider.get_meta("name", h.collider.name), "spaced": h.collider.get_meta("spaced", false)}

## For SimKit.blastAt and chainReaction. exclude = the target's own RIDs. thin: what a collider with metadata "lets" (0..1) lets through.
static func lets(space: PhysicsDirectSpaceState3D, exclude: Array[RID] = [], mask := 0xFFFFFFFF) -> Callable:
	return func(a: Vector3, b: Vector3) -> float:
		var q := PhysicsRayQueryParameters3D.create(a, b, mask, exclude.duplicate())
		var f := 1.0
		for i in 8:
			var h := space.intersect_ray(q)
			if not h or f <= 0.0:
				break
			f *= h.collider.get_meta("lets", 0.0)
			q.exclude = q.exclude + [h.rid]
		return f
