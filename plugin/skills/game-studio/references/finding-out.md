# Finding out: is it finished, is it right, is it fun?

## Each check sees one kind of fault and is blind to the rest

| Check | Finds | Does not find | Cost here |
|---|---|---|---|
| Tests of one part | broken rules, broken files | that nothing opens the part; that the test supplies what the game should | seconds; runs all the time |
| **Reading the code along the player's path**, from the title to the first success, asking at each step "what calls this?" | missing joins, before anything runs | what it looks and feels like | minutes; would have found the worst fault on day one |
| **Bot that starts at the title** with real keys and clicks | dead ends, tests writing into real saves, 165 hidden errors per new game | fun, clarity, difficulty, sound | two agents, about an hour each |
| **The same recorded run** (seed and inputs) before and after each change | what a change broke that nobody meant to touch, above all what the user loves ([after-play.md](after-play.md)) | faults that were there before | a minute, once the game has a fixed step and one source of chance; taken from another project, not measured here |
| Bot that obeys only the hints on the screen | what a newcomer runs into although the expert bot passes: wrong, late or missing hints | whether the game is good for somebody who has learned it | not measured; tried once, in a later test and not in the studio |
| Many simulated lives (thousands of random careers, generated levels, matches between two scripted sides) | faults *between* levels, dead ends, repeats | that a "costly" choice costs nothing | runs in minutes; writing it not measured |
| Independent second solver, sharing no code | wrong or ambiguous puzzles; gives freedom to rewrite | whether the puzzle is any good | up to 40 minutes a run |
| Hostile reader of the plan, before building | logic holes, giveaways | what it feels like to read | 12 minutes: 25 points, nearly all right |
| **Naive reader or player** in true order, writing down beliefs with a percentage | what the audience guesses, when it is lost, when it is ahead of the story | faults of the parts it never reaches | 26 minutes; best value |
| Fact checker, on the *built* thing | false or dangerous content (a hint told the player to touch live wires) | taste | 10 to 40 minutes |
| Your own eyes on the running game | ugliness, wrong mood, contradictions between picture and plot | motion, if you only look at stills; anything you stop looking at | minutes |
| **Blind comparison** of two versions or makers (`blind-judge` agent, `compare.py`) | which of two is better for somebody who does not know whose is whose | how good either is; steps called "tiny" often turn round with the next judge, so ask at least three | half an hour to an hour and a quarter per judge |
| **A person playing**, you silent | whether it is fun, clear, too long, too hard | nothing that matters more | twenty minutes; the check that was left out here, and the largest unknown at the end |

## The question that makes good things better

After each round, before you call it finished:

> **If this person sat down with it right now, what is the first thing they would be disappointed by? Go and check whether that is right. If it is, mend it, and ask again.**

It comes from the maker of a destruction game with more than a million plays in its first two weeks (December 2026) [R]. Two habits went with it. The one who directs never takes "the building falls" from a report: start it, shoot at it, look. And compare with the real thing picture by picture (a demolition, a wave, a running dog): "make it ten times more real" says nothing, "in the film the roof stays whole until the end, here it breaks first" says everything. What is really there is often slower, heavier and less even than one thinks.

The first version is good, and that is the trap. Treat it as a draft, let somebody fresh be picky about it, and go through it once more. What still looks wrong after a few tries: throw it out and build it again. When to stop: [studio.md](studio.md), "A waste".

**To see whether a change helped, let somebody compare, not mark.** One figure was mended three times and marked each time by two fresh judges who saw only that state: 6.1, 6.1, 6.1 and 6.1 of 10. It looked as if nothing had been gained. Then two others got the first and the last state side by side, not knowing which was which: both bought the last one, "clear". A mark says where something stands beside sold games; it is far too coarse for a step. The comparison also said which three things had been *better before* (brows, stubble, a scar). So keep every state, compare part by part, and take the best of each. And when the same part comes back on every list, change the way it is made: clothes sewn as one net instead of tubes, hair as cards with drawn strands, hips computed instead of guessed.

## About tests
- Ask of each test: which part of the real path does it replace with its own hands? Say so in its name.
- Break the thing on purpose and see the test fail. A continuity test proved itself on 26 planted contradictions; a door test passed on a walled-up door; a listening model called a deliberately sour chord "perfectly consonant" and lost its job.
- Random content: deal real seeds until every place, person and item has occurred at least once.
- When a tester meets a hole, let it put a stand-in there and go on. The owner can adopt the stand-in, and the tester sees what lies behind the hole.
- Enter each place by its real door, on a new save, with a separate save folder.

## About playing
- With people: they play, you watch and say nothing. Where do they stop, skip, smile, ask? Afterwards: what do you remember, what did you want to do next? Do not explain; the explanation will not ship with the game.
- Begin while it is rough. Valve describes building Half-Life 2 by making fifteen minutes in rough form, playtesting, using the result to plan the next week, and repeating; their slides also say that late playtests are less valuable because nothing substantial can change, and not to worry about looks, because art is less risky than play ([slides, GDC 2006](https://cdn.fastly.steamstatic.com/apps/valve/2006/GDC2006_HL2DesignProcess.pdf)). Portal was tested after one week with one half-finished room ([account](https://gmtk.substack.com/p/valves-secret-weapon)).
- A polished slice is not the only way: Ron Gilbert calls it wasteful and prefers prototypes where the risk is ([post](https://grumpygamer.com/vertical_slice)). Both sides agree that the risky part must be played early.
- With agents: a fresh one for each round. It studies every still picture, so it notices clues in a picture sooner than a person would, and hidden buttons too. Do not tell it what you are worried about: two makers did, and spoiled their own test. One that has seen the plan cannot be naive again. Give it only what a player gets. Its beliefs and its confusion are useful. Its verdict "fun" is worth as much as it has agreed with people before: compare the two once, then you know.

## Is it finished?
Useful words in a report: *met by a player walking from the start* / *works when started directly* / *built, not run* / *not checked*. The misleading ones here were "all sixteen floors work" (when started directly), "wave one is finished" (nobody could play it) and "58 percent" (of parts built, while the first level could not be completed).
