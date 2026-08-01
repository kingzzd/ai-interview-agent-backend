from importlib import import_module
from types import ModuleType

import pytest


def load_react_agent() -> ModuleType:
    """动态导入 ReAct Agent，让模块缺失表现为测试失败。"""
    try:
        return import_module("app.agents.react_agent")
    except ModuleNotFoundError:
        pytest.fail("尚未创建 app.agents.react_agent 模块")


def test_react_agent_should_execute_three_tools() -> None:
    """Agent 应该依次完成简历解析、岗位匹配和专项出题。"""
    react_agent = load_react_agent()

    result = react_agent.run_interview_react_agent(
        resume_text="熟悉 Python、FastAPI，开发过 AI-Interview 项目",
        job_description="招聘 AI Agent 实习生，要求掌握 RAG 和 Agent 工作流",
    )

    assert result.success is True
    assert len(result.steps) == 3

    tool_names = [
        step.action["tool_name"]
        for step in result.steps
    ]

    assert tool_names == [
        "parse_resume",
        "match_job",
        "generate_question",
    ]

    assert result.final_result is not None
    assert result.final_result["skill"] == "RAG"
    assert result.error is None


def test_react_agent_should_record_observations() -> None:
    """每一轮都应该保存工具执行产生的 Observation。"""
    react_agent = load_react_agent()

    result = react_agent.run_interview_react_agent(
        resume_text="掌握 Python 和 FastAPI",
        job_description="要求掌握 RAG 和 Agent 工作流",
    )

    for step in result.steps:
        assert step.observation["success"] is True
        assert step.observation["result"] is not None


def test_react_agent_should_reject_empty_resume() -> None:
    """简历为空时应该直接返回明确错误。"""
    react_agent = load_react_agent()

    result = react_agent.run_interview_react_agent(
        resume_text="",
        job_description="招聘 AI Agent 实习生",
    )

    assert result.success is False
    assert result.steps == []
    assert result.final_result is None
    assert result.error == "简历文本不能为空"


def test_react_agent_should_stop_at_max_steps() -> None:
    """最大步数不足时应该终止循环并返回错误。"""
    react_agent = load_react_agent()

    result = react_agent.run_interview_react_agent(
        resume_text="掌握 Python 和 FastAPI",
        job_description="要求掌握 RAG 和 Agent 工作流",
        max_steps=2,
    )

    assert result.success is False
    assert len(result.steps) == 2
    assert result.final_result is None
    assert result.error == "达到最大执行步数 2，任务尚未完成"