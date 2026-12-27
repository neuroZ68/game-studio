# What deserves the effort in this game

There are some three hundred things one can add to a game, and nearly every one of them makes some game better. Added all together they make none better: each costs time, frames, tests and the player's attention, and each has to fit all the others. Good games do a few things to the end and leave the rest plain on purpose. The reason is the player, who can only love a few things at once; it is not what a maker can manage.

This page helps you choose. The choice stays yours: the tables are starting points from general knowledge and 26 small test games, not measured truths. For the user it has one visible result: they can read in half a minute what this game will be good at and what it will not have.

## Five minutes at the start

**1. Six facts from the request.** Take them from the user's words. Where something is missing, assume the likeliest and say so; ask only if a wrong guess would mean starting again.

| Fact | Why it decides |
|---|---|
| Who plays, on what machine | their machine sets what light and physics may cost: measure there, not on yours (not known, and nobody to ask: assume a laptop six years old without a graphics card of its own, and let the picture get better by itself on a stronger one); a brother who has played hundreds of these needs depth, not explanation |
| What they should feel or tell a friend about | names the first pillar |
| How long they sit, how often they come back | ten minutes need no progress system; a hundred hours need little else |
| What the hand does most of the time | aim, steer, jump, place, read, choose: that chain comes before all looks |
| How near the camera is, and what is in the picture | first person needs surfaces, a top view needs outlines, a cockpit needs sky |
| What you have | hours, tokens, money, helpers, the engine and what it gives for nothing |

**2. One sentence:** "People will tell a friend about ___." If you cannot fill it in, no technique will help yet. Beside it the **nearest game** you know and what is different here; with nothing to write there, it is a copy. If the sentence would fit any game of this kind ("the shotgun feels good"), it is a floor and not yet a sentence: judges who compared plans for one shooter preferred the ones in which the gun was also how one flies.

**Be bold in the sentence, and let everything serve it.** Choosing is not the same as playing safe. An earlier version of this page made plans tidy and ordinary, and blind judges put them behind plans made without it (average place 3.1 against 1.9 of four): the better ones had one mad idea and kept more of what the person had wished for. After this paragraph and the next change it was the other way round (1.7 against 3.3, three new requests). So spend a minute on three sentences that differ, and take the one you would retell yourself.

**If their words leave the idea open, let it be a task of its own, before anybody builds.** Start three `idea-maker` agents in one message, with the user's request word for word (under a minute, no waiting for each other), then choose. Without helpers: write the idea down by yourself, complete with its ending, before the first line of code. Whoever started building took the first idea (is that still so? [dated.md](dated.md)). Four makers of a tank game, two of whom had read this page, went straight to work and built the same tank, year, country and last enemy, in two pairs with nearly the same title. Six fresh agents who were asked *only* for the idea, for the same request, gave five different ones in 35 to 60 seconds, and nobody gave that one: a last enemy that still wears every dent you gave it, a street full of tanks after which one walks round one's own and counts, a shell that glances off the gun into the turret. The wording of the advice made no difference, only the separate step did.

**3. Three that carry.** The two or three things that make that sentence true. They get at least half of everything you have, and they are done when an honest second look, better by fresh eyes, finds nothing in them. Look words up as you go: `words.py "what they should feel"`, `words.py --for s --dim 3`.

**4. The floor.** Cheap things nobody praises and everybody misses: see below. Minutes each.

**5. What the user named is made, and stays recognisable.** First try it in full, on one small piece: a wish that sounded like weeks may be an hour for you. Only when that honest try does not hold up, look for the smallest form that is still true: walls that break where they are hit before whole houses fall, one mirrored floor before ray tracing. Say so, and keep the full wish on the later list. If something has to go, cut first what nobody asked for, your own additions above all.

**6. Not in this game.** For your own additions, freely; for something they named only after an honest try, or when they agreed. Write down what you leave out, with the reason and what would change your mind, and tell the user openly about each thing they had named.

**7. A proof for each of the three:** what will be seen, heard or measured when it is good. No proof, no pillar.

Put it on **the one page** of the game, together with their words, the first minute and the first trouble: [brief.md](brief.md) has the page and the questions to ask. That is all the paper a small game needs. Look at it again at half-time, and whenever somebody says "we could also".

## What usually carries what

| Game | Often carries it | Its floor, beyond the common one | Often wasted on it |
|---|---|---|---|
| Platformer, action | the jump or the blow (curve, forgiveness, hitstop, sound), rhythm of the levels, quick restart | camera look-ahead, danger that can be read | global illumination, physics engine, progress systems |
| Shooter | trigger to hit in one chain (delay, recoil, sound, reaction of the target), enemies that show what they intend, shapes of rooms | fixed step, sensitivity, field of view, swept shots | weather, large worlds, crafting; penetration, unless walls matter |
| Tank or ship battle | why a shot failed or went through, slow turret against quick thought, weight of the vehicle | a sight that agrees with the flight of the shell, marks where one was hit | infantry detail, foot placement, reload animations inside |
| Flight, driving, sailing | the vehicle's behaviour, the feeling of speed or air, the sound that goes with it | same physics at every frame rate, horizon, landing window | detailed ground materials, people, a second vehicle before the first one is good |
| Strategy, tactics | a reason to leave home, a rival worth beating, the hand on many units ([strategy.md](strategy.md)) | outlines at the farthest zoom, keys, path-finding | materials close up, depth of field, motion blur, a story film |
| Builder, management | a decision that hurts a little, numbers one can trust, seeing the thing grow | undo, speed control, what is lacking and why | live fluid or cloth, first-person detail |
| Puzzle, cards | one rule with surprising results, the order of levels, a board that is read at once | undo, exactly one or several solutions known, no waiting for animations | 3D, realistic light, network play |
| Story, mystery, role-playing | the first scene, people who sound like themselves, a choice that is felt later ([stories-and-puzzles.md](stories-and-puzzles.md)) | readable text, save anywhere, a log | shaders, open world, fights nobody asked for |
| Horror | sound, what one does not see, the time between two scares | darkness in which one still sees where to go | gore, many monsters, clever artificial minds |
| Cozy, exploring | a place one wants to be in (light, ambience, landmarks), small things that answer when touched | no punishment, a photo of it looks good | difficulty curves, fights, points |
| Several players | what two people do to each other, and that it feels immediate at 150 ms | joining, leaving, one truth, words from strangers | rankings before there are players |
| A visual showpiece | one composition, one light, a slow camera ([light.md](light.md)) | calm edges, a frame time that holds | rules, menus, a second place |

"Wasted" means that it does not carry such a game. If it costs you next to nothing and disturbs nothing, that column does not concern you. The table describes games of one kind and of modest size. A request can sit between two rows: if one kind serves the other, take that one's floor only; **if the user wants both, take what carries from both rows**, and strike from the "wasted" column whatever the other row needs. In a large game with a campaign and a cockpit, the story film and the materials close up are not waste.

## The common floor

First own action within twenty seconds. Every action answered by picture and sound in the same moment. Text that can be read on the darkest and the brightest place. Volume, pause, restart in one press, and the second game works like the first. The click that closes a screen does nothing else (in three of four tank games a double click on "Try again" fired the first shell). A reload does not throw away ten minutes. After a defeat one line says what caused it. No crash on wrong keys or in a small window. Nothing by colour alone. The danger comes from inside the picture. One light and few colours that belong together. An ending that says it is one.

## How much fits

**Measure it, do not look it up.** Take the first real piece (the one that could sink the idea), note how long it took until it was good in the running game, and reckon from there; again at half-time. Nobody can tell you from outside, and what stood here before was already too small when it was written: a table allowed one pillar and only small things for an hour. Two makers read that, ignored it and were right: in under an hour they delivered a landscape with a village, eleven or more tanks that fight back, armour with thickness and angle, a picture that explains each hit, houses that fall, sound, a beginning and an end. All of it served one sentence. Take that as the floor of December 2026.

What does not change with speed:
- **Two or three pillars**, whether you have an hour or a month, because that is what a player remembers. They say where the best care goes, not what is dropped: everything the user named is made (step 5), and if they named five things, look for the sentence that makes them one. More strength goes into depth first: the same three, better than anybody has seen them. Then into more of the world.
- **What is there already, use**: an engine's global illumination, shadows and fog, a kit, a library. Switch it on, look, keep what helps.
- **Prove each heavy thing by itself**, in a small piece, before the game leans on it; several side by side if you have the hands.
- **Time to play the finished thing** from start to end. It is what every maker ran out of.

If the user names many wishes, order them by the sentence in step 2 and bring them in one after the other, first rough, so that the whole can be played, then each properly, until all are in; show the game whenever one is done. If time or allowance ends before that, say which are missing. "A little of everything" is the commonest way to a game nobody shows to a friend.

## Before you add something

Four questions, ten seconds:
1. Which of the three pillars does it serve, or is it floor? Neither: write it on the later list.
2. What does it push out, if anything: time, frames, the player's attention?
3. Would a stranger notice it at real size, at real speed? Make two pictures, or two short plays, with and without, and let somebody who does not know say which is better. If they cannot tell, take it out again: it still costs frames, tests and care.
4. Does the engine, or something you already have, do it? Turning on beats building.

And the other direction: a pillar that is still dull after the second honest try will not be saved by adding a third system. Change the pillar.

## Order

Risk first (what could sink the sentence in step 2), then the pillars in grey boxes, in a large game then one small piece at final quality, then the whole thing rough with its floor, then looks and sound, pillars first, then a whole run by fresh eyes, then the later list if there is time. Optimise only what was measured.

Four things that were missing in nearly every plan we have compared (eight plans, five judges), so write them down: **the minute by which a complete rough game exists**, from start to end (about half of the time; after it, nothing may break that run); **a fixed time for looking at pictures and measuring sound**, because it is always the first to be eaten; **the first thirty seconds** of somebody who just took the mouse, without you beside them; and **a reserve**, a tenth of the time that belongs to nothing yet, with the one thing named that shrinks first.

## What such a page looks like

One example, from a kind of game you are probably not making. Earlier this page had three about common wishes; fresh agents copied them, down to the numbers. Yours will look different.

> **Request:** "A game about a lighthouse radio operator, for a long train ride, on my old laptop."
> **Told to a friend:** "I had to choose which ship to answer."
> **Carry:** voices in the noise (sound, first of all: how clear, how far, how afraid); three calls at once and one microphone.
> **Floor:** subtitles, pause at any second, readable at half brightness, saves by itself, no graphics card needed.
> **Not in it:** walking about, ships one can see, weather as a simulation (it is heard), a second night before the first one holds. *Would change it:* a player who asks to look out of the window.
> **Shown by:** somebody plays with the picture switched off and still knows which ship is in trouble.

You would choose well without this page, too. What it is for comes later, when tools, kits and three hundred techniques lie within reach and each of them is a good idea.
