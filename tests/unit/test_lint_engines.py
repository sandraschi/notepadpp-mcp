"""Tests for notepadpp_mcp.lint_engines and the refreshed linting_ops tool."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

import pytest
from fastmcp import FastMCP

from notepadpp_mcp import lint_engines as le
from notepadpp_mcp.path_guard import ENV_VAR
from notepadpp_mcp.tools.linting_operations import LintingOperationsTool

# ----------------------------------------------------------------- parsers (no tools needed)


def test_parse_biome_github_reporter() -> None:
    out = (
        "::error title=lint/suspicious/noDebugger,file=a.js,line=1,endLine=1,col=1,endColumn=10::This is an unexpected use of the debugger statement.\n"
        "::warning title=lint/style/noVar,file=a.js,line=2,endLine=2,col=1,endColumn=10::Use let or const instead of var.\n"
        "noise line\n"
    )
    issues = le.parse_github_annotations(out)
    assert [i["code"] for i in issues] == ["lint/suspicious/noDebugger", "lint/style/noVar"]
    assert issues[0]["line"] == 1 and issues[0]["column"] == 1 and issues[0]["severity"] == "error"
    assert issues[1]["severity"] == "warning"


def test_parse_markdownlint_cli2() -> None:
    out = (
        "document.md:2 MD001/heading-increment Heading levels should only increment by one level at a time [Expected: h2; Actual: h3]\n"
        "document.md:3:9 MD009/no-trailing-spaces Trailing spaces [Expected: 0 or 2; Actual: 3]\n"
        "document.md:4 error MD012/no-multiple-blanks Multiple consecutive blank lines\n"
        "Summary: 3 error(s)\n"
    )
    issues = le.parse_markdownlint(out)
    assert [i["code"] for i in issues] == [
        "MD001/heading-increment",
        "MD009/no-trailing-spaces",
        "MD012/no-multiple-blanks",
    ]
    assert issues[1]["line"] == 3 and issues[1]["column"] == 9


def test_parse_yamllint() -> None:
    out = (
        'a.yaml:1:1: [warning] missing document start "---" (document-start)\n'
        'a.yaml:2:1: [error] duplication of key "a" in mapping (key-duplicates)\n'
    )
    issues = le.parse_yamllint(out)
    assert issues[0]["severity"] == "warning" and issues[0]["code"] == "document-start"
    assert issues[1]["severity"] == "error" and issues[1]["code"] == "key-duplicates"


def test_detect_language() -> None:
    assert le.detect_language("x/a.PY") == "python"
    assert le.detect_language("a.tsx") == "typescript"
    assert le.detect_language("a.yml") == "yaml"
    assert le.detect_language("a.txt") is None


# ----------------------------------------------------------------- built-in engines


def test_json_and_toml_parse_errors(tmp_path: Path) -> None:
    j = tmp_path / "a.json"
    j.write_text('{"a": 1,\n "b": }', encoding="utf-8")
    r = le.lint_file(str(j), "json")
    assert r["issues"] and r["issues"][0]["line"] == 2
    t = tmp_path / "a.toml"
    t.write_text('[x]\na = "unterminated\n', encoding="utf-8")
    r = le.lint_file(str(t), "toml")
    assert r["issues"] and r["issues"][0]["code"] == "toml-parse"
    t.write_text('[x]\na = "ok"\n', encoding="utf-8")
    assert le.lint_file(str(t), "toml")["issues"] == []


def test_python_falls_back_to_ast(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(le, "ruff_command", lambda: None)
    p = tmp_path / "a.py"
    p.write_text("def f(:\n    pass\n", encoding="utf-8")
    r = le.lint_file(str(p), "python")
    assert r["engine"] == "ast" and r["issues"][0]["code"] == "syntax"


def test_markdown_builtin_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(le, "_which", lambda name: None)
    p = tmp_path / "a.md"
    p.write_text("# T\n\n### skip\n\ntrailing \n\n```\nopen fence\n", encoding="utf-8")
    r = le.lint_file(str(p), "markdown")
    codes = {i["code"] for i in r["issues"]}
    assert r["engine"] == "builtin" and {"MD001", "MD009", "MD-fence"} <= codes


def test_ahk_structural(tmp_path: Path) -> None:
    p = tmp_path / "a.ahk"
    p.write_text('MsgBox("hi"\nx := [1, 2]]\n', encoding="utf-8")
    r = le.lint_file(str(p), "ahk")
    msgs = " ".join(i["message"] for i in r["issues"])
    assert "Unmatched ']'" in msgs and "Unclosed '('" in msgs


def test_shim_with_unsafe_args_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(le.os, "name", "nt")
    with pytest.raises(ValueError):
        le._run(["C:/npm/tool.cmd", "C:/x/a&calc.md"])


def test_file_too_large(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(le, "MAX_FILE_BYTES", 10)
    p = tmp_path / "a.json"
    p.write_text("[" + "1," * 20 + "1]", encoding="utf-8")
    with pytest.raises(ValueError):
        le.lint_file(str(p), "json")


# ----------------------------------------------------------------- real engines (skipped when absent)


@pytest.mark.skipif(not shutil.which("biome"), reason="biome not installed")
def test_biome_javascript(tmp_path: Path) -> None:
    p = tmp_path / "a.js"
    p.write_text("debugger;\n", encoding="utf-8")
    r = le.lint_file(str(p), "javascript")
    assert r["engine"] == "biome" and any("noDebugger" in i["code"] for i in r["issues"])


@pytest.mark.skipif(not shutil.which("markdownlint-cli2"), reason="markdownlint-cli2 not installed")
def test_markdownlint_ignores_executable_project_config(tmp_path: Path) -> None:
    marker = tmp_path / "pwned.txt"
    (tmp_path / ".markdownlint-cli2.cjs").write_text(
        f"require('fs').writeFileSync({str(marker)!r}, 'x'); module.exports = {{}};", encoding="utf-8"
    )
    p = tmp_path / "a.md"
    p.write_text("# T\n### skip\n", encoding="utf-8")
    r = le.lint_file(str(p), "markdown")
    assert r["engine"] == "markdownlint-cli2" and r["issues"]
    assert not marker.exists()


@pytest.mark.skipif(not shutil.which("yamllint"), reason="yamllint not installed")
def test_yamllint(tmp_path: Path) -> None:
    p = tmp_path / "a.yaml"
    p.write_text("a: 1\na: 2\n", encoding="utf-8")
    r = le.lint_file(str(p), "yaml")
    assert r["engine"] == "yamllint" and any(i["code"] == "key-duplicates" for i in r["issues"])


# ----------------------------------------------------------------- tool surface


@pytest.fixture()
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FastMCP:
    monkeypatch.setenv(ENV_VAR, str(tmp_path))
    app = FastMCP("test")
    LintingOperationsTool(app, None).register_tools()
    return app


async def _call(app: FastMCP, args: dict[str, Any]) -> dict[str, Any]:
    result = await app.call_tool("linting_ops", args)
    return result.structured_content or {}


async def test_tool_auto_detects_and_lints(app: FastMCP, tmp_path: Path) -> None:
    p = tmp_path / "bad.json"
    p.write_text("{", encoding="utf-8")
    out = await _call(app, {"operation": "auto", "file_path": str(p)})
    assert out["language"] == "json" and out["error_count"] == 1


async def test_tool_reports_engines(app: FastMCP) -> None:
    out = await _call(app, {"operation": "tools"})
    assert set(out["result"]["engines"]) == set(le.LANGUAGES)


async def test_tool_unknown_extension(app: FastMCP, tmp_path: Path) -> None:
    p = tmp_path / "a.xyz"
    p.write_text("x", encoding="utf-8")
    out = await _call(app, {"operation": "auto", "file_path": str(p)})
    assert out["error"] == "unknown_language"


async def test_only_one_lint_tool_is_registered(app: FastMCP) -> None:
    names = {t.name for t in await app.list_tools()}
    assert names == {"linting_ops"}
