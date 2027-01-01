"""Resolve one window owner without inspecting titles, arguments or documents."""

import ctypes as c
from ctypes import wintypes as w

import psutil

user = c.WinDLL("user32", use_last_error=True)
user.GetForegroundWindow.restype = w.HWND
user.GetWindowThreadProcessId.argtypes = (w.HWND, c.POINTER(w.DWORD))


def process(hwnd):
    pid = w.DWORD()
    if not hwnd or not user.GetWindowThreadProcessId(hwnd, c.byref(pid)):
        return ""
    try:
        return psutil.Process(pid.value).name().casefold()
    except psutil.Error:
        return ""


def names(value):
    return {name.strip().casefold() for name in value.split(",") if name.strip()}
