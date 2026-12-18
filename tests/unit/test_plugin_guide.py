"""The Help manifest, the docs file, and the README describe the same plugins."""

from pathlib import Path

from notepadpp_mcp.docs_manifest import get_help_manifest

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = (
    "Markdown Features",
    "DSpellCheck",
    "XML Tools",
    "Explorer",
    "HEX-Editor",
    "ComparePlus",
    "TomlLint",
    "NppLspClient",
    "rust-analyzer",
    "rustnpp",
)


def test_plugin_guide_lists_the_installed_set():
    manifest = get_help_manifest()
    assert manifest["version"] == 3
    names = {row["name"] for row in manifest["plugin_guide"]}
    for name in REQUIRED:
        assert name in names
    body = next(sec["body_md"] for sec in manifest["sections"] if sec["id"] == "installed_plugins")
    assert "Ctrl+Shift+M" in body
    assert "Folder as Workspace" in body


def test_readme_and_docs_name_the_same_plugins():
    guide = (ROOT / "docs" / "PLUGINS.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in REQUIRED:
        assert name in guide
        assert name in readme
    assert "docs/PLUGINS.md" in readme
