"""Read the current handler. Windows owns file defaults and startup switches."""

import ctypes as c
import os
import re
import winreg
from pathlib import Path

VERB = r"Software\Classes\*\shell\NBS.OpenInNotepad"
TITLE = "Open in Notepad (NBS)"
COMMAND = f'"{Path(os.environ["SystemRoot"]) / "System32/notepad.exe"}" "%1"'
USER = winreg.HKEY_CURRENT_USER


def association(suffix):
    value = suffix.strip().lower().lstrip(".")
    if not re.fullmatch(r"[a-z0-9_+-]{1,24}", value):
        raise ValueError("Enter a file extension such as .pdf.")
    handler = c.create_unicode_buffer(2048)
    length = c.c_ulong(len(handler))
    # ASSOCSTR_FRIENDLYAPPNAME
    result = c.windll.shlwapi.AssocQueryStringW(
        0, 4, "." + value, None, handler, c.byref(length)
    )
    return "." + value, handler.value if result == 0 else "No named handler"


def startup():
    for key in ("APPDATA", "ProgramData"):
        if base := os.environ.get(key):
            folder = Path(base) / "Microsoft/Windows/Start Menu/Programs/Startup"
            for item in folder.glob("*"):
                if item.is_file() and item.name.casefold() != "desktop.ini":
                    yield (
                        item.name,
                        "My startup folder"
                        if key == "APPDATA"
                        else "Shared startup folder",
                    )


def state():
    try:
        key = winreg.OpenKey(USER, VERB)
    except FileNotFoundError:
        return "Off"
    with key:
        if winreg.QueryInfoKey(key)[:2] != (1, 1):
            return "Modified"
        try:
            if winreg.QueryValueEx(key, "") != (TITLE, winreg.REG_SZ):
                return "Modified"
            with winreg.OpenKey(key, "command") as command:
                if winreg.QueryInfoKey(command)[:2] == (0, 1) and winreg.QueryValueEx(
                    command, ""
                ) == (COMMAND, winreg.REG_SZ):
                    return "On"
        except FileNotFoundError:
            pass
    return "Modified"


def change(enable):
    if state() != ("Off" if enable else "On"):
        raise ValueError("This entry was modified. Refresh before making changes.")
    if enable:
        with winreg.CreateKey(USER, VERB) as key:
            if winreg.QueryInfoKey(key)[:2] != (0, 0):
                raise ValueError("The menu entry already exists.")
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, TITLE)
            with winreg.CreateKey(key, "command") as command:
                winreg.SetValueEx(command, "", 0, winreg.REG_SZ, COMMAND)
    else:
        # Remove only our two matching keys. Never remove unrelated shell entries.
        winreg.DeleteKey(USER, VERB + r"\command")
        winreg.DeleteKey(USER, VERB)
