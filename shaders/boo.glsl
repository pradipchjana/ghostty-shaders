#define GHOSTTY_SHADER_SPEED 1.0

const float PI = 3.14159265359;

float booRandom(float seed) {
    return fract(sin(seed * 127.1 + 311.7) * 43758.5453);
}

float ghostDistance(vec2 p) {
    float cap = length(vec2(p.x, p.y - 0.08)) - 0.52;
    float hem = -0.30 + 0.06 * cos(5.0 * PI * p.x / 0.52);
    return max(cap, hem - p.y);
}

vec2 booWaypoint(float seed, vec2 lower, vec2 upper) {
    vec2 randomPoint = vec2(booRandom(seed + 19.7), booRandom(seed + 53.1));
    return mix(lower, upper, randomPoint);
}

void mainImage(out vec4 color, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;
    color = texture(iChannel0, uv);

    vec2 effectPixel = vec2(pixel.x, iResolution.y - pixel.y);
    float t = iTime * GHOSTTY_SHADER_SPEED;
    float size = min(iResolution.x * 0.09, iResolution.y * 0.20);
    float margin = size * 0.68;
    float left = margin;
    float right = iResolution.x - margin;
    float bottom = margin;
    float top = iResolution.y - margin;
    vec2 lower = vec2(left, bottom);
    vec2 upper = vec2(right, top);
    float segment = floor(t / 2.4);
    float progress = smoothstep(0.0, 1.0, fract(t / 2.4));
    vec2 center = mix(booWaypoint(segment, lower, upper),
                      booWaypoint(segment + 1.0, lower, upper), progress);

    vec2 p = (effectPixel - center) / size;
    p.y += 0.035 * sin(t * 3.0);
    float shape = ghostDistance(p);
    float aa = max(fwidth(shape), 0.0015);
    float body = 1.0 - smoothstep(-aa, aa, shape);
    float outline = 1.0 - smoothstep(0.018, 0.018 + aa, abs(shape));

    float leftEye = 1.0 - smoothstep(0.055, 0.075,
        length((p - vec2(-0.17, 0.08)) * vec2(1.0, 1.25)));
    float rightEye = 1.0 - smoothstep(0.055, 0.075,
        length((p - vec2(0.17, 0.08)) * vec2(1.0, 1.25)));
    float background = 1.0 - smoothstep(
        0.035, 0.26, distance(color.rgb, iBackgroundColor.rgb));
    float glow = exp(-7.0 * max(0.0, length(p) - 0.36));
    vec3 blue = vec3(0.23, 0.48, 1.0);
    vec3 fill = mix(iForegroundColor.rgb, vec3(0.62, 0.78, 1.0), 0.25);
    vec3 ghost = mix(color.rgb, fill, body * background * 0.38);
    ghost = mix(ghost, blue, outline * background * 0.62);
    ghost = mix(ghost, iBackgroundColor.rgb, max(leftEye, rightEye) * background * 0.55);
    ghost += blue * glow * background * 0.035;
    color.rgb = ghost;
}
