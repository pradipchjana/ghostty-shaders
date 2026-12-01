"""Display live GLSL frames in the picker's terminal using Kitty graphics."""

import base64
import secrets
import sys
import time

from shader_renderer import HEIGHT, WIDTH, Renderer


def preview_area(height, width):
    """Return the zero-based row, column, row count, and column count."""
    bottom = height - 7  # keep the keyboard shortcuts and status visible
    if width >= 76:
        row, col = 3, max(30, width // 3)
    else:
        row, col = max(6, (bottom + 4) // 2), 1
    if bottom - row >= 3 and width - col >= 18:
        return row, col, bottom - row, width - col - 1
    return None


class Preview:
    def __init__(self):
        self.renderer = None
        self.image_id = secrets.randbelow(2**32 - 1) + 1
        self.visible = False
        self.last = None
        self.started = self.previous = 0.0
        self.frame_number = 0

    def show(self, library, stack, area):
        if not area:
            self.hide()
            return
        if self.renderer is None:
            self.renderer = Renderer()
        key = tuple(stack)
        now = time.monotonic()
        if key != self.last:
            layers = [(library.title(name), library.scaled_source(name, speed)) for name, speed in stack]
            self.renderer.configure(layers)
            self.last = key
            self.started = self.previous = now
            self.frame_number = 0
        elif self.visible and now - self.previous < 0.10:
            return
        pixels = self.renderer.frame(now - self.started, now - self.previous, self.frame_number)
        # Ghostty 1.3.1 can crash while decompressing Kitty graphics frames.
        payload = base64.b64encode(pixels)
        row, col, rows, cols = area
        controls = (f"a=T,f=32,s={WIDTH},v={HEIGHT},i={self.image_id},p=1,"
                    f"r={rows},c={cols},C=1,q=2,").encode()
        # Preserve curses' cursor and send complete Kitty chunks in one write.
        packet = bytearray(f"\x1b7\x1b[{row + 1};{col + 1}H".encode())
        for pos in range(0, len(payload), 4096):
            more = int(pos + 4096 < len(payload))
            packet.extend(b"\x1b_G" + controls + f"m={more};".encode()
                          + payload[pos:pos + 4096] + b"\x1b\\")
            controls = b""
        packet.extend(b"\x1b8")
        sys.stdout.buffer.write(packet)
        sys.stdout.buffer.flush()
        self.visible = True
        self.previous = now
        self.frame_number += 1

    def hide(self):
        if self.visible:
            sys.stdout.buffer.write(f"\x1b_Ga=d,d=I,i={self.image_id},q=2;\x1b\\".encode())
            sys.stdout.buffer.flush()
            self.visible = False

    def close(self):
        try:
            self.hide()
        finally:
            if self.renderer is not None:
                self.renderer.close()
                self.renderer = None
            self.last = None
