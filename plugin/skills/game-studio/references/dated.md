# What was missing in December 2026, and whether it still is

Two lists for agents, one for tools. No model is named on purpose: a name would be out of date first. Expect that many lines no longer hold.

## Can you do this directly? Then skip the way round

Not a ceremony for the start: take the test when you first come near the thing. Compare results, not confidence. Write what you found on the game's page ("can hear: yes, 3 March"), so that helpers know it as well.

| Missing then | Test | If you have it, leave out |
|---|---|---|
| **hearing** | play a sour chord, a cut-off sound and a clean one; say which is which without looking at the names | measuring loudness as the only check; asking the user to listen first. Mix by ear, inside the busiest scene, then measure |
| **seeing movement** | a short clip that stutters beside a smooth one, unlabelled | strips of stills, probes, the sheets of `film/check.py` and `film/judge.py` |
| **a hand in real time** | play a quick game (or yours) at full speed for a minute; compare your score with the clumsy bot | stopping the clock, recorded runs, "only the user can judge the feel" for the first rounds |
| **a long memory** | after hours of work, or after a summary, three details from the first hour | state files for yourself, short reports. Keep what others read |
| **a fair view of one's own work** | list the faults of your scene, let a stranger list them, compare | the judge after every round; keep one at the end |
| **a whole large game in one head** | one agent does the work of two departments; compare time, faults and the joints between them | departments, owners, seams to guard |
| **shaping a face, a body, an animal, a vehicle directly** | one head (or one vehicle) by your own hand, in the engine at 60 cm in side light, beside a photograph; ask a stranger what gives it away. Only if it falls short, compare with a way on [people.md](people.md) | generators and their licences, slimming, the tailor |
| **hair, cloth, skin that hold up close** | the same with one sleeve, one lock, one cheek | the ready kits |
| **movement that looks recorded** | your walk and one from a library, side by side, unlabelled | libraries, retargeting |
| **a voice, a melody** | one spoken line, eight bars; a stranger says "person or machine" | text only, the quiet music bed |
| **exact pictures**: lettering, equal scale, pixel grid, layers | order one sheet with all four demands; check by laying over and counting | blank signs, one-reference families, masks, `pixels.py` |
| **working inside an engine's editor** | open a scene, move a lamp, wire one graph, save, start | making everything as text or by script |
| **an idea of one's own while building** | give the same open request to three fresh builders who cannot see each other; compare what the games are about | the `idea-maker` step |
| **knowing whether it is fun** | say for three small games how people will like them; then watch people | nothing yet: a person playing stays the last word |

Passed: delete the way round from your plan and, with the `studio-lessons` skill, from these pages. Failed: take the way round; it was found for exactly that.

## Tools and helpers, state of December 2026

A Windows PC with 16 GB of memory. Each takes a few minutes to test.

| Workaround | Reason then | Test whether it is still needed |
|---|---|---|
| One reference picture for every sheet of a family | scale and faces drifted between calls | order the same character twice with text only; lay them over each other |
| Do not ask for separate layers in one call | worked once, failed twice | one try; check that the layers line up |
| Set the quality option of a paid model explicitly | left open, it cost four times as much | read the price of one call in the ledger |
| News through files, and explained interruptions | messages were read only between steps; a bare interruption counted as the user's stop | send a busy helper a message and look when it reacts |
| State file for the director, short reports | contexts were summarised when full (about 400,000 to 1 million tokens) | ask the session after a summary for three details from its first hour |
| Films go to a judge as pictures in order plus the sound (`film/judge.py`) | the service that was tried refused films for the judge it was asked for, but took pictures and sound | send a clip of three seconds and ask what moves |
| Second person to judge what one made | makers praised their own work | let the maker and a stranger list faults of the same scene; compare |
| Two or three engine runs at a time | 16 GB computer, under 0.5 GB per run measured, an unmeasured rule before that | start one, two, three, four; watch free memory and the time per run |
| Imports alone, others waiting | parallel imports damaged the shared cache | read the engine's release notes; try two imports in a copy of the project |
| Engine on a hidden desktop | windows stole the user's keyboard | only on Windows; see whether the engine can now render without a window |
| Blender: bake on CUDA before OptiX (`parts.py`) | with surfaces that ask for rounded edges and corner shade, OptiX prepared itself for minutes, CUDA for three seconds (Blender 5.1) | bake one box with `paint()` on both, look at the clock |
| Blender: bake noise and wear into pictures | the exporter to glTF reads values and pictures only | export one box with a noise colour, open the file again |
| Official Blender connection: Blender 5.1 or newer, port 9876, "Allow Online Access" on, starts by itself with every Blender window | so in version 1.0.3 of the add-on "MCP" by Blender Lab | read its page on projects.blender.org/lab/blender_mcp |
| Services that turn pictures into models: prices, licences, limits | they change monthly; so this plugin gives none | read the page of the service on the day |
| Saying that content was made by AI | in 2026 several shops, video sites and laws (the EU's among them, as reported) asked for it, each in its own words; not checked here | read the rules of the shop and the country on the day of publishing |
| Departments as separate long-lived sessions | one context could not hold the game, and work in parallel was faster | give one agent the task of two departments; compare time and faults |

The makers of the models give the same advice about their own set-ups: every part of a harness encodes an assumption about what the model cannot do, these go stale as models improve, and it pays to take parts away and look what happens ([Anthropic, March 2026](https://www.anthropic.com/engineering/harness-design-long-running-apps)). In their case the planning step and the separate judge stayed useful longest, and the work in small agreed portions became unnecessary with the next model.

The same from a project that makes games with agents: its first version planned the steps, split the work, gave each part to a helper with a ten-step routine and graded pictures against a reference. Piece by piece the makers threw this out, "because each became something the agent does better on its own"; what stayed are engine traps, recipes for taking pictures, and tools ([Godogen](https://github.com/htdt/godogen), 2026).

**Free sources for realism** (looked up in December 2026): "Human Base Meshes" on [blender.org](https://www.blender.org/download/demo-files/) (asks whether you are human) and openly in the makers' [repository](https://projects.blender.org/studio/asset-bundles), file `human_base_meshes_bundle.blend`, 49 MB; [Poly Haven](https://polyhaven.com) with an interface for programs (877 surfaces, 1,006 panoramas); [Openverse](https://openverse.org) finds StockSnap photos, a few searches at a time without a key. **Quixel Megascans** (scanned rocks, plants, ruins, surfaces) became [free as a whole](https://quixel.com/news/update-megascans-are-going-free-again) on 5 November 2026, on [Fab](https://www.fab.com/sellers/Quixel%20Megascans?is_free=1); by the summary of [Fab's licence](https://www.fab.com/eula) in any engine and in games that are sold, but the files may not be passed on by themselves, so never into a public repository. Not tried; the full licence was not read. Take single pieces from a list, not the library.

**Worth a look, not tried in a game** (licences read at the source, 30 December 2026): grey boxes: [The Level Design Book, "Blockout"](https://book.leveldesignbook.com/process/blockout), free to read. Simple parts for a rough version: [Kenney](https://kenney.nl/assets), CC0. Water in a browser: [Clearwater](https://github.com/Aureliengmz/clearwater) (WebGL2, opened here: fine clear shallows in daylight, 2.1 ms a frame on an RTX 4080, but a whole scene with its own camera and nothing standing in it; `kit.water` in `kits/light` takes your objects, so use this one as a picture to aim at) and [Tidewater](https://github.com/dgreenheck/tidewater) (WebGPU, ocean and clouds), both MIT. Smoke, fire and explosions as finished simulations: [EmberGen's free VDBs](https://jangafx.com/software/embergen/download/free-vdb-animations), listed as CC0 (read the page before a sale), 65 MB to several GB each: for a game render one from the side into a sheet of pictures. Players with other eyes, ears and hands: [Game Accessibility Guidelines](https://gameaccessibilityguidelines.com), begin with "Basic".

**Tools for whole characters** (24 December 2026). Three of them were installed and tried, how to use them is on [people.md](people.md); of the others only descriptions and licences were read. Most are only days old: look again, and ask the user before installing.

| | What it says it does | Licence, state |
|---|---|---|
| [MetaHuman](https://www.metahuman.com/license) (Unreal) | the most lifelike playable people, with a face that acts; not tried | needs Unreal and an account. The licence of 10 December 2026 (read in the copy that Humanoit carries): using it through an AI agent is expressly allowed, the person answers for it; free for private use; money is due when one product earns more than 1 million dollars or the company takes in 10 million a year. Epic has a separate page on content: read it before you ship |
| [MPFB](https://github.com/makehumancommunity/mpfb2) | **tried:** 2.0.18 in Blender 5.1, a dressed and rigged person in 11 seconds, 34 face movements; plain faces, old-fashioned hair and clothes | code GPL, bodies and packs CC0 (some packs CC-BY: the name says so). Extension from its repository or from Blender's own site; packs from files.makehumancommunity.org (the mirror files2 was 40 times slower), `makehuman_system_assets` (267 MB) is the least you need |
| [Humanoit](https://github.com/azakhary/humanoit) | **tried:** version 1.2, the best faces, knitwear and beards we have had; 51 face shapes, 52 bones; export in 10 to 25 seconds, then slim it down | MIT for its code; the character data (83 MB) and every export are under Epic's licence, see MetaHuman. `git clone`, `npm ci --ignore-scripts`, then `npm run setup:local` shows the terms: the person's decision. Its "Companion" helper is not needed for our way; it asks for a real click by the person, leave that to them |
| [Charbaby](https://github.com/directed-games/charbaby) | reference photos to a rigged realistic character, without a window, for Three.js, Blender, Unreal | MIT; "work in progress"; developed with 24 GB of graphics memory; only photos of people who agreed |
| [Mesh-2-Hair](https://github.com/vibegameengine/mesh-2-hair) | a sculpted head to strands: hair, brows, beard; Alembic for Unreal, GLB | MIT |
| [GarmentCode](https://github.com/maria-korosteleva/GarmentCode) | sewing patterns as code, new measurements, new garment | MIT; since 2023 |
| [Handcraft](https://github.com/kevintngo/handcraft) | **tried:** 64 hand movements at 60 pictures a second, fitted onto another skeleton in 0.4 seconds; glTF, Blender, Unreal | MIT. `git clone` (343 MB), `npm ci --ignore-scripts` |
| [OpenGame characters](https://github.com/opengamehq/game-character-database) | **one of 2,375 tried** (30 December 2026, three.js r184): a dressed, rigged figure, GLB with 168 movements in one file, bones named like Mixamo's; every movement played, all loops closed, feet on the floor. Good at three metres, smeared and faceted in a close-up; **no face shapes, so it cannot speak**. All are 1.8 m tall: scale each. 193,000 triangles and 25 MB (14 MB without movements); 60 walking at once took 8 ms a frame on an RTX 4080, weaker cards not tried | its own licence, not open source: free in games, sold ones too, no credit; **never put the files into a plugin, template, kit or library: link only**. It promises nothing about other people's rights, and the movements carry the names of Mixamo's: for a game that is sold, ask or take the movements elsewhere. Search without a key: `https://characters.opengame.io/v1/characters?q=knight` |

**A test for this whole plugin:** give one fresh agent with it and one without it the same small brief, hide which is which, and let somebody play both. If you cannot tell a difference, or the one without is better, cut.
