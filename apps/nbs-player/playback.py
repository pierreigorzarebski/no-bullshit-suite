"""Small MFPlay binding for a Tk window on 64-bit Windows.

Method indices follow the IMFPMediaPlayer vtable in the Windows SDK's
mfplay.h. Keep the three IUnknown entries in mind when checking the layout.
No callback enters Python from a Media Foundation worker thread.
"""

import ctypes as c
from ctypes import wintypes as w
from enum import IntEnum
from pathlib import Path


class State(IntEnum):
    EMPTY = 0
    STOPPED = 1
    PLAYING = 2
    PAUSED = 3
    SHUTDOWN = 4


class Method(IntEnum):
    RELEASE = 2
    PLAY = 3
    PAUSE = 4
    SET_POSITION = 7
    GET_POSITION = 8
    GET_DURATION = 9
    GET_STATE = 13
    SET_VOLUME = 20
    UPDATE_VIDEO = 32
    SHUTDOWN = 38


class TimeValue(c.Structure):
    """PROPVARIANT with a VT_I8 payload, including space for the x64 union."""

    _fields_ = [
        ("vt", c.c_ushort),
        ("reserved", c.c_ushort * 3),
        ("ticks", c.c_int64),
        ("padding", c.c_uint64),
    ]


TICKS = 10_000_000
TIME_FORMAT = (c.c_byte * 16)()  # MFP_POSITIONTYPE_100NS is GUID_NULL.


def checked(result):
    if result < 0:
        raise OSError(
            f"Windows media error 0x{result & 0xFFFFFFFF:08X}. Check the file and installed codecs."
        )


class Playback:
    def __init__(self):
        self.ref = c.c_void_p()
        self.api = c.WinDLL("mfplay")
        self.create = self.api.MFPCreateMediaPlayer
        self.create.argtypes = [
            w.LPCWSTR,
            w.BOOL,
            w.DWORD,
            c.c_void_p,
            w.HWND,
            c.POINTER(c.c_void_p),
        ]
        self.create.restype = c.c_long
        # Tk normally runs in a single-threaded apartment.
        result = c.windll.ole32.CoInitializeEx(None, 2)
        checked(result)
        self.initialized = True

    def call(self, method, *args):
        if not self.ref:
            raise OSError("No media is open.")
        table = c.cast(self.ref, c.POINTER(c.POINTER(c.c_void_p))).contents
        signature = c.WINFUNCTYPE(c.c_long, c.c_void_p, *(type(arg) for arg in args))
        result = signature(table[method])(self.ref, *args)
        if method != Method.RELEASE:
            checked(result)

    def open(self, path, handle, volume=1):
        path = Path(path).resolve(strict=True)
        if not path.is_file():
            raise ValueError("Choose a local media file.")
        self.close()
        try:
            checked(self.create(str(path), False, 0, None, handle, c.byref(self.ref)))
            self.volume(volume)
            self.play()
        except OSError:
            self.close()
            raise

    def state(self):
        if not self.ref:
            return State.EMPTY
        result = c.c_int()
        self.call(Method.GET_STATE, c.pointer(result))
        return State(result.value)

    def seconds(self, method):
        value = TimeValue()
        self.call(method, c.cast(TIME_FORMAT, c.c_void_p), c.pointer(value))
        return value.ticks / TICKS

    @property
    def duration(self):
        return self.seconds(Method.GET_DURATION)

    @property
    def position(self):
        return self.seconds(Method.GET_POSITION)

    def seek(self, seconds):
        value = TimeValue(vt=20, ticks=int(max(0, seconds) * TICKS))
        self.call(
            Method.SET_POSITION, c.cast(TIME_FORMAT, c.c_void_p), c.pointer(value)
        )

    def volume(self, level):
        self.call(Method.SET_VOLUME, c.c_float(max(0, min(1, level))))

    def play(self):
        self.call(Method.PLAY)

    def pause(self):
        self.call(Method.PAUSE)

    def repaint(self):
        self.call(Method.UPDATE_VIDEO)

    def close(self):
        if self.ref:
            try:
                self.call(Method.SHUTDOWN)
            finally:
                self.call(Method.RELEASE)
                self.ref = c.c_void_p()

    def dispose(self):
        self.close()
        if self.initialized:
            c.windll.ole32.CoUninitialize()
            self.initialized = False
