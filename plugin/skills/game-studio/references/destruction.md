# Things that come down

Kit: `kits/break/break_kit.js` (rules, no pictures, no libraries), `demo.html` (a street; a rocket hits the hotel by itself, keys 1 to 5 for more), `test.mjs` (12 checks, 15 seconds). Made and measured in December 2026; one small game was built with it in about 25 minutes (five houses to bring down inside a line), and what that taught stands below. Picture: `kits/pictures/break_hotel.webp`.

## How much of it does the game need?

| | Gives | Cost |
|---|---|---|
| marks, chips, dust where one hits (`kits/fx`) | every shot is answered | an hour |
| things that break into prepared pieces: crates, windows, a wall panel | the room remembers the fight | an hour or two |
| **a building with load in it** | supports go, it groans, sags, comes down: people tell others about it | this kit, or some days of your own |
| everything everywhere, dug and cut freely (small cubes) | the game *is* destruction | the most by far, and its own look |

The costs are those of December 2026, for comparing the rows with each other. If the user named falling buildings, buildings fall: third row. If it is your own idea and not one of the things that carry the game ([focus.md](focus.md)), the first or second row does it.

## What makes people stare

Looked at in the best known example of the day, a browser game with a city street [R], and learned again while building the kit:

1. **Before the hit the house is a clean, detailed house** in a street with signs, lamps and parked cars. Destruction is only as good as what is destroyed.
2. **It hesitates.** Load looks for another way, overloaded joints creep, a groan, 10 to 25 centimetres of sagging; then it goes. All at once looks like a switch.
3. **The sagging part tears off as one body** and breaks where it lands. Before that rule the house crumbled brick by brick, like sand. Equal cubes look poor for the same reason.
4. **Inside there is an inside**: rooms, floors, raw core behind the paint, wallpaper, carpet. Torn edges come from splitting the pieces at the rim first and loosening them afterwards.
5. **Sizes differ**: slabs, beams, panels, shards, bricks, crumbs. And the heap stays; a car gets its roof pressed in.
6. **Little dust, short, near the ground.** Too much hides the very thing people came to see.
7. In real demolitions the building *sits down*: the top stays whole longest, the front peels off in sheets, dust shoots out of windows floor by floor before it rolls along the street, last pieces roll for seconds. Compare strips of eight pictures with that.

## Using the kit

```js
const w = BreakKit({seed: 1});
const h = w.build(BreakKit.frame({floors: 5, bays: [5, 3], bay: [4.1, 4.3], facade: 'brick', seed: 3}), {at: [0, 0, -14], yaw: 0});
w.advance(dt);  w.blast([8, 1.7, -8], 1, 3.1);
for (const e of w.drain()) play(e.type, e.pos);          // groan, snap, crack, shatter, impact, dust, dent, fall, settled
if (!w.solid(x, y, z)) walk();                           // figures and path-finding know what is gone
```

- Builders: `frame`, `tower`, `tank` (on legs), `bridge`, `wall`. Your own: `{pieces: [{pos, size, mat, role, anchored}], bonds}`; without `bonds`, touching faces hold together. At least one piece must be `anchored`.
- Tools: `blast`, `hit`, `cut`, `quake`, `pusher` (a ball or vehicle that the game moves; `r.lost` says how much force it has spent).
- Strength follows load: when a house is built, the kit works out what each joint carries and lets it bear 1.7 to 2 times that. So any size stands, one missing inner pillar is borne, a third of them is not. `safety` and `over` set how easily it falls, `creep` and `tear` how long it hesitates.
- Drawing: 12 numbers for each piece (middle, three axes) and half sizes; the class `View` in `demo.html` does it for `light_kit.js` and can be copied; for three.js or an engine fill an instanced mesh with the same numbers.

## What the first game taught

- **Outcomes are chaotic.** Another `seed`, or a car moved by a metre, turns a win into a loss; the same seed and the same calls repeat exactly, in Node and in the browser. So choose the seed for each level, leave room to spare, and play every level by script with right, nearly right and wrong plans before a person does: rules alone run at 3 to 6 ms a step without pictures.
- "Is it down?" is a question of height. `w.destroyed(h)` counts what has come loose, and a house that stands loose as one body already says 96 %.
- A house sits down more than it tips: with one side of five floors cut, the middle of the rubble moves about 2 m. A tower tips about 5 m with 4 of 10 blocks cut; with 2 or 3 it can go anywhere.
- With the default `least: .3` a small house stands on two corners of four; `.1` makes each pillar matter.
- One pillar only: `blast` with power .6, radius .9 and `shock: .3`; the default cracks everything near it.
- Tell the player what a pillar carries, in tonnes, before the charge is set, and afterwards in one line why it fell as it did. About half the dust of the demo is right for a single house. Single pieces can fly 70 m and more: ignore what lies far off.

## Numbers, and what is not in it yet

3,161 pieces with about 970 moving: 5.5 to 5.9 ms a step on an eight-core desktop. The demo ran at 48 to 62 frames a second at 1920x1080 on a strong card while a corner fell. A wrecking ball of 7 tonnes took down about a third of a house of five floors in 14 seconds (rules only, without pictures; `w.destroyed(h)` counts one house, without a number the whole street). 500 bodies move at once, the smallest beyond that turn to dust: raise the number, or move the sums to the graphics card, if your machine carries it. Not in it yet: small pieces that push each other while they move (they pass through, so the heap is smaller than the house was), ground that is not flat. In one of six seeds some pieces still moved after 20 seconds. The tuning is touchy: change one number, run `node test.mjs`. Never checked: the sounds by ear, a vehicle driving in, the fall of the bridge and wall builders, weak computers.

**In an engine** take its own: Chaos geometry collections in Unreal; elsewhere pieces cut beforehand, joined by joints or by your own load rule from this kit. The rules of this kit repeat exactly from the same seed; do not count on that from an engine's own physics on two machines, there one machine decides and sends what broke (general knowledge, not tried). Path-finding, saving and network play must know what is gone; decide that before the first explosion.
