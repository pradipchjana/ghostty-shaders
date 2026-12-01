"""Shader discovery, presets, and Ghostty configuration."""

import fcntl
import hashlib
import json
import math
import os
import re
import tempfile
from pathlib import Path

BUILTINS = Path(__file__).resolve().parent / "shaders"
TITLES = {
    "calm-water": "Calm Water",
    "space": "Space",
    "matrix-rain": "Matrix Rain",
    "blue-glow": "Blue Glow",
    "phantom-spin": "Phantom Spin",
    "polar-curtain": "Polar Curtain",
    "phosphor-sweep": "Phosphor Sweep",
    "event-horizon": "Event Horizon",
    "circuit-pulse": "Circuit Pulse",
    "boo": "Boo",
}
SPEED = re.compile(r"^([ \t]*#[ \t]*define[ \t]+GHOSTTY_SHADER_SPEED[ \t]+)"
                   r"(?:\d+(?:\.\d*)?|\.\d+)(?=[ \t]*(?://[^\n]*)?$)", re.M)
HEADER = "# ghostty-shaders stack "
SPEEDS = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0)


def write_atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
        name = temp.name
        try:
            temp.write(data.encode("utf-8"))
            temp.flush()
            os.replace(name, path)
        finally:
            Path(name).unlink(missing_ok=True)


def ghostty_config():
    mac = Path.home() / "Library/Application Support/com.mitchellh.ghostty"
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "ghostty"
    for folder in (mac, xdg):
        for name in ("config.ghostty", "config"):
            if (folder / name).is_file():
                return folder / name
    return mac / "config.ghostty"


class Library:
    def __init__(self, root, config):
        self.root = Path(root).resolve()
        self.config = Path(config)
        self.active = self.root / "active.ghostty"
        self.refresh()

    def refresh(self):
        self.shaders = {s: BUILTINS / (s + ".glsl") for s in TITLES}
        for path in sorted((self.root / "imports").glob("*.glsl")):
            self.shaders["user/" + path.stem] = path

    def title(self, key):
        return TITLES.get(key, key.removeprefix("user/"))

    def source(self, key):
        return self.shaders[key].read_text(encoding="utf-8")

    def add(self, path):
        path = Path(path).expanduser()
        if not path.is_file() or path.suffix.lower() != ".glsl":
            raise ValueError("Choose an existing .glsl file.")
        source = path.read_text(encoding="utf-8")
        if not re.search(r"\bvoid\s+mainImage\s*\(", source):
            raise ValueError("Expected a Ghostty shader with a mainImage function.")
        if not path.stem.isprintable():
            raise ValueError("Use a printable shader filename.")
        target = self.root / "imports" / (path.stem + ".glsl")
        target.parent.mkdir(parents=True, exist_ok=True)
        # Publish the complete file without replacing a same-named import.
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp) / "import"
            stage.write_text(source, encoding="utf-8")
            try:
                os.link(stage, target)
            except FileExistsError:
                if target.read_text(encoding="utf-8") != source:
                    raise ValueError("This name already exists. Rename the file before importing.")
        self.refresh()
        return "user/" + path.stem

    def check(self, stack):
        if not isinstance(stack, list):
            raise ValueError("Invalid saved stack.")
        seen = set()
        for entry in stack:
            if not isinstance(entry, (tuple, list)) or len(entry) != 2:
                raise ValueError("Invalid saved layer.")
            key, speed = entry
            if not isinstance(key, str) or key not in self.shaders or key in seen:
                raise ValueError(f"Unknown or duplicate layer: {key}")
            if type(speed) not in (int, float) or not math.isfinite(speed) or speed not in SPEEDS:
                raise ValueError(f"Invalid speed for {key}.")
            seen.add(key)
        return [(key, float(speed)) for key, speed in stack]

    def scaled_source(self, key, speed):
        return SPEED.sub(lambda m: m[1] + str(float(speed)), self.source(key), count=1)

    def render(self, stack, directory):
        stack = self.check(stack)
        lines = [HEADER + json.dumps(stack, ensure_ascii=True)]
        for key, speed in stack:
            source = self.scaled_source(key, speed)
            digest = hashlib.sha256(source.encode()).hexdigest()
            path = directory / (digest + ".glsl")
            if any(c in str(path) for c in '\r\n"'):
                raise ValueError("Shader directory has an unsupported quote or newline in its path.")
            if not path.exists():
                write_atomic(path, source)
            lines.append(f'custom-shader = "{path}"')
        return "\n".join(lines) + "\n"

    def active_stack(self):
        if not self.active.exists():
            return []
        first = self.active.read_text(encoding="utf-8").partition("\n")[0]
        if not first.startswith(HEADER):
            raise ValueError(f"Unrecognized managed config: {self.active}")
        return self.check(json.loads(first[len(HEADER):]))

    def apply(self, stack):
        content = self.render(stack, self.root / "generated")
        if not stack and not self.active.exists():
            return
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / "apply.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if self.active.exists():
                with self.active.open(encoding="utf-8") as managed:
                    if not managed.readline().startswith(HEADER):
                        raise ValueError(f"Unrecognized managed config: {self.active}")
            if stack:
                self.config.parent.mkdir(parents=True, exist_ok=True)
                include = f'config-file = "?{self.active}"'.encode()
                with self.config.open("a+b") as file:
                    file.seek(0)
                    original = file.read()
                    if include not in [line.strip() for line in original.splitlines()]:
                        if original and not original.endswith(b"\n"):
                            file.write(b"\n")
                        file.write(include + b"\n")
            write_atomic(self.active, content)

    def preset_names(self):
        return sorted(p.stem for p in (self.root / "presets").glob("*.json"))

    def preset_path(self, name):
        if not re.fullmatch(r"[\w][\w .-]{0,59}", name):
            raise ValueError("Use 1–60 letters, numbers, spaces, dots, hyphens or underscores.")
        return self.root / "presets" / (name + ".json")

    def save(self, name, stack):
        write_atomic(self.preset_path(name), json.dumps(self.check(stack)) + "\n")

    def load(self, name):
        return self.check(json.loads(self.preset_path(name).read_text(encoding="utf-8")))
