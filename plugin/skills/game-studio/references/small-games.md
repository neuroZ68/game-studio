# A small game, alone

From 26 test runs in December 2026: eight briefs for browser games of five to fifteen minutes (a lighthouse, a bakery mystery, a museum at night, a shooter, two strategy games, a flight simulator, a tank battle), given to fresh agents, half of them with earlier versions of this plugin. All 26 delivered a complete game in 36 to 83 minutes. That was their pace; yours may be another. What follows is what they had in common, what went wrong, and what they wished for afterwards.

## Your first idea is everybody's first idea

Agents who cannot see each other make nearly the same game. Four lighthouses: ships that follow the beam, a foghorn on click, a red and a green harbour lamp, a storm; three had the same title. Four bakery mysteries: in three the thief was the helpful assistant who writes the notes. The one that all three judges put first had asked who the *player* is. Four tank games: four times the same American tank in Germany in the spring of 1945, a village, and a Tiger at the end; two bore the same title, the two others nearly the same, and in each pair one maker had read this paragraph. One of them, asked why, said that the user had already named the idea. The user had named a tank and a village, and nothing of the rest.

"Drop your first idea" helps only halfway. For a museum at night, both makers who had read it dropped the torch and the things that must be back in place by dawn, and both arrived at living shadows. Judges liked that idea a little better and still put one of the torch games first. An idea is worth something; care is worth at least as much.

What gave variety was to make the idea a question of its own, before any code. Twelve fresh agents, asked only for title, hand, heart and ending of that museum game, needed 41 seconds, and none of them proposed the torch: a code of knocks on the glass, a bandage that somebody pulls at the other end, a guard who must pose as the missing exhibit, a hiccup that swaps the weights of things. So start three `idea-maker` agents in one message and add your own; what two of them share is everybody's. It was the same with the tank game: asked only for the idea, six fresh agents gave five different ones, none of them the one that all four makers had built. (Whether games made from such ideas are better was not tried.) A detail from the user's own life beats all of this, if you can ask for one. And where the user has said who one is, what happens and how it ends, that is the idea; be original inside it.

**A new idea has no proven controls.** One of the judges found the shadows fiddly to handle. Try the one new movement with grey shapes before you write its story, first with a script that is clumsy, then with somebody fresh.

**One page, one round of questions.** If the person is there, ask at most eight things, each with the answer you recommend, then write the page of [brief.md](brief.md): two or three minutes, and it holds the lines that thin games lack, above all the first minute and the first trouble. After they have played: [after-play.md](after-play.md).

## A route

The times are those of an hour's work then. Read them as shares; the order is what matters.

| About | What | Why then |
|---|---|---|
| first minute | three `idea-maker` agents at once, while you read | otherwise you build the first idea, and it is everybody's |
| to 10 min | the heart (above); the rules as plain code without pictures; a bot that plays them badly, middling and well | the numbers for "gets harder" and "a careless player still reaches the end" come before the art. **Include a player who does nothing**, and repeat it after the last change: in two of four action games doing nothing scored as well as playing |
| for a story | the bare script to a naive reader, one scene at a time, **before anything is drawn** | one maker did this at the 25th minute and could still change the plot; two others learned after everything was drawn that their culprit could be guessed from the first room, and patched |
| 10 to 25 | the look of one moment, seen in the running game; then the rest of the pictures, sound, text | one maker drew eight scenes before judging the first; that it went well was luck |
| by 25 | played from the title to the ending with real clicks | found here: a crash in the finale, a click area lying over a person whom one must talk to, two conversations started by one click |
| **half-time** | **a first-time player, limited to 10 to 15 minutes.** Start them in the background if your tool can do that, or the call blocks you for that time: all four makers of the last two rounds who did this lost seven to eleven minutes of their hour. If it cannot, give them six minutes and your two most important scenes, or start them together with another helper, so that the waiting pays twice. Let the game open at any chapter by a switch, so that a second one can begin in the middle: the first seldom reaches the end | seven of the eight makers who were asked afterwards called it the most useful step. In the first four runs it came late, took up to 17 minutes, and left no time to try the repairs on somebody fresh |
| then | repairs, worst first; then a fresh pair of eyes on **the repair itself** | a tester could not follow "hold your light on the flame". The maker changed the colour of the flame and checked it with a script that knew the right spot. Two of three later players aimed at the flame, as told, and nothing happened: only the rock under it counted |
| | accept whatever looks right to the eye | a fish that looked like a fish was refused, because it was not the planned one. A bot that knows the answer cannot find this |
| last 10 | a whole run at real speed from the file as the user will open it, **after the last change to the rules**; **then "play again" without reloading**, after a win and after giving up; small window; reload; pause; each ending; then the request once more, sentence by sentence | three makers had meant to do the last one and did not. The tank game that a judge liked best was dead at the second start, every time: its bot and its tester had each played it once. Another maker had made the enemies stronger after the only complete run |

## Playing a real-time game that is quicker than you

Can you play it at full speed, with your own eyes and hand? Then do that first; it tells more than everything below. If each look takes you seconds, the ships do not wait. Then, in this order: a clumsy bot plays while you record pictures and read them; you play the important minute yourself with the clock stopped between looks; a first-time player does the same; and the user gets sliders (`tune.js`) for what only a hand can feel. What helped with it:
- `web_play.mjs` can stop the game's clock while you think (`pause`, `resume`), or play a long scripted stretch in one call. Give the same tool to a first-time player.
- Let a bot play and record a picture every few seconds (`record` in the same tool); a first-time player reads them in order. It then says much about clarity and nothing about the hand.
- `speed 6` runs the game's clock faster in many small steps, so that the physics and a bot inside the page still behave as at normal speed. Good for "does it reach the end?".
- A bot that sends its input from outside distorts the difficulty when the game is speeded up, because it then reacts more rarely. At 2.6 times the speed one lost six of seven ships and the maker eased the game partly because of it. Use it to find crashes. Judge difficulty at real speed or in the plain rules.

"Feels good in the hand" can be checked in part: time from input to the first changed frame; strips of the first half second; whether the thing under the pointer moves at once although the heavy thing follows slowly; whether a slightly wrong press is forgiven. The rest needs a hand.

## Sound made purely in code

`kits/sound/sound_kit.js` was made after two makers had asked for it: 54 sounds (guns, blasts, impacts, steps, engine, weather, places, menu), distance that makes things quieter, duller and later, volumes by group, warnings that push the rest down, a limiter, and a quiet music bed with a tension that a game can move.

    const snd = SoundKit();  snd.play('shot', {pos});  const h = snd.loop('engine', {pos}); h.set({rpm:3200, load:.7});  snd.listener(eye, forward);
    fx.onSound = snd.fx;     // every effect of fx_kit.js gets its sound

Its levels were measured against each other (`node measure.mjs`, or open `measure.html`), and **nobody has listened to it**. If you can hear, listen first and repair what is wrong. Else: `node measure.mjs` for the levels, `sound` in `web_play.mjs` for the running game (nothing silent, nothing clipped, warnings above the music), and ask the user to spend two minutes with `kits/sound/demo.html`, or with your game, and to name the three worst; the table at the top of the file is made to be changed. Single sounds are rendered ahead and kept (`await snd.prepare(['shot','boom'])` on a loading screen); a very busy scene took a fifth of one processor core here, most of it for engines, weather and music. Give it `max:12` on phones, where it was never tried. If you write your own, or have recordings, the rest of this section still holds.

Nearly every first mix here had the same fault: voices, clicks, steps and warning bells drowned under music or sea, by 10 to 20 dB. Measure again after the correction. Write the sound engine so that it takes the audio context as a parameter. Then it can also be given an `OfflineAudioContext`: render each piece of music and each effect by itself, measure loudness, peak and the silence at the start, and set the levels from that list. (`sound` in `web_play.mjs` listens to the running game instead; use both.) A warning must stand clearly above the music at its loudest place. Put a limiter at the end. Browsers start sound only after the first click.

## Pictures made purely in code

Two ways that came out well, without one generated picture (others may suit your game better):
- **A small 3D scene** in plain WebGL: models of few faces built by code, one warm light against blue, fog in which the beam can be seen, reflections on the water, and a colour plan from dusk to dawn. About one or two milliseconds a frame on a good graphics card. Let the picture get coarser by itself on a slow one, and try it once without a graphics card.
- **Flat shapes with a material.** Draw people and places as SVG in code. Then render them *once* in the unseen browser with a paper filter (edges bent a little by noise, grain, a soft shadow under each layer), add some glow, and pack the results into the page as WebP, 4 to 6 MB. Shapes that were drawn live, without a material, got lower marks for looks.

Give the palette a reason that belongs to this game, and look at one finished moment at real size before you draw the other eight scenes.

## Say at the end
How to start it, where the file is and that it should be copied out of a temporary folder; what is missing or broken; what you guessed; what you could not hear, feel or try; that no person has played it yet. An example is in [examples.md](examples.md). Then ask for the best and the worst moment.
