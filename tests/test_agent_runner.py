from importlib import import_module
from types import ModuleType

import pytest


def load_agent_runner() -> ModuleType:
    """动态导入 AgentRunner 模块，让模块缺失表现为测试失败。"""
    try:
        return import_module("app.agents.agent_runner")
    except ModuleNotFoundError:
        pytest.fail("尚未创建 app.agents.agent_runner 模块")


def test_agent_runner_should_record_success_steps() -> None:
    """成功运行时应该记录输入、规划和执行三个步骤。"""
    agent_runner = load_agent_runner()

    result = agent_runner.run_agent_with_trace(
        "请生成一道 RAG 面试题"
    )

    assert result.success is True
    assert [
        step.step_name
        for step in result.steps
    ] == [
        "input",
        "planning",
        "execution",
    ]
    assert result.final_result is not None
    assert result.final_result["skill"] == "RAG"
    assert result.error is None


def test_agent_runner_should_record_tool_call() -> None:
    """规划步骤应该保存 Planner 生成的 ToolCall。"""
    agent_runner = load_agent_runner()

    result = agent_runner.run_agent_with_trace(
        "请生成一道 Agent 工具调用题"
    )

    planning_step = result.steps[1]

    assert planning_step.step_name == "planning"
    assert planning_step.tool_call is not None
    assert planning_step.tool_call["tool_name"] == "generate_question"
    assert planning_step.tool_call["arguments"]["skill"] == "Agent"


def test_agent_runner_should_record_execution_result() -> None:
    """执行步骤应该保存 Executor 返回的执行结果。"""
    agent_runner = load_agent_runner()

    result = agent_runner.run_agent_with_trace(
        "请考察 FastAPI 路由拆分"
    )

    execution_step = result.steps[2]

    assert execution_step.step_name == "execution"
    assert execution_step.tool_result is not None
    assert execution_step.tool_result["success"] is True
    assert execution_step.tool_result["result"]["skill"] == "FastAPI"


def test_agent_runner_should_record_planning_error() -> None:
    """Planner 无法理解输入时，应该保留输入轨迹和错误信息。"""
    agent_runner = load_agent_runner()

    result = agent_runner.run_agent_with_trace("随便聊聊")

    assert result.success is False
    assert [
        step.step_name
        for step in result.steps
    ] == ["input"]
    assert result.final_result is None
    assert result.error == "暂时无法从输入中识别技能方向：随便聊聊"