// UnityRays.cs - the bridge between Unity's rays and SimKit.cs. Compiled against Unity 6000.2, never run in the editor.
//   var hit = SimKit.traceBullet(UnityRays.Walls(mask, Describe), muzzle, dir, SimKit.ROUNDS["rifle"], rng);
//   var shot = SimKit.shootPlates(UnityRays.Plates(armourMask, c => c.GetComponent<YourPlate>()...), muzzle, dir, SimKit.SHELLS["ram"], metres, SimKit.penRoll(rng));
// Call from FixedUpdate. You say what a collider is; these two only cast.
#if UNITY_5_3_OR_NEWER
using System;
using UnityEngine;

public static class UnityRays
{
    public struct About { public string material, name; public bool target; }
    public struct Plate { public double mm; public string name; public bool spaced; }

    // thickest: walls are searched for their far side up to this many metres.
    public static SimKit.CastWall Walls(LayerMask mask, Func<Collider, About> describe, float thickest = 2f) => (from, dir, reach, skip) =>
    {
        if (!First(from, dir, (float)reach, mask, skip as Collider, out RaycastHit h, out float dist)) return null;
        // Unity does not say where a ray leaves: cast back from behind against this one collider.
        float thick = h.collider.Raycast(new Ray(h.point + dir * thickest, -dir), out RaycastHit back, thickest) ? thickest - back.distance : thickest;
        About a = describe(h.collider);
        return new SimKit.WallRay { dist = dist, distOut = dist + thick, n = h.normal, material = a.material ?? "wood", name = a.name ?? h.collider.name, target = a.target, id = h.collider };
    };
    // Each plate a collider of its own. A MeshCollider shows only its front faces: draw plates outward, or give them thickness.
    public static SimKit.CastPlate Plates(LayerMask mask, Func<Collider, Plate> describe) => (from, dir, reach) =>
    {
        if (!Physics.Raycast(from, dir, out RaycastHit h, (float)reach, mask, QueryTriggerInteraction.Collide)) return null;
        Plate p = describe(h.collider);
        return new SimKit.PlateRay { dist = h.distance, n = h.normal, mm = p.mm, name = p.name ?? h.collider.name, spaced = p.spaced };
    };
    // For blastAt and chainReaction. own = the target itself; share = what a collider lets through, 0..1.
    public static Func<Vector3, Vector3, double> Lets(LayerMask mask, Transform own, Func<Collider, double> share) => (a, b) =>
    {
        double f = 1; Vector3 d = b - a;
        foreach (RaycastHit h in Physics.RaycastAll(a, d.normalized, d.magnitude, mask, QueryTriggerInteraction.Ignore))
            if (own == null || !h.collider.transform.IsChildOf(own)) f *= share(h.collider);
        return f;
    };
    static bool First(Vector3 from, Vector3 dir, float reach, LayerMask mask, Collider skip, out RaycastHit h, out float dist)
    {
        float gone = 0;
        for (int i = 0; i < 4; i++) // the wall just left may be met again: go on a millimetre behind that hit
        {
            if (!Physics.Raycast(from + dir * gone, dir, out h, reach - gone, mask, QueryTriggerInteraction.Ignore)) break;
            if (h.collider != skip) { dist = gone + h.distance; return true; }
            gone += h.distance + 0.001f;
        }
        h = default; dist = 0; return false;
    }
}
#endif
