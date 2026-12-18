"""Drive ComparePlus: dual-pane colored diff and next/previous diff jumps."""

from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path
from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from pydantic import Field

from ..compare_menu import COMMANDS, collect_menu_items, find_command_id, post_command
from ..path_guard import resolve_allowed

CompareOp = Literal[
    "status",
    "compare",
    "set_first",
    "next",
    "previous",
    "first",
    "last",
    "clear",
]


def compareplus_dll() -> Path:
    appdata = os.environ.get("APPDATA", "")
    user_dll = Path(appdata) / "Notepad++" / "plugins" / "ComparePlus" / "ComparePlus.dll"
    return user_dll


def _installed_dll(exe: str | None) -> Path | None:
    candidates = [compareplus_dll()]
    if exe:
        candidates.append(Path(exe).parent / "plugins" / "ComparePlus" / "ComparePlus.dll")
    for path in candidates:
        if path.is_file():
            return path
    return None


class CompareOperationsTool:
    """Portmanteau tool for the ComparePlus plugin."""

    def __init__(self, app: FastMCP, controller=None):
        self.app = app
        self.controller = controller

    def register_tools(self) -> None:
        @self.app.tool()
        async def compare_ops(
            operation: Annotated[
                CompareOp,
                Field(
                    description=(
                        "status reports ComparePlus; compare opens left_path and right_path "
                        "in a colored dual pane; set_first marks the active tab; "
                        "next/previous/first/last jump between diff blocks; clear closes the compare."
                    )
                ),
            ],
            left_path: Annotated[
                str | None,
                Field(description="Older file for compare. Must sit inside NOTEPADPP_MCP_ALLOWED_DIRS."),
            ] = None,
            right_path: Annotated[
                str | None,
                Field(description="Newer file for compare. Shown in the right pane by ComparePlus defaults."),
            ] = None,
        ) -> dict[str, Any]:
            """COMPARE_OPS - Open a ComparePlus dual-pane diff and jump between changes.

            ComparePlus paints the colors and the two panes. This tool posts the
            plugin's own menu commands. Restart Notepad++ after the DLL is installed
            or the menu items are not there yet.

            Paths must resolve inside NOTEPADPP_MCP_ALLOWED_DIRS (default: Documents).
            """
            if self.controller is None:
                return _fail(operation, "windows_api_unavailable", "Notepad++ controller is not available")
            if not await self.controller.ensure_notepadpp_running():
                return _fail(operation, "notepadpp_not_running", "Notepad++ is not running")

            hwnd = self.controller.hwnd
            items = collect_menu_items(hwnd) if hwnd else []
            loaded = find_command_id(items, COMMANDS["compare"]) is not None
            dll = _installed_dll(getattr(self.controller, "notepadpp_exe", None))

            if operation == "status":
                return {
                    "success": True,
                    "operation": operation,
                    "summary": "ComparePlus is loaded" if loaded else "ComparePlus is not loaded",
                    "result": {
                        "installed": dll is not None,
                        "dll": str(dll) if dll else "",
                        "loaded": loaded,
                        "commands": {key: find_command_id(items, label) is not None for key, label in COMMANDS.items()},
                    },
                    "next_steps": [] if loaded else ["Restart Notepad++ so ComparePlus loads"],
                }

            if operation == "compare":
                if not left_path or not right_path:
                    return _fail(operation, "missing_paths", "compare needs left_path and right_path")
                left = resolve_allowed(left_path)
                right = resolve_allowed(right_path)
                if left is None or right is None:
                    return _fail(
                        operation,
                        "path_not_allowed",
                        "Both files must be inside NOTEPADPP_MCP_ALLOWED_DIRS",
                    )
                if not loaded:
                    return _fail(
                        operation,
                        "plugin_not_loaded",
                        "ComparePlus is installed but its menu is not loaded. Restart Notepad++.",
                    )
                exe = self.controller.notepadpp_exe
                subprocess.Popen([exe, left], shell=False)
                await asyncio.sleep(0.6)
                fired = _post(hwnd, items, "set_first")
                if not fired:
                    return _fail(operation, "menu_missing", "Set as First to Compare is not in the menu")
                await asyncio.sleep(0.4)
                subprocess.Popen([exe, right], shell=False)
                await asyncio.sleep(0.6)
                if not _post(hwnd, items, "compare"):
                    return _fail(operation, "menu_missing", "Compare is not in the menu")
                return {
                    "success": True,
                    "operation": operation,
                    "summary": "ComparePlus is comparing the two files",
                    "result": {"left_path": left, "right_path": right},
                    "next_steps": ["compare_ops next or previous to jump between diff blocks"],
                }

            if operation not in COMMANDS:
                return _fail(operation, "unknown_operation", f"Unknown compare operation '{operation}'")
            if not loaded:
                return _fail(
                    operation,
                    "plugin_not_loaded",
                    "ComparePlus menu is not loaded. Restart Notepad++.",
                )
            if not _post(hwnd, items, operation):
                return _fail(operation, "menu_missing", f"{COMMANDS[operation]} is not in the menu")
            return {
                "success": True,
                "operation": operation,
                "summary": COMMANDS[operation],
                "result": {"command": COMMANDS[operation]},
            }


def _post(hwnd: int, items: list[tuple[str, int]], key: str) -> bool:
    item_id = find_command_id(items, COMMANDS[key])
    if item_id is None:
        return False
    post_command(hwnd, item_id)
    return True


def _fail(operation: str, error: str, summary: str) -> dict[str, Any]:
    return {
        "success": False,
        "operation": operation,
        "error": error,
        "summary": summary,
    }
