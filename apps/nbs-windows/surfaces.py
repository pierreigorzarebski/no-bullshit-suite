"""Read top-level window metadata, then revalidate the owner before acting."""

import ctypes as c
import os
from ctypes import wintypes as w
from dataclasses import dataclass

import psutil

user = c.WinDLL("user32", use_last_error=True)
dwm = c.WinDLL("dwmapi")
ENUM = c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
DISPLAY = c.WINFUNCTYPE(w.BOOL, w.HANDLE, w.HDC, c.POINTER(w.RECT), w.LPARAM)


def api(fn, *args):
    fn.argtypes = args
    fn.restype = w.BOOL
    return fn


class Info(c.Structure):
    _fields_ = [
        ("size", w.DWORD),
        ("area", w.RECT),
        ("work", w.RECT),
        ("flags", w.DWORD),
    ]


user.GetWindowThreadProcessId.argtypes = (w.HWND, c.POINTER(w.DWORD))
user.GetWindowTextW.argtypes = (w.HWND, w.LPWSTR, c.c_int)
user.GetClassNameW.argtypes = (w.HWND, w.LPWSTR, c.c_int)
user.GetWindowLongW.argtypes = (w.HWND, c.c_int)
user.GetWindow.argtypes = (w.HWND, w.UINT)
user.GetWindow.restype = w.HWND
dwm.DwmGetWindowAttribute.argtypes = (w.HWND, w.DWORD, c.c_void_p, w.DWORD)
visible = api(user.IsWindowVisible, w.HWND)
minimized = api(user.IsIconic, w.HWND)
maximized = api(user.IsZoomed, w.HWND)
read_rect = api(user.GetWindowRect, w.HWND, c.POINTER(w.RECT))
show = api(user.ShowWindowAsync, w.HWND, c.c_int)
activate = api(user.SetForegroundWindow, w.HWND)
monitor = api(user.GetMonitorInfoW, w.HANDLE, c.POINTER(Info))
move = api(
    user.SetWindowPos, w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT
)


def box(rect):
    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top


def displays():
    screens = []

    @DISPLAY
    def collect(handle, _dc, _rect, _data):
        info = Info()
        info.size = c.sizeof(info)
        if monitor(handle, c.byref(info)):
            screens.append((not bool(info.flags & 1), box(info.work)))
        return True

    if not user.EnumDisplayMonitors(None, None, collect, 0) or not screens:
        raise OSError("No display work area available.")
    return [rect for _, rect in sorted(screens)]


def owner(hwnd):
    pid = w.DWORD()
    user.GetWindowThreadProcessId(hwnd, c.byref(pid))
    return pid.value


@dataclass(frozen=True)
class Item:
    hwnd: int
    pid: int
    name: str
    title: str
    rect: tuple
    zoomed: bool = False
    iconic: bool = False

    def valid(self):
        return visible(self.hwnd) and owner(self.hwnd) == self.pid


def windows(include_self=False):
    items = []
    names = {}

    @ENUM
    def collect(hwnd, _data):
        if (
            not visible(hwnd)
            or user.GetWindow(hwnd, 4)
            or user.GetWindowLongW(hwnd, -20) & 0x80
        ):
            return True
        pid = owner(hwnd)
        if not pid or (pid == os.getpid() and not include_self):
            return True
        cloak = w.DWORD()
        dwm.DwmGetWindowAttribute(hwnd, 14, c.byref(cloak), c.sizeof(cloak))
        if cloak.value:
            return True
        rect = w.RECT()
        text = c.create_unicode_buffer(512)
        cls = c.create_unicode_buffer(128)
        user.GetClassNameW(hwnd, cls, len(cls))
        if cls.value in (
            "Progman",
            "WorkerW",
            "Shell_TrayWnd",
            "Shell_SecondaryTrayWnd",
        ):
            return True
        if not user.GetWindowTextW(hwnd, text, len(text)) or not read_rect(
            hwnd, c.byref(rect)
        ):
            return True
        if pid not in names:
            try:
                names[pid] = psutil.Process(pid).name()
            except psutil.Error:
                names[pid] = ""
        if names[pid]:
            items.append(
                Item(
                    hwnd,
                    pid,
                    names[pid],
                    text.value,
                    box(rect),
                    bool(maximized(hwnd)),
                    bool(minimized(hwnd)),
                )
            )
        return True

    user.EnumWindows(collect, 0)
    return items


def switch(item):
    if not item.valid():
        return False
    if minimized(item.hwnd):
        show(item.hwnd, 9)
    return bool(activate(item.hwnd))


def place(item, rect, zoom=False):
    if not item.valid() or minimized(item.hwnd):
        return False
    if maximized(item.hwnd):
        show(item.hwnd, 9)
    # No activation, z-order changes or waiting on another UI thread.
    if not move(item.hwnd, None, *rect, 0x4000 | 0x10 | 0x04):
        return False
    if zoom:
        show(item.hwnd, 3)
    return True
