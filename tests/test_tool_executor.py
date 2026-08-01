from app.agents.function_calling import ToolCall
from app.agents.tool_executor import execute_tool_call


def test_execute_tool_call_should_return_success_result() -> None:
    """合法工具调用应该执行成功。"""
    tool_call = ToolCall(
        tool_name="generate_question",
        arguments={
            "skill": "RAG",
            "difficulty": "medium",
        },
    )

    result = execute_tool_call(tool_call)

    assert result.tool_name == "generate_question"
    assert result.success is True
    assert result.error is None
    assert result.result is not None
    assert result.result["skill"] == "RAG"
    assert result.result["difficulty"] == "medium"


def test_execute_tool_call_should_return_error_for_unknown_tool() -> None:
    """未知工具应该返回失败结果。"""
    tool_call = ToolCall(
        tool_name="unknown_tool",
        arguments={},
    )

    result = execute_tool_call(tool_call)

    assert result.tool_name == "unknown_tool"
    assert result.success is False
    assert result.result is None
    assert result.error is not None
    assert "工具未注册" in result.error


def test_execute_tool_call_should_return_error_when_handler_fails() -> None:
    """工具内部报错时，执行器应该返回失败结果。"""
    tool_call = ToolCall(
        tool_name="generate_question",
        arguments={
            "skill": "",
        },
    )

    result = execute_tool_call(tool_call)

    assert result.tool_name == "generate_question"
    assert result.success is False
    assert result.result is None
    assert result.error is not None
    assert "技能名称不能为空" in result.error