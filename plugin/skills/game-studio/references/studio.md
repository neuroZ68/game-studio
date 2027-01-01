# What a good studio is armed with, and what of it you need

The modeling department uses the [historical workflow](history.md) on every request for real-world fidelity, including small jobs. The lead coordinates parallel research, a shared evidence register and an interactive comparison from first export to handoff.

From talks and papers by studios (read in December 2026, linked) and from one studio of agents. Lines marked *(j)* are judgement, not source. Studios that failed with the same habits are not in this picture.

## The difference between them and you

A studio has many people because one head cannot learn ten crafts. You may know all of them, some better than a studio could pay for. What was missing in agents in December 2026 was fresh eyes for their own work, room in the memory, ears, and a body that enjoys a game; [dated.md](dated.md) has a test for each. For whatever is missing in you, borrow it: a stranger's eyes, a file, a measurement, the user. For the rest, most disciplines are worth having as a question that somebody must ask, and not as a seat *(j)*. The same wish for a game-making tool, given to one agent of early 2026, took 20 minutes and its play mode was broken; planner, builder and judge took 6 hours and it could be played ([Anthropic, 2026](https://www.anthropic.com/engineering/harness-design-long-running-apps)). The judge paid only where the work went beyond what the builder did reliably alone, and that border moves with every model. Sixteen agents on one undivided problem overwrote each other ([same place](https://www.anthropic.com/engineering/building-c-compiler)).

Give a discipline its own agent if one of these is true *(j)*: it **must not know** how the thing was made (playing, judging); its result has a **narrow edge** (a sound, a level file, an effect); it needs a **long memory of its own** (a story bible, an economy); it can **run while others work** (performance, exports).

A division that worked then. Sizes mean how much work it is for you, not how much game:

| Size | Who |
|---|---|
| **an hour** | one builder, and one fresh player who gets the game and not the code |
| **some days** | a lead who owns the player's whole way; two or three builders, each on a slice that a player can feel; a fresh player after each slice; one maker for look or sound if things are made |
| **weeks** | in addition: tools and tests (the first to come), technical art, sound, story or economy (whichever carries the game), performance and release, a reader from outside who changes. As many who write at the same time as there are pieces with a clear edge (three to five in our case) |

## A large game in one head

If the whole game fits into your head, you need no departments, and most of what this page guards against does not happen. What stays, in this order:

1. The pieces that could sink it, each by itself, grey: the shot, the talking face, the falling house, the crowd.
2. **One small piece as good as the finished game**: three minutes in which everything is there. It shows what the rest will cost you; reckon from it, and tell the user.
3. The whole thing rough, from title to end, as early as you can, because pace shows only there. The user plays it.
4. Then act by act up to the level of piece 2, and after each act somebody fresh, who has seen nothing.
5. Hand out what has a clear edge and does not need your head: props, rooms, sounds, a second language. Everything about people, story and joining stays with you.
6. One complete play at real speed after the last change. Then a stranger, then the user.

## The questions

Go through them once at the beginning and once at half-time. Most take a sentence. The ones for your pillars ([focus.md](focus.md)) take work.

| Discipline | The question only it asks | When nobody asked |
|---|---|---|
| Game design | why would I do this a second time? | features that work, and no game: Half-Life after its first year ([Valve](https://www.jmeiners.com/shamans/papers/art/half_life_design.pdf)) |
| Levels, encounters | what does the player know at this spot, and what is new here? | good pieces that do not join |
| Gameplay code | what happens in the first tenth of a second after the press? | right on paper, dead in the hand |
| Tools | how long until I see my change? | whole teams waiting; at one famous studio 20 minutes to open a map |
| Technical art, effects | does the picture say what the rules do? | an explosion larger than its damage, everything equally loud |
| Look | does this belong here, and what do I see first? | each piece fine, together a jumble; with agents, the look of everybody |
| Animation | can I tell what it will do before it does it? | pretty and slow |
| Sound | what do I know with my eyes shut? | silent hits, missed warnings |
| Interface | what does the player think is happening? | right rules nobody can read |
| Story | would this person say that, now? | contradictions; a story cut to pieces late |
| Economy, balance | what will nobody pick, and what will everybody? | one best way |
| Physics, simulation | is it the same every time and at every frame rate? | shots through walls |
| Producing | what are we *not* doing, and who waits for whom? | two versions of one scene |
| Tests | what broke that worked yesterday? | new things keep breaking old ones |
| Playtests | where did they stop, and what did they believe? | the makers cannot see it |
| Performance | which was the worst frame, and who spent it? | found at the end, when only cutting helps |
| Release | can a stranger start this? | no proof that it runs anywhere else |
| Access, languages | who is shut out? | cannot be added late |

## The tools, in the order in which they pay for agents

Good studios build these before content, because everything after them gets quicker. A small game (minutes of play) needs 1 and the pause of 2; a large one 1 to 6.

| | Tool | Smallest version that helps | Here |
|---|---|---|---|
| 1 | **One command** to start, test, take a picture, export; something missing shows a stand-in and never crashes | a script | `engine.py`, `web_play.mjs` |
| 2 | **Same input, same result**, and a replay. Build it first, it is hard to add | fixed step, one seeded random source, the input in a file | `sim_kit.mjs`, `determinism` in `words.py` |
| 3 | **Rule tests** without pictures, all in under a minute | starts, can be won, can be lost, does nothing | `tournament.py` |
| 4 | **The same pictures from every build**: five to ten fixed cameras; a program finds what changed, the agent looks only at that | a list of cameras | `compare.py` |
| 5 | **Values one can move while it runs**, for the user above all: feel cannot be described in words | one data file, read again when it is saved, and a panel with sliders | `tune.js` |
| 6 | **Levels as text or grey boxes**, with a check that everything can be reached | one file per level | |
| 7 | **A line for each event** (died, stopped, bought, left) and a drawing of it | one print, one script | |
| 8 | **Every crash with its seed and input** | a log folder | |
| 9 | **A frame-time limit that turns red** on the heaviest moment | a number per build | `fps` in `web_play.mjs`, profiler of the engine |

What they are for in one sentence: the time from a change to seeing it as a player would. Measure it once. If it is over a minute, shorten it before you build more.

## Dividing and joining

- **By slices a player can feel, not by layers** *(j, after Valve's groups of six from different crafts who built what they had designed)*. "The first fight" and not "all interface". The studio behind this plugin divided by layers, and nobody made the game.
- **The lead plays the joined game after every join.** That is the job, more than handing out work.
- **Gates**, each a thing that can be seen: (0) one action is fun while ugly; (1) one small piece as good as the finished game; (2) rough but playable from start to end, because pace shows only then; (3) from here on only cuts and repairs; (4) a stranger finishes it. A small game needs 0, 2 and 4; anything that is to stand beside the big ones needs all five.
- **A cut counts once everybody who is working on it knows.** Tell running agents.
- **Quarrels** are settled by watching somebody play in silence. Players show *where* it fails; the makers decide what to do about it.
- **Repair between testers,** not after all of them: one Microsoft team solved 30 of 31 problems with 16 people that way ([paper](https://jpattonassociates.com/wp-content/uploads/2015/04/rite_method.pdf)).

## Where good studios disagree

- *Many throw-away prototypes* (Cerny, Insomniac) or *none* (id). A known kind of game: build the real thing at once. A new idea: prototype *(j)*.
- *Polish from the start* (Blizzard, id) or *rough first* (Half-Life 2). Polish the one action early and the rest late *(j)*.
- *Trust the test* (Valve) or *trust the team* (Supercell let one go on against nine of ten leads). See the pillars: test the floor, defend the heart *(j)*.

## A waste for a team of agents

An agent for each job title. Votes among copies of one model: they share their blind spots. Status reports. Asking for a mark for fun instead of where one stopped, what one believed, what one never used. A judge for what the builder does right anyway. An own engine, a graphical level editor or hundreds of tests that take longer than the game they serve. Polishing without end: for the things that carry the game, go on until a stranger who has the best game of the kind beside it no longer names them first; for everything else fix the number of rounds before you begin.

How to brief, wait, warn and hand over: [organisation.md](organisation.md).
