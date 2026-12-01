#define GHOSTTY_SHADER_SPEED 1.0

float pulseHash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void mainImage(out vec4 color, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;
    color = texture(iChannel0, uv);

    float t = iTime * GHOSTTY_SHADER_SPEED;
    vec2 effectUv = vec2(uv.x, 1.0 - uv.y);
    vec2 grid = effectUv * vec2(iResolution.x / iResolution.y * 18.0, 18.0);
    vec2 cell = floor(grid);
    vec2 within = fract(grid);

    float seed = pulseHash(cell);
    float node = 1.0 - smoothstep(0.035, 0.075, length(within - 0.5));
    node *= step(0.78, seed);

    float traceDirection = step(0.5, pulseHash(cell + vec2(3.7, 9.2)));
    float horizontalTrace = 1.0 - smoothstep(0.035, 0.060, abs(within.y - 0.5));
    float verticalTrace = 1.0 - smoothstep(0.035, 0.060, abs(within.x - 0.5));
    float trace = mix(horizontalTrace, verticalTrace, traceDirection);
    trace *= step(0.64, pulseHash(cell));

    float lane = fract(seed * 7.0 + t * (0.18 + seed * 0.12));
    float lanePosition = mix(within.y, within.x, traceDirection);
    float pulse = exp(-55.0 * abs(lanePosition - lane));
    pulse *= step(0.82, seed);

    float background = 1.0 - smoothstep(
        0.035, 0.26, distance(color.rgb, iBackgroundColor.rgb));
    vec3 cyan = vec3(0.18, 0.82, 0.78);
    vec3 violet = vec3(0.52, 0.32, 0.88);
    vec3 circuit = mix(cyan, violet, seed) * (trace * 0.10 + node * 0.28 + pulse * 0.65);
    color.rgb = mix(color.rgb, mix(color.rgb, circuit + iBackgroundColor.rgb * 0.18,
                                  0.55) * color.a, background * 0.52);
}
