#define GHOSTTY_SHADER_SPEED 1.0

void mainImage(out vec4 color, in vec2 pixel) {
    color = texture(iChannel0, pixel / iResolution.xy);
    float t = iTime * GHOSTTY_SHADER_SPEED;
    vec2 effectPixel = vec2(pixel.x, iResolution.y - pixel.y);
    vec2 p = (effectPixel - iResolution.xy * vec2(0.68, 0.5)) / (0.15 * min(iResolution.x, iResolution.y));
    p = mat2(0.97, -0.243, 0.243, 0.97) * p;
    float r = length(p);
    // The far side of the tilted disk appears as an arc above the shadow.
    vec2 tilted = vec2(p.x, p.y * 5.1);
    float diskRadius = length(tilted);
    float disk = smoothstep(0.77, 1.15, diskRadius) * exp(-0.62 * max(0.0, diskRadius - 1.15));
    float angle = atan(tilted.y, tilted.x + 0.00001);
    float streak = 0.72 + 0.28 * sin(15.0 * diskRadius + 3.0 * angle - 1.6 * t);
    float arcRadius = length(vec2(p.x, p.y * 1.13));
    float arc = exp(-9.0 * abs(arcRadius - 1.02)) * smoothstep(-0.12, 0.40, p.y);
    float shadow = 1.0 - smoothstep(0.80, 0.89, r);
    float nearSide = 1.0 - smoothstep(-0.05, 0.12, p.y);
    float ring = exp(-33.0 * abs(r - 0.86));
    vec3 glow = vec3(0.94, 0.39, 0.14) * disk * streak * (1.0 - shadow * (1.0 - nearSide));
    glow += vec3(1.0, 0.73, 0.41) * (0.82 * arc + 0.54 * ring);
    float background = 1.0 - smoothstep(0.04, 0.28, distance(color.rgb, iBackgroundColor * color.a));
    color.rgb = mix(color.rgb, color.rgb * (1.0 - shadow * 0.74) + glow * color.a * 0.60, background);
}
