# ghostty-shaders

A keyboard-driven shader picker for Ghostty on macOS. Browse calm water, drifting stars, Matrix rain, and a blue glow. Adjust animation speed, combine effects in order, or import your own GLSL.

## Run from a clone

Use Ghostty 1.3.1 or later on macOS and Python 3.9 or later with curses.

```sh
git clone https://github.com/pradipchjana/ghostty-shaders.git
cd ghostty-shaders
./ghostty-shaders
```

Highlight **Calm Water** and press **Enter** to open the preview. Put the preview beside the picker and return keyboard focus to the picker. Browse with **↑/↓** and change the speed with **←/→**. Press **a**, then **⌘⇧,** in your regular Ghostty window to see the applied effect.

## Controls

| Key | Action |
| --- | --- |
| ↑ / ↓ | Select a shader or stack layer |
| ← / → | Change the selected layer’s speed from 0× (freeze) to 4× for shaders with speed support |
| Enter | Open or close the live preview |
| Space | Add the highlighted shader to the stack or remove it |
| Tab | Switch between the library and the ordered stack |
| [ / ] | Move a stack layer earlier or later |
| i | Import a local `.glsl` file by path |
| s / l | Save a named preset or load one into the stack |
| a / o | Apply the current selection or turn managed effects off |
| q / Esc | Close the picker and its preview |

In the library, preview, save, and apply use the highlighted shader. In the stack, those actions use every layer in order. For example, add Space and Matrix Rain with **Space**, press **Tab**, then slow down Space while keeping the rain at 1×. Ghostty feeds each layer’s output into the next layer.

## Bring your own shader

Press **i** and enter the path to a UTF-8 `.glsl` file. The picker copies it to your library. Imports use Ghostty’s Shadertoy-style `mainImage` function. Sample `iChannel0` to include the incoming terminal image. Ghostty compiles the shader when it renders the preview. For a blank or missing effect, check Ghostty’s application logs for compiler diagnostics. [Ghostty shader reference](https://ghostty.org/docs/config/reference#custom-shader)

To expose the speed control, add the following numeric definition on its own line and multiply your animation time by it.

```glsl
#define GHOSTTY_SHADER_SPEED 1.0

void mainImage(out vec4 color, in vec2 pixel) {
    vec2 uv = pixel / iResolution.xy;
    color = texture(iChannel0, uv);
    float t = iTime * GHOSTTY_SHADER_SPEED;
    float glow = 0.5 + 0.5 * sin(uv.x * 8.0 - t);
    color.b += 0.08 * glow * color.a;
}
```

Shaders without this definition use their original timing. The manager changes the speed in a generated copy. See [Calm Water](shaders/calm-water.glsl) for a full example that blends reflections into the terminal background.

## Configuration and recovery

On first apply, the picker appends an optional `config-file` include to your Ghostty config. Managed effects run after any existing shader settings in that file. Imports, presets, generated shaders, and the active stack live under `~/.local/share/ghostty-shaders` or `$XDG_DATA_HOME/ghostty-shaders`. For a custom Ghostty config path, start the picker with `./ghostty-shaders --config /path/to/config.ghostty`.

To turn off the managed stack from another terminal, run the following command from the clone, then reload Ghostty with **⌘⇧,**.

```sh
./ghostty-shaders --off
```

To uninstall, remove the manager’s `config-file` line, then delete the manager’s data directory and clone.
