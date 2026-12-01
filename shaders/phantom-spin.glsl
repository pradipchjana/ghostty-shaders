// A little glass ghost turns on its vertical axis. Longitude drives the face and pleated hem.
#define GHOSTTY_SHADER_SPEED 1.0

void mainImage(out vec4 color, in vec2 pixel) {
    color = texture(iChannel0, pixel / iResolution.xy);
    float t = iTime * GHOSTTY_SHADER_SPEED;
    float size = min(iResolution.x, iResolution.y) * 0.24;
    vec2 effectPixel = vec2(pixel.x, iResolution.y - pixel.y);
    vec2 p = (effectPixel - iResolution.xy * vec2(0.72, 0.50)) / size;
    p.y -= 0.065 * sin(t * 0.75);
    if (abs(p.x) > 0.86 || abs(p.y) > 1.05) return;

    float cap = max(p.y - 0.16, 0.0) / 0.82;
    float radius = 0.67 * sqrt(max(0.0, 1.0 - cap * cap)) + 0.10 * max(-p.y, 0.0);
    float nx = clamp(p.x / max(radius, 0.001), -1.0, 1.0);
    float longitude = asin(nx) - t * 0.68;
    float hem = -0.67 + 0.115 * cos(5.0 * longitude) + 0.035 * sin(2.0 * longitude);
    float edge = max(max(abs(p.x) - radius, p.y - 0.98), hem - p.y);
    float aa = 1.5 / size;
    float body = 1.0 - smoothstep(-aa, aa, edge);

    vec3 normal = normalize(vec3(nx, cap, sqrt(max(0.0, 1.0 - nx * nx))));
    float light = max(0.0, dot(normal, normalize(vec3(-0.55, 0.75, 0.58))));
    float pleat = (0.5 + 0.5 * cos(5.0 * longitude)) * (1.0 - smoothstep(-0.6, 0.35, p.y));
    vec3 glass = mix(vec3(0.16, 0.21, 0.53), vec3(0.55, 0.95, 0.94), 0.72 * light + 0.22 * pleat);
    glass += vec3(0.18, 0.24, 0.36) * exp(-24.0 * abs(edge));
    // Wrap the face with the surface; it disappears naturally around the back.
    float faceAngle = atan(sin(longitude), cos(longitude));
    float eye = length(vec2((abs(faceAngle) - 0.33) / 0.095, (p.y - 0.27) / 0.145));
    glass = mix(glass, vec3(0.025, 0.055, 0.11), 1.0 - smoothstep(0.82, 1.15, eye));
    float background = 1.0 - smoothstep(0.04, 0.28, distance(color.rgb, iBackgroundColor * color.a));
    color.rgb = mix(color.rgb, glass * color.a, body * background * 0.55);
}
