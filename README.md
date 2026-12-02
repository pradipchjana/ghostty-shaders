# ghostty-shaders

A keyboard-driven shader picker for Ghostty on macOS. Preview an animated background inside your terminal, adjust its speed, and apply it when you like how your text looks. The library includes ten effects, each with adjustable speed.

![Calm Water draws soft teal ripples behind a sample shell session](docs/images/calm-water.png)

*One frame from the inline preview of Calm Water.*

## Shader gallery

![Four live preview frames showing a turning glass ghost, green aurora, CRT scanlines, and a tilted black hole](docs/images/effects.png)

| Shader | Effect |
| --- | --- |
| **Phantom Spin** (top left) | A little glass ghost turns in place. Its face slips out of sight as its scalloped hem rotates. |
| **Polar Curtain** (top right) | Three folded curtains of green and violet light drift across the background. |
| **Phosphor Sweep** (bottom left) | Fine scanlines and a slow green refresh band add a CRT finish. Try it as the last layer over Matrix Rain. |
| **Event Horizon** (bottom right) | Amber streaks orbit a black hole in a tilted disk, with a second arc above its shadow. |

The picker also includes **Calm Water**, **Space**, **Matrix Rain**, **Blue Glow**, **Circuit Pulse**, and **Boo**, a shader-native glowing ghost that wanders between pseudo-random points over the terminal background.

### Ghostty’s original rotating logo

Press **b** in the picker to play Ghostty’s own website animation in the current terminal. It needs at least **100 columns × 41 rows**. Press **Esc** to return to the picker with your stack intact. You can also run `ghostty +boo` directly. For a rotating ghost that stays behind your shell while you type, choose **Phantom Spin**, this project’s stackable GLSL effect. [Upstream animation](https://github.com/ghostty-org/ghostty/discussions/7010)

## What you can do with it

- **Find a background you can read over.** Compare effects on the same shell output. Slow the animation down or set it to 0× to keep a still frame.
- **Save a combination you like.** Give each layer its own speed, choose the order, and save the stack as a preset you can load later.
- **Try a shader you wrote or downloaded.** Import a Ghostty-compatible GLSL file and preview it before applying it to your everyday terminal.

## Run from a clone

Run the picker directly inside Ghostty 1.3.1 or later on macOS, with Python 3.9 or later and curses. The picker uses Python’s standard library.

```sh
git clone https://github.com/pradipchjana/ghostty-shaders.git
cd ghostty-shaders
./ghostty-shaders
```

Run `ghostty-shaders --help` for the in-terminal controls, shader speed convention, and configuration tips.

## Install with Homebrew

On macOS, install the picker from the project’s Homebrew tap:

```sh
brew install pradipchjana/ghostty-shaders/ghostty-shaders
```

Install [Ghostty](https://ghostty.org/) separately, then run `ghostty-shaders` from inside a Ghostty terminal. Homebrew installs the Python runtime and the picker’s bundled shaders. The picker is currently supported on macOS.

## Try Calm Water

1. Highlight **Calm Water** and press **Enter**. The live preview appears to the right of the list, or underneath it in a narrow terminal. Keep using the arrow keys in the same window.
2. Press **←** twice to slow the water from **1×** to **0.5×**. Use **↑/↓** to preview the other shaders in the same window.
3. With your preferred shader highlighted, press **a** to apply it. In your regular Ghostty window, press **Command + Shift + comma** to reload the configuration.
4. To turn the effect off, press **o** in the picker and reload Ghostty again.

![Terminal picker with Calm Water highlighted, the shader library, and the keyboard controls](docs/images/shader-picker.png)

## Build a preset

For drifting stars with green rain, highlight **Space** in the library and press the **Space bar** to add it. Do the same for **Matrix Rain**, then press **Tab** to open the stack. Highlight Space and press **←** twice for **0.5×** stars while the rain stays at **1×**.

Ghostty feeds each layer’s output into the next. Use **[** or **]** to move the selected layer earlier or later. Press **s** and enter a name such as `Night Rain`. Next time, press **l** (lowercase L), choose the preset, and press **a** to apply it. Reload Ghostty to see it.

## Controls

**Library** actions preview, save, or apply the highlighted shader. In **Stack**, the same actions use every layer in order.

| Key | Action |
| --- | --- |
| ↑ / ↓ | Select a shader or stack layer |
| ← / → | Change the selected layer’s speed from 0× (freeze) to 4× for shaders with speed support |
| Enter | Open or close the live preview |
| Space | Add the highlighted shader to the stack or remove it |
| Tab | Switch between the library and the ordered stack |
| [ / ] | Move a stack layer earlier or later |
| b | Play the original Ghostty logo demo. Esc returns to the picker |
| i | Import a local `.glsl` file by path |
| s / l | Save a named preset or load one into the stack |
| a / o | Apply the current selection or turn managed effects off |
| q / Esc | Close the picker and its preview |

## Bring your own shader

Press **i**, enter the path to a UTF-8 `.glsl` file (for example, `~/Downloads/ripples.glsl`), and press **Enter**. The picker copies it to your library and selects it. Press **Enter** to open the preview, or **Space** to add it to a stack. Imports use Ghostty’s Shadertoy-style `mainImage` function. Sample `iChannel0` to include the incoming terminal image. The inline preview uses macOS OpenGL 4.1 and Ghostty’s Kitty graphics support to display the effect on sample text. It uses a fixed sample theme and cursor state. Preview compiler errors appear in the picker. When you apply a shader, Ghostty renders it with Metal and your actual terminal theme. Shaders using newer GLSL features can render differently or require testing directly in Ghostty. [Ghostty shader reference](https://ghostty.org/docs/config/reference#custom-shader)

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

To turn off the managed stack from another terminal, run the following command from the clone, then reload Ghostty with **Command + Shift + comma**.

```sh
./ghostty-shaders --off
```

To uninstall, remove the manager’s `config-file` line, then delete the manager’s data directory and clone.
