#define GHOSTTY_SHADER_SPEED 1.0

float starHash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void mainImage(out vec4 color, in vec2 pixel) {
    color = texture(iChannel0, pixel / iResolution.xy);
    float t = iTime * GHOSTTY_SHADER_SPEED;
    vec2 effectPixel = vec2(pixel.x, iResolution.y - pixel.y);
    vec2 p = effectPixel / iResolution.y;
    vec2 grid = (p + vec2(0.006, 0.001) * t) * 32.0;
    vec2 cell = floor(grid);
    float seed = starHash(cell);
    vec2 center = 0.14 + 0.72 * vec2(seed, starHash(cell + 4.7));
    float star = (1.0 - smoothstep(0.012, 0.08, length(fract(grid) - center)))
        * smoothstep(0.68, 0.94, seed) * (0.75 + 0.25 * sin(t + 40.0 * seed));
    float haze = exp(-5.0 * abs(p.y - 0.5 - 0.22 * sin(p.x * 3.0 + t * 0.03)));
    float background = 1.0 - smoothstep(0.04, 0.25, distance(color.rgb, iBackgroundColor.rgb));
    color.rgb = mix(color.rgb, (vec3(0.045, 0.055, 0.14) * haze
        + vec3(0.73, 0.85, 1.0) * star) * color.a, background * 0.76);
}
