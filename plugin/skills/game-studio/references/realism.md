# Hyper-realistic: people, things, cutscenes

For a faithful depiction of a real subject, run [historical research and comparison](history.md) before shaping or texturing. Have independent researchers establish the variant and date. Inspect the exported geometry in the interactive photo viewer at each pass before judging lighting or surface detail.

For games and films that should look photographed. Kit: `kits/real/real.py` (Blender, Cycles). Pictures: `kits/pictures/real_captain.webp`, `real_old_man.webp`, `real_table.webp`, `real_live.webp` (left Blender, middle and right live in Godot). The bar is a photograph and the close-ups of the best games, not these pictures; lay yours beside both. Stylised people: [models.md](models.md).

## The one idea

**What worked here: measure instead of inventing.** Scanned shapes, photographed surfaces, photographed light, a real lens. What you add by hand is what happened to the thing: wear, dirt, age, untidiness. Heads we sculpted from formulas alone looked like dolls; the same evening's work on a scanned head passed for a photo at first glance. If you can shape one that holds up beside a photograph, you do not need the scan.

| Need | Free source (all public domain, CC0; ask the user before each download and name file and size) |
|---|---|
| heads, bodies, hands, eyes, teeth | "Human Base Meshes", Blender Studio, 49 MB: scanned woman and man, 680,000 faces each. Do not mix them: the fine points are numbered differently, the surface tears. `shape()`, `wrinkles()`, hair and age make somebody new of either |
| surfaces | Poly Haven, ambientCG: colour, roughness, normals, height at 2K to 8K |
| light | Poly Haven panoramas (HDRI): studio, window, overcast, night street |
| the bar to reach | three or four stock photos (StockSnap through Openverse, CC0): one portrait, one thing on a table, one place. Lay your picture beside them |

**Never rebuild a real person** from a photo without their consent: photos show how skin, light and lenses behave, not whom to make.

## A person

`p = Real(scans, man=1, seed=4)` takes the man (0: the woman) and makes the face uneven; `shape()` pushes the flesh; `wrinkles()`; `skin()`; `eyes() lashes() tears() brows()`; `grow()` for hair, beard, stubble, down; `sweater()`; `light() camera() render()`. Finished people as examples lie beside it; **start from `captain/`** (`python make.py quick`), the best of them: change the numbers in captain.py until she is somebody else. In the order in which eyes notice:

1. **Eyes.** Cornea as its own clear shell that bulges over a sunken iris (2 mm deep), pupil small in the sun, a light that mirrors in them. The white is grey-beige with veins (.46 .40 .36), never white: too clean whites were the last thing that gave ours away. A wet line on the lower lid. Lashes 5 to 7 mm, uneven, thin.
2. **Skin.** Light goes under it (subsurface about 1.7 mm for red, a third of that for green); more and it turns to wax. Pores as height, .2 mm deep; roughness .35 on the nose, .5 on the cheeks. Colour is a map of blood: red nose, cheeks, ears; bluish under the eyes; freckles, spots, shadow of the beard. Down (25,000 hairs of 1.6 mm) catches the light at the edge of the cheek.
3. **Hair: every hair a curve.** 60,000 to 80,000 on the head, 70,000 in a beard, 500 to 900 in a brow; .04 to .05 mm at the root; clumps, strays, two lengths. The skin under it must be darker, or it looks bald. A hairline is a zone of 1 cm, not a line. Combing directions change smoothly, or a parting opens where none should be.
4. **Wrinkles**: half as deep as you think, .1 to .6 mm, with a raised edge, broken, different left and right. The first version looked like clay.
5. **Cloth** with a photographed weave, laid on by the metre, height included; folds that hang; a collar that covers the place where model and cloth meet.

**What the judges saw at once in the captain, and what mended it** (second pass, looked at by us only):

| Gave it away | Numbers that helped |
|---|---|
| skin like even leather, tiny glints everywhere | scan points lie .7 mm apart: draw a map of .08 mm a point (`captain/maps.py`). By zone: pores .1 to .15 mm deep beside the nose, crossed lines .03 to .09 on the forehead, nothing on the lids. Shine only on nose, forehead, chin, lower lid; elsewhere roughness +.085 |
| lips a smooth rubber band | a crease every 1.3 mm, .3 to .6 mm deep; upper lip a fifth lower; a border that dissolves in places; dry |
| a smile that moves only the mouth | three moves on one side: corner of the mouth 6 mm up, cheek 4 mm up and forward, lower lid 8 degrees |
| eyes that look past each other, a glassy lid rim | aim each eye at the same point, 1.5 degrees beside the lens; eyeball .7 mm behind the lids; rim .5 mm, matt; flesh in the inner corner; a weak lamp near the lens (.36 W, 11 cm) |
| loose hair like a sheet, a cut hairline | about 25 closed locks a side, 60 hairs each, tapering to a fifth; a hairline 1.5 cm deep with 16,000 short fine hairs; show how the hair is held (knot, pencil, clip) |
| only a window behind her | three things that tell the place (lamp, clock, wheel), out of focus; at 90 mm and f/4.5 they must be 8 cm or bigger to be read |
| wrinkles pressed on like clay (the other studio) | age is form first: jaw, lids, temples, neck; then lines |

A jumper knitted from yarn curves (stitches of 5.2 mm, `captain/dress.py`) is cheap and convinced both judges more than any photographed weave. Last step for every still: `captain/lens.py` (a little glow, softer corners, grain).

## A thing, a table

Simple shapes are enough when edges are round (.5 to 4 mm), surfaces photographed and **nothing is alone or straight**: planks not quite level, 34 pages that do not lie exactly on each other, a mug chipped where one drinks, a pencil on the book, a key in front. One light from a window (area lights, bluish, four panes), a weak panorama for the rest. Chips, rust and stains where hands and lips go, nowhere else.

## The camera is half of it

85 to 105 mm for a face, 50 to 65 for a table; aperture 2.8 to 5.6 with the focus on the nearer eye; AgX or filmic tones, a little more contrast; exposure so that skin is not washed out; a hint of hand movement (1 mm) and motion blur (half a frame) in films. 24 pictures a second.

## Cutscenes

Planning, camera, cuts, acting, sound and checks: **[cutscenes.md](cutscenes.md)**. For the hyper-realistic look: stills of each shot at full quality, then a rough film at a third of the size, only then the frames. Cheap and strong: a slow push, focus from the thing to the face, light that lives (candle: energy of three irregular curves). Write frames as pictures and set the renderer not to overwrite: a stop costs nothing. Faces: eyes move first (two or three frames), then lids, then head; blink on every larger turn of the eyes; breath in the chest. For speech and strong feeling, recorded movement (a phone with face capture, or the engine's own tool) is the measure: lay your own keys beside it.

## Numbers (graphics card of 2020, 8 GB)

| | |
|---|---|
| portrait 1080x1290, 200 to 260 samples | 1 to 2 minutes, 10 to 25 seconds of building before it |
| table 1920x1280, 384 samples | about half a minute |
| film 1280x544, 36 to 56 samples, motion blur | 10 to 20 seconds a frame: 60 frames are a coffee, not a day |
| **live in Godot 4, 1080x1290**: 376,000 triangles, 4K skin, light under the skin, 17,000 strips of hair, soft shadows | **8.6 ms a frame on the card**, one head that fills the picture on a card of 2020. Skin and hair cost by the area they cover, so four faces in one shot are not four times that: measure your shot |

Where our live head fell behind the still picture: hair (coarser, stubble nearly gone) and cloth that stands off the neck. Look there first.

## In the engine, live

What the exact renderer does by itself needs a trick each:

| | Any engine | Worth knowing |
|---|---|---|
| shape | bake 260,000 faces into colour, roughness and normal map 4K on 40,000 to 60,000 triangles | seams under hair and collar, never in the face |
| skin | the engine's skin shader (light under the surface), light through ears | Unreal: subsurface profile; Unity HDRP: diffusion profile; Godot: `SSS_STRENGTH`, skin mode |
| hair | strips ("cards") with some hairs drawn on each, or real strands; skin under it nearly as dark as the hair | Unreal: Groom for strands; Unity HDRP: hair system; Godot and web: strips, alpha hash + temporal smoothing |
| light | a panorama for reflections, one large key light with soft shadow, contact shadows in the small | Unreal Lumen, Unity path tracing for stills, Godot SSIL/SSAO |
| people as a whole, faces that talk | [people.md](people.md): Humanoit, MPFB, MetaHuman | our heads: portraits, statues, cutscenes, engines without such a tool |

**Beyond this kit.** It holds portraits, things and slow shots. Not in it yet: hair that moves, and a head of this quality on a whole body that walks and speaks ([people.md](people.md) has the bodies). Whoever joins the two has the next step; nothing in principle stands in the way.
