# Cutscenes: from the thought to the film

For every engine, live or rendered, two people talking or a ship going down. Pictures as such: [light.md](light.md), [realism.md](realism.md). People: [people.md](people.md). Plot and dialogue: [stories-and-puzzles.md](stories-and-puzzles.md).

**What a stranger said about a film whose faces had taken days:** level "test", story 3 of 10, place 1. The two people stood on an empty floor, he said "stay low" and strolled off upright, and their eyes did not meet. Nobody mentioned the pores. A cutscene is judged as a scene: *where are we, who wants what, what changes, what now?*

**This page is older than you.** It holds what helped in December 2026, not how far one can go. If you see a scene in your head and can put it on the screen, film it, watch it with sound, and come back here only for what a stranger faults. Numbers below are places to start from; rules of cutting are there to be broken by somebody who knows why.

## Do you need one?

A cutscene takes the game out of the player's hands. It has to give something back: a face, a turn, a place seen as it cannot be seen while playing, a goal. If the player could do it, let them. If one line over the running game says it, use the line. As long as it holds, no longer; skippable always, and whoever skips still knows what to do next.

## An order that works

1. **The change, in one sentence.** Before: he wants to leave. After: they stay. If nothing is different at the end, there is no scene yet. Then what the player knows, wants and fears after it. **Two studios filmed the same request; three judges out of three took the plainer staged film, for its story.** What decided it, in their words:
   - *A bond with a reason one can name.* He came back because he had promised to find her brother. In the other film he "broke an order for her": thinner, though it had the better faces and the only real action.
   - *The turn is about them.* She finds the brother's name in the register of a dead line, and under it their own two, the ink still wet. The other find was about "six trains" of strangers.
   - *One sees it.* The page itself tells it, in a picture that needs no line. A sentence such as "Mine is the seventh. They're all still on it" has to be worked out, and the scene has gone on by then. Read every line aloud once to somebody: understood at first hearing?
   - *Somebody with a name at the other end.* Two openings of a flight game, the same plane, storm and silent radio station: the one won in which the station was a person at a lit window, who falls silent in mid-sentence and then sends up a flare. "She's alive" beat a dark, nameless hut.
   - *They decide something together, and it costs.* "We can still walk away." "Daniel got on." "Then so do we."
2. **Three plans, not one** (or one, if a stranger retells it at once). This is where films are won: teams that measured it found that two films from one request differ more than any setting can change, and that the difference was made in the first plan. So write three `scene.json` that differ in idea, not in lens (who we are with, what we see first, what is held back), and let somebody choose who made none of them. An hour of planning costs less than a night of light on the wrong shot.
3. **Look at the plan while it is made of boxes.** `python kits/film/plan.py a.json b.json c.json --out plan` draws every shot through its lens, the floor from above and every cut as a pair, and asks about cuts that jump, a camera that changes sides, eyes that miss each other, lines nobody can say in that time, pictures that stand still. `web/animatic.html` plays it. Give `READ.md` with the sheets to a reader who does not know the story: what they retell is your film. If they retell another one, mend the plan. What only a face, a light or a sound can tell does not show in boxes: keep it, and ask again after step 4.
4. **The whole film, rough, in the engine**: final people, simple place, real movements, first sound. Watch it once from start to end without stopping. Now cut: try each shot without its first and last second, and keep what is better.
5. **The hardest thing more than once.** Whatever would spoil the film if it failed (a hand that takes a letter, the face that understands, water): build it two or three times in different ways, choose blind. Of everything that was measured in the project named below, this showed its worth most clearly. If your first one holds in front of a stranger, go on.
6. **Place, light, small life, sound.** Then `check.py`, a judge who sees it for the first time, mend the worst, once more.

| In `kits/film/` | |
|---|---|
| `FORMAT.md`, `example.json`, `example_hard.json` | the scene as data: shots, lens, camera path, who stands where, looks at whom, says what; also things that move, slow motion, flashback, somebody's own eyes |
| `plan.py` | draws and questions one plan or several; blind copies for a choice. `--place nell.eyes close 35`, `over:tom`, `nell+tom medium`: says where the camera has to stand to see that |
| `web/animatic.html` | plays a plan in the browser, on a phone too; `web/animatic.py scene.json out.html` makes one page to send to the person whose game it is |
| `godot/cutscene.gd`, `web/cutscene.js` | play the scene in the game: camera, focus, a hand that holds it, eyes and heads that turn to each other, face shapes, subtitles, skip, back to the game's camera. They tell the game about every shot, line and event (light, sound, props are yours), and each part can be replaced. Same camera in both, to a thousandth of a millimetre |
| `check.py` | the finished film, frame by frame |
| `match.py` | your picture beside photographs of the real thing, in numbers: how dark, how blue the shadow, how much fine detail; what lies outside all of them, the largest first |
| `judge.py` | a first look by somebody else: a model that watches films gets the film, any other gets pictures in order and the sound; `--sheets` gives you the pictures for a helper of your own |

Unity: Timeline with Cinemachine; Unreal: Sequencer with a Cine Camera: read `scene.json` into them (axes: FORMAT.md), or build there and use the checks alone.

## When the player has to choose at the end

A choice is hard when **both answers cost somebody we have met**. "My little brother is eating bark" against "My daughter lives in the last green valley", and "Promise me it won't spread." "I can't.": called the harder one, also by a judge who preferred the other film. In the other one she risked her family and he only an old regret: three readers of three would have given in at once. Ask two strangers what they would choose and why; if all choose the same, the weaker side needs a face, a name, a price of its own. Take away the way round ("why not half of it?", "why not both?") inside the scene. The last picture shows both, the answers say in a few words what they do, not what is right, and each gets its own consequence, however short.

## What a shot can give

Habits that helped, each with many good films that did otherwise.

- **What is it about, in five words?** What does it add that the others do not? No answer: it goes. A line over the face of whoever *hears* it is often the better shot.
- **One subject, found at once** on a picture 240 pixels wide. It helps when it is the brightest, sharpest or most colourful thing, what supports it stays at half that, and the rest is calm; a third of the frame may be nearly empty. (Blind votes: 34 to 8 for the sparser of two versions, though the fuller one had the finer detail.)
- **Depth**: often something near the lens at one edge, the subject, a background that says where we are. A silhouette or a bare wall can be stronger.
- **Height and lens for a reason.** Low gives weight, high shows the ground, long presses together, wide and near makes deep. 50 mm at eye level is a choice too, if it was one.
- **A camera move reveals, follows or arrives.** A quiet move starts near 20 to 60 cm in five seconds for a wide shot, 10 to 30 for a medium one, centimetres for a close one; a crane, a chase, a flight goes as far as it tells something. Even speed reads as cut out of a longer movement; coming to rest reads as arriving. A camera that stands still is a choice as well.
- **A hand is never still, and it does not shake in sines.** Slow irregular drift with a small fast part that comes and goes; sizes as shares of the picture, so that a long lens does not tremble more (`hand` in the format does it).
- **First and last frame are pictures too**: the cut sits on them.

## Cuts

30 degrees or a clearly other size, or it jumps. Stay on one side of the line between two people. Leave on movement, on a look, or when the eye has read the picture, not when the animation ends. After a look comes what is seen. Change size and length: three close pictures in a row weaken the third. Let a voice run across the cut (`over`): the reaction begins before the sentence ends. Hold back the strongest picture; the last one may stand. A new place needs its way or its pause: a jump outside while the sentence still ran, and a person who crossed the lens a moment later, made the climax "hard to read". **The big moment is the shot to build more than once**: in both films it was the weakest built (a bare tunnel wall, a lever nobody understood).

## People who act

- **Eyes first.** Somebody who thinks looks at something: the thing, the other, away. `look` in the cast keys; eyes, then head, then shoulders. A look that arrives late or slips away says more than the line. Blink on turns of thought, not by the clock.
- **The body says the same as the words, or the opposite on purpose.** "Quick" with hanging arms is a fault everybody sees. Give everyone something to do with their hands that belongs to the scene: a strap, a wet sleeve, a lamp, the thing it is about.
- **Lips that say the line.** Your own performance, one take over the whole scene, if you can give one. Otherwise `plan.py scene.json --lines mara` writes the order for `kits/people/moves.py`, which makes one movement per line, with stress and gestures; the players play them by themselves. A general "talk" under every line was noticed by its own maker and by the judges.
- Before a line: a breath, a movement of the eyes. After it: the one who heard it needs half a second to a second to understand.
- **Two close-ups are a conversation when the eyes fit together**: each a little past the lens, she to one side, he to the other, the same height, the other one's shoulder or hand in the picture now and then. Faces straight to the camera, by turns, were called "two separate character performances" in three of six films.
- Objects that change hands: the moment to look at one picture at a time. Fingers through a glass, a thing that floats above the palm or lands with its label to the lens were seen at once.
- Distance is feeling: where they stand, who steps closer, who turns away. Plan it on the floor as well as in the face.
- Clothes and light are part of the acting: a wet T-shirt under a hard lamp turned a good figure into "a balloon, glossy plastic" (three judges); the same man in a dull jacket was not mentioned. Thick coats need shoulders, or the head sits on a sack; a sleeve must reach the hand, and hands need the colour of the face. Look at skin and cloth under the light of *this* scene, and at which wetness it stops being skin.
- Feet that slide, hands that go through things, two people breathing in step: look at contact in close-up and mend it; frame it out if a stranger still sees it.
- Try the difficult thing openly first: the hand that takes the letter, the embrace, tears. Only if it fails in front of a stranger, let the frame help: hands behind a table, the turn during the cut, the embrace from behind, the reaction instead of the action.

## The place lives

What gives a set away, most often named first: everything equally sharp; everything tidy, in rows, at right angles; the frame filled evenly; soft things stiff; wet ground that shines evenly; paint instead of wear; two matched colours; nothing moves, or all at one speed. So: groups and gaps; things that lean, sag, were mended, left behind; dirt where hands, feet and water go; contact at every foot; for example one thing in a colour that does not belong. **Movement at three speeds**: something large and slow, something steady, something small and quick, at different depths, and none of it louder than the subject. Rain, steam, breath and insects need light from behind to be seen at all. Light comes from something that is there: a window, a lamp, a sky; lamps of different age and colour.

## Sound carries half

Everything heard has a cause, begins at its frame (20 ms late is felt), sits on its side, and falls silent with its cause; no loop that can be recognised, no two hits alike. A room tone or weather that runs across all cuts glues the scene together. Near things have highs, far ones do not. Leave a hole before the line that matters. If you can act voices or write music, do; give them their places in `events` and `sound`. Without voices, a murmur made in code that almost sounds like speech was heard as broken speech: rather tones, clicks, breath. The `events` of the scene file carry time, side and strength for exactly this; `sound/sound_kit.js` has the parts.

Subtitles: at most two lines, about 15 to 17 letters a second, not across a cut unless the voice does, away from the mouth. No repeated flashing (it can cause seizures); a single flash or a sudden loud moment where it is meant.

## When it should look filmed

Six films of ours of 45 seconds with faces, made from memory, were called "not even close" by the person they were for, beside films others had made with the same means. What those others did, and what changed our next picture more than anything before it:

- **One place, one take, ten seconds.** All the work goes into what one lens sees. A thing for every ten centimetres near the camera; several builders, one for each part of the frame, on shared numbers (camera path, light, who stands where) and a block model that already works as boxes.
- **No faces at first.** Hands in gloves, things, weather, machines, somebody from behind. A first-person view puts the viewer there without showing anybody.
- **Real material:** photographed surfaces and skies (Poly Haven, ambientCG: CC0), scans, the heights of real mountains (USGS and other national surveys). Ask the person before each download: what, from where, how large. Keep a list of sources and licences.
- **Reference photos for every part, and numbers instead of memory:** `match.py`. Its first sentence about our mountains was that the shadows were far too yellow and that more than half of the fine detail was missing; nobody had seen the first by eye.
- **Light before detail:** one source with a reason (low sun from the side, one lamp), cool shadows, darks that are really dark. Then a change of light in the middle of the shot: it tells more than a cut.
- **Path tracing, motion blur, a real aperture.** On a good home card about 20 to 30 seconds a picture at 1920 across; estimate it, tell the person, render into single pictures so that a stop costs nothing.
- **Before the long render:** a few large stills for the person to choose from, and the whole take small and rough (640 across, a few samples: a quarter of an hour instead of a night). Ours was fine in eight large stills and had a black hole in the rock for ten pictures that nobody had seen. Positions of hands, feet and camera compared from picture to picture by numbers.
- **Have the rough take retold.** Somebody who knows nothing says what happened, before the long render. We looked at ours for movement only. The finished flight was then called "big production", light and place 9 of 10, and story 5: a hand goes to the instruments, but nobody could tell why; a red light stands in the pass, but is it a signal, a fire, a crash? Show the reason before the hand arrives (the needle drops), let the thing answer while the hand leaves, give a light its source and its spot on the ground, and let sound or movement react in the moment it is first seen.
- **A stranger with photographs, before the last round and not after it.** Eight stills, no word about the plan, reference photos beside them: at first sight photo or render and why; the worst faults with place, number and what should be there instead; and what must **not** be touched. Then each builder gets only the points of their own part. This order gave us more than any new detail.
- **How much would it really be?** Most of what looked wrong was a wrong share, not a missing thing: a flare that dyed a mountain in daylight, a propeller disc that hid a third of the view where two blades cover a twentieth, sunlit snow at grey. Work the share out, or measure it on a photo.
- **Scans are shells.** One that stands out of the ground shows its hollow back: `backs.py` follows the camera and names it.
- **Sound from the same numbers as the picture:** the engine turns as fast as the propeller, the needle moves with the Morse signs, the rock throws the noise back while it is near. Nothing has to be placed by hand, and it stays right when the picture changes. Listen on small speakers too: there, deep tones are silence.
- **A start for it:** `kits/film/shot/`. `shot.py` puts the parts of several builders together on one file of shared numbers (`base.py`), shows boxes for whatever is not built yet or breaks, renders stills or the film and goes on where it stopped; `backs.py`; `flicker.py` finds missing pictures, jumps in brightness and single flashes; `finish.py` adds glow and grain; `film.py` makes the mp4. `example/` is a cup on a table whose lamp goes out: a few minutes to run, meant to be replaced.
- **Everything that is held stays held, everything that stands stays put:** movement as a function of time in one file that all builders read.

## Live or rendered

**The last picture is the first one of the game.** Whoever takes over sees where to go, in the picture and not in a caption: a red light in the gap, a door that stands open. And the danger is still there, unless the scene has ended it: a storm that has turned into a golden evening by the time the player may steer takes the reason away. Weather, light and time of day belong on one list that every shot is checked against; a bright sky after a black blizzard was the worst fault named in both films.

**Live** (default): the player's clothes and weather are right, nothing to download, it can end in the hand of the player without a cut. Since the camera is yours, each shot may spend more than play can: shadow size, hair, lights for the face alone, a set that is only built where the lens looks. The hardest moment of a live scene is its first picture: load, warm up shaders and textures behind black. Motion blur at half a frame when recorded. **Rendered**: when the scene gains by it, and for trailers; every shot from one file, frames as pictures, so that a stop costs nothing; the grain, lens and colour of the engine on top, or the player sees the seam.

A finish that won blind on every shot of one film in the project below (try it on yours): a little grain, a red-orange glow round the brightest lights, motion blur of half a frame. What lost: softness to hide things, an open aperture that makes the place disappear, haze everywhere.

## Looking at it

Can you watch and hear a film yourself? Then do that first, from start to end; the checks only save you the counting.

1. `python kits/film/check.py film.avi --scene scene.json`: cuts off their place, flashes, doubled frames, jumps, standstill, shots that differ in brightness, sound that starts late.
2. Somebody who does not know the plan, with the questions of `judge.py`: retell it first, then the faults with their times. A judge who is told the story sees the story.
3. Two versions: side by side, twice, sides swapped, and once with the same film on both sides: whoever finds a winner there is guessing. One film against one film says little about the method behind them.
4. Then the person whose game it is, with sound, on their screen.

Much of the order, the numbers on votes and the list of what gives a set away come from the open notes of **nanolize / nano-code2video** (NVIDIA, Apache-2.0, github.com/NVlabs/nanolize): films built as Blender scenes by hundreds of agents, with a cluster behind them. Its craft cards (`nano-code2video/harness/kit/cards`) are worth reading for a rendered film; its tools need Linux, Slurm and Blender. The tools here are our own.
