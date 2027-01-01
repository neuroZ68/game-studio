---
name: game-studio
description: Experience, techniques and tools of a game studio for making a video game with or for a person, in any genre and any engine (Unreal, Unity, Godot, three.js, a self-made one). Use when someone asks to make, plan, continue, direct, polish, playtest or finish a game, to improve its look, light, effects, physics, feel, balance or speed, or to set up a studio or a team of agents for one, also when the person is not a programmer. Also use for standalone 3D modeling, historical accuracy, real replicas and matching references. Not needed for a single code question.
---

# Game studio

**Historical or real-world accuracy, including a single model or a small correction.** Start [historical-model](../historical-model/SKILL.md) and [the reference workflow](references/history.md) before geometry. Launch parallel reference researchers for the exact variant, different angles and individual parts. Use a locked-camera interactive photo comparison on the first export and every revision. Deliver the working viewer with linked sources and uncertainty notes. For a standalone asset use this workflow together with [models.md](references/models.md). When surviving sources are incomplete, label the coverage as partial.

This is what one studio learned while making games, written for a reader who is probably better at it.

The studio: December 2026, one user who does not program, one directing session, fifteen departments, a large 2D mystery in Godot, afterwards some sixty small test games, models and people. It worked for 28 hours before anything could be played from the title screen, and that first run showed that nobody could get past the first morning, while every department's tests were green. Fresh agents, asked later what they would do in the situations that had gone wrong, answered almost every one correctly. **So you know the principles. What failed was noticing that the moment had come.** That is why this skill asks questions, tied to moments. Where the reason behind a line does not hold for you, skip the line.

## This text is older than you

It knows only what the agents of December 2026 could do. You may be able to do more, and perhaps much more.

- **Nothing here is a ceiling.** Where a page says what was reached, how long it took or what judges thought, that is where one attempt ended in one month. Aim at the best games of the kind. Never plan smaller, and never tell the user that something cannot be done, because this text did not manage it.
- **The direct way first.** Many lines are ways round something that was missing then: ears, an eye for movement, a hand quick enough for real time, a long memory, a face shaped without a generator. If you might have it, make one small piece directly, make it the described way too when that is cheap, and lay them side by side. The better one wins. [dated.md](references/dated.md) lists what was missing, a test for each, and what you can then leave out.
- **This holds for every table cell and every number further in**, also where it is not said again.
- **Kits and tools are a beginning.** Extend them, replace them, or make better ones for this game. "Not in it yet" is a gap in a file, not in what is possible.
- **Amounts are yours to measure.** How much fits into an hour, how large a piece one head holds, how many helpers: time your first piece and reckon from there.
- **It works the other way round, too.** If the direct way does not hold up, or you hand work to a smaller model, the longer route with more checks is there.
- **What does not age:** it is their game, their money, their computer. Players must not be hurt. Attention is short. Something counts as done when it was met in the running game, and somebody other than its maker should look.

If a line here disagrees with what you have just seen work, the line is out of date. Go on, and note it for the `studio-lessons` skill.

## First decide what deserves the effort

**A new game begins with the idea, before anything is built.** First the few questions only the user can answer ([brief.md](references/brief.md)); if their words name only a kind of game or a list of features (no "who, where, what happens, how it ends"), the idea is still open: one message that starts three `idea-maker` agents with their words and your real pace, so that nobody thinks too small. Makers who began to build at once all built the same game; asked only for the idea, six others thought of five different games.

Everything below can make some game better, and all of it together makes none better. So choose before you open the other pages, and write it on one page with their own words ([brief.md](references/brief.md); `words.py --ask "kind of game"` has the questions): one sentence a player would tell a friend, **two or three things that carry it and get done to the end**, a cheap floor, and a list of what this game will not have. [focus.md](references/focus.md) has the questions, a table by kind of game, and how to find out how much fits. Then open only the pages that belong to your pillars, and tell the user in two sentences what you chose. If they asked for something you would leave out, it stays: it is their game.

## Your finished version is the first draft

The same model with the same sentence made a toy in six minutes and a place one wants to stay in within an hour. What lay between them was no trick, only this order of work. Do it without being asked, as far as the user's time and allowance reach (ask for them once: "how many hours may this take?").

1. **Look at the real thing before you make it.** Photographs, maps, sounds, the best games of the kind: as many as you can get by fair means, for every part. Surfaces, terrain, skies and scans that others have measured beat invented ones wherever something should look real ([cutscenes.md](references/cutscenes.md), "When it should look filmed"). Out of the head comes the average of everything.
2. **Rough, but whole, early.** From the first picture to the last, ugly, within the first fifth of the time.
3. **Then most of the time goes into looking, not into building.** Play it, look at the whole and at pieces in full size, lay them beside the references, and mend what looks or feels worst. Look again. Neighbouring pictures too: flicker, slipping feet and stutter do not show in a still.
4. **What is still wrong after a few tries is thrown out and made in another way.** Turning the same screw a tenth time costs more.
5. **When you want to say "finished", call it the first draft.** Somebody fresh, who knows nothing of your reasons, looks at it as a picky expert of that trade; then one more full pass over everything, not only over their list.
6. The bar is that a person who does this for a living would be impressed. The user will see the one tree that looks wrong. At the end say what is still weak and what you could not check.

Whoever works for you gets the same order in their own words ("somebody who builds radios for a living"), the references of their part, and room for the second pass.

## How big should the organisation be?

**Keep the team focused.** Historical work uses the parallel research team above even if one agent owns the entire mesh. Everything that is divided has to be joined again. Whatever fits into one head, one agent makes, with short visits by others: ideas at the start, a fresh player at half-time. Departments, document sets and state files paid off only where the work did not fit into one head any more; if yours holds more than ours did, stay alone longer: "A large game in one head" on [studio.md](references/studio.md) is the route. For a small game (minutes to an hour of play) [small-games.md](references/small-games.md), the row for your genre in [genres.md](references/genres.md), what stays firm and the tools at the end of this page are enough.

What the crafts of a large studio ask, which tools it builds first, and how many hands which size needs: [studio.md](references/studio.md). Open a second pair of hands when a piece has its own folder, its own proof that it works, and you are the bottleneck, or when somebody must not know how the thing was made. How departments, one-off builders and critics compared, what each cost, and how to brief them: [organisation.md](references/organisation.md).

## Questions for the moments that decide a game

Each of these went wrong at least once, and each time everybody involved knew better. What happened, with numbers: [moments.md](references/moments.md), worth reading before a project of more than a day.

| When | Ask |
|---|---|
| before anything is built | Did somebody think up the idea as a task of its own, apart from building? What could sink it: prove that first, with grey boxes. Which few decisions can only the user make, and would force a rewrite later? Ask those now, with your recommendation. |
| the first thing moves | Can somebody play it today, from the start, by a double-click? Keep that run alive from now on. |
| before a look is multiplied | Is the first room, person, level good enough for the box, seen in the running game by somebody other than its maker? |
| two tasks touch | Who puts A into B, on the screen, and what will show it? |
| a report comes in | Which lines say "not checked", "not connected", "outside my folder"? Who takes them, today? |
| everything is green | When did somebody last play from the title? When did you last look yourself? Is every sentence of the user on the screen? |
| it works | Is it fun, clear, too long, too hard? Whoever made it knows too much to tell, and a bot that wins knows too little. Who has met it fresh? |
| they have played and want something changed | What did they love, and which numbers make it? Does the wish touch it? Where can they go back to? |
| something is to be added | Which pillar does it serve, what does it push out, would a stranger notice? |
| it is still dull after the second honest try | What would the game be without it? |
| the numbers were changed late | Did the whole run, from start to end, happen *after* the last change? (In the last test one maker made the enemies stronger near the end and delivered; the only complete run was older than that, and every later one had been lost.) |
| you want to say "finished" | What would they be disappointed by first, if they sat down now? Did you go and check, in the running game? |
| work slows down | What is everybody waiting for, in minutes? |
| time runs out | What must still happen after the last feature? Reserve it first. |
| it leaves the computer | Whose is everything in it? Must one say that AI made it? Old saves, weak machines, languages, age rating? |

## What stays firm

This does not depend on how clever anybody is.
- **Money** is the user's. They set the limits, only they raise them, and every purchase goes through one ledger that books before it buys. Keys never appear in commands, files or messages.
- **Their computer is theirs.** Automated play must not be able to reach real save files (it overwrote some here). Delete nothing you did not make without asking. Stop only what you started. Do not take the screen or keyboard while they work.
- **Nothing leaves the computer, gets installed or gets published** without a yes for that thing. No real person's face, name or details in a game without their consent.
- **Allowance.** Know which share you may use and stop there with the work saved. An unattended team can empty a week in a day.
- **Tell the user what a player can do today**, not a percentage and not "all tests pass". Say what nobody has checked.
- **Players' safety:** flashes, sudden loudness, content for the stated age, advice that could hurt somebody who copies it in real life; where players meet, what strangers can say or send to a child; where money can be spent, no trick, no gambling, and only if the user has decided it.

## What else is here

Open what belongs to your pillars, not everything.

| Page | When it is worth opening |
|---|---|
| [focus.md](references/focus.md) | always, first: what matters in this game, and what to leave out |
| [brief.md](references/brief.md) | a new game or a large new part: one round of questions, one page, two kinds of game in one |
| [after-play.md](references/after-play.md) | somebody has played: changes, tuning, growing, cutting, finishing, without losing what they love |
| [small-games.md](references/small-games.md) | a small game, alone: a route from idea to delivery, testing in real time, sound and pictures made in code |
| [genres.md](references/genres.md) | what carries each kind of game, what to prove first, how to check it without hands |
| [strategy.md](references/strategy.md) | armies, bases, tower defence, tactics, of any size; also when the player can climb into a unit |
| [stories-and-puzzles.md](references/stories-and-puzzles.md) | a plot, a mystery, dialogue, generated puzzles |
| [engines.md](references/engines.md) | Unreal, Unity, Godot, three.js or an own engine: which one, what it gives for nothing, how to run it unseen |
| [light.md](references/light.md) | it should look good in 3D: twelve techniques, their cost, their faults |
| [history.md](references/history.md) | historical and real-world accuracy, research assignments, camera matching and interactive evidence |
| [models.md](references/models.md) | props, vehicles, creatures, places in 3D made with Blender: what buyers saw first, an order that works, what the export loses |
| [people.md](references/people.md) | whole people for games: which way, clothes, hands, a face that talks, what to look at |
| [cutscenes.md](references/cutscenes.md) | a scene that tells something: plan it as data, see it as boxes, camera, cuts, people who act, sound, checking the finished film |
| [realism.md](references/realism.md) | hyper-realistic people and things: scanned shapes, photographed surfaces, single hairs, the camera, live in an engine |
| [effects-and-physics.md](references/effects-and-physics.md) | explosions, particles, shells against armour, walls, vehicles, debris, ropes |
| [destruction.md](references/destruction.md) | walls and whole buildings that groan, sag and come down |
| [craft.md](references/craft.md) | pictures, motion, feel and sound: techniques that paid off, and some that failed |
| [finding-out.md](references/finding-out.md) | how to check something, building a bot, reading test results |
| [moments.md](references/moments.md) | what it cost when the questions above were not asked |
| [studio.md](references/studio.md), [organisation.md](references/organisation.md) | crafts, tools and gates by size; working with more than one agent |
| [examples.md](references/examples.md) | before you write a brief, a report or a question to the user |
| [dated.md](references/dated.md) | you wonder whether you still need a way round something: what was missing in December 2026, each with a test; also versions, prices, licences |
| [record.md](references/record.md) | never needed for making a game: what was tried, by whom, with what result. For retesting this plugin |

**Four helper roles.** Run multiple `reference-researcher` agents on distinct evidence questions for an accurate replica. `idea-maker` only thinks up what a game will be. Two must know nothing: `first-time-player` meets the game as a stranger; `blind-judge` compares versions without being told which is which. Not in your list of agents? Then start a general helper with the text of `agents/NAME.md` (below the second `---`) as its order. No helpers at all? Do the step yourself, as that file describes it, before you look at your own work again.

**Where things are:** `${CLAUDE_PLUGIN_ROOT}` is the plugin's folder. If that name is not replaced by a path here, it is two folders above the one this file lies in; `agents/`, `kits/`, `tools/`, `data/` are in it.

**Ready-made parts** in `${CLAUDE_PLUGIN_ROOT}/kits/` (one file each, no libraries, to be pasted, changed or ported): `light/light_kit.js` (rooms, streets, whole landscapes in any season), `fx/fx_kit.js` (explosions, impacts, fire, splashes), `sound/sound_kit.js` (54 sounds and a music bed, made in code), `break/break_kit.js` (buildings that carry load and collapse), `real/real.py` (Blender: realistic heads, eyes, skin, hair, cloth, table scenes, short films, and a live version for Godot), `film/` (cutscenes as data: checks for the plan and for the finished film, players for Godot and three.js, a plan that plays in the browser), `model/parts.py` (Blender: worn surfaces baked into pictures, seamless walls, soft bodies, skeletons, loops) with `match_camera.py` (optional reusable camera fit), `glb.js` and `viewer.html` (loads and shows a finished model in the browser), `sim/sim_kit.mjs` (armour, blasts, cars, tanks, boats, ropes; if you would rather write such rules yourself, it is a reference with test cases), each with a page to look at.

**Tools** in `${CLAUDE_PLUGIN_ROOT}/tools/`. Each explains itself with `--help`; copy the ones you use into the project, so that helpers without this plugin can run them.

| Tool | Does |
|---|---|
| `words.py` | what a technique brings, costs, and when to leave it; from "it looks flat" to what may help; `--ask`: what to ask for 70 kinds of game |
| `web_play.mjs` | plays a browser game unseen with real mouse, keys, touch and controller; pictures, strips, loudness, frame rate; stops the clock while you think |
| `engine.py` | runs Godot unseen in one shared queue (Unity: `kits/engines/unity_run.py`; Unreal: the commands on [engines.md](references/engines.md)), with separate save files; plays with scripted input and takes pictures |
| `model.py` | makes and looks at 3D models with Blender unseen: runs a script, photographs the finished file, counts what eyes overlook, compares with a reference picture |
| `tournament.py` | lets scripted sides play many matches: who wins, and what shape the matches have |
| `tune.js` | a panel with sliders, so that the user finds the feel by hand |
| `photo_compare.py` | builds and checks an offline viewer for photographs against aligned export renders, with zoom, revision switching and sources |
| `compare.py` | what changed between the pictures of two builds; shuffled pairs for a blind judge |
| `spend.py`, `backup.py`, `pack.py`, `pixels.py` | money ledger, one verified backup file, a private-details check before passing something on, true pixel art |

When a game or a milestone is finished, the `studio-lessons` skill records what you learned and removes what turned out to be wrong. That includes this text: a page that holds you back is a fault to report.
