# Shells, walls, blasts, vehicles, ropes, particles

Two kits come with this plugin, built and tested in December 2026: `kits/sim/` (the rules, without pictures) and `kits/fx/` (what one sees). Engines have rays, rigid bodies and particle systems; they do **not** have armour that can be explained, bullets that lose force in a wall, blasts that respect cover, chain reactions. That is what these are for. In an engine take its rays, its bodies and its particle system, and call the rules with the results.

First ask whether the game needs it ([focus.md](focus.md)):

| Part | A simulation | An arcade game |
|---|---|---|
| fixed step, seeds, swept shots, springs, falloff with distance, record of *why* | yes | yes, they are cheap and prevent the worst faults |
| cover with several points, chain reactions | yes | yes |
| angle of the plate, bouncing off | yes | one rule: front, side, rear |
| spaced layers, splinters, crew and modules | yes | waste |
| drag and wind | beyond 300 m | waste; the drop alone is enough |
| force lost per wall | yes | "thin walls let half through" |
| tyre curve, tracks, water by points | yes | steer the body directly, a sine for the boat |

Thousands of vehicles and one of them driven by the player: the full rules near the player, the simple ones for the rest, and duels to check that both give the same average (general knowledge, not tried).

## The rules: `kits/sim/`

`sim_kit.mjs` holds small pure functions, one file, nothing needed. `range.html` opens by double-click and is the quickest way to find numbers: a plate with a shell and the map "where does this shell go through?", bullets through several walls, a bomb among crates and cover. `node test.mjs` runs 130 checks in about ten seconds. `values.json` has 68 inputs with their results: whoever carries a function over to another language compares with it. Ports for Godot, Unity and C++ lie beside it; what of them really ran stands in `ports.md`.

**What makes each part good**

- **Armour.** The sentence matters more than the model: "95 mm at 58 degrees (bites in to 53) = 158 mm, shell 150 mm: stopped" turns "this game cheats" into "aim lower". Show the same words in the hit mark, the log and the garage. 10 percent of luck plays well, 25 feels like dice. Let bouncing begin gradually between 68 and 72 degrees: with a hard limit one degree decides everything. Two kinds of shell need two answers: a skirt is useless against solid shot and takes a third from a shaped charge. Colour the aiming map by *verdict for this shell at this distance*, not by thickness.
- **Bullets in walls.** Give each material a loss per centimetre, not a share: then "15 cm of brick stop a rifle" is always true and can be learned. Two walls are enough for most games. Show the hole where it comes out, or the player believes the shot vanished.
- **Fast things.** 1,500 m/s is 25 metres per step. Testing the end points missed a wall of 2 cm in 999 of 1,000 shots, testing the way between them never. A sweep must say "hit at once" when it begins inside something: a grenade thrown while touching a wall fell through it.
- **Aim and recoil.** A plain ray is better than a flying bullet below 100 metres. For computer players solve the aim exactly and then add an error on purpose. Recoil is a spring: half to one and a half degrees a shot, back at 3 to 6 per second.
- **Blast.** Seven points of the body instead of one, or a hedge is either a bunker or air. A straight falloff is fair, a cubic one is all or nothing. Limit the change of *speed* (6 to 7 m/s kept the crates in the picture, 12 threw them out). A chain is a list with times, each barrel once.
- **Vehicles.** Set the springs by frequency (1.2 soft, 2 sporty) and not by stiffness. Tanks: two track speeds, a second or two to get going; instant turning makes a toy.
- **Water.** Add up all pushes and then apply them. A crate treated push by push turned for ever.
- **Crates.** Use the engine's bodies. The small world in the kit is for pages without an engine: ten crates stand, twenty fall, no joints, about 1 ms for a heap of fifty.

**Faults and what they look like:** boxes that slide too far (friction at each corner by itself); stacks that tremble (gaps measured before the move); towers that sway more and more (contacts always solved in the same order); parked cars that creep (gravity applied after the tyres); smoke like cotton wool (pulled towards rest instead of towards the moving air); a camera that behaves differently at 60 and 144 frames (`x += (goal - x) * 0.1`: use the exact spring in the kit).

## What one sees: `kits/fx/`

`fx_kit.js` draws particles, chips, flashes, marks and smoke on top of `kits/light/light_kit.js`; `demo.html` is a proving ground with 20 effects, slow motion and a switch for each layer. All numbers stand in one table at the top of the file, so that they can be carried to Niagara, VFX Graph, GPUParticles3D or a pool of your own. Look at `kits/pictures/fx_beginner_and_kit.webp` first: the same explosion as 140 orange dots, and done properly.

**An explosion is ten things, each at its own time:**

| From (ms) | Layer | The point of it |
|---|---|---|
| 0 | flash, 75 ms | gone before the eye can study it |
| 0 | light on the scene, most of it gone after 70 ms | ties the blast to the place |
| 0 | blast ring | bends what is behind it, has no colour |
| 0 | sparks | thin, drawn out along their flight, they bounce |
| 0 to 40 | fireball | very fast, then nearly stopped: **the braking makes the bang** |
| 10 | thrown pieces, some with trails | uneven spacing, or they look like strings of beads |
| 30 | dust along the ground | puts it on *this* ground |
| 50 | scorch mark | stays |
| 90 to 1,000 | rolling smoke | dark and glowing first, then grey, rises |
| 2,000 to 4,000 | small bits fall down again | nobody expects them, everybody likes them |
| distance / 343 m/s | shake and thump | late, and weaker with distance |

**What brings most:** (1) the *whole cloud* has a lit and a dark side, not only each puff; before that it was a black lump. (2) Fire is a temperature that covers what is behind it and cools into smoke, not orange light added on top. (3) Drag and staggered starts. (4) Light on the scene and dust. Hardly noticed: blast ring, embers.

**Cost:** 0.4 to 0.7 ms for the big one at 1920x1080 on a strong card. What costs is not the count but the layers over each other: the camera inside the smoke, 2 ms; smoke at half size, 0.6. Short of time or frames, three layers (flash with light, fireball into smoke, dust) are still far ahead of the dots.

**Faults:** sparks white instead of orange (far too bright: tone mapping turns overbright colours white); popcorn (one small picture stretched to three metres); water like soap bubbles (balls instead of 120 tiny drops); smoke that flips and pops (sorting); rings that vanish in the ground (lift them 3 cm); the first explosion late (draw one invisible particle while loading). In a browser, creating the sound system can stop the page for up to two seconds: do it while loading.

**What three judges noticed in four tank games** (December 2026; good for any game in which things are shot at):
- The request said "when something blows up it should really blow up". In one game that was true and rare: one of some fifteen kills exploded, the others ended in a little smoke, as in reality. A judge put it last for that. A wish is also a number: how often will the player see it?
- The best kill of all was slow: flames from the hatches for two seconds, then the blast, then the turret falls beside the wreck. It is seen because it waits until the shooter's own smoke has gone. Smoke that hides the target for three seconds after each shot was a complaint in another game.
- A sight that promises "goes through" must follow the whole way of the shell. A tree or a wreck in between, and the promise was a lie, without a word.
- Say why a shot *missed*, too ("short by 45 metres"). One game did, and was praised for it.
- What stands on a thing falls with it: roofs collapsed, and the chimney and a window stayed in the air.
- Being hit in the same place again and again must not take away the gun each time: seven seconds helpless, three times running.
- A minute without an enemy, a hint or a goal is long. "Hold this position" and nobody came: that was the weakest moment of two games.
- Realism in what the brother knows best: a tank that must roll to turn was loved, a Tiger without tracks was not.

**Safety:** never more than three bright flashes in a second (the kit dims the fourth), a switch for reduced effects, `prefers-reduced-motion`. That is a precaution and no medical test.

Particles are looks. What is hit and how hard is decided by the rules above, at one moment, and the picture must tell the truth about it: an explosion that looks larger than its damage makes players angry.

## In the engines

| | Unreal | Unity | Godot 4 | three.js |
|---|---|---|---|---|
| bodies, fast ones | Chaos, CCD | PhysX, Continuous | Jolt, continuous_cd | Rapier: CCD; cannon-es: none |
| ray for the rules | LineTraceMulti, complex collision for the face normal | RaycastAll; back from behind for the exit | `intersect_ray` in a loop | Raycaster, or Rapier castRay |
| blast | radial damage has cover by one ray | AddExplosionForce ignores cover | none | none |
| vehicles, cloth, ropes | Chaos Vehicles, Cloth, Cable | WheelCollider, Cloth, joints | VehicleBody3D, SoftBody3D | ray vehicle; no cloth in Rapier |
| breaking | Geometry Collection | cut beforehand | cut beforehand | ConvexObjectBreaker |

(General knowledge, not tried. More names and versions: [engines.md](engines.md).)

Numbers here are for play. They are invented or typical of games, and say nothing about real weapons or vehicles.
