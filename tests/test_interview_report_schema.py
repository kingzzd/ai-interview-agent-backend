from importlib import import_module
from importlib.util import find_spec
from types import ModuleType
from typing import Any

import pytest
from pydantic import ValidationError


def load_schema_module() -> ModuleType:
    """动态加载待实现的报告 Schema 模块。"""
    module_name = "app.schemas.interview_report"
    module_spec = find_spec(module_name)

    assert module_spec is not None, (
        "app.schemas.interview_report 尚未实现"
    )

    return import_module(module_name)


def get_schema_class(class_name: str) -> Any:
    """获取并检查指定的 Pydantic 模型。"""
    module = load_schema_module()
    schema_class = getattr(module, class_name, None)

    assert schema_class is not None, (
        f"{class_name} 尚未实现"
    )

    return schema_class


def build_valid_request_data() -> dict[str, Any]:
    """构造一份合法的报告请求数据。"""
    return {
        "candidate_name": "张三",
        "match_result": {
            "score": 85,
            "strengths": ["具备 Python 基础"],
            "weaknesses": ["Agent 经验不足"],
        },
        "answer_results": [
            {
                "score": 90,
                "strengths": ["理解 RAG"],
                "weaknesses": ["流式输出不完整"],
                "suggestions": ["补充 SSE 实践"],
            },
            {
                "score": None,
                "strengths": [],
                "weaknesses": ["评分服务不可用"],
                "suggestions": ["稍后重新评分"],
            },
        ],
    }


def test_valid_request_should_be_accepted() -> None:
    """合法请求应该成功转换成结构化模型。"""
    request_class = get_schema_class(
        "InterviewReportRequest"
    )

    request = request_class(
        **build_valid_request_data()
    )

    assert request.candidate_name == "张三"
    assert request.match_result.score == 85
    assert len(request.answer_results) == 2
    assert request.answer_results[0].score == 90
    assert request.answer_results[1].score is None


def test_candidate_name_should_be_trimmed() -> None:
    """候选人姓名前后的空格应该被清理。"""
    request_class = get_schema_class(
        "InterviewReportRequest"
    )
    request_data = build_valid_request_data()
    request_data["candidate_name"] = "  张三  "

    request = request_class(**request_data)

    assert request.candidate_name == "张三"


def test_blank_candidate_name_should_be_rejected() -> None:
    """纯空格姓名应该触发校验错误。"""
    request_class = get_schema_class(
        "InterviewReportRequest"
    )
    request_data = build_valid_request_data()
    request_data["candidate_name"] = "   "

    with pytest.raises(ValidationError):
        request_class(**request_data)


def test_invalid_score_should_be_rejected() -> None:
    """超过 100 的评分应该触发校验错误。"""
    request_class = get_schema_class(
        "InterviewReportRequest"
    )
    request_data = build_valid_request_data()
    request_data["answer_results"][0]["score"] = 120

    with pytest.raises(ValidationError):
        request_class(**request_data)


def test_empty_answer_results_should_be_rejected() -> None:
    """评分列表为空时不能生成报告。"""
    request_class = get_schema_class(
        "InterviewReportRequest"
    )
    request_data = build_valid_request_data()
    request_data["answer_results"] = []

    with pytest.raises(ValidationError):
        request_class(**request_data)


def test_unknown_field_should_be_rejected() -> None:
    """未知字段应该被禁止，避免接口契约漂移。"""
    request_class = get_schema_class(
        "InterviewReportRequest"
    )
    request_data = build_valid_request_data()
    request_data["unknown_field"] = "错误字段"

    with pytest.raises(ValidationError):
        request_class(**request_data)