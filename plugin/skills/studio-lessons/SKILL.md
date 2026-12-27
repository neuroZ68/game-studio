---
name: studio-lessons
description: Records what a game project taught, retests old advice and removes what no longer holds, including advice in the game-studio plugin itself. Use after a milestone or a finished game, after a costly mistake, when a new model or engine version arrives, or when the user asks what was learned or wants to improve or share the game-studio plugin.
---

# Keeping the experience alive

Advice about how to work with models ages quickly, and nobody notices, because following it still works. The purpose here is therefore as much to remove as to add.

## Where lessons live

- **This project:** one file in the project, for example `docs/LESSONS.md`.
- **All of the user's games:** one file outside the project, for example `~/game-studio-lessons.md`. It is their computer: ask before you create it, once. The `game-studio` skill does not read it by itself, so mention it in the next project's start file.
- **The plugin itself:** an installed plugin is replaced by updates. Change a copy, not the installed folder (see below).

## Worth recording

Something that surprised a capable agent, cost real time, or made something clearly better, and that is not obvious from the code. One entry:

```
### Who puts the people into the park?
2026-12-23 | seen once | cost: five days unnoticed
What happened: three teams finished their parts; nobody had been asked to join them.
Because: each task named its own output and nobody the joint.
Next time ask: who shows A inside B, on the screen?
Drop when: a fresh agent asks this by itself while planning (test below).
```

The reason and the "drop when" matter most. A lesson without them turns into a rule that nobody dares to touch. Write it as an observation or a question, not as a command, unless it protects money, files, privacy, consent or somebody's health.

## Write it so that it does not hold a stronger reader back

A lesson is read later, by somebody who can do more than you. Three kinds of sentences, and only one of them ages badly:

| About | Write |
|---|---|
| people, players, money, consent, physics | plainly; it lasts |
| a tool, an engine, a price, a licence | with version and date, and where to look it up |
| **what you could not do** | never as a fact about the thing ("faces cannot be made by hand", "too much for an hour", "keep people small"). Say what a good result looks like and how to see it. The missing ability goes into [dated.md](../game-studio/references/dated.md), with a test and what falls away when somebody passes it |

A result ("bought by 2 of 2", "took 40 minutes", "nobody could") belongs in [record.md](../game-studio/references/record.md), not between instructions: there it reads like a ceiling. `pack.py` points at sentences that sound like one.

## Is a piece of advice still needed?

Two cheap tests:
1. **Ask.** Describe the situation to a fresh agent of the current model, without the advice and without hinting at the trap. If it does the right thing in two or three tries, it knows. Then the advice is at most a reminder for the right moment; shorten it to a question. (Fifteen situations from the studio were tried like this. Fresh agents answered 14 to 15 correctly, and most of the first draft of this plugin was thrown away because of it.)
2. **Try.** Give the same small task to one agent with the advice and to one without, and compare without knowing which is which. More than one pair if you can afford it, because two runs of the same agent differ as well.

When a new model or engine arrives, begin with the first list in [dated.md](../game-studio/references/dated.md): each test that is passed takes a whole way round with it. Then go through the rest of that page and through your own lessons, strike what passed, and add the date to what still holds. If you are unsure whether an instruction helps, take it out and look what happens.

## Changing the plugin

1. Copy the plugin folder somewhere the user knows, raise the version in `plugin.json`, edit.
2. Add little. For every line that goes in, look for one that can go out. Numbers and places stay with their claims.
3. Check with `claude plugin validate <folder>`, and give it to a fresh agent with a small brief.
4. `python tools/pack.py <folder> --forbid name1,name2` looks for private details and packs it into a folder `dist` beside it. Let the user add names that only they know to be private. It cannot recognise a plot without names: let a stranger read the text too, and ask them what they can guess about the game it came from.
5. Installing the new version, giving it to somebody or publishing it is the user's decision, each time.
