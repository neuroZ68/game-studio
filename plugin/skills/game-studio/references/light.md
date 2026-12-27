# Light and surfaces: name the technique, not the wish

"Make it realistic" or "make it look better" says little about what to do. The name of a technique says it. You know how each of these works; the list is there so that none is forgotten. The list of twelve comes from a short video that adds them to one small 3D scene, one after another ("stop prompting 'make it realistic', use these 12 rendering words"). All twelve were then built here, switched one by one, looked at and timed: `kits/light/light_kit.js`, a single file without libraries, and `kits/light/demo.html`, where the keys 1 to 9, 0, - and = turn them on and off. Look at `kits/pictures/light_twelve.webp` before you decide: it shows each with and without.

Whether a scene needs any of it is another question ([focus.md](focus.md)). What is only ever seen from far above needs fog, shadows and tone mapping and hardly notices the rest. A flat, drawn look needs none.

## The twelve, by what they brought in a night scene

Cost in milliseconds at 1920x1080 on a strong graphics card (RTX 3070 Ti); all together 1.9 above the plain picture, the plain picture 1.4. A weak card may need ten times as much.

| Name | What it does | ms | For the eye here | Unreal / Unity (URP) / Godot 4 / three.js (knowledge, not tried) |
|---|---|---|---|---|
| **Fog with depth** (volumetric, with light shafts) | far things fade and turn blue, lamps get a halo | 0.36 | **most**: black cut-outs became a landscape | Exponential Height Fog with volumetrics / fog, volumes only in HDRP / Environment fog and volumetric fog / Fog, own pass for shafts |
| **Translucency** (cheap subsurface scattering) | paper, leaves, skin glow from behind | 0.07 | **much, for nothing**: a dull ball became a lantern | Two Sided Foliage, Subsurface / Translucency in Shader Graph / Backlight, SSS / transmission |
| **ACES tone mapping**, linear light, HDR | bright things keep colour and form | 0.05 | **much**: paper stays paper and does not clip to yellow | on by default / Tonemapping override / Environment tonemap / ACESFilmicToneMapping, AgX |
| **Roughness** that varies | wet beside dry, polished beside worn | 0.14 | **much**: one puddle under a lamp made the whole wood wet | Roughness input / Smoothness map / Roughness texture / roughnessMap |
| **Soft shadows** from one light | things stand on the ground | 0.62 | much by day; at night mostly darkness under things | Virtual Shadow Maps / Soft Shadows / light size, PCF / PCFSoft, VSM |
| **Procedural noise** | grain and age without picture files | 0.19 | few pixels change, yet paint turns into wood | Noise node / Shader Graph noise / FastNoiseLite, shader / own shader, TSL |
| **Normal (bump) mapping** | grooves that catch light | 0.47 | the same: small and necessary close up | Normal input / Normal map / Normal map / normalMap |
| **Planar reflection** | the scene a second time, upside down | 0.46 | strong at calm water only | Planar Reflection, Lumen / own or HDRP planar probe / SubViewport trick, SSR / Reflector |
| **Caustics** | light webs under clear water | 0.07 | a surprise for whoever looks down | Light Function / decal or HDRP water / projected texture / projected texture |
| **Ambient occlusion** | dark where things touch | 0.13 | hardly seen at night; by day and on grey models one of the first | Lumen or SSAO / SSAO feature / SSAO, SSIL / GTAOPass |
| **Fresnel rim light** | a thin bright edge | 0.00 | hardly seen; good for figures before a dark ground | Fresnel node / Fresnel node / rim, shader / own term |
| **Bloom** | lamps bleed into the air | 0.06 | hardly more than the fog had already done | Post Process / Bloom override / Environment glow / UnrealBloomPass |

By day the order changes: shadows, ambient occlusion, sky light and the colour of the shadow side come first. The order above is one scene, judged by the agent who built it.

## An order that works

1. **One light with a reason**, warm against cool: a window, a low sun, a fire. Then a dark shape before a bright one where the player should look. Without that the twelve only polish it.
2. Linear light, HDR and tone mapping, *before* you set a single lamp: afterwards everything has to be set again.
3. Shadow and the colour of the shaded side (sky from above, ground from below; never grey, never black).
4. Fog or haze, in a colour taken from the sky.
5. Surfaces: roughness first, then noise, then grooves. Bevel every edge: a sharp box catches no light.
6. The one special thing of this place: water, leaves, neon, rain.
7. Occlusion, bloom and the rest, in small doses. Then take each away once and look. Leave out what nobody misses.

A picture in grey tells whether the light carries it. If it is one even grey, no technique helps.

## Outdoors

The kit began with a scene of twenty metres. The first maker who used it for a landscape had to write a second shadow map, grass, clouds and tracks first. They are part of it now: `kits/light/land.html` shows one land as spring, autumn, winter, desert and red planet, changed only by parameters (picture: `kits/pictures/land_places.webp`). The head of that page explains every option.

    const land = kit.land({size:480, height:(x,z)=>m, cover:(x,z)=>({road,field,snow,grass}), colors:{ground:['#4c5a24','#8a8f46']}, grass:{tall:.4}, horizon:2400});
    kit.sun({range:24, far:200}); kit.sky({clouds:.5, shade:.5});       // fine shadows near, coarse ones far; clouds that drag their shadow
    land.at(x,z); land.normal(x,z); land.track(x,z,yaw,halfWidth,halfLength,depth); land.burn(x,z,r);

What makes an outdoor picture, in the order in which its lack was noticed: shadows that reach the horizon; distance that turns pale and blue; a sky with some structure; ground made of three or four materials with ragged borders instead of one; something short and soft in front of the camera (grass); traces of what has happened there. Cost at 1920x1080 on the same strong card: 4.5 ms in the grass, 3.9 from above, at quality 2; grass is the dearest part with 0.9. From very near, road and bare ground look a little smeared.

## Settings that turned out well

Night: moon 1.15, sky 0.40, exposure 1.3; small lamps 0.4 to 0.6, the shop 3.2. A paper lantern is not a glowing surface: put a lamp *inside* and let the paper pass 36 percent. Bloom 0.14, only above a brightness of 1.2. Light shafts at a third of what seems right. Occlusion within half a metre. Boards 17 cm wide. A lamp has to hang low to be mirrored in a puddle in front of it.

## Faults one meets, and what they look like

| On the screen | Cause |
|---|---|
| dotted black lines that look like bad shadows | grooves thinner than a pixel: widen them to one pixel and weaken them equally |
| salt and pepper in soft shadows | the search for the blocker gives up too early |
| grey milk over the picture | light shafts or bloom too strong. Seen only because the picture "without shadows" looked better |
| a dark dashed line where water meets a post | fog mixed differently above and below |
| ghostly line round every object standing in water | depth read from the wrong pixel |
| a grey sky on a blue day | fog calculated for the sky as if it were half a kilometre of haze: `kit.fog({sky:120})` |
| twigs and wires break into dots | no edge smoothing at the lowest quality; a thin thing needs a width of a pixel |
| white parts come out in the colour of the whole | colours of merged parts are multiplied by the material's: leave the material white |
| nothing at all | a factor four times too small. Test each effect alone, in the light that shows it |
| the pattern swims when one walks | noise tied to the camera and not to the world |
| feet that float, or stripes on flat ground | shadow bias too large, or too small |

**The best test of all was "everything on except this one".** It found two faults that the full picture had hidden. Take such pictures with a stopped clock; `compare.py` finds what changed and can shuffle pairs for a judge who does not know which is which.

## Using the kit

    const K = LightKit, kit = K(canvas);              // null without WebGL2: say so to the player
    kit.mesh(K.plane(40,40), {color:'#8a8f6a', bump:'stone', size:.6});
    kit.mesh(K.box(2,1.4,1.2,.03), {color:'#b5614a', bump:'bricks'}).place([{pos:[0,.7,0]}]);   // one or a thousand
    kit.sun({dir:[-.4,.5,-.7], color:'#9db8ff', power:1.2}); kit.water({y:0}); kit.camera({eye:[-3,2.6,6.5], target:[0,.6,0]});
    kit.render(seconds); kit.set('ao', false);

It lowers its quality by itself when frames get slow, tries once to come back after a good while, and survives a lost graphics context. Not in it yet, add what your game needs: shadows from lamps (only sun or moon casts one), water at several heights, picture textures, animated figures, more than twelve lamps. Not measured on integrated graphics or phones; without a graphics card it draws correctly and far too slowly (241 ms a frame), so give such players a plain picture. Paste it into the page, change it as you like, and do not let every game look like the demo.

In an engine, do not port it: switch on what is there, in the order above, and keep the table of faults.

More words of this kind with cost and use: `words.py --area light`, `shadow`, `material`, `reflection`, `air`, `water`, `camera`.
