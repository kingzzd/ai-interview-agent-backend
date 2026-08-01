from importlib import import_module
from typing import Any

import pytest


def get_workflow_module() -> Any:
    """动态导入真实面试路由模块。"""
    return import_module(
        "app.graphs.interview_routing_workflow"
    )


def test_high_score_should_generate_standard_question() -> None:
    """高匹配分数应该生成综合题。"""
    module = get_workflow_module()

    result = module.run_interview_routing_workflow(
        resume_text="熟悉 Python 和 FastAPI",
        job_description="招聘 AI Agent 实习生",
    )

    assert result["match_result"]["score"] == 80
    assert result["match_status"] == "success"
    assert result["question_type"] == "standard"
    assert result["trace"] == [
        "validate_resume",
        "prepare_interview",
        "match_job",
        "standard_question",
    ]


def test_low_score_should_generate_targeted_question(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """低匹配分数应该生成短板专项题。"""
    module = get_workflow_module()

    def fake_match_job_tool(
        resume_summary: str,
        job_description: str,
    ) -> dict[str, Any]:
        return {
            "score": 60,
            "strengths": ["具备 Python 基础"],
            "weaknesses": ["缺少 RAG 项目经验"],
        }

    monkeypatch.setattr(
        module,
        "match_job_tool",
        fake_match_job_tool,
    )

    result = module.run_interview_routing_workflow(
        resume_text="熟悉 Python",
        job_description="要求掌握 RAG 和 Agent",
    )

    assert result["match_status"] == "success"
    assert result["question_type"] == "targeted"
    assert result["question_result"]["skill"] == "RAG"
    assert result["trace"] == [
        "validate_resume",
        "prepare_interview",
        "match_job",
        "targeted_question",
    ]


def test_empty_job_description_should_not_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """岗位描述为空时，不应该调用匹配工具。"""
    module = get_workflow_module()
    call_count = 0

    def fake_match_job_tool(
        resume_summary: str,
        job_description: str,
    ) -> dict[str, Any]:
        nonlocal call_count
        call_count += 1
        return {"score": 80}

    monkeypatch.setattr(
        module,
        "match_job_tool",
        fake_match_job_tool,
    )

    with pytest.raises(
        module.InterviewWorkflowError,
        match="岗位描述不能为空",
    ):
        module.run_interview_routing_workflow(
            resume_text="熟悉 Python",
            job_description="",
        )

    assert call_count == 0


def test_temporary_error_should_retry_and_recover(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """前两次临时失败后，第三次应该恢复。"""
    module = get_workflow_module()
    call_count = 0

    def flaky_match_job_tool(
        resume_summary: str,
        job_description: str,
    ) -> dict[str, Any]:
        nonlocal call_count
        call_count += 1

        if call_count < 3:
            raise module.TemporaryJobMatchError(
                f"第 {call_count} 次匹配暂时失败"
            )

        return {
            "score": 60,
            "strengths": ["具备 Python 基础"],
            "weaknesses": ["缺少 RAG 项目经验"],
        }

    monkeypatch.setattr(
        module,
        "match_job_tool",
        flaky_match_job_tool,
    )

    result = module.run_interview_routing_workflow(
        resume_text="熟悉 Python",
        job_description="要求掌握 RAG",
    )

    assert call_count == 3
    assert result["match_status"] == "success"
    assert result["question_type"] == "targeted"
    assert result["error_message"] == ""


def test_retry_exhausted_should_use_fallback_question(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """重试三次仍失败时，应该生成降级题目。"""
    module = get_workflow_module()
    call_count = 0

    def unavailable_match_job_tool(
        resume_summary: str,
        job_description: str,
    ) -> dict[str, Any]:
        nonlocal call_count
        call_count += 1

        raise module.TemporaryJobMatchError(
            f"第 {call_count} 次匹配暂时失败"
        )

    monkeypatch.setattr(
        module,
        "match_job_tool",
        unavailable_match_job_tool,
    )

    result = module.run_interview_routing_workflow(
        resume_text="熟悉 Python",
        job_description="要求掌握 RAG",
    )

    assert call_count == 3
    assert result["match_status"] == "failed"
    assert result["question_type"] == "fallback"
    assert result["status"] == "fallback"
    assert result["error_message"] == "第 3 次匹配暂时失败"
    assert result["trace"] == [
        "validate_resume",
        "prepare_interview",
        "match_job_failed",
        "fallback_question",
    ]