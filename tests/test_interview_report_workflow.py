from typing import Any

import pytest

from app.graphs import interview_report_workflow as workflow


InterviewReportWorkflowError = (
    workflow.InterviewReportWorkflowError
)
aggregate_answer_results = workflow.aggregate_answer_results


def run_report(
    candidate_name: str,
    match_result: dict[str, Any],
    answer_results: list[dict[str, Any]],
) -> dict[str, Any]:
    """调用面试报告工作流。"""
    runner = getattr(
        workflow,
        "run_interview_report_workflow",
        None,
    )

    assert callable(runner), (
        "run_interview_report_workflow 尚未实现"
    )

    return runner(
        candidate_name=candidate_name,
        match_result=match_result,
        answer_results=answer_results,
    )


def build_sample_results() -> list[dict[str, Any]]:
    """构造通用评分测试数据。"""
    return [
        {
            "score": 100,
            "strengths": ["理解 RAG 检索"],
            "weaknesses": [],
            "suggestions": ["补充 Embedding 细节"],
        },
        {
            "score": 80,
            "strengths": ["理解 FastAPI"],
            "weaknesses": ["流式输出说明不完整"],
            "suggestions": ["练习 StreamingResponse"],
        },
        {
            "score": None,
            "strengths": [],
            "weaknesses": ["评分服务暂时不可用"],
            "suggestions": ["稍后重新评分"],
        },
    ]


def test_valid_scores_should_be_aggregated() -> None:
    """有效评分参与统计，None 不参与平均分。"""
    result = aggregate_answer_results(
        build_sample_results()
    )

    assert result["total_answers"] == 3
    assert result["scored_answers"] == 2
    assert result["fallback_answers"] == 1
    assert result["overall_score"] == 90.0
    assert result["highest_score"] == 100.0
    assert result["lowest_score"] == 80.0


def test_all_fallback_results_should_return_none_score() -> None:
    """全部评分降级时，总分应该为 None。"""
    answer_results = [
        {
            "score": None,
            "strengths": [],
            "weaknesses": ["评分服务不可用"],
            "suggestions": ["稍后重新评分"],
        },
        {
            "score": None,
            "strengths": [],
            "weaknesses": ["评分服务不可用"],
            "suggestions": ["稍后重新评分"],
        },
    ]

    result = aggregate_answer_results(answer_results)

    assert result["total_answers"] == 2
    assert result["scored_answers"] == 0
    assert result["fallback_answers"] == 2
    assert result["overall_score"] is None
    assert result["highest_score"] is None
    assert result["lowest_score"] is None


def test_duplicate_texts_should_be_removed() -> None:
    """重复文字应该按照原顺序去重。"""
    answer_results = [
        {
            "score": 90,
            "strengths": ["理解 RAG", "理解 FastAPI"],
            "weaknesses": ["缺少项目细节"],
            "suggestions": ["补充代码示例"],
        },
        {
            "score": 80,
            "strengths": ["理解 RAG"],
            "weaknesses": ["缺少项目细节"],
            "suggestions": ["补充代码示例"],
        },
    ]

    result = aggregate_answer_results(answer_results)

    assert result["strengths"] == [
        "理解 RAG",
        "理解 FastAPI",
    ]
    assert result["weaknesses"] == ["缺少项目细节"]
    assert result["suggestions"] == ["补充代码示例"]


def test_fallback_messages_should_be_system_warnings() -> None:
    """降级信息不能被当成候选人的能力问题。"""
    result = aggregate_answer_results(
        build_sample_results()
    )

    assert result["weaknesses"] == [
        "流式输出说明不完整",
    ]
    assert result["suggestions"] == [
        "补充 Embedding 细节",
        "练习 StreamingResponse",
    ]
    assert result["system_warnings"] == [
        "评分服务暂时不可用",
        "稍后重新评分",
    ]


def test_invalid_score_should_raise_error() -> None:
    """超过有效范围的分数应该被拒绝。"""
    answer_results = [
        {
            "score": 120,
            "strengths": [],
            "weaknesses": [],
            "suggestions": [],
        }
    ]

    with pytest.raises(
        InterviewReportWorkflowError,
        match="score 必须在 0 到 100 之间",
    ):
        aggregate_answer_results(answer_results)


def test_empty_results_should_raise_error() -> None:
    """没有评分结果时不能生成统计数据。"""
    with pytest.raises(
        InterviewReportWorkflowError,
        match="至少需要一条回答评分结果",
    ):
        aggregate_answer_results([])


def test_workflow_should_generate_markdown_report() -> None:
    """工作流应该生成完整的 Markdown 报告。"""
    result = run_report(
        candidate_name="张三",
        match_result={
            "score": 85,
            "strengths": ["具备 Python 基础"],
            "weaknesses": ["RAG 经验不足"],
        },
        answer_results=build_sample_results(),
    )

    assert result["status"] == "report_generated"
    assert result["statistics"]["overall_score"] == 90.0
    assert "# 张三的模拟面试报告" in result["report_markdown"]
    assert "岗位匹配分数：85" in result["report_markdown"]
    assert "有效评分数：2" in result["report_markdown"]
    assert "降级结果数：1" in result["report_markdown"]
    assert result["trace"] == [
        "validate_report_input",
        "aggregate_results",
        "build_report",
    ]


def test_workflow_should_handle_all_fallback_results() -> None:
    """所有评分降级时仍应生成报告。"""
    result = run_report(
        candidate_name="李四",
        match_result={"score": 70},
        answer_results=[
            {
                "score": None,
                "strengths": [],
                "weaknesses": ["评分服务不可用"],
                "suggestions": ["稍后重新评分"],
            }
        ],
    )

    assert result["statistics"]["overall_score"] is None
    assert "平均分：暂无有效评分" in result["report_markdown"]
    assert result["status"] == "report_generated"


def test_empty_candidate_name_should_raise_error() -> None:
    """候选人姓名为空时应该主动报错。"""
    with pytest.raises(
        InterviewReportWorkflowError,
        match="候选人姓名不能为空",
    ):
        run_report(
            candidate_name="   ",
            match_result={"score": 80},
            answer_results=build_sample_results(),
        )