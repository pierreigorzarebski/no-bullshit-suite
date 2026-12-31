"""Windows shell file operations without a third-party COM dependency.

Vtable positions and method signatures follow IFileOperation in ShObjIdl_core.h.
https://learn.microsoft.com/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifileoperation
"""

import ctypes as c
import os
import re
from contextlib import ExitStack, contextmanager
from ctypes import wintypes as w
from pathlib import Path
from uuid import UUID

PTR = c.c_void_p
GUID = c.c_ubyte * 16
CLASS = GUID.from_buffer_copy(UUID("3ad05575-8857-4850-9277-11b85bdb8e09").bytes_le)
OPERATION = GUID.from_buffer_copy(UUID("947aab5f-0a5c-4c13-b4d6-4bf7836fc9f8").bytes_le)
ITEM = GUID.from_buffer_copy(UUID("43826d1e-e718-42ee-bc55-a1e261c37bfe").bytes_le)
ADD_UNDO = 0x20000000
RECYCLE_ON_DELETE = 0x00080000
WARN_PERMANENT = 0x4000
RENAME_ON_COLLISION = 0x0008

ole = c.windll.ole32
shell = c.windll.shell32
shell.SHCreateItemFromParsingName.argtypes = [w.LPCWSTR, PTR, PTR, c.POINTER(PTR)]
ole.CoCreateInstance.argtypes = [PTR, PTR, w.DWORD, PTR, c.POINTER(PTR)]


def check(status):
    if status < 0:
        raise OSError(
            f"Windows Shell error 0x{status & 0xFFFFFFFF:08X}: {c.FormatError(status)}"
        )


def invoke(obj, index, types=(), *args):
    vtable = c.cast(obj, c.POINTER(c.POINTER(PTR))).contents
    function = c.WINFUNCTYPE(c.c_long, PTR, *types)(vtable[index])
    result = function(obj, *args)
    if index != 2:  # IUnknown::Release returns a reference count.
        check(result)


@contextmanager
def interface(path=None):
    """Own each COM reference until the entire batch has been performed."""
    obj = PTR()
    if path is None:
        check(ole.CoCreateInstance(CLASS, None, 1, OPERATION, c.byref(obj)))
    else:
        check(shell.SHCreateItemFromParsingName(str(path), None, ITEM, c.byref(obj)))
    try:
        yield obj
    finally:
        invoke(obj, 2)


def validate(paths, destination):
    if not paths:
        raise ValueError("Select an item first.")
    if destination is not None and not destination.is_dir():
        raise ValueError("Choose an existing folder.")
    for path in paths:
        if not path.is_absolute() or path.parent == path or not os.path.lexists(path):
            raise ValueError(f"Unavailable item: {path}")
        if destination is not None:
            if destination.resolve().is_relative_to(path.resolve()):
                raise ValueError("Choose a destination outside the selected folder.")
            if os.path.lexists(destination / path.name):
                raise FileExistsError(
                    f"Already present in the destination: {path.name}"
                )


def perform(action, paths, destination=None, owner=None):
    """Return False if Windows reports that some part of a batch was cancelled."""
    if action not in ("copy", "move", "recycle") or (action == "recycle") != (
        destination is None
    ):
        raise ValueError("Invalid file operation.")
    validate(paths, destination)
    check(ole.CoInitializeEx(None, 2))  # COINIT_APARTMENTTHREADED
    try:
        with ExitStack() as refs:
            op = refs.enter_context(interface())
            flags = ADD_UNDO if owner else 0
            flags |= (
                (RECYCLE_ON_DELETE | WARN_PERMANENT)
                if action == "recycle"
                else RENAME_ON_COLLISION
            )
            invoke(op, 5, [w.DWORD], flags)
            if owner:
                invoke(op, 9, [w.HWND], owner)
            target = refs.enter_context(interface(destination)) if destination else None
            for path in paths:
                item = refs.enter_context(interface(path))
                if action == "recycle":
                    invoke(op, 18, [PTR, PTR], item, None)
                else:
                    method = 14 if action == "move" else 16
                    invoke(
                        op, method, [PTR, PTR, w.LPCWSTR, PTR], item, target, None, None
                    )
            invoke(op, 21)
            aborted = w.BOOL()
            invoke(op, 22, [c.POINTER(w.BOOL)], c.byref(aborted))
            return not aborted.value
    finally:
        ole.CoUninitialize()


def child(parent: Path, name: str):
    """Accept a leaf name only. Don't let a dialog supply an alternate stream or path."""
    if (
        not name
        or name.endswith((".", " "))
        or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
        or re.fullmatch(
            r"CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]",
            name.partition(".")[0].strip(),
            re.IGNORECASE,
        )
    ):
        raise ValueError("Enter a valid Windows file or folder name.")
    target = parent / name
    if os.path.lexists(target):
        raise FileExistsError(f"{name} already exists.")
    return target
