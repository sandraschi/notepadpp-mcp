"""Buffer search honors regex and reports a 1-based line for each hit."""

from __future__ import annotations

import re

import pytest

from notepadpp_mcp.docs_manifest import get_help_manifest
from notepadpp_mcp.tools.text_operations import locate_matches


def test_literal_find_is_escaped_and_reports_the_line():
    text = "a+b\nsee a+b again\n"
    located = locate_matches(text, "a+b", regex=False, case_sensitive=True)
    assert located["count"] == 2
    assert located["matches"][0]["line"] == 1
    assert located["matches"][1]["line"] == 2


def test_regex_find_does_not_treat_plus_as_literal():
    text = "ab\naab\n"
    located = locate_matches(text, "a+b", regex=True, case_sensitive=True)
    assert located["count"] == 2
    assert [hit["text"] for hit in located["matches"]] == ["ab", "aab"]


def test_invalid_regex_raises():
    with pytest.raises(re.error):
        locate_matches("abc", "(", regex=True, case_sensitive=True)


def test_help_manifest_lists_the_current_operations():
    body = get_help_manifest()["sections"][0]["body_md"]
    assert "save_as" in body
    assert "markdown_lsp" in body
    assert "compare_ops" in body
    assert "typescript" in body
    paths = [row["path"] for row in get_help_manifest()["rest_endpoints"]]
    assert "/api/plugins/markdown-lsp" in paths
