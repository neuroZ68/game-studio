class_name CutscenePlayer extends Node
## Plays a scene.json (FORMAT.md beside plan.py) in Godot 4.3 or newer: camera, focus, cast, gaze, subtitles, skip. One file, nothing else to install. MIT licence.
##   var cut := CutscenePlayer.new(); add_child(cut)
##   cut.line_started.connect(func(who, text, seconds): voices.say(who, text))
##   cut.play("res://letter.json", {"mara": $Mara, "joe": $Joe}); await cut.finished
## Without a camera as third argument it uses its own and gives the picture back to the game's camera at the end. That is the safer way: no script of the game pulls at it meanwhile.
## Watch a plan as blocks: put this script on a node, set scene_file, run the scene. As a film: godot --path . --write-movie out.avi --fixed-fps 30, with quit_at_end.
## One picture out of order: cut.clock = false; cut.seek(7.2). With a shot's name the time is that shot's own and may lie before or after it: cut.seek(-.5, "S3").
## The scene lies where `origin` puts it. Models look along +z (as glTF does); one that looks along -z needs a parent node and half a turn inside it.
signal shot_started(id: String, shot: Dictionary)                 # the whole entry from the file, with every field the player does not know. Also after a seek into another shot: light and set per shot stay right
signal event(what: Dictionary)                                    # the whole entry, plus "shot" and "at" (seconds of film). Lines come here too, and kinds nobody has thought of yet
signal cast_key(who: String, key: Dictionary)                     # another cast key holds from now on (also after a seek or a flashback): for fields of your own, such as "holds": "letter"
signal transition(kind: String, what: Dictionary)                 # how the new shot comes in. "fade" and "dissolve" the player does itself, every other word is yours
signal line_started(who: String, text: String, seconds: float)
signal line_ended
signal finished                                                   # the game has its camera back, everybody stands at the last key; `skipped` says how it came

# Every number below is a start value that looked right here, to be changed by whoever sees better. Every part can be switched off, or replaced through `replace`.
@export_file("*.json") var scene_file := ""
@export var quit_at_end := false                                  # for films: ends the program after the last picture
@export var blocks := "auto"                                      # auto: a stand-in for everybody without a model, boxes and light if there is no model at all; all; none
@export var labels := true                                        # names on the stand-ins
@export_group("Parts")
@export var move_camera := true
@export var depth_of_field := true                                # needs Forward+ or Mobile (Godot 4.8: the Compatibility renderer draws none)
@export var move_cast := true                                     # and the things
@export var animate := true
@export var gaze := true                                          # eyes, head and upper back follow `look` in the cast keys
@export var subtitles := true
@export var transitions := true                                   # fade and dissolve
@export var bars := true                                          # hide what lies outside the planned frame
@export var can_skip := true
@export_group("Camera")
@export_enum("head", "body", "nothing") var eyes_of_hides := "head"   # in a shot through somebody's eyes: the head goes (hands stay in view), or all of the body but its shadow
@export var blend_out := 0.0                                      # seconds from the last picture over to the game's camera; 0 is a cut
@export var hand := 1.0                                           # how much of the camera's shaking; 0 for tests and for players who get sick from it. The kinds themselves: `hands`
@export var blur := 1.0                                           # 1: as much as a real lens of that fstop on a 36 mm wide frame
@export var longest_step := .25                                   # a picture that took longer than this holds the scene up: a hitch should not swallow a line
@export_group("Gaze")
@export var head_share := .6                                      # of the angle to the goal; the eyes do what head and back leave
@export var back_share := .1
@export var eyes_reach := Vector2(30, 25)                         # degrees to the side, up and down: where most people rather turn the head than the eyes
@export var head_reach := Vector2(60, 40)
@export var back_reach := Vector2(10, 6)
@export var eyes_time := .1                                       # seconds until the eyes are there
@export var head_time := Vector2(.4, .7)                          # for a small and for a right-angled turn
@export var head_delay := .04
@export var back_delay := .1
@export var blink_from := 30.0                                    # degrees: people tend to blink when they turn that far
@export var face_time := .4                                       # seconds a `face` of the cast keys takes to come
@export var eyes_apart := .064                                    # metres: each eye aims by itself, so near things are looked at and not past
@export var eye_shape_degrees := 0.0                              # how far a full eyeLookIn/Out/Up/Down shape turns the eye. 0: measured on the model's eyeballs (30 if they are not found)
@export_group("On the picture")
@export var bars_ratio := 0.0                                     # 2.39 for a wider frame than the plan's; 0 keeps the plan's
@export var speaker_names := false
@export var subtitle_size := .044                                 # of the picture's height
@export var subtitle_width := .8
@export var subtitle_edge := .07                                  # distance from the lower edge: inside the safe area of a television
@export var subtitle_stays := .4                                  # seconds after the voice, unless the next line comes
@export var subtitle_letters := 42                                # longer lines are broken into two of about the same length
@export var skip_action := &""                                    # an action of the input map; empty: Space, Enter, Escape, A, B, Start or a finger
@export var skip_hold := .6
@export var skip_text := "Hold to skip"
@export var fade_out := .25
@export var fade_in := .35
@export_group("Movement")
@export var anim_blend := .3
@export var loops := PackedStringArray(["idle", "walk", "run", "talk", "breath", "listen", "sit_idle"])   # glTF has no field for what repeats: names that begin like this do

# Your own code in place of a part: replace.subtitles = func(text): my_label.text = text. The player still works out what the part needs and hands it over:
#   camera(place: Transform3D, lens, shot, seconds)   focus(distance, fstop, lens, disc: share of the width)   cast(who or what, node, place: Transform3D)   anim(who, node, movement, seconds_in)
#   gaze(who, node, angles: eyes, head, back in degrees)   subtitles(text)   bars(frame: Rect2, open: 0 to 1)   transition(kind, what, seconds since the cut)   point(what, time) -> Vector3 or null: names that only your game knows, such as "mara.hand"
var replace := {}
# Kinds of `hand`; add your own or change these. slow, fast: size (rms) as a share of the picture's width, so that every lens shakes alike; rate, quick: changes a second; roll in degrees;
# move: the camera's own place, as a share of the width at the subject; reach: how far an operator lets the frame drift before he brings it back, and how often (seconds)
var hands := {"tripod": {slow = .0005, rate = .35, fast = .00015, quick = 6., roll = 0., move = 0., reach = 0., every = 1.7}, "held": {slow = .0016, rate = .45, fast = .0005, quick = 5.5, roll = .3, move = .004, reach = .009, every = 1.7}, "mount": {slow = .003, rate = .3, fast = .0013, quick = 8., roll = .2, move = .002, reach = 0., every = 1.7}}
var eases := {}                                                   # kinds of `ease` of your own: name -> func(seconds, length) -> seconds on the clock of the keys
var bones := {"head": ["head"], "neck": ["neck", "neck_01", "neck1"], "back": ["upperchest", "spine2", "spine_03", "spine_05", "chest", "spine1", "spine_02", "spine"], "left": ["lefteye", "eye_l", "eye.l", "l_eye", "facial_l_eye", "eyel"], "right": ["righteye", "eye_r", "eye.r", "r_eye", "facial_r_eye", "eyer"]}   # names in small letters, the best first (Godot, Unreal, Mixamo)

var origin := Transform3D.IDENTITY
var clock := true                                                 # false: only seek() moves the time
var speed := 1.0
var paused := false
var skipped := false
var t := 0.0; var total := 0.0; var shot := -1                    # seconds of film, their whole number, index of the running shot
var now := 0.0                                                    # the moment of the scene: not the same as t where a shot has `from` or `speed`
var data := {}
var cam: Camera3D
var lens := 35.0; var focus_distance := 0.0; var fstop := 0.0     # what the camera does now, for the game's own effects

const COLOURS := ["e8a33d", "5aa9e6", "7bd389", "e36588", "b39ddb", "f2e863"]; const GREYS := ["7f8896", "b9b2a2", "8d9a94", "a39bab", "97a3b5"]
var _on := false; var _fresh := false; var _last := -1.0; var _jump := true; var _shots: Array = []; var _line: Array = []; var _next := 0; var _people := {}; var _told := {}; var _things := {}; var _keys := {}; var _hidden := ""; var _kept: TextureRect; var _kept_for := -1
var _leave := ""; var _u := 0.0; var _from: Dictionary; var _own := false; var _home: Camera3D; var _saved: Array = []; var _back := {}; var _att: CameraAttributesPractical; var _stage: Node3D
var _ui: CanvasLayer; var _bar: Array[ColorRect] = []; var _label: Label; var _ring: Ring; var _black: ColorRect; var _held := false; var _hold := 0.0; var _hint := 0.0; var _open := 0.0

func _mine(part: String, on: bool, args: Array) -> bool:              # does the player do this part itself? If the game replaced it, the game's code is called
	if replace.has(part): replace[part].callv(args); return false
	return on

func _ready() -> void:
	if scene_file: play(scene_file)

## what: path of a scene.json or its Dictionary. nodes: cast name -> Node3D. False (and an error that says why) if the plan cannot be played.
func play(what: Variant, nodes := {}, camera: Camera3D = null) -> bool:
	if _on: _give_back(); _clean()
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(what)) if what is String else what
	if not d is Dictionary: push_error("cutscene: no plan in %s" % [what]); return false
	data = d.duplicate(true); var bad := _faults()
	if bad: push_error("cutscene: " + bad); return false
	_shots = data.shots; total = 0.; var m := 0.
	for x in _shots: x.f0 = total; total += float(x.seconds); m = x.get("from", m); x.t0 = m; m = _when(x, x.seconds)
	_told = {}; _keys = {}; _hidden = ""; _kept_for = -1; now = 0.; _last = 0.; _on = true; paused = false; skipped = false; _leave = ""; shot = -1; _fresh = true; _hold = 0.; _hint = 0.; _held = false; _open = 0.
	_take_camera(camera); _build_ui(); _cast(nodes); _timeline(); seek(0.); return true

## Jump to a time. Signals that lie between are not sent, except shot_started. With a shot (name) the time is that shot's own clock.
func seek(time: float, in_shot := "") -> void:
	if not _on: return
	var at := -1
	if in_shot:
		for i in _shots.size():
			if _shots[i].get("id", "") == in_shot: at = i; time += _shots[i].f0
	_leave = ""; _black.color.a = 0.; _open = 0.; _jump = true; t = time if at >= 0 else clampf(time, 0., total); _show(at); _next = 0
	while _next < _line.size() and _line[_next].t < t - 1e-4: _next += 1

func pause() -> void: paused = true
func resume() -> void: paused = false

## What a held key does: short fade, end state, `finished`.
func skip() -> void:
	if _on and _leave == "": skipped = true; _leave = "dark"; _u = 0.

func _process(dt: float) -> void:
	if not _on: return
	if _fresh: _fresh = false; dt = 0.                                # the first picture is time 0, not time 0 plus a frame
	_skip_ring(dt)
	match _leave:
		"dark":
			_u += dt / maxf(fade_out, .001); _black.color.a = minf(1., _u)
			if _u >= 1.: _leave = "light"; _u = 0.; _end_state(); _give_back(); finished.emit(); return
		"light":                                                      # the game plays already; only the black goes away
			_u += dt / maxf(fade_in, .001); _black.color.a = 1. - minf(1., _u)
			if _u >= 1.: _clean()
			return
		"blend":
			_u += dt / blend_out; _anim(now + _u * blend_out); _towards_home(smoothstep(0., 1., minf(1., _u)))
			if _u >= 1.: _give_back(); _finish()
			return
	if clock and not paused:
		t += minf(dt, longest_step) * speed
		if t >= total - 1e-4:
			t = total; _fire()
			if quit_at_end: _show(); _on = false; finished.emit(); get_tree().quit(); return      # a film ends on its last picture, not on a glimpse of the game
			_end_state()
			if blend_out > 0. and move_camera and not replace.has("camera"): _leave = "blend"; _u = 0.; _towards_home(0.)
			else: _give_back(); _finish()
			return
		_show(); _fire()

func _finish() -> void:
	_clean(); finished.emit()

# ---------------------------------------------------------------- the plan: the same numbers as plan.py
func _faults() -> String:
	var known: Array = data.get("cast", {}).keys() + data.get("things", {}).keys(); var asked: Array = []
	if not data.get("shots"): return "the plan has no shots"
	if not data.has("cast"): data.cast = {}
	for n in data.get("cast", {}):
		if not data.cast[n].get("keys"): return "%s has no keys" % n
		for k in data.cast[n]["keys"]: asked.append(k.get("look"))
	for x in data.shots:
		if x.get("transition") is String: x.transition = {"kind": x.transition, "seconds": 1.}      # a word is enough
		if not x.get("seconds") or not x.get("camera") and not data.cast.has(x.get("eyes_of", "")): return "shot %s needs seconds, and a camera or eyes_of" % x.get("id", "?")
		for k in x.get("camera", []): asked.append(k.get("look")); if k.get("on") and not known.has(k.on): return "camera on %s, who is neither in cast nor in things" % k.on
		var f: Variant = x.get("focus"); if f is Array and f and f[0] is Dictionary: asked.append_array(f.map(func(q): return q.on))
		else: asked.append(f)
	if not replace.has("point"): for a in asked: if a is String and not known.has(a.get_slice(".", 0)): return "%s is neither in cast nor in things (a name of your own? See replace.point)" % a
	return ""

func person(n: String, T: float) -> Dictionary:
	var c: Dictionary = data.cast[n]; var K: Array = c["keys"]; var h: float = c.get("height", 1.75); var low: float = c.get("sits", 0.); var i := 0
	for k in K.size(): if K[k].t <= T + 2e-4: i = k                        # a hair early: the picture on the cut already shows the new place
	var a: Dictionary = K[i]; var b: Dictionary = K[mini(i + 1, K.size() - 1)]; var f: float = 0. if b.t <= a.t or b.get("cut", false) else clampf((T - a.t) / (b.t - a.t), 0., 1.)
	var p := _v(a.at).lerp(_v(b.at), f); var w := _turned(a, b, f); var face := Vector3(sin(w), 0., cos(w)); low = lerpf(a.get("sits", low), b.get("sits", low), f); var own: Variant = c.get("eyes", a.get("eyes", b.get("eyes")))
	if own:                                                             # lying, riding, a dragon: where the eyes are is said (to the left, up, to the front)
		var q := _v(a.get("eyes", own)).lerp(_v(b.get("eyes", own)), f); var e := p + Vector3(face.z, 0., -face.x) * q.x + Vector3(0, q.y, 0) + face * q.z; return {at = p, turn = w, face = face, h = h, low = low, eyes = e, mid = p + (e - p) * .6}
	return {at = p, turn = w, face = face, h = h, low = low, eyes = p + Vector3(0, h * .936 - low, 0) + face * .09, mid = p + Vector3(0, h * .55 - low, 0)}

func _turned(a: Dictionary, b: Dictionary, f: float) -> float: var u: float = a.get("turn", 0.); return deg_to_rad(u + (fposmod(b.get("turn", u) - u + 180., 360.) - 180.) * f)   # the short way round
func _when(x: Dictionary, s: float) -> float: return x.t0 + s * x.get("speed", 1.)            # a moment of the shot -> the moment of the scene
func _box(n: String) -> Array: var b: Variant = data.things[n]; return b.box if b is Dictionary else b
func thing(n: String, T: float) -> Dictionary:                      # where its middle is and how far it has turned
	var b := _box(n); var mid := (_v(b[0]) + _v(b[1])) / 2.; if not data.things[n] is Dictionary or not data.things[n].get("keys"): return {mid = mid, rest = mid, turn = 0.}
	var K: Array = data.things[n]["keys"]; var i := 0
	for k in K.size(): if K[k].t <= T + 2e-4: i = k                        # a hair early: the picture on the cut already shows the new place
	var p: Dictionary = K[i]; var q: Dictionary = K[mini(i + 1, K.size() - 1)]; var f: float = 0. if q.t <= p.t or q.get("cut", false) else clampf((T - p.t) / (q.t - p.t), 0., 1.)
	return {rest = mid, mid = mid + _v(p.get("at", [0, 0, 0])).lerp(_v(q.get("at", [0, 0, 0])), f), turn = _turned(p, q, f)}

func point(x: Variant, T: float) -> Vector3:
	if replace.has("point"): var own: Variant = replace.point.call(x, T); if own != null: return own
	if x is String:
		var n: String = x.get_slice(".", 0)
		if data.cast.has(n): var q := person(n, T); return q.eyes if x.ends_with(".eyes") else q.mid
		return thing(n, T).mid
	return _v(x)

func focus_point(x: Dictionary, s: float) -> Variant:
	var f: Variant = x.get("focus"); if not f: f = x.see[0] if x.get("see") else null
	if f == null: return null
	if f is Array and f[0] is Dictionary:
		var i := 0
		for k in f.size(): if f[k].t <= s: i = k
		var a: Dictionary = f[i]; var b: Dictionary = f[mini(i + 1, f.size() - 1)]; var w: float = 0. if b.t <= a.t else smoothstep(0., 1., (s - a.t) / (b.t - a.t)); return point(a.on, _when(x, s)).lerp(point(b.on, _when(x, s)), w)
	return point(f, _when(x, s))

## Where the camera is at `s` seconds of a shot, before the hand: {at, look, lens, roll}
func camera_at(x: Dictionary, s: float) -> Dictionary:
	if not x.get("camera"):                                             # nothing said: what these eyes see
		var W := _when(x, s); var me := person(x.eyes_of, W); var see: Variant = null
		for k in data.cast[x.eyes_of]["keys"]: if k.has("look") and k.t <= W + 2e-4: see = k.look
		return {at = me.eyes, look = me.eyes + (me.face if see == null else (point(see, W) - me.eyes).normalized()) * 2., lens = x.get("lens", 35.), roll = 0.}
	var K: Array = x.camera; var T: float = x.seconds; var n := K.size(); var q := clampf(s / T, 0., 1.); var u := s; var P: Array[PackedFloat64Array] = []; var ts: Array[float] = []; var ease: String = x.get("ease", "through")
	if n > 1 and eases.has(ease): u = eases[ease].call(s, T)
	elif n > 1 and ease != "through": u = (1.4 * s if s < 0. else T + .6 * (s - T) if s > T else .6 * s + .4 * T * (1. - (1. - q) * (1. - q))) if ease == "settle" else T * q * q * (3. - 2. * q)
	for k in K:
		var a := _v(k.at); var l := point(k.look, _when(x, s))
		if k.get("on"):
			var c := person(k.on, _when(x, s)) if data.cast.has(k.on) else thing(k.on, _when(x, s)); if k.get("turns"): a = a.rotated(Vector3.UP, c.turn)
			a += c.at if c.has("at") else c.mid
		P.append(PackedFloat64Array([a.x, a.y, a.z, l.x, l.y, l.z, k.get("lens", x.get("lens", 35.)), k.get("roll", 0.)])); ts.append(k.get("t", 0.))
	var v := _curve(P, ts, u); return {at = Vector3(v[0], v[1], v[2]), look = Vector3(v[3], v[4], v[5]), lens = v[6], roll = v[7]}

func _curve(P: Array[PackedFloat64Array], ts: Array[float], u: float) -> PackedFloat64Array:   # cubic Hermite, straight on beyond the ends
	var n := P.size(); if n == 1: return P[0]
	var i := 0; var out := PackedFloat64Array()
	for k in n - 1: if ts[k] <= u: i = k
	var d := maxf(1e-6, ts[i + 1] - ts[i]); var w := (u - ts[i]) / d
	for k in P[0].size():
		var m := func(j: int) -> float: return (P[mini(j + 1, n - 1)][k] - P[maxi(j - 1, 0)][k]) / maxf(1e-6, ts[mini(j + 1, n - 1)] - ts[maxi(j - 1, 0)])
		if w > 1.: out.append(P[i + 1][k] + m.call(i + 1) * (u - ts[i + 1]))
		elif w < 0.: out.append(P[0][k] + m.call(0) * (u - ts[0]))
		else: out.append((2 * w ** 3 - 3 * w * w + 1) * P[i][k] + (w ** 3 - 2 * w * w + w) * d * m.call(i) + (3 * w * w - 2 * w ** 3) * P[i + 1][k] + (w ** 3 - w * w) * d * m.call(i + 1))
	return out

func _basis(f: Vector3, roll: float) -> Basis:
	var r := f.cross(Vector3.UP if absf(f.y) < .9999 else Vector3.FORWARD).normalized(); var u := r.cross(f)   # straight down or up: the top of the picture is -z
	return Basis(r * cos(roll) + u * sin(roll), u * cos(roll) - r * sin(roll), -f)

func _v(a: Variant) -> Vector3: return a if a is Vector3 else Vector3(a[0], a[1], a[2])

# ---------------------------------------------------------------- the hand: noise that every player computes alike, and a function of time only, so that a picture out of order is the same picture
static func _h(n: int, s: int) -> float:
	var x := (n * 374761393 + s * 668265263) & 0xFFFFFFFF; x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF; return (x ^ (x >> 16)) / 2147483647.5 - 1.
static func _noise(x: float, s: int) -> float:                     # smooth and without a beat; rms about 1
	var i := floori(x); var f := x - i; return 2.5 * (_h(i, s) * (1 - f) ** 3 + _h(i + 1, s) * (3 * f ** 3 - 6 * f * f + 4) + _h(i + 2, s) * (-3 * f ** 3 + 3 * f * f + 3 * f + 1) + _h(i + 3, s) * f ** 3) / 6.

func sway(x: Dictionary, s: float) -> PackedFloat64Array:          # across, up (shares of the width), roll (degrees), own movement across, up
	var o := PackedFloat64Array([0, 0, 0, 0, 0]); var kind: String = x.get("hand", "tripod"); if hand == 0. or kind == "still": return o
	if not hands.has(kind): _tell("no hand called %s: the camera stands still. Add it to `hands`" % kind); return o
	var H: Dictionary = hands[kind].merged({slow = 0., rate = .4, fast = 0., quick = 6., roll = 0., move = 0., reach = 0., every = 1.7}); var seed_ := 2166136261
	for c in str(x.get("id", "")): seed_ = ((seed_ ^ c.unicode_at(0)) * 16777619) & 0xFFFFFFFF
	seed_ &= 0xFFFFFF; var gust := clampf(_noise(s * .45, seed_ + 1) * .9 + .1, .1, 1.6)
	for k in 2: o[k] = H.slow * _noise(s * H.rate, seed_ + 2 + k) + H.fast * gust * _noise(s * H.quick, seed_ + 4 + k); o[3 + k] = H.move * _noise(s * H.rate * .8, seed_ + 6 + k)
	o[2] = H.roll * _noise(s * H.rate * .6, seed_ + 8)
	if H.reach > 0.:                                                 # the operator: the frame drifts off, is noticed after a second or two and brought back in a third of a second, a little too far
		var P: Array[PackedFloat64Array] = []; var ts: Array[float] = []; var beat: float = H.get("every", 1.7); var j := floori(s / beat)
		for i in range(j - 2, j + 3):
			var c := (i + .3 * _h(i, seed_ + 10)) * beat; var a := _h(i, seed_ + 11); var b := .6 * _h(i, seed_ + 12)
			ts.append(c); P.append(PackedFloat64Array([a, b])); ts.append(c + .32 + .12 * _h(i, seed_ + 13)); P.append(PackedFloat64Array([-.18 * a + .15 * _h(i, seed_ + 14), -.18 * b + .1 * _h(i, seed_ + 15)]))
		var v := _curve(P, ts, s); o[0] += H.reach * v[0]; o[1] += H.reach * v[1]
	for k in 5: o[k] *= hand
	return o

# ---------------------------------------------------------------- one moment
func _show(at := -1) -> void:
	if at < 0:
		at = 0
		for i in _shots.size(): if t >= _shots[i].f0 - 1e-4: at = i
	var x: Dictionary = _shots[at]; var s: float = t - x.f0; var how: Dictionary = x.transition if x.get("transition") is Dictionary else {}
	if transitions and how.get("kind") == "dissolve" and at > 0 and s < how.get("seconds", 1.) and _kept_for != at and not replace.has("transition"): _keep_picture(_shots[at - 1]); _kept_for = at
	if at != shot:
		shot = at; shot_started.emit(str(x.get("id", at)), x);
		if how: transition.emit(str(how.get("kind", "")), how)
	_through_eyes_of(str(x.get("eyes_of", ""))); _moment(x, s); _between(at, s, how); _overlay(); _jump = false
func _moment(x: Dictionary, s: float) -> void:
	now = _when(x, s)
	var c := camera_at(x, s); var f: Vector3 = (c.look - c.at).normalized(); var B := _basis(f, deg_to_rad(c.roll)); var fp: Variant = focus_point(x, s); var deep: float = (fp - c.at).dot(f) if fp != null else (c.look - c.at).length(); var wide: float = 36. / c.lens
	var o := sway(x, s); var place: Vector3 = c.at + (B.x * o[3] + B.y * o[4]) * minf(wide * maxf(deep, .1), 6.)
	if o[0] != 0. or o[1] != 0. or o[2] != 0.: f = (f + (B.x * o[0] + B.y * o[1]) * wide).normalized(); var r := (B.x - f * B.x.dot(f)).normalized(); B = Basis(r, r.cross(f), -f) * Basis(Vector3.BACK, deg_to_rad(o[2]))
	lens = c.lens; focus_distance = deep; fstop = x.get("fstop", 0.); var to := origin * Transform3D(B, place)
	if _mine("camera", move_camera, [to, lens, x, s]): cam.global_transform = to; cam.fov = _fov(lens)
	if _mine("focus", true, [focus_distance, fstop, lens, disc()]): _blur(1.)
	_stand(now); _anim(now); _look(1.)
func _stand(T: float, to_last := false) -> void:
	for n in _people:
		var q: Dictionary = _people[n]; var p := person(n, maxf(T, data.cast[n]["keys"][-1].t) if to_last else T); var place := Transform3D(origin.basis * Basis(Vector3.UP, p.turn) * Basis.from_scale(q.scale), origin * p.at)
		if _mine("cast", move_cast, [n, q.node, place]): q.node.global_transform = place
	for n in _things:
		var p := thing(n, maxf(T, data.things[n]["keys"][-1].t) if to_last else T); var q: Dictionary = _things[n]; var place: Transform3D = origin * Transform3D(Basis(Vector3.UP, p.turn), p.mid) * Transform3D(Basis.IDENTITY, -p.rest) * q.start
		if _mine("cast", move_cast, [n, q.node, place]): q.node.global_transform = place
	for n in data.cast:
		var K: Array = data.cast[n]["keys"]; var i := 0
		for k in K.size(): if K[k].t <= T + 1e-4 or to_last: i = k
		if _keys.get(n) != i: _keys[n] = i; cast_key.emit(n, K[i])

# ---------------------------------------------------------------- from one shot to the next
func _between(at: int, s: float, how: Dictionary) -> void:            # a function of time too, except the held picture of a dissolve, which is drawn once at the cut
	var long: float = how.get("seconds", 1.); var black := 0.
	if how and not _mine("transition", transitions, [how.get("kind", ""), how, s]): how = {}
	if how.get("kind") == "fade": black = 1. - smoothstep(0., long / 2., s)
	if at + 1 < _shots.size() and transitions and not replace.has("transition"):
		var n: Variant = _shots[at + 1].get("transition"); if n is Dictionary and n.get("kind") == "fade": black = maxf(black, 1. - smoothstep(0., n.get("seconds", 1.) / 2., _shots[at].seconds - s))
	_black.color.a = black; _kept.visible = how.get("kind") == "dissolve" and s < long and _kept_for == at; _kept.modulate.a = 1. - smoothstep(0., long, s)
func _keep_picture(before: Dictionary) -> void:                       # the end of the shot before is drawn once more without text and bars, then it lies over the new shot and goes
	_jump = _jump or shot < 0 or _shots[shot] != before; _through_eyes_of(str(before.get("eyes_of", ""))); _moment(before, before.seconds); _ui.visible = false
	for n in _people: for sk in _people[n].node.find_children("*", "Skeleton3D", true, false): sk.notification(Skeleton3D.NOTIFICATION_UPDATE_SKELETON)
	var im: Image = null; if DisplayServer.get_name() != "headless": RenderingServer.force_draw(false); im = get_viewport().get_texture().get_image()
	_ui.visible = true; _kept.texture = ImageTexture.create_from_image(im) if im else null
func _through_eyes_of(who: String) -> void:
	if _hidden == who: return
	for pair in [[_hidden, false], [who, true]]:
		if not _people.has(pair[0]) or eyes_of_hides == "nothing": continue
		var q: Dictionary = _people[pair[0]]
		if q.has("doll"): q.node.visible = not pair[1]
		elif q.has("mod") and eyes_of_hides == "head": q.mod.headless = pair[1]
		else: for m: GeometryInstance3D in q.node.find_children("*", "GeometryInstance3D", true, false): if pair[1]: m.set_meta("cutscene_shadow", m.cast_shadow); m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		if not pair[1] and not q.has("doll"): for m: GeometryInstance3D in q.node.find_children("*", "GeometryInstance3D", true, false): if m.has_meta("cutscene_shadow"): m.cast_shadow = m.get_meta("cutscene_shadow"); m.remove_meta("cutscene_shadow")
	_hidden = who

func disc() -> float: return lens * lens / (fstop * maxf(1., focus_distance * 1000. - lens)) / 36. if fstop > 0. else 0.     # what a point far behind the focus is blurred to, as a share of the picture's width

func _aspect() -> float: var r := get_viewport().get_visible_rect().size; return r.x / maxf(1., r.y)
func _plan_aspect() -> float: var s: Array = data.get("size", [1920, 1080]); return float(s[0]) / float(s[1])
func _fov(mm: float) -> float: return rad_to_deg(2. * atan(18. / mm / minf(_aspect(), _plan_aspect())))   # what was planned is always inside: a wider window shows more at the sides, a narrower one above and below

# The blur of a real lens: a point far behind the focus becomes a disc of lens² / (fstop · (distance - lens)) millimetres on the 36 mm wide frame. Godot takes the size of that disc
# (with transition -1 it computes every other depth from it as a lens would); its amount 1 is a disc of 128 pixels, whatever the resolution, so the share of the frame is turned into pixels here.
func _blur(share: float) -> void:
	if not _att: return
	var on := depth_of_field and fstop > 0. and share > 0. and focus_distance > .05; _att.dof_blur_far_enabled = on; _att.dof_blur_near_enabled = on; if not on: return
	var px := get_viewport().get_texture().get_size(); var wide := minf(px.x, px.y * _plan_aspect()) * get_viewport().scaling_3d_scale
	_att.dof_blur_far_distance = focus_distance; _att.dof_blur_near_distance = focus_distance; _att.dof_blur_far_transition = -1.; _att.dof_blur_near_transition = -1.; _att.dof_blur_amount = share * blur * disc() * wide / 128.

# ---------------------------------------------------------------- the clock's list: shots, events, lines
func _timeline() -> void:
	_line = []; var n := 0
	for x in _shots:
		for e in x.get("events", []):
			var a: float = x.f0 + e.t; var q: Dictionary = e.duplicate(); q.shot = x.get("id", ""); q.at = a; var b: float = x.f0 + e.get("until", x.seconds); _line.append({t = a, n = n, what = "event", e = q}); n += 1
			if e.get("line"): _line.append({t = a, n = n, what = "line", e = q, long = b - a}); _line.append({t = b, n = n + 1, what = "end"}); n += 2
	_line.sort_custom(func(a, b): return a.t < b.t if a.t != b.t else a.n < b.n)
func _fire() -> void:
	while _on and _next < _line.size() and _line[_next].t <= t + 1e-4:
		var l: Dictionary = _line[_next]; _next += 1
		match l.what:
			"event": event.emit(l.e)
			"line": line_started.emit(str(l.e.get("who", "")), l.e.line, l.long)
			"end": line_ended.emit()

# ---------------------------------------------------------------- cast
func _cast(nodes: Dictionary) -> void:
	_people = {}; var alone := nodes.is_empty(); var i := 0; _stage = Node3D.new(); add_child(_stage); _stage.global_transform = origin
	for n in data.get("cast", {}):
		var node: Node3D = nodes.get(n); var q := {}; var block := node == null
		if block: if blocks == "none": continue
		if block: node = _doll(n, Color(COLOURS[i % 6]), q)
		i += 1; q.node = node; q.scale = node.global_transform.basis.get_scale(); _people[n] = q; _keep(node, "physics_interpolation_mode", Node.PHYSICS_INTERPOLATION_MODE_OFF); q.acts = []; q.now = -1; q.looks = _looks(n)
		if block: continue
		if animate: for a in node.find_children("*", "AnimationTree", true, false): _keep(a, "active", false)      # it would drive the same bones
		var ap: Array = node.find_children("*", "AnimationPlayer", true, false);
		if ap and not (animate or replace.has("anim")): pass
		elif ap: q.ap = ap[0]; _keep(q.ap, "callback_mode_process", AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL); _keep(q.ap, "speed_scale", 1.); q.acts = _acts(n, q.ap)
		else: _tell(n + " has no AnimationPlayer and stands still")
		_face(n, q)
	_things = {}
	for n in nodes:
		if data.get("things", {}).has(n): if data.things[n] is Dictionary and data.things[n].get("keys"): _things[n] = {node = nodes[n], start = origin.affine_inverse() * nodes[n].global_transform}      # it stands where the box stands and moves as the box does
		if not data.cast.has(n) and not data.get("things", {}).has(n): _tell("%s is neither in the plan's cast nor in its things" % n)
	if blocks == "all" or (blocks == "auto" and alone): _set_of_boxes(nodes)

func _acts(n: String, ap: AnimationPlayer) -> Array:               # [from when, name, where its own clock stands at 0]. A key that repeats `do` goes on; `does` in an event lies over it until the event ends
	var base: Array = []; var over: Array = []; var cuts := {}
	for k in data.cast[n]["keys"]:
		var a := _find(ap, k.get("do", ""), n); if a and (base.is_empty() or base[-1][1] != a): var s: float = k.t if base else minf(0., k.t); base.append([s, a, s]); cuts[s] = 1
	for x in _shots: for e in x.get("events", []): if e.get("who") == n and (e.get("does") or e.get("line")):
		var own := "talk_%s_%d" % [x.id, x.events.filter(func(q): return q.get("line")).find(e) + 1]                                       # what plan.py --lines and moves.py make; without it whatever `does` says
		var a := own if e.get("line") and ap.has_animation(own) else _find(ap, e.does) if e.get("does") else ""; if a: var s := _when(x, e.t); var b := _when(x, e.get("until", x.seconds)); over.append([s, a, s, b]); cuts[s] = 1; cuts[b] = 1
	var out: Array = []; var ts := cuts.keys(); ts.sort()
	for s in ts:
		var now: Variant = null
		for b in base: if b[0] <= s: now = b
		for o in over: if o[0] <= s and s < o[3]: now = o
		if now and (out.is_empty() or out[-1][1] != now[1]): out.append([s, now[1], now[2]])
	return out
func _find(ap: AnimationPlayer, want: String, who := "") -> String:
	if want == "": return ""
	for exact in [true, false]: for a in ap.get_animation_list():
		if a == want if exact else a.get_file().to_lower() == want.to_lower():
			var r := ap.get_animation(a); for l in loops: if a.get_file().to_lower().begins_with(l) and r.loop_mode == Animation.LOOP_NONE: r.loop_mode = Animation.LOOP_LINEAR
			return a
	if who: _tell("%s has no movement called %s; there are: %s" % [who, want, ", ".join(ap.get_animation_list())])
	return ""
func _anim(T: float) -> void:
	for n in _people:
		var q: Dictionary = _people[n]; var S: Array = q.acts; if S.is_empty(): continue
		var ap: AnimationPlayer = q.ap; var j := 0
		for k in S.size(): if S[k][0] <= T: j = k
		var start: float = S[j][0]; if not _mine("anim", animate, [n, q.node, S[j][1], T - S[j][2]]): continue
		if _jump or T < _last - 1e-4 or T > _last + 1. or q.now < 0 or absi(j - q.now) > 1:
			ap.stop(true); var early: bool = j > 0 and T - start < anim_blend
			if early: ap.play(S[j - 1][1], 0.); ap.seek(start - S[j - 1][2], true)
			ap.play(S[j][1], anim_blend if early else 0.); ap.seek(start - S[j][2], false); ap.advance(0.); ap.advance(T - start); ap.advance(0.)      # the first advance after play() moves nothing, whatever it is given; the weights of a blend come one advance late
		elif j != q.now: ap.advance(start - _last); ap.play(S[j][1], anim_blend); ap.seek(start - S[j][2], false); ap.advance(0.); ap.advance(T - start); ap.advance(0.)
		else: ap.advance(T - _last); if T - start < anim_blend + 1.: ap.advance(0.)
		q.now = j
	_last = T
func _tell(what: String) -> void: if not _told.has(what): _told[what] = 1; push_warning("cutscene: " + what)

# ---------------------------------------------------------------- gaze: eyes first, then the head, the upper back last and least
func _looks(n: String) -> Array:                                    # [from when, at what, how long the head needs, how far it is]
	var out: Array = []; if not gaze: return out
	if not data.cast[n]["keys"][0].has("look"): out.append([minf(0., data.cast[n]["keys"][0].t), null, head_time.x, 0.])               # until the first `look` straight ahead
	for k in data.cast[n]["keys"]: if k.has("look") and (out.is_empty() or str(out[-1][1]) != str(k.look)):           # as text: a name and a point cannot be compared otherwise
		var s: float = k.t if out else minf(0., k.t); var far := 0.
		if out: far = (_angles(n, k.look, s) - _angles(n, out[-1][1], s)).length()
		out.append([s, k.look, lerpf(head_time.x, head_time.y, clampf(far / 90., 0., 1.)), 0. if k.get("cut", false) else far, k.get("cut", false)])
	return out
func _angles(n: String, what: Variant, T: float) -> Vector2:       # to the person's left and up, from straight ahead, in degrees
	if what == null: return Vector2.ZERO
	var p := person(n, T); var d: Vector3 = Basis(Vector3.UP, -p.turn) * (point(what, T) + _lift(what) - p.eyes - _lift(n)); return Vector2(rad_to_deg(atan2(d.x, d.z)), rad_to_deg(atan2(d.y, Vector2(d.x, d.z).length())))
func _lift(who: Variant) -> Vector3:                                # a model whose eyes are not where the plan has them: people still meet each other's eyes
	var n: String = who.get_slice(".", 0) if who is String else ""; return Vector3(0, _people[n].get("lift", 0.), 0) if _people.has(n) and (n == who or who.ends_with(".eyes")) else Vector3.ZERO
func _gaze(n: String, T: float) -> Dictionary:                      # a function of time only: each new look is laid over the one before with its own weight
	var L: Array = _people[n].looks; var g := {eyes = Vector2.ZERO, head = Vector2.ZERO, back = Vector2.ZERO, aim = 0., blink = 0., near = 0.}
	for i in L.size():
		var e: float = T - L[i][0]; if e < 0. and i > 0: break
		var d: float = L[i][2]; var a := _angles(n, L[i][1], T); var w := Vector3.ONE if i == 0 or L[i].size() > 4 and L[i][4] else Vector3(smoothstep(0., eyes_time, e), smoothstep(head_delay, head_delay + d, e), smoothstep(back_delay, back_delay + d + .2, e))
		g.eyes = g.eyes.lerp(a, w.x); g.head = g.head.lerp((a * head_share).clamp(-head_reach, head_reach), w.y); g.back = g.back.lerp((a * back_share).clamp(-back_reach, back_reach), w.z); g.near = lerpf(g.near, 0. if L[i][1] == null else rad_to_deg(atan(eyes_apart / 2. / maxf(.05, (point(L[i][1], T) - person(n, T).eyes).length()))), w.x); g.aim = lerpf(g.aim, 0. if L[i][1] == null else 1., w.x)
		if i > 0 and L[i][3] > blink_from: g.blink = maxf(g.blink, smoothstep(0., .07, e) * (1. - smoothstep(.1, .24, e)))
	return g
func _mien(n: String, T: float) -> Dictionary:                      # face shapes and weights: every `face` is laid over the one before; {} lets it go
	var out := {}; var first := true
	for k in data.cast[n]["keys"]:
		if not k.has("face"): continue
		if k.t > T and not first: break
		var to: Dictionary = k.face if k.face is Dictionary else {}; var w := 1. if first and k.t <= 0. else smoothstep(0., face_time, T - k.t); first = false
		for f in to: if not out.has(f): out[f] = 0.
		for f in out: out[f] = lerpf(out[f], to.get(f, 0.), w)
	return out
func _look(share: float) -> void:
	for n in _people:
		var q: Dictionary = _people[n]; if q.looks.is_empty() and not q.has("shapes"): continue
		var g := _gaze(n, now); g.face = _mien(n, now); g.share = share; g.reach = eyes_reach; if not _mine("gaze", true, [n, q.node, g]): continue
		if q.has("doll"): var a: Vector2 = (g.head + g.back) * share; q.doll.basis = Gaze.turned(a); var e: Vector2 = ((g.eyes * g.aim - a) * share).clamp(-eyes_reach, eyes_reach); for i in 2: q.eyes[i].basis = Gaze.turned(e + Vector2(g.near * g.aim * share * (1 - 2 * i), 0))
		elif q.has("mod"): q.mod.g = g
		elif q.has("shapes"): Gaze.lay(q.shapes, g, Vector2.ZERO, Vector2.ZERO, {}, share, false)

func _face(n: String, q: Dictionary) -> void:
	var shapes: Array = []; var full := {}; var asked := {}
	for k in data.cast[n]["keys"]: if k.get("face") is Dictionary: asked.merge(k.face)
	for mi: MeshInstance3D in q.node.find_children("*", "MeshInstance3D", true, false): if mi.mesh: for s in mi.get_blend_shape_count():
		var nm: String = mi.mesh.get_blend_shape_name(s); if asked.has(nm) or (gaze and (nm.begins_with("eyeLook") or nm.begins_with("eyeBlink"))): shapes.append([mi, s, nm, mi.get_blend_shape_value(s), mi.get_blend_shape_value(s)])
		if gaze and nm.begins_with("eyeLook"): var a := eye_shape_degrees if eye_shape_degrees > 0. else _shape_turn(mi.mesh, s, nm); if a > 0.: full[nm] = a
	for f in asked: if not shapes.any(func(z): return z[2] == f): _tell("%s has no face shape called %s" % [n, f])
	if shapes: q.shapes = shapes
	for sk: Skeleton3D in q.node.find_children("*", "Skeleton3D", true, false):
		var found := {}
		for part in bones: for want in bones[part]:
			if found.has(part): break
			for i in sk.get_bone_count(): if sk.get_bone_name(i).to_lower().get_slice(":", sk.get_bone_name(i).get_slice_count(":") - 1).trim_prefix("mixamorig_").trim_prefix("mixamorig") == want: found[part] = i; break
		if not found.has("head"): continue
		var m := Gaze.new(); m.bones = found; m.body = q.node; m.name = "CutsceneGaze"; sk.add_child(m); q.mod = m
		m.shapes = shapes; m.full = full
		var rest: Vector3 = (q.node.global_transform.affine_inverse() * sk.global_transform) * m.eye_middle(sk); var has: float = rest.y * q.scale.y; var c: Dictionary = data.cast[n]; var plan: float = c.get("height", 1.75) * .936
		if c.get("sits", 0.) == 0. and not c.has("eyes"): q.lift = has - plan
		if absf(has - plan) > .05: _tell("the eyes of %s are %.2f m high, the plan has them at %.2f: with \"height\": %.2f the camera would meet them" % [n, has, plan, has / .936])
		if looks_wanted(q) and not found.has("left") and m.shapes.is_empty(): _tell(n + " has neither eye bones nor eyeLook shapes: only the head follows")
		return
	if looks_wanted(q): _tell(n + " has no bone called Head: the gaze stays as it is")
func _shape_turn(mesh: Mesh, shape: int, nm: String) -> float:     # degrees a shape turns an eyeball by: the best fitting rotation of the points it moves; 0 if they do not turn like a ball
	if not mesh is ArrayMesh: return 0.
	for i in mesh.get_surface_count():
		if mesh.surface_get_array_len(i) > 6000: continue               # skin and lashes, not eyeballs
		var P: PackedVector3Array = mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]; var Q: PackedVector3Array = mesh.surface_get_blend_shape_arrays(i)[shape][Mesh.ARRAY_VERTEX]; var delta: bool = mesh.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_RELATIVE
		var a: Array[Vector2] = []; var b: Array[Vector2] = []; var ma := Vector2.ZERO; var mb := Vector2.ZERO; var side := nm.contains("In") or nm.contains("Out")
		for k in P.size():
			var q := P[k] + Q[k] if delta else Q[k]
			if q.distance_squared_to(P[k]) > 1e-10: a.append(Vector2(P[k].z, P[k].x if side else P[k].y)); b.append(Vector2(q.z, q.x if side else q.y)); ma += a[-1]; mb += b[-1]
		if a.size() < 20: continue
		ma /= a.size(); mb /= a.size(); var c := 0.; var d := 0.; var off := 0.; var big := 0.
		for k in a.size(): c += (a[k] - ma).dot(b[k] - mb); d += (a[k] - ma).cross(b[k] - mb)
		var w := atan2(d, c); for k in a.size(): off += ((a[k] - ma).rotated(w) - (b[k] - mb)).length_squared(); big += (a[k] - ma).length_squared()
		if off < big * .01 and absf(w) > .05: return absf(rad_to_deg(w))
	return 0.
func looks_wanted(q: Dictionary) -> bool: return not q.looks.is_empty()

class Gaze extends SkeletonModifier3D:                               # works in the body's own directions, so it does not matter how the bones' axes lie
	static func turned(a: Vector2) -> Basis: return Basis(Vector3.UP, deg_to_rad(a.x)) * Basis(Vector3.RIGHT, -deg_to_rad(a.y))
	var g := {}; var bones := {}; var body: Node3D; var shapes: Array = []; var full := {}; var headless := false
	func eye_middle(sk: Skeleton3D) -> Vector3:                        # at rest, in the skeleton's space
		if bones.has("left") and bones.has("right"): return (sk.get_bone_global_rest(bones.left).origin + sk.get_bone_global_rest(bones.right).origin) / 2.
		var k := 1. / sk.global_transform.basis.get_scale().x; return sk.get_bone_global_rest(bones.head).origin + _axes(sk) * Vector3(0, .075, .09) * k
	func _axes(sk: Skeleton3D) -> Basis: return (sk.global_transform.basis.orthonormalized().inverse() * body.global_transform.basis.orthonormalized())   # body directions, seen from the skeleton
	func _process_modification_with_delta(_d: float) -> void: _process_modification()
	func _process_modification() -> void:
		var sk := get_skeleton(); if not sk: return
		if headless: sk.set_bone_pose_scale(bones.head, Vector3.ONE * .001)
		if g.is_empty(): return
		var A := _axes(sk); var was := {}; var k: float = g.share; var turn := {"back": g.back, "neck": g.back + g.head * .4, "head": g.back + g.head}
		for part in turn: if bones.has(part): was[part] = sk.get_bone_global_pose(bones[part]).basis.orthonormalized()                                     # all read before any is changed: the angles are whole ones, not on top of the parent's
		for part in ["back", "neck", "head"]: if bones.has(part): _set_bone(sk, bones[part], A * turned(turn[part] * k) * A.inverse() * was[part])
		# the eyes are aimed from where the head really is now: it may nod and sway with the animation, the look stays on its goal
		var rest := sk.get_bone_global_rest(bones.head).basis.orthonormalized(); var now := A.inverse() * sk.get_bone_global_pose(bones.head).basis.orthonormalized() * rest.inverse() * A; var d := now.inverse() * turned(g.eyes) * Vector3(0, 0, 1)
		var e := Vector2(rad_to_deg(atan2(d.x, d.z)), rad_to_deg(asin(clampf(d.y, -1., 1.)))).clamp(-g.reach, g.reach) * float(g.aim) * k
		var each := {"left": e - Vector2(g.near * g.aim * k, 0), "right": e + Vector2(g.near * g.aim * k, 0)}
		for part in each: if bones.has(part): _set_bone(sk, bones[part], A * now * turned(each[part]) * A.inverse() * sk.get_bone_global_rest(bones[part]).basis.orthonormalized())
		lay(shapes, g, each.left, each.right, full, k, not bones.has("left"))
	static func lay(what: Array, by: Dictionary, l: Vector2, r: Vector2, deg: Dictionary, k: float, eyes: bool) -> void:   # what the animation writes stays underneath
		for s in what:
			var here: float = s[0].get_blend_shape_value(s[1]); if absf(here - s[4]) > 1e-5: s[3] = here
			var nm: String = s[2]; var to: Vector2 = l if nm.ends_with("Left") else r; var out := to.x if nm.ends_with("Left") else -to.x; var add: float = by.face.get(nm, 0.) * k; var a := 0.
			if nm.begins_with("eyeBlink"): add = maxf(add, by.blink * k - s[3])
			elif eyes and nm.begins_with("eyeLook"): a = to.y if nm.contains("Up") else -to.y if nm.contains("Down") else out if nm.contains("Out") else -out
			s[4] = clampf(s[3] + add + maxf(0., a) / float(deg.get(nm, 30.)), 0., 1.); s[0].set_blend_shape_value(s[1], s[4])
	func _set_bone(sk: Skeleton3D, i: int, want: Basis) -> void:
		var p := sk.get_bone_parent(i); var up := sk.get_bone_global_pose(p).basis.orthonormalized() if p >= 0 else Basis.IDENTITY; sk.set_bone_pose_rotation(i, (up.inverse() * want).get_rotation_quaternion())

# ---------------------------------------------------------------- stand-ins
func _part(to: Node3D, mesh: Mesh, at: Vector3, col: Color, size := Vector3.ONE) -> MeshInstance3D:
	var m := StandardMaterial3D.new(); m.albedo_color = col; m.roughness = .8; var i := MeshInstance3D.new(); i.mesh = mesh; i.material_override = m; i.position = at; i.scale = size; to.add_child(i); return i
func _doll(n: String, col: Color, q: Dictionary) -> Node3D:
	var c: Dictionary = data.cast[n]; var h: float = c.get("height", 1.75); var low: float = c.get("sits", 0.); var y := h * .936 - low; var o := Node3D.new(); _stage.add_child(o)
	var body := CapsuleMesh.new(); body.radius = .21; body.height = maxf(.45, y - .145); _part(o, body, Vector3(0, body.height / 2., 0), col.darkened(.35), Vector3(1, 1, .62))
	var neck := CylinderMesh.new(); neck.top_radius = .048; neck.bottom_radius = .056; neck.height = .2; _part(o, neck, Vector3(0, y - .16, 0), col.darkened(.2))
	var ball := SphereMesh.new(); ball.radius = .5; ball.height = 1.; var head := Node3D.new(); head.position = Vector3(0, y, 0); o.add_child(head); _part(head, ball, Vector3(0, .015, 0), col, Vector3(.165, .235, .19)); q.doll = head; q.eyes = []
	var nose := BoxMesh.new(); nose.size = Vector3(.024, .05, .05); _part(head, nose, Vector3(0, -.025, .108), col.lightened(.25))
	for s in [-1, 1]: var e := Node3D.new(); e.position = Vector3(s * .033, .005, .074); head.add_child(e); _part(e, ball, Vector3.ZERO, Color.WHITE, Vector3.ONE * .034); _part(e, ball, Vector3(0, 0, .0125), Color.BLACK, Vector3.ONE * .016); q.eyes.append(e)
	if labels: _name(o, n, Vector3(0, y + .24, 0), col)
	return o
func _name(to: Node3D, what: String, at: Vector3, col: Color) -> void:
	var l := Label3D.new(); l.text = what; l.position = at; l.modulate = col.lightened(.3); l.billboard = BaseMaterial3D.BILLBOARD_ENABLED; l.fixed_size = true; l.pixel_size = .0011; l.font_size = 26; l.outline_size = 8; l.no_depth_test = true; to.add_child(l)
func _set_of_boxes(given: Dictionary) -> void:
	var i_ := 0
	for n in data.get("things", {}):
		if given.has(n): continue
		var a := _v(_box(n)[0]); var b := _v(_box(n)[1]); var m := BoxMesh.new(); m.size = (b - a).abs().max(Vector3.ONE * .004); var o := Node3D.new(); o.position = (a + b) / 2.; _stage.add_child(o); _part(o, m, Vector3.ZERO, Color(GREYS[i_ % 5])); i_ += 1; if labels: _name(o, n, Vector3.ZERO, Color(.7, .75, .82))
		if data.things[n] is Dictionary and data.things[n].get("keys"): _things[n] = {node = o, start = Transform3D(Basis.IDENTITY, o.position)}
	_lit()
	if data.get("ground", 0.) == null: return
	var floor_ := Node3D.new(); floor_.position.y = data.get("ground", 0.); _stage.add_child(floor_)
	var g := PlaneMesh.new(); g.size = Vector2(60, 60); _part(floor_, g, Vector3(0, -.004, 0), Color(.20, .22, .25)); var line := ImmediateMesh.new(); line.surface_begin(Mesh.PRIMITIVE_LINES)
	for i in range(-15, 16): for p in [Vector3(i, 0, -15), Vector3(i, 0, 15), Vector3(-15, 0, i), Vector3(15, 0, i)]: line.surface_add_vertex(p)
	line.surface_end(); _part(floor_, line, Vector3.ZERO, Color(.33, .36, .41)).material_override.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
func _lit() -> void:
	var l := DirectionalLight3D.new(); l.rotation_degrees = Vector3(-50, 35, 0); l.shadow_enabled = true; l.light_energy = 1.1; _stage.add_child(l)
	var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(.14, .155, .18); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(.62, .70, .82); e.ambient_light_energy = .55; e.ssao_enabled = true; var w := WorldEnvironment.new(); w.environment = e; _stage.add_child(w)

# ---------------------------------------------------------------- the game's camera: taken and given back
func _keep(o: Object, what: String, to: Variant) -> void: _saved.append([o, what, o.get(what)]); o.set(what, to)
func _take_camera(c: Camera3D) -> void:
	var ours := move_camera and not replace.has("camera"); if c == null and not ours: c = get_viewport().get_camera_3d()      # the game leads the camera: only the blur is laid on it
	_saved = []; _back = {}; _own = c == null; _home = get_viewport().get_camera_3d() if _own else c
	if _own: cam = Camera3D.new(); add_child(cam)
	if _own and _home: cam.near = _home.near; cam.far = _home.far; cam.cull_mask = _home.cull_mask; cam.environment = _home.environment; cam.compositor = _home.compositor
	if not _own: cam = c; _back = {place = c.transform}; if ours: for k in ["fov", "keep_aspect", "projection", "h_offset", "v_offset"]: _keep(c, k, c.get(k))
	if ours or _own: _keep(cam, "physics_interpolation_mode", Node.PHYSICS_INTERPOLATION_MODE_OFF); cam.projection = Camera3D.PROJECTION_PERSPECTIVE; cam.keep_aspect = Camera3D.KEEP_HEIGHT; cam.h_offset = 0.; cam.v_offset = 0.
	var w := get_viewport().find_world_3d(); var a: CameraAttributes = _home.attributes if _home and _home.attributes else w.camera_attributes if w else null
	_att = a.duplicate() if a is CameraAttributesPractical else CameraAttributesPractical.new(); _keep(cam, "attributes", _att); if ours or _own: cam.make_current()
	RenderingServer.camera_attributes_set_dof_blur_quality(RenderingServer.DOF_BLUR_QUALITY_HIGH, true); RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(RenderingServer.DOF_BOKEH_CIRCLE)
	_from = {}
func _towards_home(w: float) -> void:
	if _from.is_empty(): _from = {place = cam.global_transform, fov = cam.fov}
	if not is_instance_valid(_home): return
	var goal: Transform3D = _home.global_transform; var f: float = _home.fov; var keep: int = _home.keep_aspect
	if not _own: var p := cam.get_parent() as Node3D; goal = (p.global_transform if p else Transform3D.IDENTITY) * _back.place; for s in _saved: if s[0] == cam: f = s[2] if s[1] == "fov" else f; keep = s[2] if s[1] == "keep_aspect" else keep
	if keep == Camera3D.KEEP_WIDTH: f = rad_to_deg(2. * atan(tan(deg_to_rad(f) / 2.) / _aspect()))
	cam.global_transform = Transform3D(Basis(_from.place.basis.get_rotation_quaternion().slerp(goal.basis.get_rotation_quaternion(), w)), _from.place.origin.lerp(goal.origin, w)); cam.fov = lerpf(_from.fov, f, w); _blur(1. - w); _look(1. - w); _open = w; _overlay()
func _end_state() -> void:                                            # the same after the last picture and after a skip
	for n in _people:
		var K: Array = data.cast[n]["keys"]; if not skipped and person(n, maxf(now, K[-1].t)).at.distance_to(person(n, now).at) > .05: _tell("%s is still on the way when the scene ends and is put to the last key" % n)
	if skipped: now = _when(_shots[-1], _shots[-1].seconds)
	_stand(now, true)
	if skipped: _jump = true; _anim(now); _jump = false
func _give_back() -> void:
	_through_eyes_of("")
	for n in _people:
		var q: Dictionary = _people[n]; if q.has("mod") and is_instance_valid(q.mod): q.mod.g = {}; q.mod.queue_free()
		if q.has("shapes"): for s in q.shapes: if is_instance_valid(s[0]): s[0].set_blend_shape_value(s[1], s[3])
	for s in _saved: if is_instance_valid(s[0]): s[0].set(s[1], s[2])
	for n in _people: var q: Dictionary = _people[n]; if q.acts and q.ap.assigned_animation: q.ap.play()     # the last movement goes on by itself until the game says otherwise
	_saved = []; if not _own and is_instance_valid(cam) and move_camera and not replace.has("camera"): cam.transform = _back.place
	if _own: if is_instance_valid(_home): _home.make_current(); cam.queue_free()
	var S := ProjectSettings; RenderingServer.camera_attributes_set_dof_blur_quality(S.get_setting("rendering/camera/depth_of_field/depth_of_field_bokeh_quality", 1), S.get_setting("rendering/camera/depth_of_field/depth_of_field_use_jitter", false)); RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(S.get_setting("rendering/camera/depth_of_field/depth_of_field_bokeh_shape", 1))
	if is_instance_valid(_stage): _stage.queue_free()
	_people = {}; _things = {}; _att = null; _kept.visible = false; _kept.texture = null; for b in _bar: b.visible = false
	_label.text = ""; _ring.visible = false
func _clean() -> void: _on = false; _leave = ""; if is_instance_valid(_ui): _ui.queue_free()
func _exit_tree() -> void: if _on and _leave != "light": _give_back()

# ---------------------------------------------------------------- on the picture
func _build_ui() -> void:
	_ui = CanvasLayer.new(); _ui.layer = 100; add_child(_ui); _bar = []; _kept = TextureRect.new(); _kept.set_anchors_preset(Control.PRESET_FULL_RECT); _kept.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; _kept.mouse_filter = Control.MOUSE_FILTER_IGNORE; _kept.visible = false; _ui.add_child(_kept)
	for i in 4: var b := ColorRect.new(); b.color = Color.BLACK; b.mouse_filter = Control.MOUSE_FILTER_IGNORE; _ui.add_child(b); _bar.append(b)
	_label = Label.new(); _label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER; _label.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM; _label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART; _label.mouse_filter = Control.MOUSE_FILTER_IGNORE; _ui.add_child(_label)
	_label.add_theme_color_override("font_color", Color(.98, .98, .96)); _label.add_theme_color_override("font_outline_color", Color(0, 0, 0, .85)); _label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, .5)); _label.add_theme_constant_override("shadow_offset_y", 2); _label.add_theme_constant_override("line_spacing", 0)
	_ring = Ring.new(); _ring.mouse_filter = Control.MOUSE_FILTER_IGNORE; _ring.visible = false; _ui.add_child(_ring)
	_black = ColorRect.new(); _black.color = Color(0, 0, 0, 0); _black.mouse_filter = Control.MOUSE_FILTER_IGNORE; _black.set_anchors_preset(Control.PRESET_FULL_RECT); _ui.add_child(_black)
func frame_rect() -> Rect2:                                           # the planned picture inside the window
	var W := get_viewport().get_visible_rect().size; var a := _plan_aspect(); var s := Vector2(minf(W.x, W.y * a), 0); s.y = s.x / a
	if bars_ratio > a: s.y = s.x / bars_ratio
	elif bars_ratio > 0.: s.x = s.y * bars_ratio
	return Rect2((W - s) / 2., s)
func _overlay() -> void:
	var W := get_viewport().get_visible_rect().size; var r := frame_rect(); var g := r.position * (1. - _open)
	var own := _mine("bars", bars, [r, _open])
	for i in 4: _bar[i].visible = own and (g.y if i < 2 else g.x) > .5
	_bar[0].size = Vector2(W.x, g.y); _bar[1].size = _bar[0].size; _bar[1].position = Vector2(0, W.y - g.y); _bar[2].size = Vector2(g.x, W.y); _bar[3].size = _bar[2].size; _bar[3].position = Vector2(W.x - g.x, 0)
	var say := _said() if _leave == "" else ""; if not _mine("subtitles", subtitles, [say]): say = ""
	if _label.text != say: _label.text = say
	var px := int(maxf(15., r.size.y * subtitle_size)); _label.add_theme_font_size_override("font_size", px); _label.add_theme_constant_override("outline_size", maxi(4, px / 4))
	_label.size = Vector2(r.size.x * subtitle_width, r.size.y * .4); _label.position = r.position + Vector2(r.size.x * (1. - subtitle_width) / 2., r.size.y * (1. - subtitle_edge) - _label.size.y)
	var q := maxf(28., r.size.y * .055); _ring.size = Vector2(q, q); _ring.position = r.end - Vector2(q, q) - r.size * .05; _ring.text = skip_text
func _said() -> String:
	var out := PackedStringArray(); var i := 0
	for l in _line: if l.what == "line":
		var hold := subtitle_stays
		for m in _line: if m.what == "line" and m.t > l.t and m.t < l.t + l.long + subtitle_stays: hold = 0.
		if t >= l.t - 1e-4 and t < l.t + l.long + hold - 1e-4: out.append(_broken((str(l.e.get("name", l.e.get("who", ""))).capitalize() + ": " if speaker_names else "") + l.e.line)); i += 1
	return "\n".join(out) if i < 2 else "\n".join(Array(out).map(func(s): return "- " + s.replace("\n", " ")))
func _broken(s: String) -> String:                                    
	if s.length() <= subtitle_letters or s.contains("\n"): return s
	var best := -1; for i in s.length(): if s[i] == " " and (best < 0 or absi(2 * i - s.length()) < absi(2 * best - s.length())): best = i
	return s if best < 0 else s.left(best) + "\n" + s.substr(best + 1)

func _input(e: InputEvent) -> void:
	if not _on or not can_skip or _leave != "" or paused or not clock: return
	var mine: bool = e.is_action(skip_action) if skip_action else (e is InputEventKey and e.physical_keycode in [KEY_SPACE, KEY_ENTER, KEY_ESCAPE]) or (e is InputEventJoypadButton and e.button_index in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_START]) or e is InputEventScreenTouch
	if mine: _held = e.is_pressed(); _hint = 1.6; get_viewport().set_input_as_handled()
	elif e.is_pressed(): _hint = 1.6                                    # any other key shows how to skip
func _skip_ring(dt: float) -> void:
	_hold = minf(1., _hold + dt / skip_hold) if _held and _leave == "" else maxf(0., _hold - dt * 3.); _hint = maxf(0., _hint - dt) if not _held else 1.; _ring.visible = _leave == "" and (_hint > 0. or _hold > 0.); _ring.modulate.a = clampf(_hint * 2.5, 0., 1.)
	if _ring.fill != _hold: _ring.fill = _hold; _ring.queue_redraw()
	if _hold >= 1. and _leave == "": skip()
class Ring extends Control:
	var fill := 0.; var text := ""
	func _draw() -> void:
		var r := size.x / 2.; var f := get_theme_default_font(); var s := int(r * .8); draw_circle(size / 2., r * 1.15, Color(0, 0, 0, .45)); draw_arc(size / 2., r * .8, 0, TAU, 48, Color(1, 1, 1, .3), r * .22, true)
		if fill > 0.: draw_arc(size / 2., r * .8, -PI / 2., -PI / 2. + TAU * fill, 48, Color.WHITE, r * .22, true)
		if text: var w := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, s).x; var p := Vector2(-w - r * .6, r + s * .35); draw_string_outline(f, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, s, 6, Color(0, 0, 0, .8)); draw_string(f, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, s, Color.WHITE)
