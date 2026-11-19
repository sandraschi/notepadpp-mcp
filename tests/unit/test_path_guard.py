"""Tests for notepadpp_mcp.path_guard (path confinement for tool-supplied paths)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from notepadpp_mcp import path_guard
from notepadpp_mcp.path_guard import ENV_VAR, check_path, is_allowed, resolve_allowed


@pytest.fixture()
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    (allowed / "sub").mkdir()
    (allowed / "sub" / "a.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "secret.txt").write_text("SECRET=1", encoding="utf-8")
    (tmp_path / "allowed2").mkdir()
    monkeypatch.setenv(ENV_VAR, str(allowed))
    return allowed


def test_inside_root_is_allowed(root: Path) -> None:
    assert resolve_allowed(root / "sub" / "a.txt") == os.path.realpath(root / "sub" / "a.txt")
    assert is_allowed(root)


def test_new_file_inside_root_is_allowed(root: Path) -> None:
    assert is_allowed(root / "sub" / "new_file.txt")


def test_absolute_path_outside_root_is_denied(root: Path) -> None:
    assert not is_allowed(root.parent / "outside" / "secret.txt")


def test_dotdot_traversal_is_denied(root: Path) -> None:
    assert not is_allowed(str(root / "sub" / ".." / ".." / "outside" / "secret.txt"))


def test_sibling_prefix_is_denied(root: Path) -> None:
    assert not is_allowed(root.parent / "allowed2" / "x.txt")


def test_relative_path_is_resolved_against_cwd(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(root.parent / "outside")
    assert not is_allowed("secret.txt")
    monkeypatch.chdir(root)
    assert is_allowed("sub/a.txt")


@pytest.mark.parametrize("bad", ["", None, "a\x00b", r"\\server\share\x.txt", "//server/share/x.txt", r"\\?\C:\x.txt"])
def test_malformed_and_unc_paths_are_denied(root: Path, bad: str | None) -> None:
    assert not is_allowed(bad)


def test_symlink_escaping_root_is_denied(root: Path) -> None:
    link = root / "link_out"
    try:
        link.symlink_to(root.parent / "outside", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")
    assert not is_allowed(link / "secret.txt")


def test_multiple_roots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    monkeypatch.setenv(ENV_VAR, f"{a}{os.pathsep}{b}")
    assert is_allowed(a / "x") and is_allowed(b / "y")
    assert not is_allowed(tmp_path / "c" / "z")


def test_empty_env_denies_everything(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_VAR, "")
    assert path_guard.allowed_roots() == []
    assert not is_allowed(tmp_path / "x.txt")


def test_relative_root_entries_are_ignored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_VAR, "relative/dir")
    assert path_guard.allowed_roots() == []


def test_unset_env_defaults_to_documents(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_VAR, raising=False)
    assert path_guard.allowed_roots() == [os.path.realpath(Path.home() / "Documents")]


def test_check_path_error_shape(root: Path) -> None:
    resolved, err = check_path(root.parent / "outside" / "secret.txt", "save_as")
    assert resolved == ""
    assert err is not None and err["success"] is False
    assert err["error_code"] == "PATH_NOT_ALLOWED"
    assert err["operation"] == "save_as"
    resolved, err = check_path(root / "sub" / "a.txt", "open")
    assert err is None and resolved
