"""Filesystem confinement for tool-supplied paths.

Every file path that arrives through an MCP tool argument or the web bridge can be
influenced by untrusted content (for example prompt injection in a document an agent
is reading). Such paths must resolve *inside* one of the allowed base directories
before any filesystem call is made.

Configuration
-------------
``NOTEPADPP_MCP_ALLOWED_DIRS``
    One or more absolute directories, separated by ``os.pathsep`` (``;`` on Windows),
    e.g. ``C:\\Users\\me\\Documents;D:\\Dev\\repos``.

    * Unset: defaults to the current user's ``Documents`` folder.
    * Set but empty: no directory is allowed (all path-based operations are refused).
    * Relative entries are ignored.

Paths are resolved with ``os.path.realpath`` (following symlinks and junctions) and
compared case-insensitively on Windows, so ``..`` segments, absolute paths elsewhere,
links pointing outside a root and sibling-prefix tricks (``Documents2``) are rejected.
UNC and device paths (``\\\\server\\share``, ``\\\\?\\C:\\...``) are always rejected.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

ENV_VAR = "NOTEPADPP_MCP_ALLOWED_DIRS"


def _default_roots() -> list[str]:
    return [str(Path.home() / "Documents")]


def _norm(p: str) -> str:
    return os.path.normcase(os.path.normpath(p))


def allowed_roots() -> list[str]:
    """Return the configured allowed base directories (resolved, absolute)."""
    raw = os.environ.get(ENV_VAR)
    entries = raw.split(os.pathsep) if raw is not None else _default_roots()
    roots: list[str] = []
    for entry in entries:
        entry = entry.strip().strip('"')
        if not entry:
            continue
        entry = os.path.expandvars(os.path.expanduser(entry))
        if not os.path.isabs(entry) or entry.startswith(("\\\\", "//")):
            continue
        roots.append(os.path.realpath(entry))
    return roots


def resolve_allowed(path: str | os.PathLike[str] | None) -> str | None:
    """Resolve ``path`` and return it if it lies inside an allowed root, else ``None``."""
    if path is None:
        return None
    path = os.fspath(path)
    if not path or "\x00" in path:
        return None
    if path.startswith(("\\\\", "//")):
        return None
    full = os.path.realpath(os.path.abspath(os.path.expanduser(path)))
    if full.startswith(("\\\\", "//")):
        return None
    nfull = _norm(full)
    for root in allowed_roots():
        nroot = _norm(root)
        try:
            if os.path.commonpath([nroot, nfull]) == nroot:
                return full
        except ValueError:
            # Different drives (or mixed absolute/relative) - never inside this root.
            continue
    return None


def is_allowed(path: str | os.PathLike[str] | None) -> bool:
    return resolve_allowed(path) is not None


def denied_response(operation: str) -> dict[str, Any]:
    roots = allowed_roots()
    return {
        "success": False,
        "error": "path_not_allowed",
        "error_code": "PATH_NOT_ALLOWED",
        "operation": operation,
        "summary": "Path is outside the directories this server is allowed to access",
        "message": (
            "For safety, file paths must be inside one of the allowed directories. "
            f"Configure them with the {ENV_VAR} environment variable "
            f"({os.pathsep}-separated absolute paths)."
        ),
        "result": {"allowed_dirs": roots},
        "recovery_options": [
            "Use a path inside one of the allowed directories",
            f"Ask the user to add the directory to {ENV_VAR} and restart the server",
        ],
    }


def check_path(path: str | os.PathLike[str] | None, operation: str) -> tuple[str, dict[str, Any] | None]:
    """Return ``(resolved_path, None)`` when allowed, else ``("", error_response)``."""
    resolved = resolve_allowed(path)
    if resolved is None:
        return "", denied_response(operation)
    return resolved, None
