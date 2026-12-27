# People: whole figures that walk, look and talk

The aim: somebody the player believes, from 60 centimetres while talking and from behind while walking. Players look at the face first, then at hair, hands, hems and shoes, and at how somebody stands. Spend your time on **who this is**; the ways below only save you the rest.

**A good face over poor clothes was the commonest fault**, so plan the clothes and shoes as work of their own. What finally convinced: the best face and the best clothes, by two different makers, on one body.

## Which way

None of them is settled. **Your own hand first:** shape one head, put it into the engine at 60 cm in side light, a photograph beside it, and ask a stranger what gives it away. If it holds, there is nothing to install and no licence to accept: go on with "By your own hand". If it does not, compare it with one of the ways below. (In December 2026 the generators won for realistic people, and freely shaped figures for stylised ones: [record.md](record.md).)

| You want | Way | Know before |
|---|---|---|
| realistic adults, close to the camera, faces that act | **Humanoit** (`kits/people/humanoit.mjs`) | the body and face are Epic's MetaHuman data: Epic's licence applies to every export (free below 1 million dollars per product, a share above; raw characters never in a tool or asset pack you give away). **The person accepts it, not you**, and the window comes again in every new browser folder: ask before the work is handed out. Version 1.2 makes adults only |
| realistic to plain people without strings, crowds, children, old people | **MPFB** in Blender (`kits/people/mpfb_person.py`) | bodies and packs CC0, free for everything; faces plainer, hair and clothes of an older kind (version 2.0.18): look whether hair and clothes should be your own |
| stylised heroes for a family game | shape them yourself: [models.md](models.md), "People" | one drawn idea, shaped freely, beat a ready body; these generators were not tried for it |
| fingers that hold, wave, point | **Handcraft** (64 movements, MIT) | fits any skeleton with bones named like Unreal's; both ways above have them |

Installing any of them is a download on the person's computer: name file, source, size and licence, ask, then do it. What is where: [dated.md](dated.md).

## By your own hand

What the figure needs so that everything else on this page fits it: metres, feet on zero, bones named like Unreal's, Mixamo's or Godot's (then ready movements, the tailor and Handcraft fit), at most the number of weights per point that your engine takes, and face shapes with the 52 usual names (`jawOpen`, `eyeBlinkLeft`, `mouthSmileLeft` ...), so that recorded faces can drive it. In which order eyes notice faults, and numbers for eyes, skin, hair and lips: [realism.md](realism.md), "A person". Lids that close over the eyeball, a mouth with an inside, and a neck, shoulders and elbows that keep their volume in motion are what a ready body would have given you.

## Humanoit, step by step

1. `humanoit.mjs serve`, then `humanoit.mjs open Evan` (man) or `open Petite` (woman), both left running. Then `tools`, `guide hair`, `controls beard`: 2,868 sliders, each with its range.
2. **Write the steps into a file** and run it with `do`; the figure can be built again in a minute and changed in one place. Order: body and age of the shape, face, skin, eyes, hair, beard, clothes. After each group a picture: `["capture",{"angle":"triptych","focus":"head","width":1536,"height":512},"head.png"]`; `focus` full, head, eyes, hands.
3. A person, not the default: move at least a dozen face sliders by 20 to 60, a few against each other (long nose, thin lips, large ears), brows and lids most of all; make left and right differ a little (`anatomy.left.`, `anatomy.right.`).
4. Beard and brows: `appearance.faceFidelity` 1, then density, length in mm, curl, grey (`beardGray` 60 to 80; the colour below it darker than you think, or it turns snow white). For the game export set `appearance.fiberOutput` 0 (real hairs; 1 paints them flat on the skin), `beardDensity` about 45 and `beardDiameterMm` 0.2: fewer, thicker. The hairs arrive as flat ribbons turned at random: **half of them look black in the engine.** Turn every ribbon's flat side outwards (normals away from the head) and give each one a back side of its own that is lit from outside as well; the material switch "two-sided" alone turns them black at the outline in Godot.
5. Clothes: `call list_outfit` shows what there is (young street wear) and what can be changed: dye, fit, material. Plain pieces survive slimming (jumper, cap, boots); **trousers with straps, laces and pockets turn into shards**: do not take them, or give them half of all triangles. A coat, a uniform, work clothes: make them yourself, see "Clothes".
6. `["export",{"preset":"game","name":"NAME","textureSize":2048,"boneNames":"godot"}]` (also `ue5`, `mixamo`, `plain`). The first time it stops at Epic's terms: show them to the person, `license` only after their yes; `cancel` closes the dialog. Result: 52 bones, 51 face shapes (jawOpen, eyeBlinkLeft, mouthSmileLeft ...), but 300,000 to 1,000,000 triangles, no body movement, and boots that end 3 to 4 cm below zero.
7. `python glbclean.py in.glb clean.glb MASK=cards,lash,brow,fuzz` (private data out that Blender stumbles over; transparency right), then `slim.py` in Blender: a million triangles to 180,000 in 48 seconds, all face shapes kept. Teeth alone are 167,000: give them 5,000 to 15,000, then look at them: the light ones may mix the colours of tooth and gum; carry the colour over by place and direction.
8. **Closed eyes that look like white eyeballs:** face shapes that carry positions but no surface directions are lit as if the eye were open: a pale bulge with a dark rim. Blender works the directions out again, so there it looks right; look at a blink in the engine. Export the shapes with their normals (`export_morph_normal`; `slim.py` does), paint the closed lid a little darker than the cheek, darkest at the lashes.
9. The game export paints a long-sleeved base layer over the arms. For bare arms, put a top **and** trousers on in the editor before the export: then it goes away.
10. Movements on the slim file (its `.blend` lies beside it), then photograph it in the engine.

**Old people:** the default skin is young; a man of seventy looks forty with a white beard. First the form: `anatomy.left.` and `.right.` smileLine, tearTrough, lidHood, jowlPad, sunken cheeks and temples, `skin.skinLines`; then paint wrinkles into colour and normal picture **by their place in 3D, not on the flat picture** (it is cut into many small pieces): 109 lines on forehead, eyes, mouth and neck made the face that won. Half as deep as you think: carved ones were the main complaint about the other old man.

## MPFB, step by step

`person.json` says who; `mpfb_person.py` builds, moves the face shapes onto lashes, brows, teeth and beard, takes away hidden skin and exports. Then `glbclean.py old.glb out.glb MASK=brow,lash,hair-name,beard-name`: **without it every material arrives half transparent** and the figure is seen through. Eyes: `low-poly`; the `high-poly` ones have a clear shell that turns white in the engine. The skeleton has no bones for eyes and jaw: add two eye bones, open the jaw with the face shapes. Strongly hollow cheeks (`cheek-volume-decr`) let the mouth cavity poke through. Clothes stick through each other (the wool trousers through the fisherman jumper at the waist): make the inner piece smaller. Judges liked the old, bent, characterful body and head; they disliked hair cards "like straw", tufts under the nose and in the ear, wrinkles cut like grooves, a coat like clay. So: own hair, softer lines, own clothes.

## Hair

Judges name it right after the face, and it can undo a good one: a woman with praised skin and jacket was turned down as the heroine by four judges because of "a painted cap". **`python kits/people/hair.py head.glb style.json out.glb`** (or `'{"style":"bob"}'`; half a minute, no Blender) takes old hair out, paints the scalp and grows strips with drawn single hairs from it: `loose_tail`, `bob`, `short_back`, with hairline, parting, volume, looseness, length, colour, slipped locks. About 100,000 triangles, two materials.

What makes it work, if you build your own:
- **Strips with 20 to 60 drawn hairs each**, 18 different ones in one picture, darker at the root; never one ribbon of one colour for a lock.
- A dark hull under them, so that neither skin nor sky looks through; then two or three layers with gaps; stray hairs last.
- Strips follow a combing field and are lifted at the crown. The hairline is a zone of 1.5 cm: painted strokes, baby hairs lying back, thin strips, full ones; uneven, no edge, no notch. Hair covers the skin above the ear.
- Shine has to be painted into the strips: an engine cuts colours in the points off at 1, a lighter band put there never shows.
- No light between neck and tail: a gap there reads as a hole or an earring.
- Thin single hairs turn grey on skin and break into dots at two metres: draw them thicker, and look at real size.
- **Look from straight in front at two metres**: a tail behind the head reads as short hair. Let it fall over a shoulder, and let two or three locks slip out beside the face.
- In the engine: cut-out for the mass, a soft blended layer only for the edges, kept just under full opacity (.96), or its pictures punch holes into what lies behind.

Not in it yet: a tail that swings freely over a shoulder, shine along the strand, curls, braids, hair that hangs open past the shoulders.

## Clothes

Two tools dress any rigged person in metres (bones named like Unreal, Mixamo or Godot): they measure the body, keep skeleton, face shapes and movements, and remove hidden skin. NumPy, SciPy, Pillow, no Blender; a whole outfit takes about a minute and a half.

```
python kits/people/shoes/cobbler.py person.glb '{"boots":{}}' 1.glb              # or trainers, bracelet: on the bare body, first
python kits/people/tailor.py 1.glb clothes_soldier.json 2.glb                    # finds the shoes by itself; clothes_traveller.json: T-shirt, jacket, jeans
python kits/people/shoes/cobbler.py 2.glb things_soldier.json 3.glb              # belt, watch, dog tags: they lie on the cloth and move with it
python kits/people/stretch.py 3.glb                                              # where cloth is pulled in four poses
```

| Sewn as one net each (newer, better) | Older pieces, still useful |
|---|---|
| T-shirt (loose or tucked), field trousers (cargo pockets, bloused or open), jeans, short jacket in canvas or denim | long coat, jumper, straight trousers, wellingtons, knitted cap (`example_clothes.json`); at the coat's shoulder a slight ball, at the jumper's cuff the wrist may show |

The newer ones need **whole skin** under them: dress the bare body, not a figure whose skin was cut away. The coat does not go over the new trousers. The head of each file names every number: colour, cloth, wear, folds, width, length. Not in it yet: skirts, closed jackets and coats, hoods, gloves, cloth that moves by itself, a sole that lifts the figure. Add what your people wear.

If you cut something yourself (what made the second generation of these clothes so much better stands first):
- **One net for a garment, with shared points at the seams**, not tubes pushed into each other: no ball at the shoulder. The sleeve is set in, its seam sits on the shoulder bone, and folds start there.
- **Seams are raised strips with a picture of their own** (thread, puckers), hems and bands have thickness. That is what an eye at 60 cm looks for.
- The body as a distance field: cloth asks it at every step how far away the skin is.
- Shoes: build one in a standard size, bend it to the foot. Panels with edges and double seams, a lace that really crosses, a deep sole, creases where the toes bend, dust in the seams; every pixel painted by its place in 3D. They bend at the ball of the foot.
- What lies on cloth (belt, tags) takes its weights from that cloth.
- Wear: lighter edges and knees, darker hems, uneven dye.
- **Cut for the pose that the player sees for hours**, not for the raised arms of the raw file: the first shirt had a hole under the hanging arm, in plain view from behind. The tailor takes the pose of a movement called "idle" if the file has one, so give the movements first and dress afterwards.
- Measure the real body in slices of 5 mm, the widest skin point in 72 directions; bodies guessed as capsules give shoulders like balls.
- Layers by height: jumper 9 mm off the skin, trousers 12, coat 15 to 17 on top of what lies under it.
- Folds need more cloth: 8% more length in the upper sleeve, 15% at the elbow, 12% at the shin.
- Weights from the 8 nearest skin points **of the right body part only**, then smoothed; at the skirt over about 14 cm. That took the stretching at the hem from 3.3 to 2.2 times; the first version had 15.9 at the hips.
- Cuffs, front edges and hems are clean bands of their own (cuff 5 cm wide, 5.6 mm proud).
- Cloth pictures at about 0.25 mm a point; finer knitting glitters at two metres, and everything does without small copies for the distance (mipmaps). **Godot makes none for pictures that are loaded while the game runs**; the normal import does.

Look at six places, from above and behind too: shoulders, cuffs, the gap behind the neck, the edge of the cap, soles, hem.

**Look here first; it gave the best figure away:** a beard of single stiff threads with bare cheek between them, brows like flat strips of one colour, brown blurred teeth, a hand that cuts through the cuff, boots smooth as toys, a coat without wear, a face more worried than the part asks for, an idle that hardly moves.

## Movement and speech

**`kits/people/moves.py`** gives any rigged person an idle, a walk and a sentence, in seconds:

```
blender -b --python moves.py -- person.glb out.glb '{"idle":{},"walk":{"speed":1.4},"talk":{"say":"You came back. I *knew* you would.","mood":"warm"},"style":{"weight":0.3}}'
```

It measures the skeleton (names like Godot's, Unreal's or Mixamo's; seven variants of three bodies tried), computes the hips, rolls the real sole over the ground, turns letters into mouth shapes, lets eyes jump before the head follows, swings loose hair bones, and says what is missing on the figure. The order for a whole person: body, shoes, movements, clothes, belt; run it again at the end if the clothes were made without. Not in it yet: running, turning, sitting, more than one gesture, the timing of a recorded voice. English spelling; other languages are read roughly.

Its walk beat what two makers had written by hand for their own figures (seen side by side). For the talking face two judges were not convinced: brows and cheeks take too little part, the open mouth is a little skewed. A recorded face is the measure there.

If you write movements yourself:
- Blender counts 24 pictures a second unless you say otherwise: set the scene to 30 before the first key, or everything runs a quarter too slow in the engine.
- Arms hang: the file stands with arms half raised. First pose them down (upper arm 45 to 50 degrees), check shoulder and armpit, only then animate.
- Fingers: `node tools/retarget.mjs --target figure.glb --id Handle --side r --out moved.glb` in Handcraft (0.4 seconds). `library/catalog.json` lists the movements.
- **A face that talks:** three layers at once. Beard and moustache must leave the lips free, teeth must show; the face that hardly opened its mouth got 3 of 10. Mouth: jawOpen in the rhythm of the syllables, closed on m, b, p, rounded (mouthFunnel, mouthPucker) on o, u; never above 0.5 in calm speech. Eyes: they jump, then stand still (every 0.6 to 2 s), a blink every 3 to 5 s and with every larger turn of the head. Brows and head: one small nod or lift on the stressed word, a tenth of a second before the voice. Mouth alone looks like a fish.
- **Never lower the hips by a guessed amount.** One centimetre bends a standing knee by about 18 degrees; both our figures had their hips 1 to 4 cm too low, and four judges wrote "a creep", "a sneak". Compute in every frame the greatest height at which both feet still reach their places: standing leg 174 to 176 degrees, heel strike nearly straight, straight again in mid step.
- Weight: hips over the standing foot, chest against the hips, one shoulder lower. Nobody stands even.

## A whole person, in this order

1. Body and face by one of the ways above; the body's shape is final before anything is fitted to it.
2. `slim.py`, skin and brows, a painted scalp. 3. `shoes/cobbler.py`: shoes. 4. `moves.py`: idle, walk, talk. 5. `tailor.py`: clothes, cut for that idle. 6. `cobbler.py` again: belt, watch, tags. 7. `hair.py`. 8. `moves.py` once more if hair bones came in or the words changed.
9. The engine: 60 cm, two metres from straight in front, from behind, a blink, twelve moments of speech.

Two people made like this (one maker for the person, one for cloth, one for shoes, one for hair, one for movement) took about three hours side by side, most of it for making the tools you now have. Hand each part to whoever does only that; give the whole back to one who looks at the person.

## Look at it like this

Real time in the engine, face from 60 cm with the light from one side, the whole figure from 2 m, eyes closed once, mouth wide open once, arms up once. Then in this order: eyes (white too bright? lids touching?), mouth line, hairline and ears, collar and neck, cuffs, hands, shoes on the ground.
