"""Find and fire ComparePlus menu commands in a running Notepad++ window.

ComparePlus draws the dual pane and the colors. This module only locates the
menu item and posts WM_COMMAND. The editor has to be restarted after the DLL
is copied before those items exist.
"""

from __future__ import annotations

import ctypes

try:
    import win32con
    import win32gui

    _WIN = True
except ImportError:
    win32con = None  # type: ignore[assignment]
    win32gui = None  # type: ignore[assignment]
    _WIN = False

# English labels from ComparePlus 3.0 localization. Matching is exact after
# the accelerator tab and the & mnemonic are removed.
COMMANDS: dict[str, str] = {
    "set_first": "Set as First to Compare",
    "compare": "Compare",
    "clear": "Clear Active Compare",
    "previous": "Previous Diff Block",
    "next": "Next Diff Block",
    "first": "First Diff Block",
    "last": "Last Diff Block",
}


def normalize_menu_label(text: str) -> str:
    """Drop the shortcut and the & mnemonic so 'Compare' is not 'Compare Selections'."""
    label = text.split("\t", 1)[0]
    return label.replace("&", "").strip()


def find_command_id(items: list[tuple[str, int]], label: str) -> int | None:
    """Return the menu id whose visible label equals `label`, or None."""
    want = normalize_menu_label(label)
    for text, item_id in items:
        if item_id > 0 and normalize_menu_label(text) == want:
            return item_id
    return None


def _menu_string(menu: int, index: int) -> str:
    """Menu item text. pywin32 on this machine has no GetMenuString."""
    if not _WIN:
        return ""
    buffer = ctypes.create_unicode_buffer(512)
    ctypes.windll.user32.GetMenuStringW(menu, index, buffer, 512, win32con.MF_BYPOSITION)
    return buffer.value


def collect_menu_items(hwnd: int) -> list[tuple[str, int]]:
    """Every menu item under the Notepad++ menu bar: (raw text, command id)."""
    if not _WIN:
        return []
    bar = win32gui.GetMenu(hwnd)
    if not bar:
        return []
    found: list[tuple[str, int]] = []

    def walk(menu: int) -> None:
        count = win32gui.GetMenuItemCount(menu)
        if count < 0:
            return
        for index in range(count):
            text = _menu_string(menu, index)
            item_id = win32gui.GetMenuItemID(menu, index)
            found.append((text, int(item_id)))
            sub = win32gui.GetSubMenu(menu, index)
            if sub:
                walk(sub)

    walk(bar)
    return found


def post_command(hwnd: int, item_id: int) -> None:
    """Ask Notepad++ to run a menu command. Posted so a compare cannot deadlock us."""
    if not _WIN:
        raise RuntimeError("win32gui is not available")
    win32gui.PostMessage(hwnd, win32con.WM_COMMAND, item_id, 0)
