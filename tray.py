"""A Windows notification icon using only Python's standard library.

The small V1 NOTIFYICONDATA layout is enough for the icon, tip and callback.
Windows sends clicks to an invisible top-level window on this thread.
"""

import ctypes as c
import logging
from ctypes import wintypes as w
from pathlib import Path
from tkinter import messagebox

from delivery import ROOT

user = c.WinDLL("user32", use_last_error=True)
shell = c.WinDLL("shell32", use_last_error=True)
CALLBACK = 0x8001
WM_CLOSE = 16
LEFT_UP, RIGHT_UP = 0x202, 0x205
ADD, DELETE = 0, 2
MENU_SEPARATOR = 0x800
RETURN_COMMAND = 0x100
PROC = c.WINFUNCTYPE(c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
TASKBAR_CREATED = user.RegisterWindowMessageW("TaskbarCreated")


class IconData(c.Structure):
    _fields_ = [
        ("size", w.DWORD),
        ("window", w.HWND),
        ("id", w.UINT),
        ("flags", w.UINT),
        ("callback", w.UINT),
        ("icon", w.HICON),
        ("tip", w.WCHAR * 64),
    ]


def api(function, result, *args):
    """Declare handles explicitly so they are not truncated on 64-bit Python."""
    function.restype = result
    function.argtypes = args
    return function


create_window = api(
    user.CreateWindowExW,
    w.HWND,
    w.DWORD,
    w.LPCWSTR,
    w.LPCWSTR,
    w.DWORD,
    c.c_int,
    c.c_int,
    c.c_int,
    c.c_int,
    w.HWND,
    w.HMENU,
    w.HINSTANCE,
    c.c_void_p,
)
load_image = api(
    user.LoadImageW, w.HANDLE, w.HINSTANCE, w.LPCWSTR, w.UINT, c.c_int, c.c_int, w.UINT
)
notify = api(shell.Shell_NotifyIconW, w.BOOL, w.DWORD, c.POINTER(IconData))
set_proc = api(
    user.SetWindowLongPtrW if c.sizeof(c.c_void_p) == 8 else user.SetWindowLongW,
    c.c_void_p,
    w.HWND,
    c.c_int,
    PROC,
)
default_proc = api(user.DefWindowProcW, c.c_ssize_t, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
create_menu = api(user.CreatePopupMenu, w.HMENU)
append = api(user.AppendMenuW, w.BOOL, w.HMENU, w.UINT, c.c_size_t, w.LPCWSTR)
track = api(
    user.TrackPopupMenu,
    w.UINT,
    w.HMENU,
    w.UINT,
    c.c_int,
    c.c_int,
    c.c_int,
    w.HWND,
    c.c_void_p,
)
destroy_menu = api(user.DestroyMenu, w.BOOL, w.HMENU)
foreground = api(user.SetForegroundWindow, w.BOOL, w.HWND)
post = api(user.PostMessageW, w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
destroy_window = api(user.DestroyWindow, w.BOOL, w.HWND)
destroy_icon = api(user.DestroyIcon, w.BOOL, w.HICON)
set_timer = api(user.SetTimer, c.c_size_t, w.HWND, c.c_size_t, w.UINT, c.c_void_p)


class Tray:
    def __init__(self, actions):
        self.actions = actions
        self.window = create_window(
            0, "STATIC", "NBS Tray", 0, 0, 0, 0, 0, None, None, None, None
        )
        self.callback = PROC(self.receive)  # Keep a reference while Windows uses it.
        if not self.window or not set_proc(self.window, -4, self.callback):
            raise c.WinError(c.get_last_error())
        icon = load_image(None, str(Path(ROOT) / "nbs.ico"), 1, 0, 0, 0x10 | 0x40)
        if not icon:
            destroy_window(self.window)
            raise c.WinError(c.get_last_error())
        self.data = IconData(
            c.sizeof(IconData), self.window, 1, 7, CALLBACK, icon, "No Bullshit Suite"
        )

    def menu(self):
        menu = create_menu()
        try:
            for index, (title, _) in enumerate(self.actions, 1):
                append(menu, 0 if title else MENU_SEPARATOR, index, title)
            point = w.POINT()
            user.GetCursorPos(c.byref(point))
            foreground(self.window)
            choice = track(
                menu, RETURN_COMMAND | 2, point.x, point.y, 0, self.window, None
            )
            post(self.window, 0, 0, 0)
        finally:
            destroy_menu(menu)
        if choice:
            self.actions[choice - 1][1]()

    def receive(self, window, message, wp, lp):
        if message == CALLBACK and lp in (LEFT_UP, RIGHT_UP):
            try:
                self.menu()
            except Exception as exc:
                # Never propagate a Python exception through a Win32 callback.
                logging.getLogger(__name__).exception("Tray command failed")
                messagebox.showerror("NBS launcher", str(exc))
        elif message == TASKBAR_CREATED and hasattr(self, "data"):
            notify(ADD, c.byref(self.data))
        elif message in (WM_CLOSE, 0x113):  # WM_TIMER ends an automated smoke test.
            self.quit()
        else:
            return default_proc(window, message, wp, lp)
        return 0

    def attach(self, exit_suite):
        """Tk already dispatches Win32 messages on this thread."""
        self.quit = exit_suite
        self.actions += [("", None), ("Exit NBS", exit_suite)]
        if not notify(ADD, c.byref(self.data)):
            self.detach()
            raise OSError("Windows could not create the NBS tray icon.")

    def detach(self):
        notify(DELETE, c.byref(self.data))
        destroy_icon(self.data.icon)
        destroy_window(self.window)

    def quit(self):
        user.PostQuitMessage(0)

    def run(self, smoke=False):
        self.actions += [("", None), ("Exit NBS", self.quit)]
        try:
            if not notify(ADD, c.byref(self.data)):
                raise OSError("Windows could not create the NBS tray icon.")
            if smoke and not set_timer(self.window, 1, 500, None):
                raise OSError("Cannot start the tray test timer.")
            msg = w.MSG()
            while user.GetMessageW(c.byref(msg), None, 0, 0) > 0:
                user.TranslateMessage(c.byref(msg))
                user.DispatchMessageW(c.byref(msg))
        finally:
            self.detach()
