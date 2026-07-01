from getmcpauth import check_batch, is_authorized, required_scope_for_call


def test_required_scope_for_tools_call():
    body = {"method": "tools/call", "params": {"name": "search_tickets", "arguments": {}}}
    assert required_scope_for_call(body) == "tool:search_tickets"


def test_non_tools_call_requires_no_scope():
    assert required_scope_for_call({"method": "tools/list"}) is None
    assert required_scope_for_call({"method": "initialize"}) is None


def test_missing_tool_name_requires_no_scope():
    assert required_scope_for_call({"method": "tools/call", "params": {}}) is None


def test_is_authorized_with_exact_scope():
    assert is_authorized("tool:search_tickets", ["tool:search_tickets"]) is True
    assert is_authorized("tool:delete_customer", ["tool:search_tickets"]) is False


def test_is_authorized_with_wildcard():
    assert is_authorized("tool:anything", ["tool:*"]) is True


def test_check_batch_reports_missing_scopes():
    bodies = [
        {"method": "tools/call", "params": {"name": "search_tickets"}},
        {"method": "tools/call", "params": {"name": "delete_customer"}},
        {"method": "tools/list"},
    ]
    missing = check_batch(bodies, ["tool:search_tickets"])
    assert missing == ["tool:delete_customer"]


def test_check_batch_all_authorized():
    bodies = [{"method": "tools/call", "params": {"name": "search_tickets"}}]
    assert check_batch(bodies, ["tool:*"]) == []
