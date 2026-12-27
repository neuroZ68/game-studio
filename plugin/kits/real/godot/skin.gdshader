shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, sss_mode_skin;
uniform sampler2D colour : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D rough : filter_linear_mipmap_anisotropic;
uniform sampler2D bump : hint_normal, filter_linear_mipmap_anisotropic;
uniform float depth = 1.0;
void fragment() {
	ALBEDO = texture(colour, UV).rgb; ROUGHNESS = clamp(texture(rough, UV).g * 1.12 + 0.03, 0.34, 1.0); SPECULAR = 0.40;
	NORMAL_MAP = texture(bump, UV).rgb; NORMAL_MAP_DEPTH = depth;
	SSS_STRENGTH = 0.55; SSS_TRANSMITTANCE_COLOR = vec4(0.75, 0.16, 0.08, 1.0); SSS_TRANSMITTANCE_DEPTH = 0.006; SSS_TRANSMITTANCE_BOOST = 0.1;
}
