import tempfile
import unittest
from pathlib import Path

from shader_library import Library


class LibraryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="shader tests ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lib = Library(self.root / "data", self.root / "config.ghostty")

    def test_apply_repeat_reorder_and_off_preserve_user_config(self):
        original = b"# my config\r\nfont-size = 14"
        self.lib.config.write_bytes(original)
        stack = [("space", 0.25), ("matrix-rain", 2.0)]
        self.lib.apply(stack)
        saved = self.lib.config.read_bytes()
        self.assertTrue(saved.startswith(original + b"\n"))
        self.assertEqual(saved.count(b"config-file = "), 1)
        self.lib.apply(stack[::-1])
        self.assertEqual(self.lib.active_stack(), stack[::-1])
        files = self.lib.active.read_text().splitlines()[1:]
        sources = [Path(line.split('"')[1]).read_text() for line in files]
        self.assertIn("GHOSTTY_SHADER_SPEED 2.0", sources[0])
        self.assertIn("GHOSTTY_SHADER_SPEED 0.25", sources[1])
        self.lib.apply([])
        self.assertEqual(self.lib.active_stack(), [])
        self.assertNotIn("custom-shader =", self.lib.active.read_text())
        self.assertEqual(self.lib.config.read_bytes(), saved)

    def test_import_and_preset_survive_restart(self):
        source = self.root / "My effect.glsl"
        original = self.lib.source("calm-water")
        source.write_text(original)
        key = self.lib.add(source)
        self.assertEqual(self.lib.add(source), key)
        stack = [(key, 0.0), ("blue-glow", 0.5)]
        self.lib.apply(stack)
        self.lib.save("Evening", stack)
        new = Library(self.lib.root, self.lib.config)
        self.assertEqual(new.load("Evening"), stack)
        self.assertEqual(new.source(key), original)
        source.write_text(original + "\n// different\n")
        with self.assertRaises(ValueError):
            new.add(source)
        new.shaders[key].unlink()
        new.refresh()
        new.apply([])
        self.assertEqual(new.active_stack(), [])

    def test_import_without_speed_control_keeps_original_timing(self):
        original = self.lib.source("space").replace("#define GHOSTTY_SHADER_SPEED 1.0", "")
        source = self.root / "drift.glsl"
        source.write_text(original.replace(" * GHOSTTY_SHADER_SPEED", ""))
        key = self.lib.add(source)
        self.lib.apply([(key, 1)])
        generated = next((self.lib.root / "generated").iterdir())
        self.assertEqual(generated.read_text(), source.read_text())

    def test_invalid_stack_preserves_previous_selection(self):
        stack = [("calm-water", 1)]
        self.lib.apply(stack)
        for invalid in ([("missing", 1)], [("space", -1)], stack + stack):
            with self.assertRaises(ValueError):
                self.lib.apply(invalid)
            self.assertEqual(self.lib.active_stack(), stack)


if __name__ == "__main__":
    unittest.main()
