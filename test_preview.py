import base64
import io
import re
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from preview import Preview, preview_area
from shader_library import Library
from shader_renderer import HEIGHT, WIDTH, Renderer


@unittest.skipUnless(sys.platform == "darwin", "uses the macOS OpenGL framework")
class InlinePreviewTest(unittest.TestCase):
    def test_preview_matches_ghostty_coordinate_origin_and_texture_orientation(self):
        renderer = Renderer()
        try:
            renderer.configure([("passthrough", """
                void mainImage(out vec4 color, in vec2 pixel) {
                    color = texture(iChannel0, pixel / iResolution.xy);
                }
            """)])
            self.assertEqual(renderer.frame(0.0, 0.0, 0), renderer.sample)

            renderer.configure([("vertical coordinate", """
                void mainImage(out vec4 color, in vec2 pixel) {
                    float y = pixel.y / iResolution.y;
                    color = vec4(y, y, y, 1.0);
                }
            """)])
            image = renderer.frame(0.0, 0.0, 0)
            x = WIDTH // 2
            top = image[x * 4]
            bottom = image[((HEIGHT - 1) * WIDTH + x) * 4]
            self.assertLess(top, bottom)
        finally:
            renderer.close()

    def test_import_stack_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Library(Path(tmp) / "data", Path(tmp) / "config")
            shader = Path(tmp) / "color.glsl"
            shader.write_text("void mainImage(out vec4 c, in vec2 p) { c = vec4(1,0,0,1); }")
            red = lib.add(shader)
            shader = Path(tmp) / "swizzle.glsl"
            shader.write_text("void mainImage(out vec4 c, in vec2 p) {"
                              "c = texture(iChannel0, p / iResolution.xy).bgra; }")
            swizzle = lib.add(shader)
            output = io.BytesIO()
            with patch("sys.stdout", SimpleNamespace(buffer=output)):
                preview = Preview()
                try:
                    preview.show(lib, [(red, 1.0), (swizzle, 1.0)], preview_area(24, 92))
                    chunks = re.findall(rb"m=[01];([A-Za-z0-9+/=]+)\x1b\\", output.getvalue())
                    self.assertNotIn(b"o=z,", output.getvalue())
                    image = base64.b64decode(b"".join(chunks), validate=True)
                    self.assertEqual(image, b"\x00\x00\xff\xff" * WIDTH * HEIGHT)
                finally:
                    preview.close()
                self.assertIn(b"a=d,d=I", output.getvalue())
            self.assertFalse(lib.config.exists())
            self.assertFalse(lib.active.exists())

    def test_builtin_motion_and_freeze(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Library(Path(tmp), Path(tmp) / "config")
            renderer = Renderer()
            try:
                for name in lib.shaders:
                    with self.subTest(name=name):
                        renderer.configure([(name, lib.scaled_source(name, 1))])
                        first = renderer.frame(0.0, 0.0, 0)
                        self.assertNotEqual(first, renderer.sample)
                        self.assertNotEqual(first, renderer.frame(2.0, 0.1, 1))
                        renderer.configure([(name, lib.scaled_source(name, 0))])
                        self.assertEqual(first, renderer.frame(2.0, 0.1, 1))
            finally:
                renderer.close()


class PreviewLayoutTest(unittest.TestCase):
    def test_layout(self):
        self.assertGreater(preview_area(24, 80)[1], 1)
        self.assertEqual(preview_area(24, 60)[1], 1)
        self.assertIsNone(preview_area(8, 30))
