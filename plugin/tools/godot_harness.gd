extends SceneTree
## Used by engine.py with "godot -s". Lives outside the project, so the game never ships it and needs no changes for it.
## --job=FILE  play a scene (or the main scene) with a timed script of real input events, and save pictures.
## --check     load every script, scene, resource and shader, and name the ones that fail.
var steps := []
var out := ""
var clock := 0.0
var started := false
var busy := false


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a == "--check": _check(); return
		if a.begins_with("--job="):
			var job: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a.trim_prefix("--job=")))
			out = job.out
			for s: String in job.steps:
				var p := s.split(" ", false, 2)
				steps.append([float(p[0]), p[1], p[2] if p.size() > 2 else ""])
			steps.sort_custom(func(x, y): return x[0] < y[0])
			var scene: String = job.scene if job.scene != "" else str(ProjectSettings.get_setting("application/run/main_scene", ""))
			if scene == "" or change_scene_to_file(scene) != OK:
				push_error("cannot open the scene '%s'" % scene); quit(2); return
			started = true
			return
	quit(2)


func _process(dt: float) -> bool:
	if not started or busy or current_scene == null: return false
	clock += dt
	if steps.is_empty(): quit(); return false
	if steps[0][0] <= clock:
		var s: Array = steps.pop_front()
		busy = true
		_do(s[1], s[2])
	return false


func _action(a: String, down: bool) -> void:
	if not InputMap.has_action(a): push_error("no input action called '%s'" % a); return
	var e := InputEventAction.new(); e.action = a; e.pressed = down; e.strength = 1.0 if down else 0.0
	Input.parse_input_event(e)


func _move(at: Vector2, by: Vector2) -> void:
	var m := InputEventMouseMotion.new(); m.position = at; m.global_position = at; m.relative = by; m.screen_relative = by; m.button_mask = Input.get_mouse_button_mask(); Input.parse_input_event(m)


func _button(at: Vector2, down: bool, which: MouseButton, more: Array) -> void:
	var b := InputEventMouseButton.new(); b.button_index = which; b.pressed = down; b.position = at; b.global_position = at; b.shift_pressed = "shift" in more; b.ctrl_pressed = "ctrl" in more
	Input.parse_input_event(b)


func _glide(a: Vector2, b: Vector2, seconds: float, captured := false) -> void:
	var t := 0.0; var last := a
	while t < seconds:
		await process_frame
		t += root.get_process_delta_time(); var p := a.lerp(b, minf(1.0, t / maxf(seconds, 0.001)))
		_move(Vector2(root.size) / 2 if captured else p, p - last); last = p


func _value(text: String):
	var names := ["tree", "scene", "Input"]; var values: Array = [self, current_scene, Input]
	for n in root.get_children():
		if n != current_scene and ProjectSettings.has_setting("autoload/" + n.name): names.append(str(n.name)); values.append(n)
	var ex := Expression.new()
	if ex.parse(text, names) != OK: push_error("cannot read '%s': %s" % [text, ex.get_error_text()]); return null
	var r = ex.execute(values, current_scene, false)
	if ex.has_execute_failed(): push_error("failed: '%s': %s" % [text, ex.get_error_text()]); return null
	return r


func _picture() -> Image:
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()


func _do(cmd: String, arg: String) -> void:
	match cmd:
		"press": _action(arg, true)
		"release": _action(arg, false)
		"tap":
			_action(arg, true)
			await create_timer(0.06, true, false, true).timeout
			_action(arg, false)
		"key":
			for d in [true, false]:
				var k := InputEventKey.new(); k.keycode = OS.find_keycode_from_string(arg); k.physical_keycode = k.keycode; k.pressed = d
				if arg.length() == 1: k.unicode = arg.unicode_at(0)
				Input.parse_input_event(k)
				await create_timer(0.05, true, false, true).timeout
		"click", "down", "up":                                      # click X Y [right] [shift] [ctrl]
			var v := arg.split(" ", false); var at := Vector2(float(v[0]), float(v[1]))
			_move(at, Vector2.ZERO); await process_frame
			for d: bool in ([true, false] if cmd == "click" else [cmd == "down"]):
				_button(at, d, MOUSE_BUTTON_RIGHT if "right" in v else MOUSE_BUTTON_LEFT, v); await process_frame
		"drag":                                                      # drag X Y X2 Y2 SECONDS: box selection, moving things
			var v := arg.split_floats(" ", false); var a := Vector2(v[0], v[1]); var b := Vector2(v[2], v[3])
			_move(a, Vector2.ZERO); await process_frame; _button(a, true, MOUSE_BUTTON_LEFT, []); await _glide(a, b, v[4] if v.size() > 4 else 0.3); _button(b, false, MOUSE_BUTTON_LEFT, [])
		"look":                                                      # look DX DY SECONDS: mouse movement for games that capture the mouse
			var v := arg.split_floats(" ", false); await _glide(Vector2.ZERO, Vector2(v[0], v[1]), v[2] if v.size() > 2 else 0.2, true)
		"stick":                                                     # stick AXIS VALUE: game controller, axes 0-3 sticks, 4-5 triggers
			var v := arg.split_floats(" ", false); var e := InputEventJoypadMotion.new(); e.axis = int(v[0]) as JoyAxis; e.axis_value = v[1]; Input.parse_input_event(e)
		"eval": print("eval ", arg, " = ", _value(arg))
		"until":
			var end := Time.get_ticks_msec() + 60000; var ok := false
			while Time.get_ticks_msec() < end:
				var r = _value(arg)
				if r: ok = true; break
				await create_timer(0.1, true, false, true).timeout
			print("until ", arg, " : ", "yes" if ok else "NEVER HAPPENED")
			if not ok: push_error("waited 60 s for: " + arg)
		"shot":
			var img := await _picture(); var path := "%s/%s.png" % [out, arg if arg != "" else "shot"]
			img.save_png(path); print("SHOT ", path)
		"strip":
			var v := arg.split(" ", false); var n := int(v[1]) if v.size() > 1 else 6; var gap := float(v[2]) if v.size() > 2 else 0.1
			var cols := mini(n, 4); var sheet: Image = null; var size := Vector2i.ZERO
			for i in n:
				var img := await _picture(); img.convert(Image.FORMAT_RGB8)
				size = img.get_size() / 2; img.resize(size.x, size.y, Image.INTERPOLATE_BILINEAR)
				if sheet == null: sheet = Image.create(size.x * cols, size.y * ceili(float(n) / cols), false, Image.FORMAT_RGB8)
				sheet.blit_rect(img, Rect2i(Vector2i.ZERO, size), Vector2i(i % cols * size.x, i / cols * size.y))
				await create_timer(gap, true, false, true).timeout
			var path := "%s/%s.png" % [out, v[0]]
			sheet.save_png(path); print("STRIP ", path, " (", n, " pictures, ", gap, " s apart, left to right, top to bottom)")
		_: push_error("unknown command: " + cmd)
	busy = false


func _check() -> void:
	await process_frame                                       # autoloads are ready now
	var count := [0, 0]
	_walk("res://", count)
	print("checked %d files, %d failed" % count)
	quit(1 if count[1] else 0)


func _walk(dir: String, count: Array) -> void:
	for d in DirAccess.get_directories_at(dir):
		if not d.begins_with(".") and not FileAccess.file_exists(dir.path_join(d).path_join(".gdignore")): _walk(dir.path_join(d), count)
	for f in DirAccess.get_files_at(dir):
		if f.get_extension() in ["gd", "tscn", "scn", "tres", "res", "gdshader"]:
			count[0] += 1
			var r = load(dir.path_join(f))
			if r == null or (r is GDScript and not r.can_instantiate() and not r.is_abstract()): count[1] += 1; print("FAILED ", dir.path_join(f))
