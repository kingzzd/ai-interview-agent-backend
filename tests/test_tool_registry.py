import pytest

from app.agents.tool_registry import get_tool, list_tools
from app.agents.tool_schema import ToolRegistryError


def test_list_tools_should_return_default_tools() -> None:
    """默认工具应该能被列出来。"""
    tools = list_tools()
    tool_names = {tool["name"] for tool in tools}

    assert "parse_resume" in tool_names
    assert "match_job" in tool_names
    assert "generate_question" in tool_names


def test_get_tool_should_return_tool_definition() -> None:
    """根据工具名应该能拿到工具定义。"""
    tool = get_tool("generate_question")

    assert tool.name == "generate_question"
    assert "面试题" in tool.description


def test_get_unknown_tool_should_raise_error() -> None:
    """查询不存在的工具时，应该抛出清晰错误。"""
    with pytest.raises(ToolRegistryError):
        get_tool("unknown_tool")