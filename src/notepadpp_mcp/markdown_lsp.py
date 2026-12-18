"""Marksman language server for Notepad++ via NppLspClient."""

from __future__ import annotations

import os
from pathlib import Path

MARKSMAN_VERSION = "2026-02-08"
NPP_LSP_CLIENT_VERSION = "0.0.40"


def marksman_exe() -> Path:
    override = os.environ.get("NOTEPADPP_MARKSMAN_EXE", "").strip()
    if override:
        return Path(override)
    local = os.environ.get("LOCALAPPDATA", "")
    return Path(local) / "Marksman" / "marksman.exe"


def npp_plugins_root() -> Path:
    appdata = os.environ.get("APPDATA", "")
    return Path(appdata) / "Notepad++" / "plugins"


def lsp_client_dll() -> Path:
    return npp_plugins_root() / "NppLspClient" / "NppLspClient.dll"


def lsp_config_file() -> Path:
    return npp_plugins_root() / "Config" / "NppLspClient" / "NppLspClient.toml"


def config_text(exe: Path) -> str:
    """TOML NppLspClient reads. Three keys cover the preinstalled UDL and a plain markdown id."""
    exe_s = str(exe)
    block = f"mode = \"io\"\nexecutable = '{exe_s}'\nargs = 'server'\nauto_start_server = true\n"
    return (
        f"# Marksman {MARKSMAN_VERSION} via NppLspClient {NPP_LSP_CLIENT_VERSION}.\n"
        "# Restart Notepad++ after a change.\n"
        "# Folder as Workspace is what makes links across files work.\n"
        "\n"
        '[lspservers."Markdown (preinstalled)"]\n'
        f"{block}\n"
        '[lspservers."markdown (preinstalled)"]\n'
        f"{block}\n"
        "[lspservers.markdown]\n"
        f"{block}"
    )


def markdown_lsp_status() -> dict[str, object]:
    exe = marksman_exe()
    dll = lsp_client_dll()
    cfg = lsp_config_file()
    return {
        "marksman_exe": str(exe),
        "marksman_present": exe.is_file(),
        "marksman_version": MARKSMAN_VERSION if exe.is_file() else "",
        "lsp_client_dll": str(dll),
        "lsp_client_present": dll.is_file(),
        "lsp_client_version": NPP_LSP_CLIENT_VERSION if dll.is_file() else "",
        "config_file": str(cfg),
        "config_present": cfg.is_file(),
        "restart_notepadpp": True,
    }


def ensure_markdown_lsp_config() -> dict[str, object]:
    """Write the client config when Marksman is installed and the file is absent."""
    status = markdown_lsp_status()
    if not status["marksman_present"]:
        status["wrote_config"] = False
        status["error"] = "marksman_missing"
        return status
    if status["config_present"]:
        status["wrote_config"] = False
        return status
    cfg = Path(str(status["config_file"]))
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(config_text(Path(str(status["marksman_exe"]))), encoding="utf-8", newline="\n")
    status["config_present"] = True
    status["wrote_config"] = True
    return status
