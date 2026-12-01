#define GHOSTTY_SHADER_SPEED 1.0

void mainImage(out vec4 color, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;
    color = texture(iChannel0, uv);
    float t = iTime * GHOSTTY_SHADER_SPEED;
    float lineHeight = max(3.0, iResolution.y / 175.0);
    float scanline = 0.5 + 0.5 * cos(6.283185 * pixel.y / lineHeight);
    float phase = fract(uv.y + 0.09 * t);
    float beam = exp(-34.0 * phase) * smoothstep(0.0, 0.012, phase);
    float background = 1.0 - smoothstep(0.03, 0.26, distance(color.rgb, iBackgroundColor * color.a));
    vec3 phosphor = vec3(0.23, 0.78, 0.52);
    float vignette = 1.0 - 0.36 * dot(uv - 0.5, uv - 0.5);
    color.rgb *= 1.0 - 0.08 * scanline;
    color.rgb = mix(color.rgb, color.rgb * vignette + phosphor * color.a
                    * (0.035 + 0.038 * scanline + 0.20 * beam), background);
}
