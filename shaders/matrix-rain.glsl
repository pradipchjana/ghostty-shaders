#define GHOSTTY_SHADER_SPEED 1.0

float rainHash(vec2 p) {
    return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5453);
}

void mainImage(out vec4 color, in vec2 pixel) {
    color = texture(iChannel0, pixel / iResolution.xy);
    vec2 grid = vec2(pixel.x, iResolution.y - pixel.y) / vec2(14.0, 20.0);
    vec2 cell = floor(grid);
    float seed = rainHash(vec2(cell.x, 3.0));
    float t = iTime * GHOSTTY_SHADER_SPEED;
    float tail = mod(t * (3.0 + 4.0 * seed) + 47.0 * seed - cell.y, 36.0);
    vec2 dotGrid = fract(grid) * vec2(6.0, 8.0);
    float ink = step(0.52, rainHash(cell + floor(dotGrid) * 9.7 + floor(t * 1.4)));
    ink *= step(dotGrid.x, 4.8) * step(dotGrid.y, 6.8);
    ink *= (1.0 - smoothstep(0.30, 0.52, length(fract(dotGrid) - 0.5)));
    float background = 1.0 - smoothstep(0.045, 0.30, distance(color.rgb, iBackgroundColor.rgb));
    color.rgb = mix(color.rgb, mix(vec3(0.04, 0.62, 0.22), vec3(0.53, 0.97, 0.65),
        exp(-3.0 * tail)) * color.a, background * ink * exp(-0.22 * tail) * 0.65);
}
