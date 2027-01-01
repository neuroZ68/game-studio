# 3D models

**Matching a real subject?** Follow [historical models](history.md) for every build and revision, including a standalone part. Before geometry dispatch several independent reference agents with complementary assignments. Compare actual exports interactively to photographs at matched angles and scale from the grey pass onward. Include the viewer, whole views and detail crops in delivery. The static outline check and blind ranking below answer different questions.

For props, vehicles, creatures and places made with Blender and scripts. Tool: `tools/model.py` (runs Blender unseen, opens the finished file again, takes pictures, counts faults). Ready parts: `kits/model/parts.py`; to look at models in a browser or load them in an engine of your own: `kits/model/viewer.html`, `glb.js`, `pack_viewer.py`.

**Where the list below comes from:** judges who looked, blind and in the engine, at some fifteen models by fresh agents, made with and without this page. You can make models without it; what it offers are the faults that makers overlooked and buyers saw at once. The bar is the best model you know of this kind, not ours. Results: [record.md](record.md). Lines marked [R] are reports by others, not tried here.

## What buyers saw first, and the makers had overlooked

| Seen in | Fault | Before you deliver |
|---|---|---|
| scooter | a bar under the cloth, an inner wall behind the paint: two skins nearly parallel cut each other, dark slits and lines | leave 1 cm, or delete the hidden one; `check` finds the places |
| scooters | a hole in the floor behind the pedals, a pure black void under the front, a cab too dark to see into | look from where the player will sit, and from below; light colours inside |
| fox | the blink: closed lids a flat orange disc. "Would be reported as a bug on day one" | picture of every state of the face, closed eyes included; lids get fur, a lash line, a shadow |
| foxes | tufts and flaps that end in square cut edges; cheeks like a mask from the side | the profile and the three-quarter view from close by, not only the front |
| foxes | walk 0.45, run 1.5 to 2 m/s: far too slow for a player's figure | decide the speed of the game first, then stride and time. A small animal: walk about 1, run 4 to 6 |
| place | the same coarse grain on stone, plaster, table and awning: "everything looks like sandpaper" | every material its own size and strength of grain; cloth and painted wood nearly none |
| places | plaster with the same damage on three houses; joints that wobble as if melted; washing like boards | shift and turn repeats, straight things straight, cloth with folds |
| place | a bright shop at eye height whose inside is a flat picture with a person without a face | the brightest spot gets the most work, or a curtain |
| places | 560 to 620 draw calls and 320 MB of pictures for one corner | see "ready for the game" |
| place | half the leaves black, the stone glittering: seen only in the engine, never in Blender | open it in the real engine once at half-time, not at the end |
| smiths | people: faces like puppets, a dark bar of shadow between the eyes, hair like sausages, an apron like a board, a free hand in empty air | the head decides, so give it the time it needs, close up, in the light of the game: a brow that throws no bar across both eyes, a jaw without dark shading (it reads as a beard), thinner lips, hair in large locks and not in even ribs. Give both hands something to do, and let the blow land where the thing being struck would be |
| tanks | sacks like boulders, bedrolls like tree trunks, spare links like planks; everything one brown | each thing on it recognisable by outline alone, and its own colour against the vehicle |
| scooters, tank | the big sides smooth like painted plastic (173 pixels on a metre; two metres away needs about 500), while small things got the care | the largest surface gets its own set of pictures and a history: worn edges, a repaired spot in another shade, streaks below bolts and hinges, lettering, a dent in the shape itself. The van made with this line won 2 of 2, "better than most indie vehicles" |
| hut | all wood with the same hard black streaks: walls, floor and furniture melt together and tire the eye | calm wood; three kinds of it that differ in brightness |
| hut | dark shards behind the window, a stove that lights the floor and shows no fire | what a lamp or window promises must be there to see |

What won: a cab one wants to sit in; a tank with a name, a goose and a pennant, so that one knows whose it is; a laid table that tells at once that somebody is waiting; steps, a terrace, a second level instead of a square with houses round it; materials that differ from each other; small things that tell who lives there; a figure with clothes, a bag, a story; a gallop in which back, tail and scarf follow.

## An order that worked

1. **Describe the thing, not the technique**, in the words of somebody who knows it: a mechanic, a mason, a botanist, a camera operator. "Limestone piers with chipped joints, moss only on ledges that face up" brings more than "use a normal map" [R, several]. Then six to twelve lines one can answer with yes or no, with numbers in them ("never a solid shell"; "bristles 0.2 of the leg's thickness").
2. **Numbers before shapes.** A list of the parts: place, size, what each one touches; proportions as shares of the length. Measure parallel views against known scale. For perspective images fit a camera to multiple landmarks and report uncertainty. A wrong number costs one line now and a rebuild later.
3. **Grey, from four sides and at game size**, until the shape is right; only then materials. Later compare the same views before and after each round, and keep the last good state: rounds also make things worse.
4. Large forms, then what sits on them, then what happened to them. Leave quiet areas.
5. **Judge only the exported file.** Every maker named looking at the finished file, or at the engine, among the things that helped most: a hole in the wall, trim inside out, limbs through the coat were invisible before. One script that takes the same twenty pictures in fifteen seconds pays from the second round on; for moving figures close-ups *in the pose*.
6. **Hunt for what looks computed**, as a round of its own: things that float, repeat, have perfect edges, one roughness, the wrong size; light that never touches a second surface. Order by how much it hurts, repair the worst five, same views again.
7. **A stranger** gets pictures and the list from step 1: at most five faults, worst first, each with a number. After three rounds without a clear step rebuild the part or change the idea.

If the user is there: show them the grey one early, once, and close-ups before the end. "The stone still feels fake" is a good order; they need no technical words.

## Which way for which thing

| | |
|---|---|
| anything that you shape by your own hand so that it holds beside a photograph | do that; the rows below are ways round |
| could be measured with a ruler | code, part by part; a car cab as one surface (`loft`), so that windows and seals fit |
| the same in many forms: houses, trees, crates | a function with parameters and a seed; a kit in fixed steps (1 m, 3 m) |
| soft: animals, stylised figures, cushions | formulas that melt into each other (`Flesh`). Take colour, direction of the fur and weights from the same formulas, painted for each pixel: no seams, clean borders. For a figure seen from close by: shape it at 1 to 3 mm of detail, then carry colour, shade and normals over to the light mesh |
| realistic people, a likeness | compare once: your own hand, a free generator ([people.md](people.md)), a scan ([realism.md](realism.md)); generators won in December 2026. Services turn pictures into models [R]: they cost money, some licences exclude whole countries, and what comes back is one fused lump: feet to 0, merge points, normals, split into parts, reduce, bake, then bones. Front, side and back view in their own slots, empty hands |

## People

Judges look at the face, then at hair and hems, and at nothing else for long. What the best stylised ones had: one drawn idea (cap too big, one sock down, spectacles forgotten on the cap); face, hair and beard as smooth forms of their own with grooves, not many small locks; visible weave, seams, patches, buttons; eyes that close cleanly; pictures from 60 cm after every build. A ready body bent by numbers lost to figures that were shaped freely around one idea. Look twice at: the neck (no funnel), the fingers, a walk with drive.

**Realistic people, or many people: [people.md](people.md)** (your own hand first, ready generators, clothes, talking faces). What follows here is for stylised heroes. Portraits and cutscenes: [realism.md](realism.md).

## What gets lost on the way into the game

| Trap | What to do |
|---|---|
| **Materials made of nodes do not survive.** The exporter takes plain values and pictures and says nothing: a worn thing arrives in one flat colour | `bake()`; for walls and ground `tiles()` + `lay()` |
| a script fails and Blender reports success | `--python-exit-code 1` (`model.py run` does it) |
| pictures arrive empty | save a baked picture before you set its colour space |
| colours of a neighbour at the edges | pieces in the picture further apart than twice the bleeding |
| only one movement arrives | each on its own NLA track (`loop()` does it); the file does not say that it repeats, the engine must be told |
| wheels, doors, lids turn round a wrong point | own object, origin on the axis (`pivot()`), a name that says it |
| FBX with bones: "Apply Transform" | Blender's manual: "known to be broken with armatures". Off. Prefer glb |
| where does the player start, where hangs the lamp | named empty points (`marker()`); engines keep them |
| **a room with lamps is pure white in Godot** | Blender writes candela (54 for each watt), Godot takes the number as its own energy: about 2,146 times too bright. Divide `light_energy` by 2146 after loading and set the attenuation to 2: then it looks as in Blender (tried with one room) |

**Ready for the game** (for a middling PC of 2026; the engine's own profiler knows better, and an engine that thins meshes by itself, such as Unreal with Nanite, makes the number of triangles nearly irrelevant where that works): one material for a prop, five to ten for a place; pieces that repeat share one mesh; pictures of 2048 for a hero, 1024 or less for the rest (one 4096 set is 260 MB on the card uncompressed); `unseen()` removes triangles nobody can see (one maker won 2,800 of 25,000 for rounder lamps, another came from 150,000 to 89,000); `shade()` puts dark corners into the points and costs no picture; a tenth of the triangles for crowds and distance.

## Movement

- Skeleton first: where are elbow, wrist, knee, heel? Foxes and dogs walk on their toes, the "backward knee" is the heel, and at rest the hind legs are nearly straight (one judge: "it seems to sneak").
- Legs by goal points: `step()` lets the standing foot go back evenly, `reach()` bends the leg, `check` says which speed the game must use so that nothing slides.
- Hips up and down twice in a walk; the body turns against the legs; the head stays calm; tail, ears, scarf come later. Walk of an animal: back left, front left, back right, front right, a quarter apart. Gallop: back pair, front pair, all in the air, and the back bends.
- An idle breathes, shifts its weight, blinks. Hands: fingers close before the lift, the wrist gives under the load [R].
- Weights: hard parts 100 % on one bone; what is worn never follows an arm bone; never smooth across two parts; at most four bones for a point (many engines take eight by now: ask yours). For people, lay your movement beside a recorded one, unlabelled, and keep the better [R: recorded ones usually won].

## Places

Choose where the player stands before you polish a surface: eye height 1.6 m, something dark and near, the subject in the middle, a second surface that catches the light [R]. A second level and a way that leads somewhere before more houses. Then ten small things: who lives here, what did they do an hour ago, what was repaired? Check from the spots where a player will stand, against the light too, and where one sees the edge of the world.

## Blender in the background or with a window

In the background every step is a file that can be repeated, and nothing is in the user's way. A connection into an open Blender (an MCP server; Blender's makers have an official one) is good when the user wants to watch or for looking into an existing scene. It runs any code without a guard: work on copies, and while it listens, any program on the computer can use it. Two such add-ons fight for the same port. Several makers on one scene: agree on sizes, names of materials and turning points first, then one owner for each file.

`check` counts; it does not see. Leaves and stacked fruit raise false alarms, and a clean list says nothing about beauty.
