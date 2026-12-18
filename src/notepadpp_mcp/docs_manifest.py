"""Structured documentation for the HTTP dashboard Help page (single source of truth)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

PLUGIN_GUIDE: list[dict[str, str]] = [
    {
        "group": "Language server",
        "name": "NppLspClient",
        "version": "0.0.40",
        "menu": "Plugins > NppLspClient",
        "use": "Starts Marksman for Markdown and rust-analyzer for Rust. Config folder: %APPDATA%\\Notepad++\\plugins\\Config\\NppLspClient\\. Both NppLspClient.toml and NppLspClientConfig.toml list the two servers. Restart Notepad++ after a DLL or config change. View > Folder as Workspace is what gives the server a project root.",
    },
    {
        "group": "Language server",
        "name": "Marksman",
        "version": "2026-02-08",
        "menu": "Automatic on a Markdown file",
        "use": 'Completion, go to definition, references, rename, and wiki-link diagnostics. Binary: %LOCALAPPDATA%\\Marksman\\marksman.exe. plugin_ops(operation="markdown_lsp") reports it.',
    },
    {
        "group": "Language server",
        "name": "rust-analyzer",
        "version": "1.100.1",
        "menu": "Automatic on a Rust file",
        "use": "Completion, diagnostics, and go to definition. Binary: %USERPROFILE%\\.cargo\\bin\\rust-analyzer.exe. Open the folder that contains Cargo.toml with View > Folder as Workspace.",
    },
    {
        "group": "Language server",
        "name": "rustnpp",
        "version": "1.0.2",
        "menu": "Plugins > rustnpp",
        "use": "Cargo build and cargo run for the open project or the open .rs file. Published 2024-03-10. This menu does not analyze the code. rust-analyzer does that.",
    },
    {
        "group": "Markdown",
        "name": "Markdown Features",
        "version": "1.0.1",
        "menu": "Plugins > Markdown Features",
        "use": "Ctrl+Shift+M toggles the rendered view. Ctrl+Shift+O opens the heading outline. Tables, links, export, and cleanup are in the same menu. Needs the Edge WebView2 runtime, which ships with Windows 11.",
    },
    {
        "group": "Review",
        "name": "ComparePlus",
        "version": "3.0",
        "menu": "Plugins > ComparePlus",
        "use": "Set as First to Compare on the older file, then Compare on the newer file. Previous Diff Block and Next Diff Block walk the changes. compare_ops posts those commands. Both paths must be inside NOTEPADPP_MCP_ALLOWED_DIRS.",
    },
    {
        "group": "Review",
        "name": "DSpellCheck",
        "version": "1.5",
        "menu": "Plugins > DSpellCheck",
        "use": "Underlines spelling. Download a Hunspell dictionary from the plugin menu on first use. Checking can be limited to comments and strings.",
    },
    {
        "group": "Structured text",
        "name": "TomlLint",
        "version": "1.3.0",
        "menu": "Plugins > TomlLint",
        "use": "Lints TOML 1.0 as you type and can align equals signs. The built-in toml lexer already colors .toml files.",
    },
    {
        "group": "Structured text",
        "name": "FileTools",
        "version": "1.3.1.7",
        "menu": "Plugins > File Tools",
        "use": "Tidy and validate YAML, and convert YAML, JSON, and CSV. The built-in yaml lexer already colors .yml and .yaml.",
    },
    {
        "group": "Structured text",
        "name": "XML Tools",
        "version": "3.1.1.13",
        "menu": "Plugins > XML Tools",
        "use": "Check XML, pretty-print it, show the current tag path, and run XPath. Validation can use an XSD or a DTD.",
    },
    {
        "group": "Structured text",
        "name": "JsonTools",
        "version": "shipped",
        "menu": "Plugins > JSON Tools",
        "use": "Format and query JSON. This one ships with Notepad++.",
    },
    {
        "group": "Files",
        "name": "Explorer",
        "version": "1.9.9",
        "menu": "Plugins > Explorer",
        "use": "Folder tree. Double-click a file to open it. View > Folder as Workspace is the separate step that sets a project root for the language servers.",
    },
    {
        "group": "Files",
        "name": "HEX-Editor",
        "version": "0.9.14",
        "menu": "Plugins > HEX-Editor",
        "use": "Shows the current file as bytes.",
    },
    {
        "group": "Shipped and older",
        "name": "NppExport",
        "version": "shipped",
        "menu": "Plugins > NppExport",
        "use": "Export the current file to HTML or RTF.",
    },
    {
        "group": "Shipped and older",
        "name": "mimeTools",
        "version": "shipped",
        "menu": "Plugins > MIME Tools",
        "use": "Encode and decode Base64 and quoted-printable.",
    },
    {
        "group": "Shipped and older",
        "name": "NppConverter",
        "version": "shipped",
        "menu": "Plugins > Converter",
        "use": "Convert between text encodings and hex.",
    },
    {
        "group": "Shipped and older",
        "name": "ElasticTabstops",
        "version": "already installed",
        "menu": "Plugins > Elastic Tabstops",
        "use": "Keeps tab-separated columns aligned. This DLL was already in the user plugin folder.",
    },
]


def installed_plugins_markdown() -> str:
    """Full plugin guide. The Help page renders this file."""
    path = Path(__file__).resolve().parents[2] / "docs" / "PLUGINS.md"
    if not path.is_file():
        return "The plugin guide is docs/PLUGINS.md. It was not next to this package."
    return path.read_text(encoding="utf-8")


def get_help_manifest() -> dict[str, Any]:
    """Sections and API tables for the webapp Help UI."""
    return {
        "title": "Notepad++ MCP - documentation",
        "version": 3,
        "plugin_guide": PLUGIN_GUIDE,
        "sections": [
            {
                "id": "mcp_server",
                "title": "MCP server (FastMCP)",
                "body_md": """## Role
The Python package exposes a **FastMCP** server named **Notepad++ MCP Server**. It runs on **Windows** with **pywin32** and automates the real Notepad++ process (window messages, menus, clipboard).

## Transports
- **stdio** (default for Claude Desktop / many MCP clients): `mcp.run_stdio_async()`.
- **HTTP bridge**: FastAPI + **uvicorn** on **127.0.0.1:10815** with MCP streamable HTTP mounted at **`/mcp`**.

## Portmanteau tools
All automation goes through consolidated tools (one tool name, `operation` parameter):
| Tool | Typical operations |
|------|---------------------|
| `file_ops` | `open`, `new`, `save`, `save_as`, `info`, `is_dirty`, `reload_from_disk`, `find_in_files`, `diff_buffer` |
| `text_ops` | `insert`, `find` (literal or regex, with line numbers), `write`, `replace_all`, `goto_line`, `copy_selection`, `comment_uncomment`, `case`, `trim`, `line_ops`, `count` |
| `tab_ops` | `list`, `switch`, `close` |
| `session_ops` | `save`, `load`, `list` |
| `linting_ops` | `auto`, `python`, `javascript`, `typescript`, `json`, `markdown`, `yaml`, `toml`, `ahk`, `tools` |
| `display_ops` | `fix_invisible_text`, `fix_display_issue`, `theme_status`, `set_dark_mode`, `set_editor_theme` |
| `plugin_ops` | `discover`, `install`, `list`, `execute`, `markdown_lsp` |
| `compare_ops` | `status`, `compare`, `set_first`, `next`, `previous`, `first`, `last`, `clear` (ComparePlus dual pane) |
| `status_ops` | `help`, `system_status`, `health_check` |

Responses follow the project pattern: `success`, `summary`/`message`, `result`, and `error`/`recovery_options` on failure.

## Limitations
- **Tab list** is partial without full N++ plugin API: the server often sees the **active** tab via the **window title**.
- **Plugin install** uses UI automation toward **Plugin Admin**, not a hidden HTTP API (Notepad++ does not expose one).
""",
            },
            {
                "id": "webapp",
                "title": "Web dashboard (web_sota)",
                "body_md": """## Stack
**Vite + React + TypeScript** on **10814**, talking to the FastAPI bridge on **10815** via the dev **proxy** for `/api` and `/mcp`.

## Auth
Browser calls to `/api/*` use **HTTP Basic** credentials. Set on the server:
- `MCP_WEB_USER`
- `MCP_WEB_PASSWORD`

Mirror for the static dev server (optional):
- `VITE_MCP_WEB_USER`
- `VITE_MCP_WEB_PASSWORD`

## Pages
| Page | Purpose |
|------|---------|
| Dashboard | Bridge health, tool count, **live Notepad++ snapshot** (title, PID, file stats when path is known) |
| Editor | Focused **file name + on-disk stats** |
| Plugins | Installed DLL scan + official catalog search |
| Operations | Call MCP tools through the **HTTP invoke** bridge |
| Diagnostics | `status_ops` health + system snapshot |
| Tools Hub | MCP tool list with docstrings |
| Apps / Fleet | Other MCP apps health |

## Startup (typical)
```text
uv run uvicorn notepadpp_mcp.server:app --host 127.0.0.1 --port 10815
```
```text
cd web_sota
.\\start.ps1
```
""",
            },
            {
                "id": "notepad",
                "title": "Notepad++ integration",
                "body_md": """## What is automated
- Finding the main **Notepad++** window and the **Scintilla** child control.
- Optional **auto-start** if `NOTEPADPP_AUTO_START` is true (default).
- **Window title** is the primary source for the **active file name** (and `*` for modified).

## When file stats appear
If the title bar contains a **real path** that exists on disk (e.g. `D:\\\\work\\\\file.py - Notepad++`), the bridge resolves it and reports **size**, **mtime**, **line count** (for files under the internal size cap), and **extension**.

If you only see `Untitled` or a bare file name with no path, the server **cannot** stat the file until you save it to a known path or open via **File → Open** so the full path appears in the title.

## Executable discovery
`NOTEPADPP_PATH` overrides auto-detection under Program Files / AppData.
""",
            },
            {
                "id": "plugins",
                "title": "Plugin system",
                "body_md": """## Discovery
**plugin_ops → discover** downloads the official **nppPluginList** JSON from GitHub (same list as Plugin Admin).

## Installed plugins (this webapp)
The **Plugins** page lists **DLLs** under:
- `<Notepad++ dir>\\\\plugins\\\\`
- `%APPDATA%\\\\Notepad++\\\\plugins\\\\`
- `%LOCALAPPDATA%\\\\Notepad++\\\\plugins\\\\`

That is **filesystem truth**, not the live Plugins menu tree.

## Install / execute
- **install** downloads the official catalog zip and extracts it (default). `method=ui` opens Plugin Admin and is less reliable.
- **execute** uses menu automation and may need you to finish a dialog.
- **markdown_lsp** reports Marksman and NppLspClient. Restart Notepad++ after the DLL is copied.

## ComparePlus
ComparePlus 3.0 paints the two panes and the colors. `compare_ops` posts its menu commands: open the older file as first, open the newer file, Compare, then Next Diff Block and Previous Diff Block. Restart Notepad++ after the DLL is copied. Both paths must be inside `NOTEPADPP_MCP_ALLOWED_DIRS`. `diff_buffer` is a text unified diff, not this view.

## REST helpers
- `GET /api/plugins/discover?q=…`
- `GET /api/plugins/installed`
- `GET /api/plugins/markdown-lsp`
- `POST /api/plugins/install` with JSON `{ "plugin_name": "…" }`

What each installed plugin does, and the keystrokes, are in the Installed plugins section. The same text is `docs/PLUGINS.md`.
""",
            },
            {
                "id": "installed_plugins",
                "title": "Installed plugins",
                "body_md": installed_plugins_markdown(),
            },
        ],
        "rest_endpoints": [
            {
                "method": "GET",
                "path": "/api/health",
                "auth": False,
                "summary": "Liveness (no auth)",
            },
            {"method": "GET", "path": "/api/status", "auth": True, "summary": "Auth probe"},
            {
                "method": "GET",
                "path": "/api/mcp/meta",
                "auth": True,
                "summary": "Server name, instructions preview, tool list",
            },
            {
                "method": "GET",
                "path": "/api/docs/overview",
                "auth": True,
                "summary": "This manifest + endpoint table",
            },
            {
                "method": "GET",
                "path": "/api/http/routes",
                "auth": True,
                "summary": "Enumerated FastAPI routes",
            },
            {
                "method": "GET",
                "path": "/api/diagnostics",
                "auth": True,
                "summary": "status_ops health_check + system_status",
            },
            {
                "method": "GET",
                "path": "/api/editor",
                "auth": True,
                "summary": "Live N++ snapshot + file_stats when resolvable",
            },
            {
                "method": "GET",
                "path": "/api/file/stats",
                "auth": True,
                "summary": "Stat arbitrary path (size, mtime, lines)",
            },
            {
                "method": "POST",
                "path": "/api/mcp/invoke",
                "auth": True,
                "summary": "Whitelisted MCP tool invoke",
            },
            {
                "method": "GET",
                "path": "/api/plugins/discover",
                "auth": True,
                "summary": "Official plugin catalog search",
            },
            {
                "method": "GET",
                "path": "/api/plugins/markdown-lsp",
                "auth": True,
                "summary": "Marksman and NppLspClient status",
            },
            {
                "method": "GET",
                "path": "/api/plugins/installed",
                "auth": True,
                "summary": "DLLs on disk",
            },
            {
                "method": "POST",
                "path": "/api/plugins/install",
                "auth": True,
                "summary": "plugin_ops install bridge",
            },
            {
                "method": "GET",
                "path": "/api/tools",
                "auth": True,
                "summary": "Tool metadata for Tools Hub",
            },
            {"method": "GET", "path": "/api/fleet", "auth": True, "summary": "Fleet health probes"},
            {
                "method": "GET",
                "path": "/api/skills",
                "auth": True,
                "summary": "List skill:// resources",
            },
            {
                "method": "POST",
                "path": "/api/chat",
                "auth": True,
                "summary": "Placeholder AI router",
            },
        ],
    }
