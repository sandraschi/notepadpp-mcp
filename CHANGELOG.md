# Changelog

All notable changes to this project will be documented in this file.

## [0.4.0] - 2026-12-18 (Marksman)

### Fixed
- `text_ops` find always searched for the literal text, so `regex=true` did nothing. Find now honors that flag and returns a 1-based line with each hit.
- The web Help page still listed the short 2025 operation set. It now matches the tools, and the Plugins page shows Marksman status. `/api/health` includes the server version.

### Added
- `compare_ops` drives ComparePlus 3.0: dual-pane compare of two files, and first/previous/next/last diff jumps. The web Operations page can call it. `diff_buffer` remains a text unified diff.
- The dashboard opens with a bridge hero that links into the plugin guide. The Help page lists every installed plugin (menu and first use). The same text is `docs/PLUGINS.md` and the README table.

### Added
- Markdown language server for the editor: Marksman `2026-02-08` through NppLspClient `0.0.40`.
  `plugin_ops(operation="markdown_lsp")` reports the binary, the plugin DLL, and the client config.
  It writes that config when Marksman is installed and the file is missing.

### Changed
- The running server still introduced itself as 0.2.1 on FastMCP 3.1 (`server.py`, package `__version__` 0.2.0, status `server_version`). It now reports 0.4.0 on FastMCP 3.4, which is the floor already declared in `pyproject.toml`.

## [0.3.0] - 2026-11-19 (linting refresh)

### Changed
- **`linting_ops` rewritten** around a new engine module (`lint_engines.py`) with one result shape
  (`issues: [{line, column, code, message, severity}]`, `engine`, `issue_count`, `error_count`, `notes`).
  - Python: ruff (PATH, else `uvx ruff`), fallback syntax check.
  - JavaScript / **TypeScript (new)**: Biome; JS fallback `node --check`.
  - Markdown: markdownlint-cli2, fallback built-in checks (heading jumps, trailing spaces, unclosed fences).
  - **YAML (new)**: yamllint, fallback PyYAML parse. **TOML (new)**: strict `tomllib` parse.
  - JSON: strict parse with line/column. AutoHotkey: unchanged behaviour (ahk-lint + structural).
  - New `operation="auto"` detects the language from the file extension; `tools` now reports the
    engine each language would actually use (it previously claimed flake8 support that did not exist).
- `linting_ops(javascript|markdown)` previously ignored ESLint and ran only heuristics; all paths now
  share one engine per language.

### Removed
- **`lint_javascript_file`, `lint_json_file`, `lint_markdown_file`** standalone tools. Use
  `linting_ops(operation="javascript"|"json"|"markdown", file_path=...)`.
- ESLint support: its config (`eslint.config.js`) executes code from the linted file's folder.

### Security
- markdownlint-cli2 lints a copy in an empty temp folder so a `.markdownlint-cli2.cjs` next to an
  untrusted file cannot run. `.cmd`/`.bat` shims only receive arguments matching a strict
  safe-character pattern. Every linter call has a timeout and a 5 MB file-size cap.

## [0.2.2] - 2026-11-19 (security)

### Security
- **Path confinement for tool-supplied paths (High).** `file_ops` `save_as`, `open`,
  `reload_from_disk`, `find_in_files` and `diff_buffer`, the `linting_ops` / `lint_*`
  tools and the web bridge `/api/file/stats` accepted any path (only `os.path.abspath`),
  allowing arbitrary file write (-> code execution) and arbitrary file read, reachable
  via prompt injection. All such paths must now resolve (realpath, symlinks followed,
  case-insensitive) inside `NOTEPADPP_MCP_ALLOWED_DIRS` (default: `~/Documents`);
  `find_in_files` also re-checks every matched file so glob patterns cannot escape.
  Reported by Ameen (@ameen191).
- SECURITY.md: reporting now goes through GitHub private vulnerability reporting
  (the previous contact address was unreachable).

## [Unreleased] - 2026-10-09 (assfix: MCPB NONSPEC, ruff hardening, onboarding, GH triage)

### Fixed
- MCPB NONSPEC (CRITICAL): `manifest.json` + `glama.json` `PYTHONPATH ${PWD}` ->
  `${__dirname}` (Claude Desktop never expands `${PWD}`).
- Ruff hardening: removed S110/S112 from `ignore` (was masking silent swallows);
  added T20 + per-file-ignores for CLI `__main__` blocks. Fixed 5 `except: pass`
  in `tools/controller.py` with `logger.debug` fallbacks.
- Transport: `run_http_async()` (drops CORSMiddleware) replaced with
  `uvicorn.Server` on `mcp.http_app()`.
- `glama.json`: version 0.2.0 -> 0.2.1, FastMCP 2.14.1 -> 3.4.4, tools 26 -> 8.
- Pack script version 1.2.0 -> 0.2.1; justfile bare `Set-Location` lines joined;
  dashboard.tsx biome format.
- GitHub triage: closed 9 superseded dependabot PRs (#1-#7, #9-#10, ~374d old,
  red CI; Renovate now owns github-actions bumps); closed issue #11 (regex
  search already supported via `find_in_files` + `replace_all regex` flag).

### Added
- `docs/ONBOARDING.md` (Notepad++ wrappee: Windows, N++ 8+, sanity checks,
  pitfalls) + red `data-testid="onboarding-cue"` CTA on dashboard when the
  bridge is down.
- `renovate.json` (Monday schedule, stabilityDays 3, github-actions automerge).
- README: onboarding pointer + Claude Desktop `.mcpb` one-liner.

### Gates (all pass)
ruff 0 · pyright 0 · format clean · pytest 118 passed · tsc 0 · biome clean (35 files)

## [0.2.1] - 2026-10-03 (assfix: version sync + audit trail)

### Fixed
- Version sync: `server.py` 0.2.0 -> 0.2.1, `manifest.json` 0.2.0 -> 0.2.1 to match `pyproject.toml` 0.2.1.
- README badges/text: FastMCP 3.4.2 -> 3.4.4 (matches `pyproject.toml` `fastmcp>=3.4.4,<4`), version badge 0.2.0 -> 0.2.1.
- `.gitignore`: added `!docs/assess-reports/` negation (blanket `reports/` was swallowing the committed registry copy) + `mcpb/src/` staging ignore.
- `.mcpbignore`: added `*.bak.*` (was only `*.bak`).

### Added
- Committed audit copy: `docs/assess-reports/2026-10-03.md` (mirrors `reports/assess-2026-10-03.md`).

## [0.2.0] - 2026-08-07 (assfix re-run: gates green)

### Fixed
- **pyright 139 → 0**: lazy `win32api/win32con/win32gui/user32/psutil/yaml` None-bindings typed
  `Any` across 12 tool files; `await` on sync `get_window_text` removed; `hwnd or 0` guards;
  npp_theme `ElementTree` generics + `assert root is not None`; link_parser structured-log
  kwargs → formatted messages; web.py dict access; FastMCP lifespan + prefab children/rows
  typed ignores; `lint_javascript_file` missing-return suppression
- **pytest collection fixed**: `from src.notepadpp_mcp...` → `from notepadpp_mcp...` in
  test_file_validator + test_link_parser → **118 passed**
- **pyright added as dev dep**; `pyrightconfig.json` added (excludes tests/ + docs/)
- Test import fix; examples.json verified 100+ entries (was a measurement artifact)

### Gates (all pass)
ruff 0 · pyright 0 · format 0 · pytest 118 passed · tsc 0 · biome clean (33 files)

### Remaining (deferred, MEDIUM)
coverage `--cov-fail-under`, Playwright e2e, tool annotations/output_schema, webapp
data-testid/fonts/contrast polish.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `plugin_ops install` now uses **direct download+extract** by default (method='direct'):
  catalog lookup by folder/display name, ZIP download (200 MB cap), safe extraction
  with path-traversal protection, DLL verification, APPDATA plugins-dir fallback when
  the install dir is not writable. The old UI-automation path is deprecated.
- `linting_ops(operation="ahk")`: AutoHotkey v2 linting - uses the fleet `ahk-lint`
  CLI when on PATH, otherwise a structural checker (bracket/brace/quote/block-comment
  balance). Scripts are never executed.
- `text_ops comment_uncomment` now uses `;` for `.ahk`/`.ahkl` files (was `//`).

### Fixed
- `plugin_ops install` no longer fakes success via Plugin Admin keystrokes - installs
  are verified by DLL presence or return an honest error.
- Overwrite-safe text operations: `text_ops write` (whole-buffer replace, guarded),
  `replace_all` (regex/case options), `goto_line`, `copy_selection`, `comment_uncomment`,
  `case`, `trim`, `line_ops` (sort/join/duplicate), `count`.
- `file_ops save_as` (guarded overwrite), `is_dirty`, `reload_from_disk` (guarded),
  `find_in_files`, `diff_buffer`; `save` now writes a timestamped `.bak` first.
- `automation_ops` portmanteau: `macro_list`, `macro_play` (saved Notepad++ macros).
- `status_ops system_status` now reports editor KPIs (running, tab state, line count, buffer length).
- Verify-after writes: transformations confirm the buffer content before reporting success.

### Security
- Write/insert guards refuse to touch a non-empty named file unless explicitly authorized
  (force/edit_ok) - generation tasks must create a fresh tab first (`file_ops new`).

### Added
- `notepadpp_shutdown` MCP tool + `POST /api/shutdown` (agent-initiated graceful stop).
- `/api/v1/health`, `/api/v1/diagnostics`, `/api/v1/system/info` endpoints (CUA-NSIS contract).
- `/api/llm/providers` + `/api/llm/discover` (Ollama/LM Studio/vLLM probe) - Settings page now shows real provider state.
- Ring-buffer activity log on the bridge (`/api/logs*`); Logging page routed and reachable from the sidebar.
- Fleet CORS standard on the bridge (tauri://localhost + LAN/Tailscale regex).
- Chat page upgrade: localStorage history (100 cap), personalities, skill context, example prompts, export/clear, provider status, data-testid attributes.
- `llms.txt`, `llms-full.txt`, `docs/CONFIGURATION.md`, `docs/DEVELOPMENT.md`, `docs/TOOLS.md`, `docs/TROUBLESHOOTING.md`.
- Session context injection: `.claude-plugin/`, rewritten `.cursorrules`, `.windsurfrules`, `.opencode/skills/session-context/`, `.github/copilot-instructions.md`.
- MCPB prompts expanded to the 3-4-100 gate (system.md 3002w, user.md 4112w, examples 100).
- Justfile recipes: `serve`, `test`, `fmt`, `mcpb-pack`, `build-native`, `certify`.
- `assets/icon.png` (256x256).

### Fixed
- `start.ps1` used undefined `$ProjectRoot` (always exited); now uses `$RepoRoot` + backend readiness poll before opening the browser.
- `run_server.py` called `uvicorn.run` without importing uvicorn; now honors `PORT` too.
- pytest collection errors: `timeout` marker declared in `pytest.ini`.
- `web_sota/backend/server.py` removed (wildcard CORS + forbidden port 8000); logs moved to the bridge.
- Root `tests/` suite green again: megatest mock-app fix, Windows-relative nonexistent paths, validator binary/line-ending detection, link-parser nanosecond timing.
- Removed tracked junk: `coverage.xml`, root `Cargo.toml`/`Cargo.lock`/`extension.toml`/`Makefile`, `src/lib.rs`, placeholder icons, `.bak` dross.
- README now references existing just recipes.

### Changed
- Tool docstrings follow the SOTA docstring protocol: `Annotated + Field` parameter docs (no `Args:`), `## Return Format`, `## Examples` on all registered tools.
- `ai.py` chat router calls the local LLM for real (was a routing-hint stub); `POST /api/chat` accepts `{query, context?}`.
- **Industrial Startup Script**: Root `start.ps1` with `-Headless`, `-BackendOnly`, and `-NoBrowser` support.
- **Improved Port Handling**: Automatic TCP squatter termination and health-check polling.
- Plugin ecosystem integration tools (4 new tools)
- Display fix tools for invisible text and theme issues (2 new tools)
- `discover_plugins()` - Discover available plugins from official Notepad++ Plugin List
- `install_plugin()` - Automated plugin installation via Plugin Admin
- `list_installed_plugins()` - List currently installed plugins
- `execute_plugin_command()` - Execute commands from installed plugins
- `fix_invisible_text()` - Comprehensive fix for invisible text issue
- `fix_display_issue()` - Fix Notepad++ display problems
- PLUGIN_ECOSYSTEM.md documentation (300+ lines)
- HTTP request support via requests library

### Changed
- Total tool count increased from 20 to 26 tools (+30%)
- Server implementation expanded to 2,424 lines (+21%)
- Enhanced Windows API integration for plugin management
- Added requests>=2.31.0 dependency for GitHub API access

### Fixed
- Display issues with invisible text (white on white)
- Theme configuration problems
- Plugin discovery and installation workflows

## [1.1.0] - 2025-09-21

### Added
- GitHub Actions CI/CD workflows
- Automated testing pipeline with coverage reporting
- Automated release workflow
- MCPB (MCP Bundle) support
- Comprehensive development tooling

### Changed
- Migrated from DXT to MCPB
- Updated Python version requirement to >=3.9
- Enhanced build configuration
- Improved development scripts

### Fixed
- Build configuration inconsistencies
- Missing CI/CD automation
- Development workflow improvements

## [0.1.0] - 2025-01-15

### Added
- Initial release
- Notepad++ MCP server implementation
- Basic file operations (open, save, new, insert text)
- Search functionality
- Tab management
- Session management
- Linting tools integration
- Development helper script

### Features
- Windows-specific Notepad++ automation
- FastMCP 2.12 compliance
- Comprehensive tool set for file manipulation
- Type checking and code quality tools
- Pre-commit hooks configuration
