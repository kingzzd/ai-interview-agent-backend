from importlib import import_module
from typing import Any

import pytest


def get_scoring_module() -> Any:
    """动态导入回答评分工作流。"""
    return import_module(
        "app.graphs.answer_scoring_workflow"
    )


def build_question() -> dict[str, Any]:
    """生成字段完整的测试面试题。"""
    return {
        "question": "如何设计 FastAPI 流式接口？",
        "question_type": "项目题",
        "skill": "FastAPI",
        "difficulty": "medium",
        "reference_answer": (
            "可以使用 StreamingResponse 或 SSE。"
        ),
        "scoring_points": [
            "说明 StreamingResponse",
            "说明 SSE",
        ],
    }


def test_valid_answer_should_return_structured_score() -> None:
    """有效回答应该得到结构化评分。"""
    module = get_scoring_module()
    call_count = 0

    def fake_scorer(
        question: dict[str, Any],
        answer: str,
    ) -> Any:
        nonlocal call_count
        call_count += 1

        return module.AnswerScoreResponse(
            score=85,
            strengths=["能够说明流式响应"],
            weaknesses=["没有说明 SSE"],
            suggestions=["补充 SSE 实现方式"],
        )

    graph = module.build_answer_scoring_workflow(
        fake_scorer
    )

    result = graph.invoke(
        {
            "question": build_question(),
            "answer": "  我会使用 StreamingResponse  ",
            "trace": [],
        }
    )

    assert call_count == 1
    assert result["score_result"]["score"] == 85
    assert result["score_status"] == "success"
    assert result["status"] == "answer_scored"
    assert result["trace"] == [
        "validate_answer",
        "score_answer",
    ]


def test_empty_answer_should_not_call_scorer() -> None:
    """空回答不应该调用评分器。"""
    module = get_scoring_module()
    call_count = 0

    def fake_scorer(
        question: dict[str, Any],
        answer: str,
    ) -> Any:
        nonlocal call_count
        call_count += 1
        return module.AnswerScoreResponse(score=80)

    graph = module.build_answer_scoring_workflow(
        fake_scorer
    )

    with pytest.raises(
        module.AnswerScoringWorkflowError,
        match="候选人回答不能为空",
    ):
        graph.invoke(
            {
                "question": build_question(),
                "answer": "   ",
                "trace": [],
            }
        )

    assert call_count == 0


def test_missing_question_field_should_raise_error() -> None:
    """题目缺少必要字段时应该报错。"""
    module = get_scoring_module()

    graph = module.build_answer_scoring_workflow(
        lambda question, answer: (
            module.AnswerScoreResponse(score=80)
        )
    )

    question = build_question()
    question.pop("reference_answer")

    with pytest.raises(
        module.AnswerScoringWorkflowError,
        match="reference_answer",
    ):
        graph.invoke(
            {
                "question": question,
                "answer": "这是我的回答",
                "trace": [],
            }
        )


def test_scoring_points_should_be_list() -> None:
    """评分点必须是列表。"""
    module = get_scoring_module()

    graph = module.build_answer_scoring_workflow(
        lambda question, answer: (
            module.AnswerScoreResponse(score=80)
        )
    )

    question = build_question()
    question["scoring_points"] = "评分点"

    with pytest.raises(
        module.AnswerScoringWorkflowError,
        match="评分点必须是列表",
    ):
        graph.invoke(
            {
                "question": question,
                "answer": "这是我的回答",
                "trace": [],
            }
        )


def test_temporary_error_should_retry_and_recover() -> None:
    """前两次临时失败，第三次应该恢复。"""
    module = get_scoring_module()
    call_count = 0

    def flaky_scorer(
        question: dict[str, Any],
        answer: str,
    ) -> Any:
        nonlocal call_count
        call_count += 1

        if call_count < 3:
            raise module.TemporaryScoringError(
                f"第 {call_count} 次评分暂时失败"
            )

        return module.AnswerScoreResponse(
            score=78,
            strengths=["回答包含核心概念"],
            weaknesses=["细节不完整"],
            suggestions=["补充具体实现"],
        )

    graph = module.build_answer_scoring_workflow(
        flaky_scorer
    )

    result = graph.invoke(
        {
            "question": build_question(),
            "answer": "我会使用流式响应。",
            "trace": [],
        }
    )

    assert call_count == 3
    assert result["score_status"] == "success"
    assert result["score_result"]["score"] == 78
    assert result["error_message"] == ""


def test_retry_exhausted_should_use_fallback_score() -> None:
    """重试耗尽后应该返回降级评分状态。"""
    module = get_scoring_module()
    call_count = 0

    def unavailable_scorer(
        question: dict[str, Any],
        answer: str,
    ) -> Any:
        nonlocal call_count
        call_count += 1

        raise module.TemporaryScoringError(
            f"第 {call_count} 次评分暂时失败"
        )

    graph = module.build_answer_scoring_workflow(
        unavailable_scorer
    )

    result = graph.invoke(
        {
            "question": build_question(),
            "answer": "我会使用流式响应。",
            "trace": [],
        }
    )

    assert call_count == 3
    assert result["score_status"] == "failed"
    assert result["status"] == "fallback"
    assert result["score_result"]["score"] is None
    assert result["score_result"]["source"] == "fallback"
    assert result["error_message"] == (
        "第 3 次评分暂时失败"
    )
    assert result["trace"] == [
        "validate_answer",
        "score_answer_failed",
        "fallback_score",
    ]


def test_config_error_should_not_retry() -> None:
    """配置错误不应该重试或降级。"""
    module = get_scoring_module()
    call_count = 0

    def config_error_scorer(
        question: dict[str, Any],
        answer: str,
    ) -> Any:
        nonlocal call_count
        call_count += 1

        raise module.AppError(
            code=5004,
            message="缺少 LLM_API_KEY",
        )

    graph = module.build_answer_scoring_workflow(
        config_error_scorer
    )

    with pytest.raises(
        module.AppError,
        match="缺少 LLM_API_KEY",
    ):
        graph.invoke(
            {
                "question": build_question(),
                "answer": "这是我的回答",
                "trace": [],
            }
        )

    assert call_count == 1