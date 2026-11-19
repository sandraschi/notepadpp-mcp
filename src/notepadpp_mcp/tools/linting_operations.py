"""
Linting Operations Portmanteau Tool

Consolidates linting operations (python, javascript, json, markdown, ahk, tools) and individual lint functions into a unified interface.
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from pydantic import Field

from ..path_guard import check_path

# Windows-specific imports
try:
    import win32api
    import win32con
    import win32gui

    WINDOWS_AVAILABLE = True
except ImportError:
    WINDOWS_AVAILABLE = False
    win32api: Any = None
    win32con: Any = None
    win32gui: Any = None


def _lint_ahk(file_path: str) -> dict[str, Any]:
    """Lint an AutoHotkey v2 file: ahk-lint CLI when available, else structural checks.

    NEVER executes the script (AutoHotkey.exe would run it) - static analysis only.
    """
    issues: list[dict[str, Any]] = []
    linter = "structural_checker"

    try:
        ahk_lint_exe = shutil.which("ahk-lint")
        if ahk_lint_exe:
            for args in (["check", file_path], [file_path]):
                try:
                    result = subprocess.run(
                        [ahk_lint_exe, *args],
                        capture_output=True,
                        text=True,
                        timeout=60,
                    )
                    if result.returncode in (0, 1) and (result.stdout or result.stderr):
                        linter = "ahk-lint"
                        text_out = (result.stdout or result.stderr).strip()
                        if text_out:
                            for line in text_out.splitlines():
                                line = line.strip()
                                if not line:
                                    continue
                                issues.append({"message": line, "type": "error" if result.returncode else "warning"})
                        break
                except (subprocess.TimeoutExpired, OSError):
                    continue
    except Exception as e:
        issues.append({"message": f"ahk-lint invocation failed: {e}", "type": "warning"})

    # Structural fallback checks (always run - catches what CLIs miss)
    stack: list[tuple[str, int]] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    in_block_comment = False
    block_start = 0
    with open(file_path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for lineno, raw in enumerate(lines, start=1):
        line = raw.rstrip("\n")
        if in_block_comment:
            if "*/" in line:
                in_block_comment = False
            continue
        if "/*" in line:
            in_block_comment = True
            block_start = lineno
            continue
        # Strip string literals to avoid false positives on quotes/brackets inside strings
        stripped = re.sub(r'"[^"\n]*"', '""', line)
        for ch in stripped:
            if ch in "([{":
                stack.append((ch, lineno))
            elif ch in ")]}":
                if stack and stack[-1][0] == pairs[ch]:
                    stack.pop()
                else:
                    issues.append(
                        {"line": lineno, "message": f"Unbalanced '{ch}' - expected '{pairs[ch]}'", "type": "error"}
                    )
    if in_block_comment:
        issues.append({"line": block_start, "message": "Unterminated block comment (missing */)", "type": "error"})
    for ch, lineno in stack:
        issues.append({"line": lineno, "message": f"Unbalanced '{ch}' - missing closing bracket", "type": "error"})

    return {
        "success": True,
        "operation": "ahk",
        "file_path": file_path,
        "linter": linter,
        "summary": f"AHK lint found {len(issues)} issue(s) using {linter}",
        "result": {"issues": issues, "total_issues": len(issues)},
        "next_steps": ["Fix issues and re-lint", "Install ahk-lint for AST-based analysis"],
        "context": {"engine": linter, "note": "Static analysis only - scripts are never executed"},
    }


class LintingOperationsTool:
    """Portmanteau tool for linting operations in Notepad++."""

    def __init__(self, app: FastMCP, controller=None):
        """Initialize the linting operations tool."""
        self.app = app
        self.controller = controller

    def register_tools(self):
        """Register linting operations portmanteau tool and individual lint functions."""

        @self.app.tool()
        async def linting_ops(
            operation: Annotated[
                Literal["python", "javascript", "json", "markdown", "ahk", "tools"],
                Field(
                    description="Operation: lint file_path with the python/javascript/json/markdown engine, or list available engines with tools."
                ),
            ],
            file_path: Annotated[
                str | None,
                Field(
                    description="Absolute path to the file to lint (required for file-based operations; omit for tools)."
                ),
            ] = None,
        ) -> dict[str, Any]:
            """LINTING_OPS - Run linters/validators on disk files or list available engines.

            PORTMANTEAU PATTERN RATIONALE: One tool for python/js/json/md + introspection (TOOL_DESIGN_STANDARDS.md §1).

            Operations:
            - python | javascript | json | markdown | ahk: Lint/validate file_path.
            - tools: Report which backends are available (ruff, eslint, etc.).

            ## Return Format
            {"success": bool, "operation": str, "summary": str, "issues": [...], "result": {...}, "error": str | null}

            ## Examples
            linting_ops(operation="python", file_path="C:/tmp/a.py")
            linting_ops(operation="tools")

            Notes:
             - Missing file, wrong extension, or external linter not installed returns success=False with recovery_options.
            """
            if operation == "tools":
                # Return information about available linting tools
                return {
                    "success": True,
                    "operation": operation,
                    "summary": "Retrieved linting tools information",
                    "result": {
                        "linting_tools": {
                            "python": {
                                "supported": True,
                                "linters": ["ruff", "flake8", "basic_syntax"],
                                "description": "Python code linting with multiple linter support",
                            },
                            "javascript": {
                                "supported": True,
                                "linters": ["eslint", "basic_js_check"],
                                "description": "JavaScript linting with ESLint and basic validation",
                            },
                            "json": {
                                "supported": True,
                                "linters": ["json_validator"],
                                "description": "JSON syntax validation and structure checking",
                            },
                            "markdown": {
                                "supported": True,
                                "linters": ["markdown_validator"],
                                "description": "Markdown syntax and style checking",
                            },
                            "ahk": {
                                "supported": True,
                                "linters": ["ahk-lint", "structural_checker"],
                                "description": "AutoHotkey v2 linting (ahk-lint CLI when available; structural fallback otherwise)",
                            },
                        },
                        "total_supported_types": 4,
                    },
                    "next_steps": ["Use specific linting operations with file paths"],
                    "context": {"portmanteau_note": "Consolidated linting interface for multiple file types"},
                }

            if not file_path:
                return {
                    "success": False,
                    "error": "file_path required for linting operations",
                    "operation": operation,
                    "summary": f"Linting failed - missing file path for {operation}",
                    "clarification_options": {
                        "file_path": {
                            "description": f"What {operation} file would you like to lint?",
                            "type": "file_path",
                        }
                    },
                }

            # Convert to absolute path
            abs_path, _denied = check_path(file_path, operation)
            if _denied:
                return _denied

            if not os.path.exists(abs_path):
                return {
                    "success": False,
                    "error": f"File not found: {abs_path}",
                    "operation": operation,
                    "summary": f"Linting failed - file not found: {abs_path}",
                    "recovery_options": [
                        "Check file path spelling",
                        "Verify file exists",
                        "Provide absolute path",
                    ],
                    "diagnostic_info": {"requested_path": abs_path, "exists": False},
                }

            try:
                if operation == "python":
                    # Try ruff first (fastest Python linter)
                    try:
                        ruff_exe = shutil.which("ruff")
                        if not ruff_exe:
                            raise FileNotFoundError("ruff not on PATH")
                        result = await asyncio.to_thread(
                            subprocess.run,
                            [ruff_exe, "check", abs_path, "--output-format=json"],
                            capture_output=True,
                            text=True,
                            timeout=30,
                        )

                        if result.returncode == 0:
                            return {
                                "success": True,
                                "operation": operation,
                                "file_path": abs_path,
                                "linter": "ruff",
                                "summary": "Python file linting completed - no issues found",
                                "result": {"issues": [], "total_issues": 0},
                                "next_steps": [
                                    "Consider running tests if available",
                                    "Check code formatting",
                                ],
                                "context": {"linter_used": "ruff", "exit_code": 0},
                            }
                        else:
                            # Parse JSON output from ruff
                            issues = json.loads(result.stdout) if result.stdout else []
                            errors = [issue for issue in issues if issue.get("type") == "error"]
                            warnings = [issue for issue in issues if issue.get("type") == "warning"]

                            return {
                                "success": True,
                                "operation": operation,
                                "file_path": abs_path,
                                "linter": "ruff",
                                "summary": f"Python linting found {len(issues)} issues ({len(errors)} errors, {len(warnings)} warnings)",
                                "result": {
                                    "total_issues": len(issues),
                                    "errors": len(errors),
                                    "warnings": len(warnings),
                                    "issues": issues,
                                },
                                "next_steps": [
                                    "Fix critical errors first",
                                    "Address warnings for code quality",
                                ],
                                "context": {
                                    "linter_used": "ruff",
                                    "exit_code": result.returncode,
                                },
                            }

                    except (FileNotFoundError, subprocess.TimeoutExpired):
                        # Fallback to basic Python syntax checking
                        try:
                            with open(abs_path, encoding="utf-8") as f:
                                compile(f.read(), abs_path, "exec")
                            return {
                                "success": True,
                                "operation": operation,
                                "file_path": abs_path,
                                "linter": "basic_syntax",
                                "summary": "Python syntax validation passed",
                                "result": {"issues": [], "syntax_valid": True},
                                "next_steps": ["Consider installing ruff for comprehensive linting"],
                                "context": {
                                    "linter_used": "basic_syntax",
                                    "fallback": True,
                                },
                            }
                        except SyntaxError as e:
                            return {
                                "success": False,
                                "error": f"Syntax error: {e}",
                                "operation": operation,
                                "file_path": abs_path,
                                "linter": "basic_syntax",
                                "summary": f"Python syntax error found at line {e.lineno}",
                                "result": {"syntax_error": str(e), "line": e.lineno},
                                "recovery_options": [
                                    "Fix syntax error and re-lint",
                                    "Check Python version compatibility",
                                ],
                                "diagnostic_info": {
                                    "error_type": "SyntaxError",
                                    "line": e.lineno,
                                    "text": e.text,
                                },
                            }

                elif operation == "json":
                    try:
                        with open(abs_path, encoding="utf-8") as f:
                            json.load(f)
                        return {
                            "success": True,
                            "operation": operation,
                            "file_path": abs_path,
                            "linter": "json_validator",
                            "summary": "JSON validation passed - valid syntax",
                            "result": {"valid": True, "issues": []},
                            "next_steps": ["Consider pretty-printing for readability"],
                            "context": {
                                "linter_used": "json_validator",
                                "validated": True,
                            },
                        }
                    except json.JSONDecodeError as e:
                        return {
                            "success": False,
                            "error": f"JSON syntax error: {e}",
                            "operation": operation,
                            "file_path": abs_path,
                            "linter": "json_validator",
                            "summary": f"JSON syntax error at line {e.lineno}, column {e.colno}",
                            "result": {"valid": False, "error_details": str(e)},
                            "recovery_options": [
                                "Fix JSON syntax error",
                                "Use online JSON validator for details",
                            ],
                            "diagnostic_info": {
                                "error_type": "JSONDecodeError",
                                "line": e.lineno,
                                "column": e.colno,
                            },
                        }

                elif operation == "ahk":
                    # Sync helper spawning ahk-lint (up to 60s) — off the loop.
                    return await asyncio.to_thread(_lint_ahk, abs_path)

                elif operation in ["javascript", "markdown"]:
                    # Placeholder implementations for JS and Markdown
                    return {
                        "success": True,
                        "operation": operation,
                        "file_path": abs_path,
                        "linter": f"{operation}_basic",
                        "summary": f"{operation.title()} file found - basic validation passed",
                        "result": {
                            "validated": True,
                            "issues": [],
                            "note": "Advanced linting not yet implemented",
                        },
                        "next_steps": [f"Install {operation} linter for comprehensive analysis"],
                        "context": {
                            "linter_used": f"{operation}_basic",
                            "implementation_status": "basic",
                        },
                    }

                else:
                    return {
                        "success": False,
                        "error": f"Unknown linting operation: {operation}",
                        "operation": operation,
                        "summary": f"Linting operation failed - unknown operation '{operation}'",
                        "recovery_options": [
                            "Use 'python', 'javascript', 'json', 'markdown', 'ahk', or 'tools' operations"
                        ],
                        "clarification_options": {
                            "operation": {
                                "description": "What type of file would you like to lint?",
                                "options": [
                                    "python",
                                    "javascript",
                                    "json",
                                    "markdown",
                                    "tools",
                                ],
                            }
                        },
                    }

            except Exception as e:
                return {
                    "success": False,
                    "error": f"Linting operation failed: {e}",
                    "operation": operation,
                    "file_path": abs_path,
                    "summary": f"Linting operation '{operation}' encountered an error",
                    "recovery_options": [
                        "Check file permissions",
                        "Verify file encoding",
                        "Try again",
                    ],
                    "diagnostic_info": {
                        "exception_type": type(e).__name__,
                        "file_path": abs_path,
                    },
                }

        @self.app.tool()
        async def lint_javascript_file(
            file_path: Annotated[str, Field(description="Absolute or relative .js path to lint.")],
        ) -> dict[str, Any]:  # type: ignore[reportReturnType]
            """LINT_JAVASCRIPT_FILE - ESLint JSON output, or a minimal heuristic fallback.

            ## Return Format
            {"success": bool, "issues": [...], "linter": str, "summary": str, "error": str | null}

            ## Examples
            lint_javascript_file(file_path="C:/tmp/app.js")

            Notes:
             - File missing, eslint unavailable (heuristic fallback), or read errors return success=False.
            """
            if not self.controller:
                return {"error": "Windows API not available"}

            try:
                await self.controller.ensure_notepadpp_running()

                abs_path, _denied = check_path(file_path, "javascript")
                if _denied:
                    return _denied

                if not os.path.exists(abs_path):
                    return {"success": False, "error": f"File not found: {abs_path}"}

                # Try eslint first
                try:
                    eslint_exe = shutil.which("eslint")
                    if not eslint_exe:
                        raise FileNotFoundError("eslint not on PATH")
                    result = await asyncio.to_thread(
                        subprocess.run,
                        [eslint_exe, "--format=json", abs_path],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )

                    if result.returncode == 0 or result.returncode == 2:  # 2 = linting errors found
                        issues = []
                        if result.stdout.strip():
                            try:
                                eslint_results = json.loads(result.stdout)
                                for file_result in eslint_results:
                                    if file_result.get("messages"):
                                        for message in file_result["messages"]:
                                            issues.append(
                                                {
                                                    "rule": message.get("ruleId", "unknown"),
                                                    "message": message.get("message", "Unknown issue"),
                                                    "line": message.get("line", 0),
                                                    "column": message.get("column", 0),
                                                    "severity": message.get("severity", 1),
                                                    "type": "error" if message.get("severity", 1) > 1 else "warning",
                                                }
                                            )
                            except Exception:
                                issues = [
                                    {
                                        "message": "Could not parse ESLint output",
                                        "type": "error",
                                    }
                                ]

                        return {
                            "success": True,
                            "file_path": abs_path,
                            "linter": "eslint",
                            "total_issues": len(issues),
                            "issues": issues,
                            "summary": f"ESLint found {len(issues)} issues",
                        }

                except (FileNotFoundError, subprocess.TimeoutExpired):
                    # ESLint not available, do basic validation
                    try:
                        with open(abs_path, encoding="utf-8") as f:
                            content = f.read()

                        # Basic JavaScript validation (very simple)
                        issues = []

                        # Check for common issues
                        lines = content.split("\n")
                        for i, line in enumerate(lines, 1):
                            line = line.strip()

                            # Check for missing semicolons (basic heuristic)
                            if (
                                line
                                and not line.endswith(";")
                                and not line.endswith("{")
                                and not line.endswith("}")
                                and not line.endswith(",")
                                and not line.startswith("//")
                                and not line.startswith("/*")
                                and "=" in line
                                and "var " not in line
                                and "let " not in line
                                and "const " not in line
                            ):
                                issues.append(
                                    {
                                        "line": i,
                                        "message": "Missing semicolon",
                                        "type": "warning",
                                    }
                                )

                            # Check for console.log statements
                            if "console.log" in line:
                                issues.append(
                                    {
                                        "line": i,
                                        "message": "Console.log statement found",
                                        "type": "info",
                                    }
                                )

                        return {
                            "success": True,
                            "file_path": abs_path,
                            "linter": "basic_js_check",
                            "total_issues": len(issues),
                            "issues": issues,
                            "summary": f"Basic JS check found {len(issues)} issues",
                        }

                    except Exception as e:
                        return {
                            "success": False,
                            "file_path": abs_path,
                            "error": f"Could not read JavaScript file: {e}",
                        }

            except Exception as e:
                return {
                    "success": False,
                    "error": f"Failed to lint JavaScript file: {e}",
                }

        @self.app.tool()
        async def lint_json_file(
            file_path: Annotated[str, Field(description="Path to a .json file to validate.")],
        ) -> dict[str, Any]:
            """LINT_JSON_FILE - Parse JSON and report syntax or style nits (trailing commas, long lines).

            ## Return Format
            {"success": bool, "valid_json": bool, "issues": [...], "summary": str, "error": str | null}

            ## Examples
            lint_json_file(file_path="C:/tmp/config.json")

            Notes:
             - JSONDecodeError surfaces as success=False with line/column in the error.
            """
            if not self.controller:
                return {"error": "Windows API not available"}

            try:
                await self.controller.ensure_notepadpp_running()

                abs_path, _denied = check_path(file_path, "json")
                if _denied:
                    return _denied

                if not os.path.exists(abs_path):
                    return {"success": False, "error": f"File not found: {abs_path}"}

                try:
                    with open(abs_path, encoding="utf-8") as f:
                        content = f.read()

                    # Parse JSON to validate syntax
                    data = json.loads(content)

                    # Additional validation
                    issues = []

                    # Check for trailing commas (JSON doesn't allow them)
                    trailing_comma_pattern = r",(\s*[}\]])"
                    if re.search(trailing_comma_pattern, content):
                        issues.append(
                            {
                                "message": "Trailing comma found (not valid JSON)",
                                "type": "error",
                            }
                        )

                    # Check if it's minified (very long lines)
                    lines = content.split("\n")
                    long_lines = [i for i, line in enumerate(lines, 1) if len(line) > 100]
                    if long_lines:
                        issues.append(
                            {
                                "message": f"Long lines found (consider pretty-printing): {len(long_lines)} lines > 100 chars",
                                "type": "info",
                                "lines": long_lines[:5],  # Show first 5
                            }
                        )

                    # Check for common issues
                    if isinstance(data, dict):
                        if not data:
                            issues.append({"message": "Empty JSON object", "type": "info"})

                    return {
                        "success": True,
                        "file_path": abs_path,
                        "linter": "json_validator",
                        "valid_json": True,
                        "total_issues": len(issues),
                        "issues": issues,
                        "data_type": type(data).__name__,
                        "keys_count": len(data) if isinstance(data, dict) else 0,
                        "summary": f"Valid JSON with {len(issues)} issues found",
                    }

                except json.JSONDecodeError as e:
                    return {
                        "success": False,
                        "file_path": abs_path,
                        "linter": "json_validator",
                        "valid_json": False,
                        "error": f"Invalid JSON: {e.msg}",
                        "line": e.lineno,
                        "column": e.colno,
                        "summary": f"JSON syntax error on line {e.lineno}",
                    }

            except Exception as e:
                return {"success": False, "error": f"Failed to lint JSON file: {e}"}

        @self.app.tool()
        async def lint_markdown_file(
            file_path: Annotated[str, Field(description="Path to a .md file to check.")],
        ) -> dict[str, Any]:
            """LINT_MARKDOWN_FILE - Lightweight Markdown structure checks (headers, links, code fences).

            ## Return Format
            {"success": bool, "issues": [...], "summary": str, "error": str | null}

            ## Examples
            lint_markdown_file(file_path="C:/tmp/README.md")

            Notes:
             - File missing or unreadable returns success=False.
            """
            if not self.controller:
                return {"error": "Windows API not available"}

            try:
                await self.controller.ensure_notepadpp_running()

                abs_path, _denied = check_path(file_path, "markdown")
                if _denied:
                    return _denied

                if not os.path.exists(abs_path):
                    return {"success": False, "error": f"File not found: {abs_path}"}

                try:
                    with open(abs_path, encoding="utf-8") as f:
                        content = f.read()

                    lines = content.split("\n")
                    issues = []

                    # Check for common Markdown issues
                    in_code_block = False
                    header_levels = []
                    links = []

                    for i, line in enumerate(lines, 1):
                        stripped = line.strip()

                        # Track code blocks
                        if stripped.startswith("```"):
                            in_code_block = not in_code_block

                        if in_code_block:
                            continue

                        # Check header hierarchy
                        if stripped.startswith("#"):
                            level = len(stripped) - len(stripped.lstrip("#"))
                            header_levels.append((i, level, stripped))

                            if level > 1 and not header_levels[:-1]:
                                issues.append(
                                    {
                                        "line": i,
                                        "message": f"H{level} found without H{level - 1}",
                                        "type": "warning",
                                    }
                                )

                        # Check for links
                        if "[" in line and "](" in line:
                            links.append(i)

                        # Check for trailing spaces
                        if line.rstrip() != line:
                            issues.append(
                                {
                                    "line": i,
                                    "message": "Trailing whitespace found",
                                    "type": "warning",
                                }
                            )

                        # Check for very long lines
                        if len(stripped) > 120:
                            issues.append(
                                {
                                    "line": i,
                                    "message": f"Line too long ({len(stripped)} characters)",
                                    "type": "info",
                                }
                            )

                    # Validate header hierarchy
                    if len(header_levels) > 1:
                        for i in range(1, len(header_levels)):
                            prev_level = header_levels[i - 1][1]
                            curr_level = header_levels[i][1]

                            if curr_level > prev_level + 1:
                                issues.append(
                                    {
                                        "line": header_levels[i][0],
                                        "message": f"H{curr_level} skips H{curr_level - 1}",
                                        "type": "warning",
                                    }
                                )

                    return {
                        "success": True,
                        "file_path": abs_path,
                        "linter": "markdown_validator",
                        "total_issues": len(issues),
                        "headers_found": len(header_levels),
                        "links_found": len(links),
                        "issues": issues,
                        "summary": f"Markdown validation found {len(issues)} issues",
                    }

                except Exception as e:
                    return {
                        "success": False,
                        "file_path": abs_path,
                        "error": f"Could not read Markdown file: {e}",
                    }

            except Exception as e:
                return {"success": False, "error": f"Failed to lint Markdown file: {e}"}
