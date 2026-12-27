# Real-time strategy: base, army, map, rival

Where this comes from: strategy games made by fresh agents in December 2026, some with this plugin and some without. First two about ant colonies; judges found the strategy **weaker in the one made with an earlier version of this plugin**, whose maker had been told to measure the balance and did. So both were taken apart and played against themselves some hundreds of times. Below, A is the weaker one and B the better. Where a line comes from elsewhere, there is a link.

You know the genre. What went wrong was not missing knowledge, it was a question nobody asked in time. **And one warning from the makers after them: whatever this page describes gets copied, down to the numbers.** Three of the four next games, with and without the page, let the player hold glowing points on the floor. So it tells you what to test, and is vague on purpose about what others built.

## Before the rules are written: four decisions that no tuning repairs

**Where is victory made?** In A, mostly at home: whoever had more in store at nightfall. In B it also grew out on the map, in the sight of both, all the time. In A the lead in ground changed hands 0 times in a typical match, in B 3 times. Ask of your design: *why must I leave home in the next minute, and what do I lose if I don't?* If the honest answer is "later, for the attack", two people are playing alone beside each other. Holding marked points is the first answer everybody finds. Others, to loosen the mind: something valuable that moves; a road that must stay open; a resource that wanders with weather or time; a thing that only grows where nobody fights; a neutral third party to be won over; ground that is changed by whoever crosses it. Best is the one that only your world has. This question is the part of the page that has shown an effect: in the next four games, the two makers who had read it let the goal wander or fall into the battle, the two others built fixed points. A judge who played them only for the strategy gave the maps 9, 9, 6 and 6, and wrote about one of the fixed ones that minute eight resembled minute three.

**What is saved money worth?** In A the fuller larder won at nightfall, so every ant raised was a step away from victory. A colony that raised no more fighters and dug nothing after minute eight won 54 percent of its matches against one that played on. In B the same trick won 4 percent. Unspent money should never be the score, not even as a tie-break. Count what can no longer be spent: ground held, things delivered for good, enemies beaten.

**What competes for the same coin?** Workers, fighters, better fighters, ground: each should be the right answer at some moment and the wrong one at another. With one resource, all of it near home, only the order of purchases was left (A). A second one that lies out in the open and is needed for the stronger things gave the map a reason (B).

**How does it end, once it is decided?** In A a typical match went on for 4 minutes after the loser's army was gone, in B for 2½. One judge called this the weakest moment of both games; for the other, the weakest in A were the minutes of watching food pile up with nothing that forced them to act. What helps: walls that hold early and hardly matter late ([McCole 2020](https://waywardstrategy.com/2020/07/06/anti-snowball-design/)); a unit made for breaking buildings; no healing nest; a rival that throws everything into one last attack or gives up with a sentence, and lets the player choose to play on.

And before all of that: what is the one thing that armies do only in this game? In the ant games judges remembered one moment in which both sides had their hands on the same thing at the same time. Find yours, try it with grey shapes first, and let the victory hang on it.

## Keeping it open after the first lost battle

A lead has to be worth something, and one lost fight should not be the end. Means that players hardly notice as a punishment: survivors that get away and heal; a price for a large army that rises gradually and not in steps; a limit on army size, so that the leader must use the lead before it melts; ground that three cheap units can take back while the big army is elsewhere; something left behind on the battlefield. Making the loser visibly stronger is resented. ([McCole](https://waywardstrategy.com/2020/07/06/anti-snowball-design/), [Casteel 2017](https://www.gamedeveloper.com/design/the-balance-of-power-progression-and-equilibrium-in-real-time-strategy-games).) In A and B alike the later winner had been behind by a third in four to five of ten matches, and one judge praised B for two matches that turned round.

## What beats what: say it, then let them fight

Both games told the player that the shooting ant beats the soldier. **At equal cost it lost.** In B it lost every single fight, with five ants or with twenty-five; in A between two thirds and all of them. B's giant beat everything. A's advice to mix the kinds lost to soldiers alone. Neither maker nor any judge had noticed. It took 13 seconds to find out:

`tournament.py --plans soldier,archer,rider,soldier+archer+rider --no-mirror -- node duel.mjs {a} {b} {seed}`

where `duel.mjs` puts two armies of the same price into the open field, sends both forward and prints who is left. Run it for a small and a large army (shooters gain with numbers, and so does whoever gets round the side) and again in a narrow place. Price, room in the population and the time to raise a unit are three different costs: look at all three. Then correct either the numbers or the sentence on the help page, and run it **once more on the final rules**: a later maker repaired this and still delivered a help page with one false line, because the last change of a price came after the last test. A shooter that is meant to win only behind a front line is fine, if the page says so.

For an army one orders, few kinds with clearly different jobs are better than many (a garage one climbs into may be fuller): StarCraft II dropped units because their role overlapped with another ([interview, 2011](https://www.gamedeveloper.com/design/interview-making-the-fun-meant-taking-out-the-fun-in-i-starcraft-ii-i-)). Tell them apart by outline and way of moving, at the farthest zoom, in a crowd, and by team without relying on colour alone. Each judge complained about this in one of the games.

## The rival

It takes longest to get right, so it should play its first whole match before anything is drawn. Questions the better one had an answer to:
- What does it **know**? Only what its units saw, and that fades. An enemy it has not seen counts as growing, not as absent.
- How does it **choose** what to do next, and what comes before everything else? (Stopping a victory that is about to happen.) Is it ever in two places at once?
- When does it **break off** a fight, how does it gather again, do new units walk to the front in groups or one by one into death?
- Does it **use every way to win itself**, and does it react when the player comes close to one? A sat on 2,397 unspent food while the player was winning. In a later game the player's army was dead and the enemy stood in the base with up to 36 fighters, hitting whatever was nearest and hardly the one building that was about to win the match for the player. A second judge won that way twice in three tries on the hardest level, sitting at home. So play each way to win once from a hopeless position, and once by a player who does nothing else: both should fail.
- When does it **give up**? One offered its surrender after less than five minutes, at nil-nil, to a player who had not left home. A rule about army sizes alone does that; ask also who is ahead in what decides the match.
- How would a player notice that this rival is somebody?
- It pays what the player pays and sees what its units see. If a level gets a gift, say so in the menu.

**After its army is gone** it rebuilds behind its walls, tries something else or concedes. In A, on the middle level, it had no fighters for nearly three minutes and simply waited for the end.

**Levels.** Slower decisions, fewer things at once, later attacks and small mistakes make an easier rival; a smaller army alone makes a dull one. Three numbers per level: how often it beats the level below (`--ladder`); when an idle player loses; how a scripted beginner fares (raises workers, sends everybody at once, looks every ten seconds). In A the three levels needed 604, 576 and 599 seconds for an idle player: the word in the menu changed, the pressure did not. In B it was 589, 470 and 457. The hardest level of A beat the middle one in 6 of 10 matches, that of B in 12 of 14. The easy level is the one that nobody plays before delivery: in a later game it was called "slow and forgiving" and flattened two judges in six or seven minutes. Let the scripted beginner play there too, and win.

## The hand

A player gives an order every one or two seconds and several per second in battle. In Age of Empires a delay of a quarter of a second went unnoticed, and a steady delay was better than a changing one ([Bettner and Terrano, 2001](https://www.gamedeveloper.com/programming/1500-archers-on-a-28-8-network-programming-in-age-of-empires-and-beyond)). So answer in the same frame with a sound and a mark on the ground, whatever the units need to get going.

Faults found in these two games, all small, all noticed:
- Everything that can be bought needs a key, and rows must not move while one is clicking. One game's building menu had neither.
- "Attack-walk" without a leash: the army chased one fleeing ant across the map, away from what it was guarding.
- "Select all fighters" with none alive kept the old selection, and the next order sent the workers to war.
- The key that jumps to the last event went to a treasure while the message said that the nest was under attack. Jump to the most urgent one.
- Panels covered the scores in a small window. A hint stayed up for the whole match. Help lay under the pause screen.
- Buttons for units and buildings with a picture and a price, and no name until the mouse rests on them (two of four later games).
- "No room there" on ground where the game itself had put a marker: the reason was that nobody had explored it yet. A refusal should name its reason.
- A heap ran out, its workers stood still, and the key for idle ones picked them one at a time.
- A key pressed directly after a selection was lost. `Ctrl` with a number belongs to the browser: offer another way to make groups.

Then the usual ones: new workers start working by themselves, idle ones are counted on the screen and have a key, and so does "show me my base"; box and double-click selection, numbered groups, queued orders with Shift, a rally point that also takes a resource, right-click that does the sensible thing, map in the corner that can be clicked and ordered on.

## Many units

Forty through a gap, there and back, and into a corner; then carrying, fighting and building in the same gap. One shared field of directions per goal and a gentle push between bodies was enough for a hundred units in both games (the size they needed, not a limit; for thousands: sums on several cores or on the graphics card, far groups as one). What makes a crowd look stupid is usually memory, not the path: a unit that decides anew in each step undoes its own evasion ([Pottinger, 1999](https://www.gamedeveloper.com/programming/coordinated-unit-movement)); a group that never agrees it has arrived; two that wait for each other. Count those who have not moved for five seconds although they have an order.

## The numbers, and what they looked like

Let the match write a diary (army, unspent money, earnings, losses, ground held, every five seconds) and give it to `tournament.py`; the format is in its `--help`. It then reports the shape of the matches beside who won. Start while everything is still grey, repeat after every change of a price; with `--limit 50` it stops after a minute with what it has.

| | A | B |
|---|---|---|
| one plan against the others | one won 89 percent | one won 85 percent |
| stronger army at a quarter of the match wins | 59 % | 44 % |
| the same at half | 86 % | 95 % |
| lead in ground changes hands | 0 times | 3 times |
| goes on after the loser's army is gone | 247 s | 152 s |
| a side that stops spending half-way wins | 54 % | 4 % |
| fights per match | 3 | 2 |

Not a table of targets. The first three rows look alike in both games: balance between plans, which the maker of A had worked on, was not what separated them. The next three were. So besides the plans one thinks of (rush, economy, defence, mixed, a sprint for each way to win) let these play, in a run of their own: **one who stops spending, one who never leaves home, one who does nothing.** If any of them does well, something is missing.

What later makers found with it in the first twenty minutes: a rush that won every single match; a "normal" level that lost two of three to "easy"; a unit that lost to its own prey by half its strength; a map or an order of updating that let one side win two of three with equal plans. So test the two **sides** first, with one plan against itself, before you tune anything else, and never change the rules while a series is running. Look also at *how* matches are won: in one game all three ways worked, and three of four matches were still decided at the enemy's front door. How tough a home is sets the length of a match more than anything else.

An honest word about this page: four more games were made from one new request, two with it and two without. Two of three blind judges put both games made with it in front, the third put one made without it first (average place 1.8 against 3.2). Measured in the way above there was no difference: in all four the saver won no more than 6 of 100, ground changed hands 2 to 4 times, and an idle player lost within ten minutes or so. The best numbers of all, and the only help page without a false line, belonged to a game made *without* this page, by a maker who had let equal armies fight each other from the start. So the first question and the tests are what counts.

A bot does not know whether waiting is dull. Have somebody fresh play the middle level with the clock running and ask what they were doing in minute three and in minute eight.

## Where the time goes

(Shares of a small game's time; in a large one the same order, act by act.) Rules, two sides and the first whole match without pictures in the first quarter of the time; duels, the idle one and the saver before the middle; then pictures, hand and sound; a fresh player at half-time; the last sixth for one match at real speed, from the title to the end screen. Both test games were good at the start (hints that react to what the player does, everything explained in one match) and both judges praised it. What was missing came after minute eight, where no maker had been.

## Relatives

- **Without a base** (tactics in real time): the units are the money. Losing one should hurt and not end it; the next group arrives by a clock or by ground held.
- **Tower defence**: the four decisions still hold. Is there a reason to sell, to move, to call the next wave early? Let the saver and the idle one play here first.
- **Very large armies**: orders to groups first, single units when the player comes near; the picture from far away has to hold by itself.
- **The player climbs into a unit** (general knowledge, not tried): then it is two whole games in one world. One scale and one set of rules for both, or the tank one drives is another tank than the one one ordered. What does the army do meanwhile? Orders go on, a lieutenant asks. Why climb in, and why out again: each view must see something that the other does not. The way in and out is one movement without a cut. Balance twice: a good driver should turn a fight, not the war.
- **People against people**: the simulation runs in step from the same orders, or a server holds the truth. Decide before the first rule, and never use the computer's clock or unordered random numbers inside the rules. That also makes every match repeatable for you.
- **Armies, cockpits and falling houses over the network** (general knowledge, not tried) need a mixture. One machine holds the truth. Armies: orders go up, positions come back a few times a second and only for what somebody can see, drawn smoothly between. The vehicle one steers oneself: answered at once on the own machine and corrected softly by the server. Shells: an event with place, direction and time, everybody computes the flight, the server decides the hit. Houses: the list of broken joints, or the event with its seed if the collapse is exactly repeatable; dust and crumbs each machine makes for itself. Prove it in grey with two copies, 150 ms of delay and some loss before anything is drawn: it decides how all other code is written.
