"""Marksman client config is valid TOML and names the three language keys."""

from __future__ import annotations

import tomllib
from pathlib import Path

from notepadpp_mcp.markdown_lsp import config_text


def test_marksman_config_parses_and_points_at_the_exe():
    exe = Path(r"C:\Tools\marksman.exe")
    data = tomllib.loads(config_text(exe))
    servers = data["lspservers"]
    assert set(servers) == {
        "Markdown (preinstalled)",
        "markdown (preinstalled)",
        "markdown",
    }
    for section in servers.values():
        assert section["executable"] == str(exe)
        assert section["args"] == "server"
        assert section["mode"] == "io"
        assert section["auto_start_server"] is True
