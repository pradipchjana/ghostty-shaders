"""Offscreen GLSL preview using the OpenGL and CoreGraphics frameworks on macOS."""

import ctypes as ct
from pathlib import Path

WIDTH, HEIGHT = 384, 192
BG = (16 / 255, 16 / 255, 24 / 255)
FG = (0.86, 0.88, 0.91)

VERTEX = """#version 410 core
void main() {
    vec2 corner = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
    gl_Position = vec4(2.0 * corner - 1.0, 0.0, 1.0);
}
"""
PREFIX = """#version 410 core
uniform sampler2D iChannel0;
uniform vec3 iResolution, iChannelResolution[4], iPalette[256];
uniform vec3 iBackgroundColor, iForegroundColor, iCursorColor, iCursorText;
uniform vec3 iSelectionForegroundColor, iSelectionBackgroundColor;
uniform float iTime, iTimeDelta, iFrameRate, iChannelTime[4], iSampleRate;
uniform float iTimeCursorChange, iTimeFocus;
uniform int iFrame, iFocus, iCurrentCursorStyle, iPreviousCursorStyle, iCursorVisible;
uniform vec4 iMouse, iDate, iCurrentCursor, iPreviousCursor;
uniform vec4 iCurrentCursorColor, iPreviousCursorColor;
#define CURSORSTYLE_BLOCK 0
#define CURSORSTYLE_BLOCK_HOLLOW 1
#define CURSORSTYLE_BAR 2
#define CURSORSTYLE_UNDERLINE 3
#define CURSORSTYLE_LOCK 4
#define texture2D texture
#define texture(sampler, uv) texture(sampler, vec2((uv).x, 1.0 - (uv).y))
out vec4 previewColor;
#line 1
"""
# Match Ghostty's top-left shader coordinates in the bottom-left OpenGL preview.
MAIN = ("\nvoid main() { mainImage(previewColor, "
        "vec2(gl_FragCoord.x, iResolution.y - gl_FragCoord.y)); }\n")
UINT, INT, FLOAT, PTR = ct.c_uint, ct.c_int, ct.c_float, ct.c_void_p
STRING, DOUBLE = ct.c_char_p, ct.c_double
TEXTURE, FRAMEBUFFER, COLOR_ATTACHMENT = 0x0DE1, 0x8D40, 0x8CE0
RGBA, BYTE = 0x1908, 0x1401


def framework(name, signatures):
    path = Path("/System/Library/Frameworks") / (name + ".framework") / name
    lib = ct.CDLL(str(path))
    for symbol, returns, *args in signatures:
        function = getattr(lib, symbol)
        function.restype = returns
        function.argtypes = args
    return lib


def reverse_rows(pixels):
    stride = WIDTH * 4
    return b"".join(pixels[y:y + stride] for y in range(len(pixels) - stride, -1, -stride))


def terminal_sample():
    cg = framework("CoreGraphics", [
        ("CGColorSpaceCreateDeviceRGB", PTR), ("CGColorSpaceRelease", None, PTR),
        ("CGBitmapContextCreate", PTR, PTR, ct.c_size_t, ct.c_size_t, ct.c_size_t, ct.c_size_t, PTR, UINT),
        ("CGContextRelease", None, PTR),
        ("CGContextSetRGBFillColor", None, PTR, DOUBLE, DOUBLE, DOUBLE, DOUBLE),
        ("CGContextFillRect", None, PTR, Rect),
        ("CGContextSelectFont", None, PTR, STRING, DOUBLE, INT),
        ("CGContextShowTextAtPoint", None, PTR, DOUBLE, DOUBLE, STRING, ct.c_size_t),
    ])
    pixels = ct.create_string_buffer(WIDTH * HEIGHT * 4)
    color_space = cg.CGColorSpaceCreateDeviceRGB()
    context = cg.CGBitmapContextCreate(pixels, WIDTH, HEIGHT, 8, WIDTH * 4, color_space, 1)
    cg.CGColorSpaceRelease(color_space)
    if not context:
        raise ValueError("macOS could not create the preview sample.")
    try:
        cg.CGContextSetRGBFillColor(context, *BG, 1)
        cg.CGContextFillRect(context, Rect(0, 0, WIDTH, HEIGHT))
        cg.CGContextSelectFont(context, b"Menlo", 15, 1)
        for y, color, text in [
            (153, (0.48, 0.84, 0.84), b"Ghostty shader preview"),
            (111, FG, b"$ git status --short"),
            (87, (0.87, 0.76, 0.52), b" M shaders/calm-water.glsl"),
            (46, (0.68, 0.70, 0.76), b"$ echo hello"),
            (22, FG, b"hello"),
        ]:
            cg.CGContextSetRGBFillColor(context, *color, 1)
            cg.CGContextShowTextAtPoint(context, 16, y, text, len(text))
        return pixels.raw
    finally:
        cg.CGContextRelease(context)


class Rect(ct.Structure):
    _fields_ = [(name, DOUBLE) for name in ("x", "y", "width", "height")]


class Renderer:
    def __init__(self):
        self.gl = framework("OpenGL", [
            ("CGLChoosePixelFormat", INT, PTR, PTR, PTR),
            ("CGLCreateContext", INT, PTR, PTR, PTR), ("CGLDestroyPixelFormat", INT, PTR),
            ("CGLSetCurrentContext", INT, PTR), ("CGLDestroyContext", INT, PTR),
            ("glGenVertexArrays", None, INT, PTR), ("glBindVertexArray", None, UINT),
            ("glGenTextures", None, INT, PTR), ("glBindTexture", None, UINT, UINT),
            ("glTexParameteri", None, UINT, UINT, INT),
            ("glTexImage2D", None, UINT, INT, INT, INT, INT, INT, UINT, UINT, PTR),
            ("glGenFramebuffers", None, INT, PTR), ("glBindFramebuffer", None, UINT, UINT),
            ("glFramebufferTexture2D", None, UINT, UINT, UINT, UINT, INT),
            ("glCheckFramebufferStatus", UINT, UINT), ("glViewport", None, INT, INT, INT, INT),
            ("glCreateShader", UINT, UINT), ("glShaderSource", None, UINT, INT, PTR, PTR),
            ("glCompileShader", None, UINT), ("glGetShaderiv", None, UINT, UINT, PTR),
            ("glGetShaderInfoLog", None, UINT, INT, PTR, PTR), ("glDeleteShader", None, UINT),
            ("glCreateProgram", UINT), ("glAttachShader", None, UINT, UINT),
            ("glLinkProgram", None, UINT), ("glUseProgram", None, UINT),
            ("glGetProgramiv", None, UINT, UINT, PTR), ("glGetProgramInfoLog", None, UINT, INT, PTR, PTR),
            ("glDeleteProgram", None, UINT), ("glGetUniformLocation", INT, UINT, STRING),
            ("glUniform3f", None, INT, FLOAT, FLOAT, FLOAT), ("glUniform1f", None, INT, FLOAT),
            ("glUniform1i", None, INT, INT), ("glDrawArrays", None, UINT, INT, INT),
            ("glReadPixels", None, INT, INT, INT, INT, UINT, UINT, PTR),
        ])
        gl = self.gl
        fmt, self.context, count = PTR(), PTR(), INT()
        # OpenGL 4.1 core profile, allowing an offscreen renderer.
        flags = (INT * 4)(99, 0x4100, 96, 0)
        if gl.CGLChoosePixelFormat(flags, ct.byref(fmt), ct.byref(count)) or not fmt:
            raise ValueError("macOS could not create an offscreen OpenGL pixel format.")
        try:
            if gl.CGLCreateContext(fmt, None, ct.byref(self.context)):
                raise ValueError("macOS could not create an offscreen OpenGL context.")
        finally:
            gl.CGLDestroyPixelFormat(fmt)
        try:
            if gl.CGLSetCurrentContext(self.context):
                raise ValueError("macOS could not activate the preview renderer.")
            vao, fbo = UINT(), UINT()
            gl.glGenVertexArrays(1, ct.byref(vao))
            gl.glBindVertexArray(vao)
            gl.glGenFramebuffers(1, ct.byref(fbo))
            gl.glBindFramebuffer(FRAMEBUFFER, fbo)
            self.textures = (UINT * 3)()
            gl.glGenTextures(3, self.textures)
            self.sample = terminal_sample()
            for index, texture in enumerate(self.textures):
                gl.glBindTexture(TEXTURE, texture)
                for param in (0x2800, 0x2801):  # magnification and minification
                    gl.glTexParameteri(TEXTURE, param, 0x2601)
                for param in (0x2802, 0x2803):  # clamp both axes to the edge
                    gl.glTexParameteri(TEXTURE, param, 0x812F)
                pixels = reverse_rows(self.sample) if index == 0 else None
                gl.glTexImage2D(TEXTURE, 0, 0x8058, WIDTH, HEIGHT, 0, RGBA, BYTE, pixels)
            gl.glFramebufferTexture2D(FRAMEBUFFER, COLOR_ATTACHMENT, TEXTURE, self.textures[1], 0)
            if gl.glCheckFramebufferStatus(FRAMEBUFFER) != 0x8CD5:
                raise ValueError("macOS could not allocate the preview framebuffer.")
            gl.glViewport(0, 0, WIDTH, HEIGHT)
            self.vertex = self.compile(0x8B31, VERTEX)
            self.programs = []
            self.output = ct.create_string_buffer(WIDTH * HEIGHT * 4)
        except BaseException:
            self.close()
            raise

    def compile(self, kind, source):
        gl = self.gl
        shader = gl.glCreateShader(kind)
        encoded = STRING(source.encode())
        gl.glShaderSource(shader, 1, ct.byref(encoded), None)
        gl.glCompileShader(shader)
        ok = INT()
        gl.glGetShaderiv(shader, 0x8B81, ct.byref(ok))
        if not ok:
            log = ct.create_string_buffer(2048)
            gl.glGetShaderInfoLog(shader, len(log), None, log)
            gl.glDeleteShader(shader)
            raise ValueError(log.value.decode(errors="replace").strip())
        return shader

    def configure(self, layers):
        gl = self.gl
        for program, _ in self.programs:
            gl.glDeleteProgram(program)
        self.programs.clear()
        for title, source in layers:
            try:
                frag = self.compile(0x8B30, PREFIX + source + MAIN)
            except ValueError as exc:
                raise ValueError(f"{title}: {exc}") from exc
            program = gl.glCreateProgram()
            gl.glAttachShader(program, self.vertex)
            gl.glAttachShader(program, frag)
            gl.glLinkProgram(program)
            gl.glDeleteShader(frag)
            ok = INT()
            gl.glGetProgramiv(program, 0x8B82, ct.byref(ok))
            if not ok:
                log = ct.create_string_buffer(2048)
                gl.glGetProgramInfoLog(program, len(log), None, log)
                gl.glDeleteProgram(program)
                raise ValueError(f"{title}: {log.value.decode(errors='replace').strip()}")
            gl.glUseProgram(program)
            for name, vector in {
                "iResolution": (WIDTH, HEIGHT, 1), "iChannelResolution[0]": (WIDTH, HEIGHT, 1),
                "iBackgroundColor": BG, "iForegroundColor": FG, "iCursorColor": FG,
                "iCursorText": BG, "iSelectionForegroundColor": BG, "iSelectionBackgroundColor": FG,
            }.items():
                gl.glUniform3f(gl.glGetUniformLocation(program, name.encode()), *vector)
            gl.glUniform1i(gl.glGetUniformLocation(program, b"iFocus"), 1)
            timing = [gl.glGetUniformLocation(program, name) for name in (b"iTime", b"iTimeDelta", b"iFrame")]
            self.programs.append((program, timing))

    def frame(self, seconds, delta, number):
        if not self.programs:
            return self.sample
        gl = self.gl
        source = self.textures[0]
        for index, (program, (time_loc, delta_loc, frame_loc)) in enumerate(self.programs):
            target = self.textures[1 + index % 2]
            gl.glFramebufferTexture2D(FRAMEBUFFER, COLOR_ATTACHMENT, TEXTURE, target, 0)
            gl.glBindTexture(TEXTURE, source)
            gl.glUseProgram(program)
            gl.glUniform1f(time_loc, seconds)
            gl.glUniform1f(delta_loc, delta)
            gl.glUniform1i(frame_loc, number)
            gl.glDrawArrays(0x0004, 0, 3)
            source = target
        gl.glReadPixels(0, 0, WIDTH, HEIGHT, RGBA, BYTE, self.output)
        return reverse_rows(self.output.raw)

    def close(self):
        if self.context:
            self.gl.CGLSetCurrentContext(None)
            self.gl.CGLDestroyContext(self.context)
            self.context = None
