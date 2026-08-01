from importlib import import_module
from types import ModuleType

import pytest


def load_simple_workflow() -> ModuleType:
    """动态导入工作流，让模块缺失表现为测试失败。"""
    try:
        return import_module(
            "app.graphs.simple_workflow"
        )
    except ModuleNotFoundError:
        pytest.fail(
            "尚未创建 app.graphs.simple_workflow 模块"
        )


def test_workflow_should_normalize_resume() -> None:
    """工作流应该清理简历两端的空白。"""
    workflow = load_simple_workflow()

    result = workflow.run_simple_workflow(
        "  熟悉 Python 和 FastAPI  "
    )

    assert result["normalized_resume_text"] == (
        "熟悉 Python 和 FastAPI"
    )
    assert result["status"] == "ready"
    assert "候选人简历已读取" in result["resume_summary"]


def test_workflow_should_accumulate_trace() -> None:
    """两个节点的执行轨迹都应该被保留。"""
    workflow = load_simple_workflow()

    result = workflow.run_simple_workflow(
        "熟悉 RAG 和 Agent"
    )

    assert result["trace"] == [
        "validate_resume",
        "prepare_interview",
    ]


def test_workflow_should_reject_empty_resume() -> None:
    """空简历应该触发明确的工作流错误。"""
    workflow = load_simple_workflow()

    with pytest.raises(
        workflow.InterviewWorkflowError,
        match="简历文本不能为空",
    ):
        workflow.run_simple_workflow("   ")