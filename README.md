<div align="center">

# Game Studio

**A plugin that hands Claude the experience, the ready-made kits and the tools of an AI game studio.**<br>
For any genre. For Unreal, Unity, Godot, three.js or your own engine. You do not have to be a programmer.

<p>
  <a href="LICENSE"><img src="docs/media/badge-license.svg" alt="license: Apache 2.0"></a>
  <img src="docs/media/badge-version.svg" alt="version: 0.9.0">
  <img src="docs/media/badge-engines.svg" alt="engines: Unreal · Unity · Godot · three.js">
  <img src="docs/media/badge-claude.svg" alt="Claude: plugin">
</p>

<a href="#films-that-look-filmed"><img src="docs/media/cockpit.webp" width="100%" alt="First-person view from an open biplane: out of the shadow into the sun, a hand goes to the instruments, a rock wall rushes past, the ground falls away, and a red light appears in the pass ahead"></a>

<sub>Twelve seconds, one take, made by agents from code and rendered in Blender. No image or video generator.<br>Real mountain heights, scanned rock, one low sun. <a href="#films-that-look-filmed">Watch it with sound</a></sub>

</div>

---

## Install

In Claude Code:

```
/plugin install game-studio --marketplace neuroZ68/game-studio
```

<details>
<summary>Older versions of Claude Code, the desktop app, or just trying it once</summary>

<br>

**In two steps**

```
/plugin marketplace add neuroZ68/game-studio
/plugin install game-studio@game-studio
```

**For one session only**

```
git clone https://github.com/neuroZ68/game-studio
claude --plugin-dir game-studio/plugin
```

**As a file for the desktop app:** `python plugin/tools/pack.py plugin --to dist` makes `dist/game-studio.plugin`; open it in a chat.

</details>

Then just say what you would like:

> *"Make me a small game about a lighthouse keeper's grandchild."*<br>
> *"I love the jump, but it's too easy."*<br>
> *"Have a look at my game and tell me what to do next."*<br>
> *"Make a ten-second opening that looks filmed."*

---

## Games made with it

Each one was made by a single agent from one short request, most of them in about an hour, and played in the browser. Judges then compared them with games from the same request made **without** the plugin, and did not know which was which.

<table>
<tr>
<td width="33%"><img src="docs/media/game-lighthouse.jpg" alt="A lighthouse beam sweeps over a dark sea full of small lanterns"></td>
<td width="33%"><img src="docs/media/game-detective.jpg" alt="Villagers and a dog with a rosette behind a huge cake"></td>
<td width="33%"><img src="docs/media/game-toys.jpg" alt="Toy armies fight over a round carpet at night"></td>
</tr>
<tr>
<td valign="top"><b>Homelight</b><br>Lead the boats home through the fog. One small lantern is still missing.<br><sub>Best of four for 3 of 3 judges</sub></td>
<td valign="top"><b>The Butter Cloud Affair</b><br>A mystery in a bakery, told by the dog who is a suspect.<br><sub>Best of four for 3 of 3 judges</sub></td>
<td valign="top"><b>Moonlight on the Floor</b><br>Real-time strategy between toy boxes, with a patch of moonlight that wanders.<br><sub>Best of four for 2 of 3 judges</sub></td>
</tr>
<tr>
<td><img src="docs/media/game-robots.jpg" alt="First-person view in a green corridor, a small cleaning robot ahead"></td>
<td><img src="docs/media/game-flight.jpg" alt="An orange propeller aircraft on a runway in low sun"></td>
<td><img src="docs/media/game-tank.jpg" alt="View through a gun sight, a tank explodes; an x-ray drawing shows the path of the shell"></td>
</tr>
<tr>
<td valign="top"><b>Noise Complaint</b><br>A shooter against robots that hunt by sound. Throw the alarm clock.<br><sub>Better of two for 2 of 2 judges</sub></td>
<td valign="top"><b>Forty Lanterns</b><br>Carry the winter mail between four islands and light your own way home.<br><sub>Better of two for 1 of 2 judges</sub></td>
<td valign="top"><b>Zebra Mission</b><br>Tank fights with real armour rules: every hit comes with an x-ray of why.<br><sub>Best of four for 1 of 3 judges</sub></td>
</tr>
</table>

---

## Films that look filmed

<img src="docs/media/radio-desk.gif" width="100%" alt="A radio on a desk under a lamp; lightning strikes, the power dies, a red flare lights up the frosted window">

The mail plane is calling. Lightning takes the mast, the power dies, and then a red flare in the window: somebody is still out there. Nine seconds, one take.

**Both with sound.** The sound is calculated from the same numbers as the picture: the engine speeds up when the hand moves the throttle, the rock throws the noise back while it is near.

https://github.com/user-attachments/assets/85e46cb2-a9ef-496c-b76e-2fa516c99970

https://github.com/user-attachments/assets/10621abc-72ed-4d60-87d7-8a751ef15d56

<table>
<tr>
<td width="50%"><img src="docs/media/cockpit-pass.jpg" alt="Over the pass, a storm behind snowy peaks"></td>
<td width="50%"><img src="docs/media/cockpit-flare.jpg" alt="The red flare over the pass, the hand on the throttle"></td>
</tr>
</table>

What made the difference was not a better model but a different way of working, and that is what the plugin passes on: real photographs measured against the picture, one place and one light, several builders on shared numbers, a rough version of the whole take before the long render, and a stranger who says what gives it away. The kit that came out of these two films is [`kits/film/shot`](plugin/kits/film/shot).

For scenes with people there are plans as data, a check that draws every shot as blocks, and players for Godot and three.js: [`kits/film`](plugin/kits/film).

---

## Kits: ready-made parts to copy from

<table>
<tr>
<td width="50%"><img src="docs/media/hotel.gif" alt="A rocket hits a hotel; the corner cracks, tips over and falls in a cloud of dust"></td>
<td width="50%" valign="top"><b>Destruction</b><br>Houses, towers and walls that carry load, sag and come down in parts. Nothing here is animated by hand: the corner falls because what held it is gone.<br><br>Rocket, wrecking ball, cutter, charges or earthquake, live in the browser.<br><br><a href="plugin/kits/break">kits/break</a></td>
</tr>
<tr>
<td><img src="docs/media/light.gif" alt="The same jetty at night, first flat, then with fog, glow, reflections and soft shadows"></td>
<td valign="top"><b>Light</b><br>The same scene without and with twelve rendering techniques, each with its own switch: fog, glow, reflections, caustics, ambient occlusion and more.<br><br>So "make it look better" becomes a list of things with names.<br><br><a href="plugin/kits/light">kits/light</a></td>
</tr>
<tr>
<td><img src="docs/media/landscape.gif" alt="One landscape in spring, autumn, winter, on another planet and from the air"></td>
<td valign="top"><b>Landscape</b><br>One land in every season, or on another planet: roads, grass that bends, clouds, tracks in the snow, shadows from near to far.<br><br><a href="plugin/kits/light">kits/light</a></td>
</tr>
<tr>
<td><img src="plugin/kits/pictures/real_captain.webp" alt="Portrait of an invented ferry captain of sixty, grey hair in the wind, knitted collar; beside it her eyes up close"></td>
<td valign="top"><b>Realistic people and things</b><br>An invented ferry captain of sixty, built on public-domain scans: pores, wet eyes, single hairs in the wind. She does not exist.<br><br><a href="plugin/kits/real">kits/real</a> · <a href="plugin/kits/people">kits/people</a></td>
</tr>
</table>

| And also | |
|---|---|
| [`kits/fx`](plugin/kits/fx) | 20 explosions, fires, impacts and splashes, built in layers |
| [`kits/sim`](plugin/kits/sim) | shells against armour (angle, thickness, bouncing, splinters), blasts, vehicles, ropes; with tests, also in GDScript, C# and C++ |
| [`kits/sound`](plugin/kits/sound) | 54 sounds and a quiet music bed made in code |
| [`kits/model`](plugin/kits/model) | 3D models in Blender: worn surfaces, soft bodies, skeletons, walks whose feet stay put |
| [`kits/engines`](plugin/kits/engines) | harnesses to run and test a Unity or Unreal project unseen; Godot has its own in the tools |

---

## How it works

```mermaid
flowchart TD
    A["<b>Choose</b><br/>your words, and the two or three things that carry this game"] --> B["<b>Build it finished</b><br/>and call it the first draft"]
    B --> C["<b>Play it unseen</b><br/>measure, and ask a stranger"]
    C -- "worst fault first" --> B
    C --> D["<b>You play it</b>"]
    D -- "love this, change that" --> A
```

- **It chooses before it adds.** Not a pile of features, but the two or three things that carry *this* game, and an honest list of what it will not have.
- **It looks at the running game.** The tools play a browser game with real mouse and keyboard, run engines unseen, let two sides fight a hundred matches, and measure a picture against photographs.
- **It asks strangers.** Four helper roles cover idea generation, first-time play, independent reference research and blind comparison.
- **It checks historical models against their sources.** [The historical modeling workflow](plugin/skills/game-studio/references/history.md) starts with parallel research into the exact variant, viewing angles and individual parts. An [interactive comparison](plugin/tools/photo_compare.py) keeps the photo, crop and divider aligned as you switch between exported revisions.
- **It keeps what you love.** What you praise is written down and protected before anything changes, and every step has a way back.

Inside are also questions for 70 kinds of games, some 280 techniques with their cost and use, and pages on strategy, stories, physics, engines, cutscenes and studio work.

---

## Does it really help?

Measured in December 2026. Makers and judges were agents, not people, and the numbers are small. So here is everything, including what did not work.

| | Preferred the version made with the plugin |
|---|---|
| Whole small games, eight requests | **15 of 20** judges (chance: about 10) |
| Changing a game after somebody played it | **4 of 4** |
| A lifelike portrait | **2 of 2** |
| Cutscenes with people, three requests | **5 of 9**, 3 against, 1 undecided: a good sign, no proof |
| 3D models, first three rounds | **8 of 15**: no difference; that page was rewritten, then a van won 2 of 2 |

**Never tried:** Unreal (its page comes from the documentation and says so), phones, weak computers, large projects with several agents. **Nobody has listened** to the sounds yet. Nobody made the two films above without the plugin, so they show what came out and not what it adds.

**What a judge said about the flight** (a model from another house, asked once, with the pictures in order and the sound): "big production", light and place 9 of 10, camera and sound 7, story 5. It could not tell what the hand does at the gauge, or what the red light is. That lesson is in the plugin now.

The complete record, with every fault the judges named: [`record.md`](plugin/skills/game-studio/references/record.md).

---

## Made to be outgrown

Models get better every few months, and a plugin that says "this cannot be done" is wrong by spring. So this one tells the model on its first page that nothing in it is a ceiling: try the direct way first, compare, keep the better result, drop what is no longer needed. What was missing in December 2026 stands in [one list](plugin/skills/game-studio/references/dated.md), with a quick test for each point.

What stays firm does not depend on the model: your money, your computer, your consent, the safety of players, and that somebody looks at the running game.

---

## What you need

| For | You need |
|---|---|
| The knowledge and the browser kits | nothing but Claude |
| The tools | Python 3.10 or newer; some also Pillow, NumPy, SciPy |
| Playing browser games unseen | Node 22 or newer, and Chrome or Edge |
| Models and films | Blender (tried with 5.1); a good graphics card helps |

## Credits and licence

[Apache 2.0](LICENSE). The questions for kinds of games are adapted from [Claude Code Game Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) (MIT). The order of work for cutscenes follows the open notes of [nanolize](https://github.com/NVlabs/nanolize) (NVIDIA, Apache 2.0); the tools here are written anew. Surfaces, scans and skies in the pictures: [Poly Haven](https://polyhaven.com) and Blender Studio's Human Base Meshes (CC0). Mountains: heights from the U.S. Geological Survey (public domain). Everything else: [`CREDITS.md`](plugin/data/CREDITS.md).
