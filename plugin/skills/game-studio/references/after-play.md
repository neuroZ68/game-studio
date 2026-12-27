# After somebody has played

The first version is a question; the person's play is the answer. Most of a good game is made here, and here most is broken: the thing they loved disappears in the third change. Several ideas on this page come from [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) [CCGS]; the rest from our own studio and trials.

## Two questions, no more

"What was the best moment, and the worst?" Then: "Go on with it, change direction, or drop it?" Ask while it is fresh, one at a time. Whether it was fun is not for you to say, and not to be read from a silence.

- The best moment, and everything they say they love, goes on the page under **Keep**, in their words, with the numbers behind it as they are now: `the dash feels snappy: dash_speed 14, dash_time 0.12`.
- What they turn down goes under **Do not want**.
- What they said goes under **Their words**, "after play: ...".

## Before each change

1. **Did they change something by hand** since your last save? It is theirs: keep it, name it.
2. **Read Keep, Do not want, Not now.** Does the wish touch one of them? Ask, with another way: "This changes the dash you love. Change it anyway, or keep it and slow the enemies instead?"
3. Everything in one message is one change. Do what it says, not the larger rebuilding you would enjoy.

## What a note usually means

| They say | Often helps | Rarely helps |
|---|---|---|
| "too easy", "always the same" | **a new rule** that adds pressure or a choice: something that chases, grows, runs out, a second way that costs. Numbers afterwards [CCGS] | more health, more enemies of the same kind |
| "too hard" | show the danger earlier; a shorter way back after losing; then numbers | lowering everything at once: it takes the peak with it |
| "it feels wrong" | sliders (`tune.js`): let them find it, then take over their numbers | guessing in small steps by message |
| "I didn't know what to do" | the first minute again, with a stranger watching | more text |
| "it looks cheap" | ask for the spot; then the worst five things that look computed ([models.md](models.md), [light.md](light.md)) | another effect over everything |
| "make it better" | ask for three lists: **push** this, **kill** that, **leave alone** the rest [R] | a second version that is different everywhere |
| "I hate it" | what put you off most? Mend that, turn it round, or drop it: all three are fine | defending it |

A number shapes the note: ask "how often", "where", "after how many minutes".

## Nothing that was loved gets lost

- **Every number that shapes the feel in one place** from the first line of code, so that Keep can name it and a slider can move it.
- **The same run before and after.** Record one play (seed and inputs) of about a minute that passes through what they love. Play it again after every change, and look at what is different that should not be. For that the game needs a fixed step and one source of chance, and a small door: in a web page for example `window.game = { scene, state, press(key), hold(key, s), step(n), seed }`.
- Look at what the change touched: each screen once, one of them in a small window; each new thing once in play. Not the whole test again.
- **An accepted change is a point one can go back to**: one commit, "change 7: the storm comes earlier". Refused: undo it completely, but never what they did by hand. "Go back to 5" is a normal wish and becomes a point of its own.
- Show old and new side by side. Where the old one wins, bring that part back.

Two things judges found in versions that kept everything and still hurt it: a big attack timed on the very second of the loved moment (nobody looked at it any more), and a warning that often did not come true (21 of 54 times nothing followed): after the third time nobody runs. Look at what the change does **around** the loved thing, and count how often an announcement is true.

## Growing it

One thing at a time, complete, played, saved, then the next. More paper only when it hurts: when two parts disagree about a fact, or a second pair of hands comes in. The strange thing about the big studio setups people publish for agents: their own authors take parts away. One measured that the heavy path cost several times more and gave nothing back even to somebody new who took the project over [CCGS]; another replaced step-by-step guidance by a few tools and a list of traps, because each step had become something the agent does better alone [R: Godogen].

**Somebody brings a game of their own:** copy it, save it untouched as the first point, play it, take pictures, and write the page from what it *shows*. Read it to them: that is the first thing they correct. Only then change something.

## Cutting and finishing

Cut in this order, and let them choose: what "Do not want" or "Not now" already excludes; what is built and does not work (mend or cut); what no line of the page needs. **Never offer anything from Keep.** What is cut goes to "Not now" with the reason. The polish list holds only what was really seen, each with where it was seen.

With a date: decide at the start from when on nothing new comes in (then: the last third); strict checks **before** the long last step (rendering, building, uploading), not after it; and close to the end only repairs. And at every moment a version that runs, saved before each large change.

**A third change of direction on the same idea** is a question for them: is this the right idea, or are we only used to it? Two or three small different versions side by side say more than a fourth round on one. [CCGS]
