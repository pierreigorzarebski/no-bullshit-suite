"""Short-lived plaintext history. Read only new copies after explicit opt-in."""

import ctypes as c
from ctypes import wintypes as w

from foreground import process, user

kernel = c.WinDLL("kernel32", use_last_error=True)
user.GetClipboardOwner.restype = w.HWND
user.GetClipboardData.argtypes = (w.UINT,)
user.GetClipboardData.restype = w.HANDLE
kernel.GlobalSize.argtypes = (w.HANDLE,)
kernel.GlobalSize.restype = c.c_size_t
kernel.GlobalLock.argtypes = (w.HANDLE,)
kernel.GlobalLock.restype = c.c_void_p
kernel.GlobalUnlock.argtypes = (w.HANDLE,)
TEXT = 13
MAX = 16384


def sample(excluded):
    if not user.OpenClipboard(None):
        return None
    try:
        if not user.IsClipboardFormatAvailable(TEXT):
            return None
        for flag in (
            "ExcludeClipboardContentFromMonitorProcessing",
            "CanIncludeInClipboardHistory",
            "CanUploadToCloudClipboard",
        ):
            code = user.RegisterClipboardFormatW(flag)
            if not code or user.IsClipboardFormatAvailable(code):
                return None
        owner = process(user.GetClipboardOwner())
        if (
            not owner
            or owner in excluded
            or process(user.GetForegroundWindow()) in excluded
        ):
            return None
        handle = user.GetClipboardData(TEXT)
        size = kernel.GlobalSize(handle) if handle else 0
        if not 2 <= size <= MAX * 2 + 2:
            return None
        pointer = kernel.GlobalLock(handle)
        if not pointer:
            return None
        try:
            return c.wstring_at(pointer, size // 2).split("\0", 1)[0]
        finally:
            kernel.GlobalUnlock(handle)
    finally:
        user.CloseClipboard()


def updated(items, now, minutes, text=None):
    fresh = [(t, s) for t, s in items if now - t < minutes * 60 and s != text]
    if text and text.strip() and len(text) <= MAX:
        fresh.insert(0, (now, text))
    return fresh[:50]
