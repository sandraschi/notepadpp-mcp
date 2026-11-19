"""Lint engines for notepadpp-mcp.

Pure, controller-free functions: each engine takes an already-confined absolute path
(see ``path_guard``) and returns a normalized result::

    {"engine": str, "issues": [{"line", "column", "code", "message", "severity"}], "notes": [...]}

Engines (best available is used, with a built-in fallback so linting always works):

=========== ===================================== ==============================
language    preferred engine                      fallback
=========== ===================================== ==============================
python      ruff (PATH, else ``uvx ruff``)         ``ast`` syntax check
javascript  biome                                  ``node --check`` (syntax only)
typescript  biome                                  none (reported as unavailable)
json        Python ``json`` (strict parse)         -
markdown    markdownlint-cli2 (on a temp copy)     built-in structure checks
yaml        yamllint                               PyYAML ``safe_load`` if installed
toml        Python ``tomllib`` (strict parse)      -
ahk         ahk-lint + structural checks           structural checks
=========== ===================================== ==============================

Safety rules (the linted file may come from untrusted sources):

* Never run a linter whose *config* can execute code from the linted file's directory.
  ESLint (``eslint.config.js``) is therefore not used, and markdownlint-cli2
  (``.markdownlint-cli2.cjs``) only ever sees a copy in an empty temporary directory.
* Never use a shell. On Windows, ``.cmd``/``.bat`` shims are run via cmd.exe by the OS,
  so they are only invoked with arguments that match a strict safe-character pattern.
* Every subprocess has a timeout.
"""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any

TIMEOUT_S = 60
MAX_FILE_BYTES = 5 * 1024 * 1024

EXTENSIONS: dict[str, str] = {
    ".py": "python",
    ".pyi": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".json": "json",
    ".md": "markdown",
    ".markdown": "markdown",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".ahk": "ahk",
    ".ah2": "ahk",
}
LANGUAGES = ("python", "javascript", "typescript", "json", "markdown", "yaml", "toml", "ahk")

_SAFE_ARG = re.compile(r"^[A-Za-z0-9_\-.:\\/ =]+$")


def detect_language(path: str) -> str | None:
    return EXTENSIONS.get(Path(path).suffix.lower())


def _issue(line: int | None, column: int | None, code: str, message: str, severity: str = "error") -> dict[str, Any]:
    return {"line": line, "column": column, "code": code, "message": message.strip(), "severity": severity}


def _which(name: str) -> str | None:
    return shutil.which(name)


def _is_shim(exe: str) -> bool:
    return os.name == "nt" and Path(exe).suffix.lower() in {".cmd", ".bat"}


def _run(cmd: list[str], cwd: str | None = None) -> subprocess.CompletedProcess[str]:
    if _is_shim(cmd[0]) and not all(_SAFE_ARG.match(a) for a in cmd[1:]):
        raise ValueError("refusing to pass unsafe arguments to a .cmd/.bat shim")
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_S,
        cwd=cwd,
        shell=False,
    )


def _read_text(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


# --------------------------------------------------------------------------- tools


def ruff_command() -> list[str] | None:
    exe = _which("ruff")
    if exe:
        return [exe]
    uvx = _which("uvx")
    return [uvx, "ruff"] if uvx else None


def available_engines() -> dict[str, dict[str, Any]]:
    """Which engine each language would use right now."""

    def first(*cands: tuple[str, bool]) -> str:
        return next((name for name, ok in cands if ok), "none")

    ruff = ruff_command()
    biome = _which("biome")
    return {
        "python": {
            "engine": first(("ruff", bool(ruff and len(ruff) == 1)), ("ruff (via uvx)", bool(ruff)), ("ast", True))
        },
        "javascript": {"engine": first(("biome", bool(biome)), ("node --check", bool(_which("node"))))},
        "typescript": {"engine": first(("biome", bool(biome)))},
        "json": {"engine": "json (strict parse)"},
        "markdown": {"engine": first(("markdownlint-cli2", bool(_which("markdownlint-cli2"))), ("builtin", True))},
        "yaml": {"engine": first(("yamllint", bool(_which("yamllint"))), ("pyyaml", _has_pyyaml()), ("none", True))},
        "toml": {"engine": "tomllib (strict parse)"},
        "ahk": {"engine": first(("ahk-lint + structural", bool(_which("ahk-lint"))), ("structural", True))},
    }


def _has_pyyaml() -> bool:
    try:
        import yaml  # noqa: F401
    except ImportError:
        return False
    return True


# --------------------------------------------------------------------------- parsers

_GITHUB_RE = re.compile(r"^::(error|warning|notice)\s+(.*?)::(.*)$")
_MDL_RE = re.compile(
    r"^(?P<file>.+?):(?P<line>\d+)(?::(?P<col>\d+))?\s+(?:(?:error|warning)\s+)?(?P<code>MD\d+)(?:/(?P<name>\S+))?\s+(?P<msg>.*)$"
)
_YAMLLINT_RE = re.compile(
    r"^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+):\s+\[(?P<sev>\w+)\]\s+(?P<msg>.*?)(?:\s+\((?P<code>[\w-]+)\))?$"
)


def parse_github_annotations(output: str) -> list[dict[str, Any]]:
    """Parse ``--reporter=github`` lines (Biome)."""
    issues = []
    for line in output.splitlines():
        m = _GITHUB_RE.match(line.strip())
        if not m:
            continue
        sev, props, msg = m.groups()

        def prop(key: str, props: str = props) -> str | None:
            pm = re.search(rf"(?:^|,){key}=([^,]*)", props)
            return pm.group(1) if pm else None

        ln, col = prop("line"), prop("col")
        issues.append(
            _issue(
                int(ln) if ln else None,
                int(col) if col else None,
                prop("title") or "",
                msg,
                "warning" if sev == "warning" else ("info" if sev == "notice" else "error"),
            )
        )
    return issues


def parse_markdownlint(output: str) -> list[dict[str, Any]]:
    issues = []
    for line in output.splitlines():
        m = _MDL_RE.match(line.strip())
        if m:
            code = m.group("code") + (f"/{m.group('name')}" if m.group("name") else "")
            col = m.group("col")
            issues.append(_issue(int(m.group("line")), int(col) if col else None, code, m.group("msg"), "warning"))
    return issues


def parse_yamllint(output: str) -> list[dict[str, Any]]:
    issues = []
    for line in output.splitlines():
        m = _YAMLLINT_RE.match(line.strip())
        if m:
            sev = "error" if m.group("sev") == "error" else "warning"
            issues.append(
                _issue(int(m.group("line")), int(m.group("col")), m.group("code") or "yaml", m.group("msg"), sev)
            )
    return issues


# --------------------------------------------------------------------------- engines


def lint_python(path: str) -> dict[str, Any]:
    notes: list[str] = []
    cmd = ruff_command()
    if cmd:
        try:
            r = _run([*cmd, "check", "--output-format=json", "--no-cache", path], cwd=str(Path(path).parent))
            if r.returncode in (0, 1):
                data = json.loads(r.stdout or "[]")
                issues = [
                    _issue(
                        (d.get("location") or {}).get("row"),
                        (d.get("location") or {}).get("column"),
                        d.get("code") or "syntax",
                        d.get("message", ""),
                        "error",
                    )
                    for d in data
                ]
                return {"engine": "ruff", "issues": issues, "notes": notes}
            notes.append(f"ruff exited {r.returncode}: {(r.stderr or '').strip()[:200]}")
        except (OSError, subprocess.TimeoutExpired, ValueError, json.JSONDecodeError) as e:
            notes.append(f"ruff unavailable: {type(e).__name__}")
    try:
        ast.parse(_read_text(path), filename=path)
        issues = []
    except SyntaxError as e:
        issues = [_issue(e.lineno, e.offset, "syntax", e.msg)]
    notes.append("syntax check only (install ruff for full linting)")
    return {"engine": "ast", "issues": issues, "notes": notes}


def lint_biome(path: str, language: str) -> dict[str, Any] | None:
    exe = _which("biome")
    if not exe:
        return None
    r = _run([exe, "lint", "--reporter=github", "--colors=off", path], cwd=str(Path(path).parent))
    issues = parse_github_annotations(r.stdout)
    return {
        "engine": "biome",
        "issues": issues,
        "notes": [] if r.returncode in (0, 1) or issues else [(r.stderr or "").strip()[:200]],
    }


def lint_javascript(path: str) -> dict[str, Any]:
    try:
        res = lint_biome(path, "javascript")
        if res:
            return res
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        note = f"biome failed: {type(e).__name__}"
    else:
        note = "biome not installed"
    node = _which("node")
    if node and Path(path).suffix.lower() in {".js", ".mjs", ".cjs"}:
        try:
            r = _run([node, "--check", path])
            issues = []
            if r.returncode != 0:
                m = re.search(r":(\d+)\s*$", (r.stderr or "").splitlines()[0] if r.stderr else "")
                msg = next(
                    (ln for ln in (r.stderr or "").splitlines() if "Error" in ln), (r.stderr or "syntax error").strip()
                )
                issues = [_issue(int(m.group(1)) if m else None, None, "syntax", msg)]
            return {
                "engine": "node --check",
                "issues": issues,
                "notes": [note, "syntax check only (install biome for full linting)"],
            }
        except (OSError, subprocess.TimeoutExpired, ValueError):
            pass
    return {
        "engine": "none",
        "issues": [],
        "notes": [note, "no JavaScript engine available (install biome)"],
        "unavailable": True,
    }


def lint_typescript(path: str) -> dict[str, Any]:
    try:
        res = lint_biome(path, "typescript")
        if res:
            return res
        note = "biome not installed"
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        note = f"biome failed: {type(e).__name__}"
    return {
        "engine": "none",
        "issues": [],
        "notes": [note, "no TypeScript engine available (install biome)"],
        "unavailable": True,
    }


def lint_json(path: str) -> dict[str, Any]:
    try:
        json.loads(_read_text(path))
        issues = []
    except json.JSONDecodeError as e:
        issues = [_issue(e.lineno, e.colno, "json-parse", e.msg)]
    return {"engine": "json", "issues": issues, "notes": []}


def lint_toml(path: str) -> dict[str, Any]:
    try:
        tomllib.loads(_read_text(path))
        issues = []
    except tomllib.TOMLDecodeError as e:
        m = re.search(r"\(at line (\d+), column (\d+)\)", str(e))
        issues = [_issue(int(m.group(1)) if m else None, int(m.group(2)) if m else None, "toml-parse", str(e))]
    return {"engine": "tomllib", "issues": issues, "notes": []}


def lint_yaml(path: str) -> dict[str, Any]:
    exe = _which("yamllint")
    notes: list[str] = []
    if exe:
        try:
            r = _run([exe, "-f", "parsable", path], cwd=str(Path(path).parent))
            if r.returncode in (0, 1, 2):
                return {"engine": "yamllint", "issues": parse_yamllint(r.stdout), "notes": notes}
            notes.append(f"yamllint exited {r.returncode}")
        except (OSError, subprocess.TimeoutExpired, ValueError) as e:
            notes.append(f"yamllint failed: {type(e).__name__}")
    try:
        import yaml
    except ImportError:
        return {
            "engine": "none",
            "issues": [],
            "notes": [*notes, "no YAML engine available (install yamllint)"],
            "unavailable": True,
        }
    try:
        list(yaml.safe_load_all(_read_text(path)))
        issues = []
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        issues = [
            _issue(
                mark.line + 1 if mark else None, mark.column + 1 if mark else None, "yaml-parse", str(e).splitlines()[0]
            )
        ]
    return {
        "engine": "pyyaml",
        "issues": issues,
        "notes": [*notes, "parse check only (install yamllint for full linting)"],
    }


def _markdown_builtin(text: str) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    in_code = False
    prev_level = 0
    for i, line in enumerate(text.split("\n"), start=1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if re.match(r"^#{1,6}\s", stripped):
            level = len(stripped) - len(stripped.lstrip("#"))
            if prev_level and level > prev_level + 1:
                issues.append(_issue(i, 1, "MD001", f"Heading jumps from H{prev_level} to H{level}", "warning"))
            prev_level = level
        if line.rstrip(" \t\r") != line.rstrip("\r") and not line.rstrip("\r").endswith("  "):
            issues.append(_issue(i, len(line.rstrip()) + 1, "MD009", "Trailing whitespace", "warning"))
    if in_code:
        issues.append(_issue(None, None, "MD-fence", "Unclosed code fence", "error"))
    return issues


def lint_markdown(path: str) -> dict[str, Any]:
    exe = _which("markdownlint-cli2")
    notes: list[str] = []
    if exe:
        # Lint a copy in an empty temp dir: markdownlint-cli2 would otherwise load
        # .markdownlint-cli2.cjs / .mjs (executable JS) from the file's directory.
        try:
            with tempfile.TemporaryDirectory(prefix="npp_mdl_") as tmp:
                copy = Path(tmp) / "document.md"
                shutil.copyfile(path, copy)
                r = _run([exe, "document.md"], cwd=tmp)
            if r.returncode in (0, 1):
                issues = parse_markdownlint((r.stderr or "") + "\n" + (r.stdout or ""))
                return {
                    "engine": "markdownlint-cli2",
                    "issues": issues,
                    "notes": ["project markdownlint config is not applied (safety)"],
                }
            notes.append(f"markdownlint-cli2 exited {r.returncode}")
        except (OSError, subprocess.TimeoutExpired, ValueError) as e:
            notes.append(f"markdownlint-cli2 failed: {type(e).__name__}")
    notes.append("built-in checks only (install markdownlint-cli2 for full linting)")
    return {"engine": "builtin", "issues": _markdown_builtin(_read_text(path)), "notes": notes}


def lint_ahk(path: str) -> dict[str, Any]:
    """AutoHotkey v2: ahk-lint when available, plus structural checks. Never executes the script."""
    issues: list[dict[str, Any]] = []
    engine = "structural"
    exe = _which("ahk-lint")
    if exe:
        for args in (["check", path], [path]):
            try:
                r = _run([exe, *args])
            except (OSError, subprocess.TimeoutExpired, ValueError):
                continue
            if r.returncode in (0, 1) and (r.stdout or r.stderr):
                engine = "ahk-lint + structural"
                for ln in (r.stdout or r.stderr).strip().splitlines():
                    if ln.strip():
                        issues.append(_issue(None, None, "ahk-lint", ln, "error" if r.returncode else "warning"))
                break
    stack: list[tuple[str, int]] = []
    pairs = {")": "(", "]": "[", "}": "{"}
    in_block = False
    for lineno, raw in enumerate(_read_text(path).splitlines(), start=1):
        line = raw
        if in_block:
            if "*/" in line:
                in_block = False
            continue
        if line.lstrip().startswith("/*"):
            in_block = "*/" not in line
            continue
        line = re.sub(r'"(?:[^"`]|`.)*"', '""', line)
        line = re.sub(r"'(?:[^'`]|`.)*'", "''", line)
        line = re.split(r"(?:^|\s);", line, maxsplit=1)[0]
        for ch in line:
            if ch in "([{":
                stack.append((ch, lineno))
            elif ch in ")]}":
                if stack and stack[-1][0] == pairs[ch]:
                    stack.pop()
                else:
                    issues.append(_issue(lineno, None, "ahk-brackets", f"Unmatched '{ch}'"))
    for ch, ln in stack:
        issues.append(_issue(ln, None, "ahk-brackets", f"Unclosed '{ch}'"))
    if in_block:
        issues.append(_issue(None, None, "ahk-comment", "Unclosed /* block comment"))
    return {"engine": engine, "issues": issues, "notes": []}


ENGINES = {
    "python": lint_python,
    "javascript": lint_javascript,
    "typescript": lint_typescript,
    "json": lint_json,
    "markdown": lint_markdown,
    "yaml": lint_yaml,
    "toml": lint_toml,
    "ahk": lint_ahk,
}


def lint_file(path: str, language: str) -> dict[str, Any]:
    """Lint ``path`` (already confined) as ``language``. Raises ValueError for bad input."""
    if language not in ENGINES:
        raise ValueError(f"unsupported language: {language}")
    size = os.path.getsize(path)
    if size > MAX_FILE_BYTES:
        raise ValueError(f"file too large to lint ({size} bytes > {MAX_FILE_BYTES})")
    result = ENGINES[language](path)
    result.setdefault("notes", [])
    result["issues"].sort(key=lambda i: (i["line"] is None, i["line"] or 0, i["column"] or 0))
    return result


if __name__ == "__main__":  # pragma: no cover - manual check
    target = sys.argv[1]
    lang = sys.argv[2] if len(sys.argv) > 2 else detect_language(target)
    print(json.dumps(lint_file(os.path.abspath(target), lang or ""), indent=2))  # noqa: T201
