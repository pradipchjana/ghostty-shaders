#define GHOSTTY_SHADER_SPEED 1.0
void mainImage(out vec4 color, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;
    color = texture(iChannel0, uv);
    vec2 effectUv = vec2(uv.x, 1.0 - uv.y);
    float wave = 0.5 + 0.5 * sin(8.0 * effectUv.x + 4.0 * effectUv.y - iTime * GHOSTTY_SHADER_SPEED);
    float brightness = max(color.r, max(color.g, color.b));
    float shadow = 1.0 - smoothstep(0.12, 0.45, brightness);
    color.rgb += vec3(0.01, 0.04, 0.10) * wave * shadow * color.a;
}
