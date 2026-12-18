# Notepad++ MCP Server

<p align="center">
  <a href="https://github.com/casey/just"><img src="https://img.shields.io/badge/just-ready_to_go-7c5cfc?style=flat-square&logo=just&logoColor=white" alt="Just"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff"></a>
  <a href="https://python.org"><img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"></a>
  <a href="https://github.com/PrefectHQ/fastmcp"><img src="https://img.shields.io/badge/FastMCP-3.4.4-7c5cfc?style=flat-square" alt="FastMCP"></a>
</p>


> 📖 **[Installation Guide](INSTALL.md)** - quick start, manual setup, and troubleshooting
> **[Onboarding](docs/ONBOARDING.md)** - Notepad++ wrappee required (Windows, N++ 8+); sanity checks + pitfalls

**Claude Desktop one-click:** download `notepadpp-mcp.mcpb` from
[releases/latest](https://github.com/sandraschi/notepadpp-mcp/releases/latest/download/notepadpp-mcp.mcpb)
and drag it into Claude Desktop, or run `.\dist\install.ps1` after `just mcpb-pack`.

[![CI](https://github.com/sandraschi/notepadpp-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/sandraschi/notepadpp-mcp/actions/workflows/ci.yml)
[![Release](https://github.com/sandraschi/notepadpp-mcp/actions/workflows/release.yml/badge.svg)](https://github.com/sandraschi/notepadpp-mcp/actions/workflows/release.yml)
[![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://python.org)
[![FastMCP](https://img.shields.io/badge/FastMCP-3.4.4-green.svg)](https://github.com/jlowin/fastmcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Version](https://img.shields.io/badge/version-0.4.0-blue.svg)](https://github.com/sandraschi/notepadpp-mcp/releases)

MCP server for **Notepad++** on **Windows**. Uses **FastMCP 3.4.4** with portmanteau tools (fewer tools, same coverage), optional **HTTP bridge**, **sampling** (Ollama-compatible HTTP or client LLM), **prompts**, **`skill://` resources**, and **agentic** workflows.

**Editor vs this repo:** Notepad++s own strengths (Scintilla, plugins, macros, sessions, ) are separate from what this MCP exposes. See **[docs/EDITOR_AND_MCP_SCOPE.md](docs/EDITOR_AND_MCP_SCOPE.md)** for a clear split and a fuller editor-side overview.

**Markdown language server:** Marksman `2026-02-08` at `%LOCALAPPDATA%\Marksman\marksman.exe`, driven by NppLspClient `0.0.40`. The client config is `%APPDATA%\Notepad++\plugins\Config\NppLspClient\NppLspClient.toml`. `plugin_ops(operation="markdown_lsp")` reports that install and writes the config when the file is missing. Restart Notepad++ after the plugin DLL lands. Cross-file links need Folder as Workspace, or a `.marksman.toml` in the folder you are reading.

## Installed plugins

Notepad++ colors Rust, TOML, YAML, XML, and JSON by itself. Markdown coloring is the preinstalled user-defined language. The plugins add menus, checks, and language servers. They load on the next start of Notepad++. The Help page in the webapp renders this same guide from [docs/PLUGINS.md](docs/PLUGINS.md).

| Plugin | Open it | What you do |
|--------|---------|-------------|
| NppLspClient 0.0.40 | Plugins > NppLspClient | Starts Marksman and rust-analyzer. Both `NppLspClient.toml` and `NppLspClientConfig.toml` list them. |
| Marksman 2026-02-08 | Automatic on Markdown | Completion, go to definition, wiki links. Binary: `%LOCALAPPDATA%\Marksman\marksman.exe`. |
| rust-analyzer 1.100.1 | Automatic on Rust | Completion and diagnostics. Open the `Cargo.toml` folder with View > Folder as Workspace. |
| rustnpp 1.0.2 | Plugins > rustnpp | Cargo build or run. This is not the language server. |
| Markdown Features 1.0.1 | Plugins > Markdown Features | `Ctrl+Shift+M` renders the file. `Ctrl+Shift+O` opens the outline. |
| ComparePlus 3.0 | Plugins > ComparePlus | Set as First to Compare, then Compare. Next and Previous jump diffs. |
| DSpellCheck 1.5 | Plugins > DSpellCheck | Underlines spelling. Download a Hunspell dictionary from its menu on first use. |
| TomlLint 1.3.0 | Plugins > TomlLint | Lints TOML 1.0 while you type and can align `=`. |
| File Tools 1.3.1.7 | Plugins > File Tools | Tidy YAML and convert YAML, JSON, and CSV. |
| XML Tools 3.1.1.13 | Plugins > XML Tools | Check, pretty-print, current path, and XPath. |
| JSON Tools | Plugins > JSON Tools | Format and query JSON. Ships with Notepad++. |
| Explorer 1.9.9 | Plugins > Explorer | Folder tree. Double-click to open. Folder as Workspace is a separate View command. |
| HEX-Editor 0.9.14 | Plugins > HEX-Editor | Current file as bytes. |
| NppExport, MIME Tools, Converter | Plugins menu | HTML or RTF export, Base64, encoding conversion. These ship with the editor. |
| Elastic Tabstops | Plugins > Elastic Tabstops | Aligns tab columns. Already in the user plugin folder. |

`compare_ops` drives ComparePlus. Both file paths have to sit inside `NOTEPADPP_MCP_ALLOWED_DIRS`. `diff_buffer` stays a text unified diff. Keystrokes and the first click for each plugin are written out in [docs/PLUGINS.md](docs/PLUGINS.md).

---

## Requirements

| Item | Notes |
|------|--------|
| OS | Windows 10/11 (64-bit) |
| Editor | Notepad++ 8+ installed |
| Python | 3.12+ (`requires-python` in `pyproject.toml`) |
| API | **pywin32** (pulled in on Windows) |

---

## Quick Start

```powershell
git clone https://github.com/sandraschi/notepadpp-mcp
cd notepadpp-mcp
just
```

This opens an interactive dashboard showing all available commands. Run `just bootstrap` to install dependencies, then `just serve` to start the full stack (backend 10815 + webapp 10814).

### Manual Setup

If you don't have `just` installed:


## Installation

**Recommended:** [uv](https://docs.astral.sh/uv/).

From a clone of this repo:

```powershell
git clone https://github.com/sandraschi/notepadpp-mcp.git
Set-Location notepadpp-mcp
uv sync
uv run notepadpp-mcp --help
```

Or install the package in editable mode:

```powershell
uv pip install -e ".[dev]"
```

When the package is published to PyPI, you can run it with:

```text
uvx notepadpp-mcp
```

---

## Usage

### How the server runs

The published console script is **`notepadpp-mcp`** (`notepadpp_mcp.server:run` in `pyproject.toml`).

- **Default  stdio:** what most MCP hosts use (Claude Desktop, Cursor, etc.). No extra flags.
- **Optional  HTTP bridge:** FastAPI + uvicorn on `127.0.0.1`, MCP HTTP at `/mcp`.

```text
notepadpp-mcp --http --port 10815
```

Change `--port` if 10815 is taken (see central port registry if you use a fleet of MCP webapps).

### MCP client configuration

**Claude Desktop** (`claude_desktop_config.json`)  point `command`/`args` at your install. Example using `uv` from a fixed repo path:

```json
{
  "mcpServers": {
    "notepadpp-mcp": {
      "command": "uv",
      "args": ["run", "--directory", "D:/Dev/repos/notepadpp-mcp", "notepadpp-mcp"]
    }
  }
}
```

If `notepadpp-mcp` is on `PATH`:

```json
{
  "mcpServers": {
    "notepadpp-mcp": {
      "command": "notepadpp-mcp",
      "args": []
    }
  }
}
```

**Legacy:** older docs referenced `python -m notepadpp_mcp.tools.server`. Prefer **`notepadpp-mcp`** unless you are debugging that module.

### Calling tools (conceptual)

The assistant calls MCP tools by name; you do not run these in PowerShell. Examples of **operations** inside portmanteau tools:

| Tool | Typical `operation` values |
|------|----------------------------|
| `file_ops` | `open`, `new`, `save`, `info` |
| `text_ops` | `insert`, `find` |
| `status_ops` | `help`, `system_status`, `health_check` |
| `tab_ops` | `list`, `switch`, `close` |
| `session_ops` | `save`, `load`, `list` |
| `linting_ops` | `auto`, `python`, `javascript`, `typescript`, `json`, `markdown`, `yaml`, `toml`, `ahk`, `tools` |
| `display_ops` | `fix_invisible_text`, `fix_display_issue` |
| `plugin_ops` | `discover`, `install`, `list`, `execute` |

Also: **`suggest_notepad_plan`**, **`agentic_notepad_workflow`** (orchestration), depending on build.

### Linting (`linting_ops`)

One tool lints a **saved file on disk** with the best engine installed, falling back to built-in checks so it always returns something useful. `operation="auto"` picks the language from the extension; `operation="tools"` shows which engine each language would use on this machine.

| Language | Preferred engine | Fallback |
|---|---|---|
| Python | `ruff` (PATH, else `uvx ruff`) | syntax check (`ast`) |
| JavaScript | `biome` | `node --check` (syntax only) |
| TypeScript | `biome` | - |
| JSON | strict parse (line/column of the first error) | - |
| Markdown | `markdownlint-cli2` | built-in (heading jumps, trailing spaces, unclosed fences) |
| YAML | `yamllint` | PyYAML parse |
| TOML | strict parse (`tomllib`) | - |
| AutoHotkey | `ahk-lint` + structural checks | structural checks (never runs the script) |

Every result has the same shape: `issues: [{line, column, code, message, severity}]`, plus `engine`, `issue_count`, `error_count` and `notes`.

Install the engines you want: `uv tool install ruff yamllint`, `npm i -g @biomejs/biome markdownlint-cli2` (or `winget install BiomeJS.Biome`).

**Safety:** ESLint is not used because its config (`eslint.config.js`) is code that would run from the linted file's folder; markdownlint-cli2 lints a copy in an empty temp folder for the same reason (its `.markdownlint-cli2.cjs` config is code). npm `.cmd` shims are only called with safe arguments.

### Allowed directories (file access confinement)

Every path passed to `file_ops` (`open`, `save_as`, `reload_from_disk`, `find_in_files`, `diff_buffer`), `linting_ops` and the web bridge's `/api/file/stats` must resolve **inside an allowed directory**. Paths outside it (including `..` traversal, symlinks/junctions pointing out, UNC paths) are refused with `error_code: PATH_NOT_ALLOWED`.

- **`NOTEPADPP_MCP_ALLOWED_DIRS`**: absolute directories separated by `;`, e.g. `C:\Users\me\Documents;D:\Dev\repos`.
- **Unset**: defaults to your `Documents` folder. **Set but empty**: all path-based file operations are refused.

Set it in the `env` block of your MCP client config (e.g. Claude Desktop) and restart the server. This protects against prompt-injected content steering the agent into reading or writing files elsewhere on the machine.

### Session snapshots (`session_ops`)

- **save**  Copies Notepad++s live **`session.xml`** (typically `%APPDATA%\Notepad++\session.xml`), which lists **all open buffers**, into a named file under **`%APPDATA%\Notepad++\notepadpp-mcp-sessions\`**. Format matches what Notepad++ uses for **Load Session** / **`-openSession`**. If the live file is missing or lists no files, the server falls back to a **minimal session** built from the **active tab** path when that path exists on disk.
- **load**  Runs **`notepad++.exe -openSession "<saved.xml>"`**. Whether a **new** or **existing** instance opens files depends on your **Multi-instance** settings in Notepad++.
- **Overrides**  `NOTEPADPP_SESSION_STORAGE_DIR` (where named `*.xml` are stored), `NOTEPADPP_LIVE_SESSION_XML` (override path to the live `session.xml`, e.g. portable or `-settingsDir` layouts).

### Sampling (LLM for workflows)

Optional. Set env vars as documented in the server / `NotepadSamplingHandler`, for example:

- `NOTEPADPP_SAMPLING_BASE_URL`  OpenAI-compatible base (e.g. Ollama `http://127.0.0.1:11434/v1`)
- `NOTEPADPP_SAMPLING_MODEL`
- `NOTEPADPP_SAMPLING_USE_CLIENT_LLM`  let the MCP host run sampling when supported

---

## Tools overview (portmanteau)

| Tool | Purpose |
|------|---------|
| **file_ops** | Open, new, save, file info |
| **text_ops** | Insert / find in buffer |
| **status_ops** | Help, system status, health |
| **tab_ops** | List / switch / close tabs |
| **session_ops** | Save / load / list workspace sessions |
| **linting_ops** | Python, JS/TS, JSON, Markdown, YAML, TOML, AutoHotkey (ruff, Biome, markdownlint-cli2, yamllint; built-in fallbacks) - see *Linting* below |
| **display_ops** | Invisible text / display glitches |
| **plugin_ops** | Discover / install / list / execute plugins, plus `markdown_lsp` |
| **compare_ops** | ComparePlus dual pane: compare, next, previous, first, last, clear |

Responses use a consistent dict shape: `success`, `message` or `summary`, plus `error` / `recovery_options` where relevant.

---

## Documentation in repo

- `docs/PLUGINS.md`  **Installed plugins**: menu, keystrokes, and what each plugin is for. The web Help page renders this file.
- `docs/EDITOR_AND_MCP_SCOPE.md`  **Notepad++ (editor) vs this server**: strengths of the editor, boundaries of the MCP bridge
- `docs/NOTEPADPP_MACROS.md`  **Macros** (what people use them for, `shortcuts.xml`, curated-set / future tool ideas)
- `src/notepadpp_mcp/docs/`  API notes, examples, PRD where present
- `src/notepadpp_mcp/docs_manifest.py`  REST/MCP overview for the web bridge (when enabled)

---

## Development

```powershell
uv pip install -e ".[dev]"
uv run pytest src/notepadpp_mcp/tests/
uv run ruff check src/notepadpp_mcp tests
uv run ruff format src/notepadpp_mcp tests
```

Optional: `python demonstration_test.py` or project `dev.py` if present for integration smoke tests.

---

## Roadmap / TODO (extensions)

Work that is **planned or open**  good first issues for contributors:

- [ ] **Multi-instance / multi-window**  target a specific Notepad++ HWND when several are open
- [ ] **Richer plugin flows**  coordinated multi-plugin steps, better error surfaces from Plugin Admin
- [ ] **Linting**  HTML/CSS, optional config files for linters
- [ ] **Config profiles**  server-side defaults (paths, timeouts, auto-start)
- [ ] **Batch**  first-class batch file operations with progress reporting
- [ ] **Web UI** - Align docs with the actual dashboard package (e.g. `web_sota/`) and ports
- [ ] **Tests / coverage** - Raise coverage; keep CI green on Windows runners
- [ ] **Macros** - Curated XML snippets in-repo; optional read/list/merge for `%APPDATA%\Notepad++\shortcuts.xml` (see `docs/NOTEPADPP_MACROS.md`)

---

##  Webapp Dashboard

This MCP server includes a free, premium web interface for monitoring and control.
By default, the web dashboard runs on port **10814**.
*(Assigned ports: **10814** (Web dashboard frontend), **10815** (Web dashboard backend (API)))*

To start the webapp dashboard and backend:
```powershell
.\start.ps1
```

### Advanced Startup Flags
- `-Headless`: Runs everything in the background (hidden windows).
- `-BackendOnly`: Starts only the Python API server (no Vite frontend).
- `-NoBrowser`: Prevents the automatic browser opening.

Access the dashboard at `http://localhost:10814`.

Older changelog bullets (multi-instance, plugin analytics, etc.) are folded into the list above where they still apply.

---

## Troubleshooting

- **Notepad++ not found**  Install Notepad++, start it once, or enable auto-start behavior if your build supports it.
- **Windows API not available**  Use Windows; install **pywin32** in the same environment as the server.
- **Tools missing in the client**  Restart the host, check MCP logs, confirm `notepadpp-mcp` runs without errors from a terminal.
- **Session save empty / fails**  Notepad++ may not refresh `session.xml` until you have opened saved files or **restarted** the editor; ensure **Settings > Preferences > Backup** session behavior matches your expectations. For portable installs, set **`NOTEPADPP_LIVE_SESSION_XML`** to the correct `session.xml`.

---

## Changelog (short)

- **0.2.x**  **`session_ops`** persists named sessions: copies live `session.xml`, loads via **`-openSession`** (see README section *Session snapshots*).
- **0.2.0**  FastMCP 3.4.4, sampling, skills, prompts, agentic workflow, HTTP bridge + web hooks as implemented in `server.py`.
- **Earlier**  Portmanteau tool consolidation, linting and plugin tooling.

---


## 🛡️ Industrial Quality Stack

This project adheres to **SOTA 14.1** industrial standards for high-fidelity agentic orchestration:

- **Python (Core)**: [Ruff](https://astral.sh/ruff) for linting and formatting. Zero-tolerance for `print` statements in core handlers (`T201`).
- **Webapp (UI)**: [Biome](https://biomejs.dev/) for sub-millisecond linting. Strict `noConsoleLog` enforcement.
- **Protocol Compliance**: Hardened `stdout/stderr` isolation to ensure crash-resistant JSON-RPC communication.
- **Automation**: [Justfile](./justfile) recipes for all fleet operations (`just lint`, `just fix`, `just serve`).
- **Security**: Automated audits via `bandit` and `safety`.

## License

MIT  see [LICENSE](LICENSE).
