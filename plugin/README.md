# Game Studio

A plugin for Claude that hands on what one AI game studio learned: how to make a good game together with a person who may not be a programmer, alone or with many agents, in any genre and any engine.

It is not a set of rules, and not a pile of features. It starts with a choice: which two or three things will carry *this* game, given its goal, size and budget, and what it will not have.

**It is made to be outgrown.** Models get better every few months. So the plugin tells the model at the very beginning that nothing in it is a ceiling: try the direct way first, compare, keep the better result, and drop what is no longer needed. What was missing in December 2026 stands in one list with a quick test for each, old results in a separate record. What stays firm is only what does not depend on the model: your money, your computer, your consent, the safety of players, and that somebody looks at the running game.

## What is in it

- **Choosing** (`game-focus`): a few questions, a table by kind of game, a way to measure how much fits instead of guessing; every wish of the user gets an open answer: fully, in a small honest form, or not now and why
- **One page before building** (`brief.md`): your own words, kept as you typed them; one round of questions with a recommended answer to each, for 70 kinds of game, so that "you pick" is a full answer; the first minute, the first trouble, what is guessed
- **Changing a game you have played** (`change-game`): what you love is written down and protected, "too easy" gets a new rule and not only bigger numbers, every accepted change is a point you can go back to; also cutting, finishing, and games you bring along
- **Questions for the moments that decide a game**, each with what happened when nobody asked it
- **Pages** about kinds of games, strategy games, stories and puzzles, 3D models, light, effects and physics, engines, craft, checking, and how large studios divide their work
- **A vocabulary of some 280 techniques**, from coyote time to volumetric fog: what the player gets, when it is worth it, when to leave it out, what it costs. It can also be asked with a complaint: "it looks flat"
- **Ready-made parts** without libraries, each with a page to look at and to copy from:
  - light: twelve rendering techniques that can be switched one by one; a landscape with roads, grass, clouds, tracks and far shadows, in any season or on another planet
  - effects: 20 explosions, fires, impacts, splashes and the like, made of layers
  - destruction: houses, towers and walls that carry load, sag and come down in parts, with a street to try it in
  - realism: invented people from public-domain scans with pores, wet eyes and tens of thousands of single hairs, things from photographed surfaces, short film shots, and the same head live in Godot (needs two free downloads)
  - people: two free character generators driven from the command line, a step that makes their heavy files light for a game and keeps every expression of the face, a hairdresser (loose ponytail, bob, short), a tailor and a shoemaker that dress any rigged person (T-shirt, jacket, jeans, field trousers, coat, jumper, laced boots, trainers, belt, watch) in about a minute and a half, and a tool that lets any of them stand, walk at a given speed and speak a typed sentence
  - cutscenes: the scene as data (shots, lens, who stands where, looks at whom, says what); a check that draws every shot as blocks and asks about jumps, swapped sides, eyes that miss each other and people who cross the lens, with a ready camera beside each question; the plan as a moving page for the browser; players for Godot and three.js; a check of the finished film picture by picture; a judge who watches it for the first time
  - one long take that should look filmed: a kit that joins the work of several builders in Blender on shared numbers, renders on after a stop, looks for hollow backs and flicker, adds grain and makes the film (`kits/film/shot`)
  - 3D models: worn surfaces that survive the export, seamless walls and roofs, soft animal bodies from formulas, skeletons, loops whose feet stay put; a small loader and viewer for the browser
  - sound: 54 sounds and a quiet music bed made in code, levelled by measurement; nobody has listened to them yet
  - rules: shells against armour (angle, thickness, bouncing, splinters inside), walls, blasts, vehicles, ropes, with tests; also in GDScript, C# and C++
- **Tools**: make, photograph and check 3D models with Blender; play a browser game unseen with real input and take pictures; run an engine unseen in a queue; let two sides play a hundred matches; sliders for finding the feel; compare the pictures of two builds; a money ledger; true pixel art; backup; a privacy check
- **Historical models** use [independent reference research](skills/historical-model/SKILL.md) before geometry and a [camera-matched interactive photo comparison](skills/game-studio/references/history.md) from first export through delivery. Covers new work and corrections to existing real-world assets. The offline builder uses Python and Pillow.
- **Four helper roles** cover reference research, idea generation, first-time play and blind comparison.
- **A list of what agents could not do in December 2026, each with a test** (hearing, seeing movement, shaping a face by hand ...): a model that passes skips the way round it; and a way to add your own lessons and drop old ones

## Using it

Say what you would like: "Make me a small game about ...", "What should my game focus on?", "Have a look at my game and tell me what to do next", "Set up a studio for ...". After playing: "I love the jump, but it's too easy", "Go back to the version before", "What should I cut?" At the end: "What did we learn? Keep it."

## Installing it

- **From GitHub, in Claude Code:** `/plugin install game-studio --marketplace neuroZ68/game-studio`
- **Claude desktop app:** open the `.plugin` file in the chat where you received it, or choose *+ > Add plugins*.
- **Claude Code in a terminal:** unpack the `.zip` and start with `claude --plugin-dir path/to/folder` to try it for one session.

The tools need Python 3.10 or newer; `web_play.mjs` needs Node 22 or newer and an installed Chrome or Edge. `model.py` needs Blender (tried with 5.1); `compare.py`, `pixels.py` and the shrinking of pictures in `pack_viewer.py` also need Pillow, `pixels.py` NumPy and SciPy as well.

## How well does it work?

Tried in December 2026 with that month's strongest model: some makers had the plugin, others did not, and judges compared the results without knowing which was which. Makers and judges were agents, not people, and the numbers are small.

| | Preferred the version made with the plugin |
|---|---|
| whole small games, eight requests | 15 of 20 judges (chance: about 10) |
| changing a game after somebody played it | 4 of 4 |
| a lifelike portrait | 2 of 2 |
| 3D models, first three rounds | 8 of 15: no difference; the page was rewritten, then a market van won 2 of 2 |
| cutscenes of 30 to 45 seconds, three requests | 5 of 9 judges for the new cutscene part, 3 for the plugin before it, 1 undecided; by request: lost one clearly, won one clearly, won one narrowly. A good sign, no proof |
| whole people who walk and talk | the way with the generator Humanoit came first for 3 of 3, but no judge would have sold him as he was; in new clothes 2 of 2. A soldier and a young traveller made with the later tools: good for side characters in a sold game after small repairs, not yet for the lead of a game bought for its faces |

Never tried: Unreal (its page comes from the documentation and says so), phones and weak computers, large projects with several agents. Nobody has listened to the sounds, and no person has judged the games yet. The whole list, with every limit: [record.md](skills/game-studio/references/record.md).

**With another model all of this can be different, better above all.** The last lines of `dated.md` say how to find out.

**Where some of it comes from.** The questions for kinds of games (`data/genres.txt`) are adapted from [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) (MIT, see `data/CREDITS.md`), and several ideas about the page and the changes too. Not taken over: its 49 roles, 75 commands and 62 forms. Its own author measured that the heavy path made no better games. The order of work for cutscenes, the numbers on blind votes and the list of what gives a set away follow the open notes of [nanolize / nano-code2video](https://github.com/NVlabs/nanolize) (NVIDIA, Apache-2.0); the tools here are written anew and need neither Linux nor a cluster.

Licence: Apache 2.0 (`LICENSE`, `NOTICE`). The MIT text in `data/CREDITS.md` must stay with `data/genres.txt`.
