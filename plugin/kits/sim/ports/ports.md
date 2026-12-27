# Ports of the sim kit
The rules never cast a ray: you hand in a function that does, they say what the hit means. Same names as in `sim_kit.mjs`. Metres, seconds,
radians, y up; armour in millimetres and degrees from the plate's normal. Not ported: rigid bodies, rope, particles, sweeps (engines have them).

| | Godot | Unity | Unreal, own C++ engine |
|---|---|---|---|
| Rules | `SimKit.gd` | `SimKit.cs` (switches to Vector3 by itself) | `sim_kit.h`; Unreal: `#define SIMKIT_UNREAL` before it |
| Bridge to the rays | `godot_rays.gd` | `UnityRays.cs` | write it: see below |
| Call from | `_physics_process` | `FixedUpdate` | `Tick` or the async physics tick |
| Shell in flight | `shotStep`, then `intersect_ray` old p to new p | `shotStep`, `Physics.Raycast` or `SphereCast` | `shotStep`, `LineTraceSingleByChannel` |
| Units | none to change | none to change | centimetres and z up: `fromCm` in, `toCm` out, impulses * 100 |
| Check after a change | in each language: read `../values.json` and `more_values.json`, call `fn` with `args`, compare with `out` (relative 1e-6, floats 1e-4). The runners used here are not in the package | | |

**Shot at a tank**: each plate one collider with its thickness, `shootPlates(cast, ...)`; if "through", turn `point` and `dir` into the tank's space and
call `behindPlate` with plain boxes. **Bullet**: `traceBullet(cast, ...)`; the cast must also say where the line leaves the wall. **Blast**: `bodyPoints`,
then `blastAt` with a cast that ignores the target itself; apply after `frontArrival` seconds. **Boat, car**: read all points, then push all.

Unreal, for the exit point (written from knowledge, never compiled): trace with `bReturnPhysicalMaterial`, then
`Hit.GetComponent()->LineTraceComponent(Back, Hit.ImpactPoint + Dir * 200, Hit.ImpactPoint, Params)`; thickness = 200 - `Back.Distance`, in cm.

## What really ran (130 cases: 60 from `values.json`, 70 for the big functions from `more_values.json`)
- **GDScript**, Godot 4.8 headless: 130 of 130. Then 40 cases again with real colliders through `intersect_ray`, in Godot Physics and in Jolt:
  all agree. `shotStep` takes about 3 us, `solveAim` over 430 m about 1 ms.
- **C#**, Unity 6000.2's own compiler as C# 9: 130 of 130 with its .NET 6 and its Mono, and with `UnityEngine.Vector3`. The editor was never started;
  `UnityRays.cs` only compiles.
- **C++17**, Visual Studio 2022 (`/W4 /WX`): 130 of 130; clang 17 finds nothing, without exceptions and RTTI. With z up and a stand-in for FVector 112
  of 112; 18 cases hold for y up only. **Never compiled inside Unreal.**
- Eight mistakes planted in each port: all noticed, by 25 failing cases in each language.

## Traps
- GDScript integers have 64 bits: cut to 32 after every sum and product. C# rounds 2.5 to 2 (`Math.Round`): use `Floor(x + 0.5)`.
- C# writes "2,5" on a German computer: `InvariantCulture`. `windows.h` turns `near`, `far`, `min`, `max` into macros: not used as names here.
- C++ does not say which of two `rnd()` among the arguments runs first: put them into variables, or replays differ between compilers.
- A random number rounded to float can become exactly 1. Keep scalars in double; only vectors are float in Unity and Godot (agreement 1e-4).
- Sorting: C# `List.Sort` and Godot's `sort_custom` do not keep the order of equals; the crew report could change its order.
- Start the next ray a hair behind the last hit, or it finds the same plate again. MeshColliders show only their front faces.
- Godot's `callv` on a static function needs an instance: `SimKit.new().callv(...)`.
