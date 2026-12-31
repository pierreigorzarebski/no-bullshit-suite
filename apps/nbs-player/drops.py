"""Accept Windows Explorer file drops without a third-party Tcl extension."""

import ctypes as c
import logging
from ctypes import wintypes as w


def enable_drops(window, accept):
    # Subclass the Tk wrapper, keeping the callback alive until WM_NCDESTROY.
    window.update_idletasks()
    shell = c.WinDLL("shell32")
    comctl = c.WinDLL("comctl32")
    user = c.WinDLL("user32")
    user.GetAncestor.argtypes = [w.HWND, w.UINT]
    user.GetAncestor.restype = w.HWND
    hwnd = user.GetAncestor(window.winfo_id(), 2)
    result = c.c_ssize_t
    callback = c.WINFUNCTYPE(
        result, w.HWND, w.UINT, w.WPARAM, w.LPARAM, c.c_size_t, c.c_size_t
    )
    forward = comctl.DefSubclassProc
    forward.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    forward.restype = result
    query = shell.DragQueryFileW
    query.argtypes = [w.HANDLE, w.UINT, w.LPWSTR, w.UINT]
    query.restype = w.UINT
    shell.DragFinish.argtypes = [w.HANDLE]
    shell.DragAcceptFiles.argtypes = [w.HWND, w.BOOL]
    comctl.SetWindowSubclass.argtypes = [w.HWND, callback, c.c_size_t, c.c_size_t]
    comctl.RemoveWindowSubclass.argtypes = [w.HWND, callback, c.c_size_t]

    @callback
    def receive(handle, msg, wp, lp, index, data):
        if msg == 0x0233:  # WM_DROPFILES
            try:
                paths = []
                for i in range(query(wp, 0xFFFFFFFF, None, 0)):
                    buffer = c.create_unicode_buffer(query(wp, i, None, 0) + 1)
                    if query(wp, i, buffer, len(buffer)):
                        paths.append(buffer.value)
                window.after_idle(accept, paths)
            except Exception:
                logging.getLogger(__name__).exception("Could not read the file drop")
            finally:
                shell.DragFinish(wp)
            return 0
        if msg == 0x0082:  # WM_NCDESTROY
            comctl.RemoveWindowSubclass(handle, receive, index)
        return forward(handle, msg, wp, lp)

    window._file_drop = receive
    if comctl.SetWindowSubclass(hwnd, receive, 1, 0):
        shell.DragAcceptFiles(hwnd, True)
        return True
    return False
