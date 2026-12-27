# scene.json: a cutscene as data

One file that the plan check, every engine's player, the sound and the film check read. Metres, seconds, degrees; **y is up, right-handed** (Godot and three.js as they are). Unity: negate z. Unreal: (x, y, z) here = (-z, x, y) x 100 there. A person who stands with `turn` 0 looks along +z (as glTF models do); `turn` 90 looks along +x.

    {"title": "The letter", "fps": 30, "size": [1920, 1080],
     "axis": ["mara", "joe"],
     "cast":   {"mara": {"height": 1.68, "keys": [{"t": 0, "at": [0,0,0], "turn": 90, "do": "idle", "look": "joe.eyes"},
                                                  {"t": 9, "at": [1.2,0,0], "turn": 90, "do": "walk"}]}},
     "things": {"table": [[-0.6,0,-0.4],[0.6,0.75,0.4]]},
     "shots": [
       {"id": "S1", "seconds": 5, "about": "two people who avoid each other", "why": "where we are, how far apart they stand",
        "size": "wide", "lens": 32, "fstop": 4, "focus": "mara.eyes", "ease": "through", "hand": "held",
        "camera": [{"t": 0, "at": [-3,1.5,4], "look": "mara.eyes"}, {"t": 5, "at": [-2.6,1.5,3.6], "look": "mara.eyes"}],
        "see": ["mara", "joe"], "moves": ["curtain", "steam from the cup"],
        "events": [{"t": 1.2, "until": 3.4, "who": "mara", "does": "talk", "line": "You kept it."},
                   {"t": 3.6, "kind": "cup", "side": -0.4, "strength": 0.5}]}]}

| Field | Meaning |
|---|---|
| `cast.*.keys` | on the clock of the whole scene. Between two keys place and `turn` run straight, `turn` the short way round (more than half a turn needs a key between); a key with `"cut": true` is reached without a way: somebody stands elsewhere after a cut; `do` holds from its key on. The name of a movement in the model's file (`idle`, `walk`, `talk` ...); one that is missing is reported by the player and may still tell a reader what is meant. `look`: whom or what this person looks at from this key on (a name, `name.eyes`, a point, or null for straight ahead): the player turns eyes first, then the head, the shoulders last and least. `face`: face shapes with their weight (`{"mouthSmileLeft": 0.3, "browInnerUp": 0.5}`), laid softly over whatever plays until the next key that names a face. `sits`: metres that the eyes are lower than standing; from key to key it changes softly, so people sit down and get up. `eyes`: [to the left, up, to the front] from `at`, for whoever does not stand or sit like a person: lying, riding, a dog, a dragon. **Where you bring a performance of your own** (hand-made or recorded), leave out `look` and `face`: the player then touches neither eyes nor head nor face. Anything else (breath, a hand, a prop) is handed to the game when its key comes |
| `things` | boxes (lowest corner, highest corner): what stands in the way, what is seen. One that moves (ship, car, lift, door): `{"box": [[..],[..]], "keys": [{"t": 0, "at": [0,0,0]}, {"t": 8, "at": [0,-3,0], "turn": 20}]}`: moved and turned about its middle against where the box stands. `"clear": true`: one sees through it (window, fence, open door frame) |
| `ground` | height of the ground, 0; null where there is none (sea, sky, space) |
| `axis` | the two who deal with each other: the line between them that left and right hang on. A shot may name another pair, or `[]` |
| `about`, `why` | what the picture is about in five words; what the shot adds that the others do not |
| `size` | `wide`, `medium` or `close`: the intention; any word of your own is kept and not measured. The check measures how many metres high the picture is where its subject stands: a face about .5, to the belt 1.3, a whole person 2 and more |
| `camera` | keys on the clock of the **shot**. `at` a point; `look` a point, a name (middle of the body, about the belt, or of the box) or `name.eyes`; `lens` in a key makes a zoom; `roll` in degrees. `on`: a name from cast or things, then `at` is an offset that travels with it, and with `"turns": true` also goes round with it. Straight down or up, the top of the picture points to -z; turn it with `roll` |
| `lens` | millimetres on a 36 mm wide frame. Horizontal angle = 2 atan(18 / lens) |
| `fstop` | the aperture: small number, little is sharp (2.8 for a face against a soft background, 8 for a whole room). With `lens` and the distance to `focus` it gives the sharp zone that plan.json reports |
| `ease` | `through` (even speed: the shot is cut out of a longer movement; the default), `settle` (comes in moving, ends softly), `both` (soft at both ends) |
| `hand` | `still`, `tripod`, `held`, `mount`: irregular movement from noise, never sines |
| `focus` | a point, a name or `name.eyes`; or keys `[{"t": 0, "on": "cup"}, {"t": 2, "on": "mara.eyes"}]` for a pull |
| `see`, `moves` | who and what should be visible (coming in or going out is fine); what moves apart from the camera |
| `eyes_of` | the picture is what this person sees. Without `camera` it is taken from their eyes and their look |
| `from`, `speed` | the moment of the scene at which the shot begins (default: where the last one ended) and how fast the scene runs in it: flashback, the same moment from elsewhere, slow motion (.25), a freeze (0). `t` in keys and events of a shot always counts on screen |
| `transition` | how the shot comes in: absent = cut; `{"kind": "dissolve", "seconds": 1}`, `{"kind": "fade", ...}` (through black), or a kind of your own, which the game gets as a signal. The word alone means one second |
| `meant` | questions of the checks that this shot answers with "on purpose": `["standstill", "pan", "dark"]`, or true for all. At a cut it stands in the later shot. Kinds: plan.py: no reason, size, out of frame, hidden, headroom, camera inside, walks through the picture, pan, standstill, event, speech, subtitle, eyes do not meet, neck, focus, too alike, crosses the line, new place in mid-sentence, same size. check.py: flash, light that switches, cut that is not planned, planned cut not seen, jump in the movement, doubled frame, drawn on twos, standstill, little life, dark, burnt out, brightness across a cut, sound, sound not heard, sound clipped, length |
| `ask` | at the top: other numbers for the checks (`{"alike_angle": 20}`; the names stand in `ASK` in plan.py and check.py), or questions you do not want at all (`{"off": ["same size"]}`) |
| `events` | clock of the shot. With `who` and `line`: speech, from `t` until `until`; `"over": true` when the voice runs on across the cut. With `kind`: something heard, `side` -1 left to 1 right, `strength` 0 to 1. `"sound": false`: seen, not heard. `"sudden": true` for a flash or a jump that is meant |
| `handle` | seconds the movement goes on before and after the shot, so that the cut can still move (default 0.5) |

**The path between keys** (so that every player gives the same picture). T = length of the shot, t = time in it. `through`: u = t. `settle`: u = T (1 - (1 - t/T)^2) for a share of 40 % mixed with t: u = 0.6 t + 0.4 T (1 - (1 - t/T)^2). `both`: u = T s^2 (3 - 2 s) with s = t/T. Then `at`, the resolved `look` point, `lens` and `roll` go through the keys as cubic Hermite curves over their times, tangent at a key = (next value - previous value) / (next time - previous time), at the first and last key the slope to the neighbour. Names are resolved at the moment t, before the curve is taken. Before and after the shot (`handle`) the path goes on at the speed it had at that edge; `both` rests there.

**When something is not given:** `lens` 35, `hand` tripod, `ease` through, `focus` the first of `see`, `height` 1.75. Eyes sit at 0.936 of the height and 9 cm in front of the axis, the middle of the body at 0.55 (measure your model: if its eyes lie elsewhere, give the `height` that puts them there; the players warn you). An offset with `on` travels but does not turn with its carrier. Before its first key a focus rests on that key. `does` in an event plays a movement of that name until the event ends. A fade is centred on the cut; a dissolve begins at it. Cast keys after the end of the film say where somebody ends up.

**The format is a floor, not a fence.** Put in whatever your scene needs: a field that a player does not know is handed on with its shot, event or cast key and breaks nothing; `sound` at the top may list what runs under everything (weather, room, music: `{"kind": "rain", "t": 0, "until": 30, "level": 0.4}`); teach the player what it means. If you direct better inside the engine's own editor, with recorded movement, with a camera that a program flies, or in a way nobody thought of here, do that and use only the checks: they need a film, not this file.
