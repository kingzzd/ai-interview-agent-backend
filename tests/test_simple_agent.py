import pytest

from app.agents.simple_agent import (
    SimpleAgentError,
    infer_skill_from_message,
    plan_tool_call,
    run_simple_agent,
)


def test_infer_skill_should_detect_rag() -> None:
    """包含 RAG 的输入应该识别为 RAG 技能。"""
    skill = infer_skill_from_message("请生成一道 RAG 面试题")

    assert skill == "RAG"


def test_infer_skill_should_detect_agent() -> None:
    """包含 Agent 或工具调用的输入应该识别为 Agent 技能。"""
    skill = infer_skill_from_message("帮我出一道 Agent 工具调用题")

    assert skill == "Agent"


def test_infer_skill_should_detect_fastapi() -> None:
    """包含 FastAPI 或路由的输入应该识别为 FastAPI 技能。"""
    skill = infer_skill_from_message("请考察 FastAPI 路由拆分")

    assert skill == "FastAPI"


def test_infer_skill_should_reject_unknown_message() -> None:
    """无法识别技能方向时，应该抛出明确错误。"""
    with pytest.raises(SimpleAgentError):
        infer_skill_from_message("随便聊聊")


def test_plan_tool_call_should_create_generate_question_call() -> None:
    """Planner 应该把用户输入转换成 generate_question 工具调用。"""
    tool_call = plan_tool_call("请生成一道 RAG 面试题")

    assert tool_call.tool_name == "generate_question"
    assert tool_call.arguments == {
        "skill": "RAG",
        "difficulty": "medium",
    }


def test_run_simple_agent_should_execute_tool() -> None:
    """Simple Agent 应该完成规划并执行工具。"""
    result = run_simple_agent("请生成一道 RAG 面试题")

    assert result.tool_name == "generate_question"
    assert result.success is True
    assert result.result is not None
    assert result.result["skill"] == "RAG"
    assert result.error is None


def test_run_simple_agent_should_return_error_for_unknown_message() -> None:
    """Simple Agent 无法识别输入时，应该返回失败结果。"""
    result = run_simple_agent("随便聊聊")

    assert result.tool_name == "unknown"
    assert result.success is False
    assert result.result is None
    assert result.error == "暂时无法从输入中识别技能方向：随便聊聊"