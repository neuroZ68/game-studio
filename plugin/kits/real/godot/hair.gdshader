shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha, diffuse_burley, specular_schlick_ggx;
uniform vec3 tint : source_color = vec3(0.19, 0.125, 0.085);
uniform float strands = 6.0;
uniform float grey = 0.1;
float h1(float x) { return fract(sin(x * 91.345) * 47453.545); }
void fragment() {
	float card = floor(UV.x * 8.0); float u = fract(UV.x * 8.0); float a = 0.0; float id = 0.0;
	if (strands < 1.5) { a = 1.0 - smoothstep(0.55, 1.0, abs(u - 0.5) * 2.0 / max(1.0 - UV.y * 0.8, 0.05)); }
	else for (int i = 0; i < int(strands); i++) {
		float s = float(i) + card * 17.0; float c = 0.08 + 0.84 * h1(s) + (h1(s + 3.1) - 0.5) * 0.25 * UV.y; float w = 0.035 * (1.0 - 0.75 * UV.y) + 0.004; float len = 0.62 + 0.38 * h1(s + 7.7);
		float m = (1.0 - smoothstep(w * 0.5, w, abs(u - c))) * step(UV.y, len); if (m > a) { a = m; id = h1(s + 5.3); }
	}
	vec3 c3 = tint * (0.65 + 0.8 * id) * COLOR.r; if (h1(id * 71.0 + card) < grey) c3 = mix(c3, vec3(0.45, 0.43, 0.41), 0.75);
	ALBEDO = c3; ALPHA = a; ALPHA_HASH_SCALE = 1.0; ROUGHNESS = 0.46; SPECULAR = 0.30; ANISOTROPY = 0.75; BACKLIGHT = tint * 0.6; AO = mix(0.5, 1.0, smoothstep(0.0, 0.5, UV.y)); AO_LIGHT_AFFECT = 0.5;
}
