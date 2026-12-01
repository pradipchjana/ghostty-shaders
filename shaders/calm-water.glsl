// Speed convention: the manager replaces this numeric default in a working copy.
#define GHOSTTY_SHADER_SPEED 1.0

void mainImage(out vec4 color, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;
    color = texture(iChannel0, uv);
    vec2 effectPixel = vec2(pixel.x, iResolution.y - pixel.y);
    vec2 p = effectPixel / iResolution.y;
    float t = iTime * GHOSTTY_SHADER_SPEED * 0.25;
    // Two gently warped wave fronts form moving bands of reflected light.
    float swell = sin(p.x * 5.0 + p.y * 3.0 + t);
    float ripple = sin(p.y * 32.0 + 2.3 * swell - t * 1.7);
    float crossWave = sin(p.x * 13.0 - p.y * 9.0 + swell + t);
    float glint = pow(0.5 + 0.5 * ripple, 5.0) * (0.6 + 0.4 * crossWave);
    float background = 1.0 - smoothstep(0.025, 0.20,
        distance(color.rgb, iBackgroundColor.rgb));
    vec3 water = mix(vec3(0.015, 0.13, 0.18), vec3(0.19, 0.58, 0.62), glint);
    color.rgb = mix(color.rgb, water * color.a, background * 0.38);
}
