"""A private Ghostty instance showing the current selection."""

import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time

from shader_library import write_atomic

SAMPLE = """\033[1;36mGhostty shader preview\033[0m

  \033[32m❯\033[0m git status --short
   \033[33mM\033[0m shaders/calm-water.glsl

  \033[35mdef\033[0m reflect(light, water):
      \033[35mreturn\033[0m light * water

  \033[90mDim text\033[0m    Regular text    \033[1mBold text\033[0m    \033[7m Selection \033[0m

Return to the picker to browse and adjust the effect.
"""


def ghostty_parent():
    pid = os.getppid()
    while pid > 1:
        row = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "ppid=,comm="],
                             capture_output=True, text=True).stdout.strip().split(None, 1)
        if len(row) != 2:
            break
        if Path(row[1]).name.lower() == "ghostty":
            return pid
        pid = int(row[0])
    return None


def sample(directory):
    config = directory / "preview.ghostty"
    if not config.is_file():
        return
    parent = ghostty_parent()
    print(SAMPLE, flush=True)
    if not parent:
        print("Press ⌘⇧, in this window to refresh the preview.", flush=True)
    heartbeat = directory / "alive"
    heartbeat.touch()
    previous = None
    while config.exists():
        try:
            current = config.stat().st_mtime_ns
            os.utime(heartbeat, None)
        except FileNotFoundError:
            break
        if current != previous and parent:
            os.kill(parent, signal.SIGUSR2)
        previous = current
        time.sleep(0.25)


class Preview:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ghostty-shaders-")
        self.directory = Path(self.temp.name)
        self.started = 0.0
        self.last = None

    def show(self, library, stack):
        config = self.directory / "preview.ghostty"
        last = tuple(stack)
        if last != self.last:
            options = ("background = #101018\ncustom-shader-animation = always\n"
                       "title = Ghostty shader preview\nwindow-save-state = never\n"
                       "quit-after-last-window-closed = true\nconfirm-close-surface = false\n"
                       "app-notifications = no-config-reload\n")
            write_atomic(config, options + library.render(stack, self.directory))
            self.last = last
        alive = self.directory / "alive"
        if alive.exists() and time.time() - alive.stat().st_mtime < 2.0:
            return
        if time.monotonic() - self.started < 6:
            return
        app = next((str(path) for path in (Path("/Applications/Ghostty.app"),
                    Path.home() / "Applications/Ghostty.app") if path.is_dir()), "Ghostty")
        result = subprocess.run(
            ["/usr/bin/open", "-gn", "-a", app, "--args",
             "--config-default-files=false", f"--config-file={config}",
             "-e", sys.executable, str(Path(__file__).resolve()), str(self.directory)],
            capture_output=True, text=True)
        if result.returncode:
            raise ValueError(result.stderr.strip() or "Ghostty could not open the preview.")
        self.started = time.monotonic()

    def close(self):
        self.temp.cleanup()


if __name__ == "__main__":
    sample(Path(sys.argv[1]))
