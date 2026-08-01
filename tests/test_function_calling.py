import pytest

from app.agents.function_calling import (
    FunctionCallingError,
    parse_and_validate_tool_call,
    parse_tool_call,
)


def test_parse_tool_call_should_return_tool_call() -> None:
    """合法 JSON 应该能被解析成 ToolCall。"""
    raw_text = (
        '{"tool_name":"generate_question",'
        '"arguments":{"skill":"RAG","difficulty":"medium"}}'
    )

    tool_call = parse_tool_call(raw_text)

    assert tool_call.tool_name == "generate_question"
    assert tool_call.arguments["skill"] == "RAG"
    assert tool_call.arguments["difficulty"] == "medium"


def test_parse_tool_call_should_reject_invalid_json() -> None:
    """非法 JSON 应该抛出清晰错误。"""
    raw_text = '{"tool_name":"generate_question","arguments":'

    with pytest.raises(FunctionCallingError):
        parse_tool_call(raw_text)


def test_parse_and_validate_tool_call_should_reject_unknown_tool() -> None:
    """没有注册过的工具不能通过校验。"""
    raw_text = '{"tool_name":"unknown_tool","arguments":{}}'

    with pytest.raises(FunctionCallingError):
        parse_and_validate_tool_call(raw_text)


def test_parse_tool_call_should_reject_empty_text() -> None:
    """空字符串不是合法工具调用。"""
    with pytest.raises(FunctionCallingError):
        parse_tool_call("")