"""ComparePlus menu labels match the whole item, not a shorter neighbor."""

from notepadpp_mcp.compare_menu import COMMANDS, find_command_id, normalize_menu_label


def test_compare_does_not_match_compare_selections():
    items = [
        ("Compare Selections\tCtrl+Alt+S", 10),
        ("&Compare\tCtrl+Alt+C", 11),
        ("Compare Options (ignore, etc.)...", 12),
    ]
    assert find_command_id(items, COMMANDS["compare"]) == 11
    assert normalize_menu_label("Next &Diff Block\tF7") == "Next Diff Block"
