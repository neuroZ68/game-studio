extends Node3D
# godot --path . -- GLB_FOLDER DL_FOLDER OUT_FOLDER
func tex(p: String, srgb := false) -> ImageTexture:
	var i := Image.load_from_file(p)
	if i == null: print("missing ", p); return null
	if i.get_format() != Image.FORMAT_RGBF and i.get_format() != Image.FORMAT_RGBE9995: i.convert(Image.FORMAT_RGBA8)
	i.generate_mipmaps(srgb == false and p.contains("normal")); return ImageTexture.create_from_image(i)
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); var G := a[0]; var D := a[1]; var out := a[2]; var vp := get_viewport(); vp.use_taa = true; vp.msaa_3d = Viewport.MSAA_4X
	var e := Environment.new(); var sky := Sky.new(); var pm := PanoramaSkyMaterial.new(); pm.panorama = tex(D + "/studio_small_09_2k.hdr"); sky.sky_material = pm; sky.radiance_size = Sky.RADIANCE_SIZE_512; e.sky = sky; e.background_mode = Environment.BG_SKY; e.sky_rotation = Vector3(0, deg_to_rad(110), 0); e.background_energy_multiplier = 0.55
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 1.0; e.ssao_enabled = true; e.ssao_radius = 0.03; e.ssao_intensity = 2.2; e.ssil_enabled = true; e.ssil_radius = 0.2; e.ssil_intensity = 0.7; e.glow_enabled = true; e.glow_intensity = 0.12; e.adjustment_enabled = true; e.adjustment_contrast = 1.08; e.adjustment_saturation = 1.02
	var w := WorldEnvironment.new(); w.environment = e; add_child(w)
	var doc := GLTFDocument.new(); var st := GLTFState.new(); print("load ", doc.append_from_file(G + "/man.glb", st)); var n := doc.generate_scene(st); add_child(n)
	for x in [[Vector3(-.75, .55, .95), 2.6, .07, Color(1, .95, .88)], [Vector3(.95, .35, -.45), 3.2, .05, Color(.80, .88, 1)]]:
		var l := SpotLight3D.new(); add_child(l); l.look_at_from_position(x[0], Vector3(0, 0, .08)); l.light_energy = x[1]; l.light_size = x[2] * 1.6; l.light_specular = 0.55; l.light_color = x[3]; l.spot_range = 4; l.spot_angle = 26; l.shadow_enabled = true; l.shadow_bias = 0.004; l.shadow_normal_bias = 0.15; l.shadow_blur = 1.6
	var sk := ShaderMaterial.new(); sk.shader = load("res://skin.gdshader"); sk.set_shader_parameter("colour", tex(G + "/colour.png")); sk.set_shader_parameter("rough", tex(G + "/rough.png")); sk.set_shader_parameter("bump", tex(G + "/normal.png"))
	var wool := StandardMaterial3D.new(); wool.albedo_texture = tex(D + "/knitted_fleece_diff.jpg"); wool.albedo_color = Color(.58, .63, .70); wool.normal_enabled = true; wool.normal_texture = tex(D + ("/knitted_fleece_nor.png" if FileAccess.file_exists(D + "/knitted_fleece_nor.png") else "/knitted_fleece_nor.jpg")); wool.normal_scale = 1.3; wool.roughness = 0.95; wool.rim_enabled = true; wool.rim = 0.25; wool.rim_tint = 0.6
	var tris := 0
	for m in n.find_children("*", "MeshInstance3D", true, false):
		var nm: String = m.name.to_lower(); var mat: Material = null
		for s in m.mesh.get_surface_count(): tris += m.mesh.surface_get_array_index_len(s) / 3
		if nm.begins_with("skin"): mat = sk
		elif nm.begins_with("jumper") or nm.begins_with("collar"): mat = wool
		elif nm.begins_with("hair") or nm.begins_with("stubble") or nm.begins_with("brow") or nm.begins_with("lash"):
			var h := ShaderMaterial.new(); h.shader = load("res://hair.gdshader"); h.set_shader_parameter("strands", 6.0 if nm.begins_with("hair") else 1.0); h.set_shader_parameter("grey", 0.08 if nm.begins_with("hair") else 0.0); mat = h
			if nm.begins_with("lash"): h.set_shader_parameter("tint", Color(.03, .02, .017))
			if nm.begins_with("stubble"): m.cast_shadow = 0
		elif nm.begins_with("cornea"):
			var c := StandardMaterial3D.new(); c.albedo_color = Color(0, 0, 0, .10); c.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; c.roughness = 0.03; c.metallic_specular = 0.5; mat = c; m.cast_shadow = 0
		elif nm.begins_with("white"):
			var c := StandardMaterial3D.new(); c.vertex_color_use_as_albedo = true; c.albedo_color = Color(.92, .90, .89); c.roughness = 0.16; c.clearcoat_enabled = true; c.clearcoat_roughness = 0.03; mat = c
		if mat: m.material_override = mat
		print(m.name, " ", m.get_aabb().size)
	print("triangles ", tris)
	var cam := Camera3D.new(); add_child(cam); cam.near = 0.02; cam.far = 50; var at := CameraAttributesPractical.new(); cam.attributes = at; RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)
	for s in [["studio", Vector3(.42, -.018, 1.10), Vector3(0, -.018, .06), 19.4, .012, 1.05], ["eyes", Vector3(.10, .012, .42), Vector3(.012, -.004, .12), 18.0, .0, .30], ["side", Vector3(1.0, .02, .35), Vector3(0, -.01, .04), 20.0, .012, 1.0]]:
		cam.fov = s[3]; cam.look_at_from_position(s[1], s[2]); at.dof_blur_far_enabled = s[4] > 0; at.dof_blur_far_distance = s[5] + .16; at.dof_blur_far_transition = .5; at.dof_blur_amount = .12
		for i in 90: await RenderingServer.frame_post_draw
		var t := 0.0
		for i in 30: await RenderingServer.frame_post_draw; t += RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid())
		vp.get_texture().get_image().save_png(out + "/g_" + s[0] + ".png"); print("SHOT ", s[0], " gpu ms ", snappedf(t / 30, .01))
	print("DONE"); get_tree().quit()
