# Craft: techniques that paid off, and some that failed

For every genre. Stories, mysteries and generated puzzles are in [stories-and-puzzles.md](stories-and-puzzles.md), and what differs from genre to genre is in [genres.md](genres.md). Take what fits. Judgements of beauty here are by agents, not yet by players. "Paid" means generated through a paid service. The part about pictures is for games with painted or generated art; if everything is made in code, go on to "Motion and feel", and see [small-games.md](small-games.md) and [light.md](light.md) for pictures and sound from code.

## Pictures

**Ask for the whole thing first.** What follows was found with image models that painted well and were inexact: lettering, equal scale, a true pixel grid, layers that line up. Order one finished piece directly, with every exact demand in the order. What comes back right needs none of the detours below ([dated.md](dated.md) has the tests); what does not, does.

**One target before any pipeline.** For each family (building, person, room, thing) paint or generate one picture you would be proud of, and only then decide how to produce the rest. The portrait team built 585 layers in code before somebody made a painted target in a few minutes; everything was then replaced. About 635 tool calls went before the 149 that solved it.

**Divide the labour.** The image model does what it does well (then: texture, light, character). Code does what must be exact and does not come out exact (then: size, palette, lettering, anchors, motion, night glow, variants). This was behind all the good art here.

**Sheets instead of single pictures.** One prompt with N numbered objects in a grid, very wide gaps, flat loud background, fixed style text, signs blank, nothing that will move. State proportions in words ("door one fifth of the height"). 38 sheets for $1.64 became 14 buildings and 327 props. Then `pixels.py cut`, and a line-up beside a person, by day and by night.

**One family from one reference.** For parts that must fit together (hair on heads, clothes on bodies): generate one bare base. Order every other sheet with that base as the *only* reference and the words "draw that EXACT same bust, same grid positions, same size". Use loud code colours for what will be recoloured. A layer is whatever differs from the base. 14 sheets, $0.59, 45 minutes, aligned to the pixel. Text-only prompts drifted in scale; new heads never fitted old hair, so replace a family as a whole.

**Fit a painting to a layout.** Draw the layout in flat colours, let the model paint over that sketch with a finished picture as style reference, then measure the result against the sketch. Rooms drawn in code looked plain; painted over, they did not. Judge density and composition while it is still grey boxes: later the positions are fixed.

**Change with masks, not by repainting.** For a variant of a face (glasses off, other mood) replace only the pixels concerned. Everything else stays identical, and nobody sees a jump.

**Free variety from one source.** Palette swaps, a second state of the whole world (season, damage, night) made by code from the same pictures, with the same collision, a crop of the real room behind an open door. The second state cost nothing, and the director called its first appearance the best moment of the game.

**What one's own eyes miss.** Four makers opened about 970 pictures, mostly of what they had just changed, enlarged. They missed text running off signs, huts in complete darkness and the same hallway behind fifteen doors. Look at whole scenes in the game at real size. Count what can be counted (text margins, lit windows, people inside walls). Let somebody else say what a picture *means*: a ship's mast at night read as a cross on a grave.

**Rooms.** One thing a stranger would photograph, everything else built around it; one line about who lives here and what just happened.

## Motion and feel
- Watch it move, at real speed. If you only see stills, make strips (`engine.py play --do "... strip run 8 0.08"`), and measure: on a fast monitor the player's figure stood still on 58 percent of the drawn frames, because movement ran on the physics clock.
- (From the studio's feel notes; not tried on people.) Forgiveness that players feel and never notice: accept a press up to about 0.12 s early, a jump up to 0.1 s late, targets a few pixels larger than they look. But the press that closes a dialogue must not open the next one.
- Weight: a freeze of 0.08 to 0.12 s at a single heavy impact while the sound runs on (not for rapid fire, races or games over a network); doors and drawers ease over 0.2 to 0.3 s.
- Judge rhythm against the time of the playing sound, never against a frame counter.
- Settings for shake, flashes and reduced motion from the start; every colour signal also as shape or word.

## Sound
Hear it, if you can: that beats every line below. Nobody in this studio could, so it measured:
- One sentence per effect: what makes it, what it does, how it ends, how many seconds, "no music, no voice". 432 effects and 80 loops for under $4.
- Trim silence at the start to under 10 ms, or every press feels late. Set levels from measured loudness, one target for all effects, repeated ones (steps, cursor) 3 to 6 dB lower.
- A listening model describes each take *without being told what it should be*; compare. First test the listener on sounds you know: one was useless, and the good one could not judge harmony.
- Mechanical clicks from synthesis sounded electronic; cutting and pitching generated recordings worked.
- Loops: count how often a player will hear them. An 84-second song covered a whole game until a critic did the sum. End loops on a bar, and fold the tail over the start.
- Not heard by you? Give the user a list of ten files to listen to first.

## Small games inside the game
The clearest gains came from building them out of the real world of the game (its creek, its props) and from sections that each teach one thing. More time alone did not do it: the one that got two to four times as long still looked flat. Ask the maker for an honest ranking, worst first; it became the order of the next round.
