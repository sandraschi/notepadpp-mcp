"""Regression tests: file_ops and linting_ops refuse paths outside the allowed directories.

Covers the reported issues (arbitrary write via save_as, arbitrary read via
find_in_files / diff_buffer / reload_from_disk / open, and the lint tools).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastmcp import FastMCP

from notepadpp_mcp.path_guard import ENV_VAR
from notepadpp_mcp.tools.file_operations import FileOperationsTool
from notepadpp_mcp.tools.linting_operations import LintingOperationsTool


class FakeController:
    notepadpp_exe = "notepad++.exe"

    def __init__(self) -> None:
        self.buffer = "PoC marker"

    async def ensure_notepadpp_running(self) -> bool:
        return True

    def get_buffer_text(self) -> tuple[str, str]:
        return self.buffer, "fake"

    def get_active_tab_state(self) -> dict[str, Any]:
        return {"dirty": False, "untitled": True, "filename": "", "title": "", "path": ""}

    def set_buffer_text(self, text: str) -> bool:
        self.buffer = text
        return True

    def verify_buffer(self, text: str) -> bool:
        return self.buffer == text


@pytest.fixture()
def dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    (outside / "secret.txt").write_text("SECRET=poc123\n", encoding="utf-8")
    (outside / "x.json").write_text('{"SECRET": "poc123"}', encoding="utf-8")
    monkeypatch.setenv(ENV_VAR, str(allowed))
    # Never launch a real editor from tests
    monkeypatch.setattr("subprocess.Popen", lambda *a, **k: None)
    return allowed, outside


async def _call(app: FastMCP, tool: str, args: dict[str, Any]) -> str:
    result = await app.call_tool(tool, args)
    return str(getattr(result, "structured_content", None) or result)


@pytest.fixture()
def app() -> FastMCP:
    app = FastMCP("test")
    ctl = FakeController()
    FileOperationsTool(app, ctl).register_tools()
    LintingOperationsTool(app, ctl).register_tools()
    return app


@pytest.mark.parametrize(
    "args",
    [
        {"operation": "save_as", "file_path": "{outside}/poc_marker.txt"},
        {"operation": "save_as", "file_path": "{allowed}/../outside/poc_marker.txt"},
        {"operation": "find_in_files", "file_path": "{outside}", "search": "SECRET"},
        {"operation": "diff_buffer", "file_path": "{outside}/secret.txt"},
        {"operation": "reload_from_disk", "file_path": "{outside}/secret.txt", "force": True},
        {"operation": "open", "file_path": "{outside}/secret.txt"},
    ],
)
async def test_file_ops_outside_allowed_is_refused(app: FastMCP, dirs: tuple[Path, Path], args: dict[str, Any]) -> None:
    allowed, outside = dirs
    args = {k: (v.format(allowed=allowed, outside=outside) if isinstance(v, str) else v) for k, v in args.items()}
    out = await _call(app, "file_ops", args)
    assert "PATH_NOT_ALLOWED" in out
    assert "poc123" not in out
    assert not (outside / "poc_marker.txt").exists()


async def test_find_in_files_glob_cannot_escape(app: FastMCP, dirs: tuple[Path, Path]) -> None:
    allowed, _outside = dirs
    out = await _call(
        app,
        "file_ops",
        {"operation": "find_in_files", "file_path": str(allowed), "search": "SECRET", "glob_filter": "../outside/*"},
    )
    assert "poc123" not in out


async def test_save_as_inside_allowed_still_works(app: FastMCP, dirs: tuple[Path, Path]) -> None:
    allowed, _ = dirs
    out = await _call(app, "file_ops", {"operation": "save_as", "file_path": str(allowed / "ok.txt")})
    assert "PATH_NOT_ALLOWED" not in out
    assert (allowed / "ok.txt").read_text(encoding="utf-8") == "PoC marker"


async def test_lint_outside_allowed_is_refused(app: FastMCP, dirs: tuple[Path, Path]) -> None:
    _, outside = dirs
    out = await _call(app, "linting_ops", {"operation": "json", "file_path": str(outside / "x.json")})
    assert "PATH_NOT_ALLOWED" in out
    assert "poc123" not in out
