"""Linting Operations Portmanteau Tool.

One tool, ``linting_ops``, lints files on disk with the best engine available
(ruff, Biome, markdownlint-cli2, yamllint, ...) and falls back to built-in checks.
Engine logic lives in ``notepadpp_mcp.lint_engines``; paths are confined by
``notepadpp_mcp.path_guard``.
"""

from __future__ import annotations

import asyncio
import os
from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from pydantic import Field

from ..lint_engines import LANGUAGES, available_engines, detect_language, lint_file
from ..path_guard import ENV_VAR as ALLOWED_DIRS_ENV
from ..path_guard import check_path

Operation = Literal["auto", "python", "javascript", "typescript", "json", "markdown", "yaml", "toml", "ahk", "tools"]


class LintingOperationsTool:
    """Portmanteau tool for linting files."""

    def __init__(self, app: FastMCP, controller=None):
        self.app = app
        self.controller = controller

    def register_tools(self):
        @self.app.tool()
        async def linting_ops(
            operation: Annotated[
                Operation,
                Field(
                    description=(
                        "Language to lint file_path as, 'auto' to detect it from the file extension, "
                        "or 'tools' to report which engine each language would use."
                    )
                ),
            ],
            file_path: Annotated[
                str | None,
                Field(
                    description=(
                        "File to lint (required unless operation='tools'). Must be inside the allowed "
                        f"directories ({ALLOWED_DIRS_ENV}, default: the user's Documents folder)."
                    )
                ),
            ] = None,
            max_issues: Annotated[
                int, Field(description="Maximum issues to return (default 200).", ge=1, le=2000)
            ] = 200,
        ) -> dict[str, Any]:
            """LINTING_OPS - Lint a file on disk with the best available engine.

            PORTMANTEAU PATTERN RATIONALE: one tool for every language instead of one tool per linter.

            Engines (preferred -> fallback):
            - python: ruff (PATH or `uvx ruff`) -> syntax check
            - javascript: Biome -> `node --check` (syntax only)
            - typescript: Biome
            - json: strict JSON parse (line/column of the first error)
            - markdown: markdownlint-cli2 -> built-in checks (heading jumps, trailing spaces, unclosed fences)
            - yaml: yamllint -> PyYAML parse
            - toml: strict TOML parse (tomllib)
            - ahk: ahk-lint + structural checks (never executes the script)

            Safety: linters whose config files can run code (ESLint, markdownlint .cjs configs) are not
            given access to the file's directory. Paths outside the allowed directories are refused.

            ## Return Format
            {"success": bool, "operation": str, "language": str, "engine": str, "file_path": str,
             "issue_count": int, "error_count": int, "issues": [{"line", "column", "code", "message", "severity"}],
             "truncated": bool, "notes": [str], "summary": str}

            ## Examples
            linting_ops(operation="auto", file_path="C:/Users/me/Documents/app/main.py")
            linting_ops(operation="markdown", file_path="C:/Users/me/Documents/README.md")
            linting_ops(operation="tools")
            """
            if operation == "tools":
                engines = await asyncio.to_thread(available_engines)
                return {
                    "success": True,
                    "operation": operation,
                    "summary": "Engine each language would use right now",
                    "result": {
                        "engines": engines,
                        "extensions": "auto-detects .py .js .ts .tsx .json .md .yaml .toml .ahk",
                    },
                }

            abs_path, denied = check_path(file_path, operation)
            if denied:
                return denied
            if not os.path.isfile(abs_path):
                return {
                    "success": False,
                    "error": "file_not_found",
                    "operation": operation,
                    "summary": f"File not found: {abs_path}",
                    "recovery_options": ["Check the path", "Save the buffer first (file_ops save / save_as)"],
                }

            language = detect_language(abs_path) if operation == "auto" else operation
            if language not in LANGUAGES:
                return {
                    "success": False,
                    "error": "unknown_language",
                    "operation": operation,
                    "summary": f"Cannot detect a language for '{os.path.basename(abs_path)}'",
                    "recovery_options": [f"Pass the language explicitly: one of {', '.join(LANGUAGES)}"],
                }

            try:
                res = await asyncio.to_thread(lint_file, abs_path, language)
            except ValueError as e:
                return {"success": False, "error": "lint_refused", "operation": operation, "summary": str(e)}
            except Exception as e:  # engine crash should not take down the tool
                return {
                    "success": False,
                    "error": "lint_failed",
                    "operation": operation,
                    "summary": f"Linting failed: {type(e).__name__}: {e}",
                }

            issues = res["issues"]
            errors = sum(1 for i in issues if i["severity"] == "error")
            unavailable = bool(res.get("unavailable"))
            return {
                "success": not unavailable,
                "operation": operation,
                "language": language,
                "engine": res["engine"],
                "linter_used": res["engine"],
                "file_path": abs_path,
                "issue_count": len(issues),
                "error_count": errors,
                "issues": issues[:max_issues],
                "truncated": len(issues) > max_issues,
                "notes": res.get("notes", []),
                "summary": (
                    f"No {language} engine available"
                    if unavailable
                    else f"{res['engine']}: {len(issues)} issue(s), {errors} error(s) in {os.path.basename(abs_path)}"
                ),
            }
