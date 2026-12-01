#define GHOSTTY_SHADER_SPEED 1.0

void mainImage(out vec4 color, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;
    color = texture(iChannel0, uv);
    vec2 effectUv = vec2(uv.x, 1.0 - uv.y);
    float t = iTime * GHOSTTY_SHADER_SPEED * 0.17;
    float x = pixel.x / iResolution.y;
    vec3 glow = vec3(0.0);
    for (int layer = 0; layer < 3; layer++) {
        float i = float(layer);
        float fold = x * (3.1 + 0.3 * i) + t + 0.68 * sin(4.3 * x - t + i);
        float foot = 0.38 + 0.14 * sin(fold + i) + 0.11 * i;
        float altitude = effectUv.y - foot;
        float curtain = smoothstep(-0.024, 0.012, altitude) * exp(-max(altitude, 0.0) * 10.0);
        float filaments = 0.57 + 0.43 * sin(38.0 * fold + i * 7.0);
        vec3 tint = mix(vec3(0.07, 0.77, 0.51), vec3(0.55, 0.23, 0.84),
                        clamp(altitude * 3.6 + i * 0.17, 0.0, 1.0));
        glow += tint * curtain * filaments * 0.30;
    }
    float background = 1.0 - smoothstep(0.035, 0.27, distance(color.rgb, iBackgroundColor * color.a));
    color.rgb = mix(color.rgb, (iBackgroundColor * 0.76 + glow) * color.a, background);
}
