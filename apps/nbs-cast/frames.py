"""Read a visible Windows rectangle into one reusable top-down BGRA buffer."""

import ctypes as c
from ctypes import wintypes as w


def api(library, name, result, *args):
    function = getattr(library, name)
    function.argtypes = args
    function.restype = result
    return function


user = c.WinDLL("user32", use_last_error=True)
gdi = c.WinDLL("gdi32", use_last_error=True)
get_dc = api(user, "GetDC", w.HDC, w.HWND)
release_dc = api(user, "ReleaseDC", c.c_int, w.HWND, w.HDC)
memory_dc = api(gdi, "CreateCompatibleDC", w.HDC, w.HDC)
delete_dc = api(gdi, "DeleteDC", w.BOOL, w.HDC)
delete = api(gdi, "DeleteObject", w.BOOL, w.HANDLE)
select = api(gdi, "SelectObject", w.HANDLE, w.HDC, w.HANDLE)
dib = api(
    gdi,
    "CreateDIBSection",
    w.HANDLE,
    w.HDC,
    c.c_void_p,
    w.UINT,
    c.POINTER(c.c_void_p),
    w.HANDLE,
    w.DWORD,
)
copy = api(
    gdi,
    "BitBlt",
    w.BOOL,
    w.HDC,
    c.c_int,
    c.c_int,
    c.c_int,
    c.c_int,
    w.HDC,
    c.c_int,
    c.c_int,
    w.DWORD,
)
flush = api(gdi, "GdiFlush", w.BOOL)


class CursorInfo(c.Structure):
    _fields_ = [
        ("size", w.DWORD),
        ("flags", w.DWORD),
        ("handle", w.HANDLE),
        ("position", w.POINT),
    ]


class IconInfo(c.Structure):
    _fields_ = [
        ("icon", w.BOOL),
        ("x", w.DWORD),
        ("y", w.DWORD),
        ("mask", w.HANDLE),
        ("image", w.HANDLE),
    ]


cursor_info = api(user, "GetCursorInfo", w.BOOL, c.POINTER(CursorInfo))
icon_info = api(user, "GetIconInfo", w.BOOL, w.HANDLE, c.POINTER(IconInfo))
draw = api(
    user,
    "DrawIconEx",
    w.BOOL,
    w.HDC,
    c.c_int,
    c.c_int,
    w.HANDLE,
    c.c_int,
    c.c_int,
    w.UINT,
    w.HANDLE,
    w.UINT,
)


class Frames:
    def __init__(self, rect, mouse=False):
        self.x, self.y, self.width, self.height = rect
        self.mouse = mouse
        self.screen = self.buffer = self.bitmap = self.previous = None

    def __enter__(self):
        # BITMAPINFOHEADER: negative height selects top-down rows. One plane,
        # 32 bits per pixel and BI_RGB avoid a conversion before feeding FFmpeg.
        header = (c.c_int32 * 10)(40, self.width, -self.height, 1 | (32 << 16))
        bits = c.c_void_p()
        self.screen = get_dc(None)
        self.buffer = memory_dc(self.screen)
        self.bitmap = dib(self.screen, header, 0, c.byref(bits), None, 0)
        if self.screen and self.buffer and self.bitmap and bits.value:
            self.previous = select(self.buffer, self.bitmap)
        if not self.previous:
            self.close()
            raise OSError("Could not allocate a Windows screen buffer.")
        self.data = (c.c_ubyte * (self.width * self.height * 4)).from_address(
            bits.value
        )
        return self

    def cursor(self):
        cursor = CursorInfo(size=c.sizeof(CursorInfo))
        info = IconInfo()
        if (
            cursor_info(c.byref(cursor))
            and cursor.flags & 1
            and icon_info(cursor.handle, c.byref(info))
        ):
            try:
                draw(
                    self.buffer,
                    cursor.position.x - self.x - info.x,
                    cursor.position.y - self.y - info.y,
                    cursor.handle,
                    0,
                    0,
                    0,
                    None,
                    3,
                )
            finally:
                for bitmap in (info.mask, info.image):
                    if bitmap:
                        delete(bitmap)

    def grab(self):
        if not copy(
            self.buffer,
            0,
            0,
            self.width,
            self.height,
            self.screen,
            self.x,
            self.y,
            0x00CC0020,
        ):
            raise OSError("The screen is no longer available.")
        if self.mouse:
            self.cursor()
        flush()
        return memoryview(self.data).cast("B")

    def close(self):
        if self.previous:
            select(self.buffer, self.previous)
        if self.bitmap:
            delete(self.bitmap)
        if self.buffer:
            delete_dc(self.buffer)
        if self.screen:
            release_dc(None, self.screen)

    def __exit__(self, *args):
        self.close()
