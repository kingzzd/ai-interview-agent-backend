from typing import Any

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def build_valid_payload() -> dict[str, Any]:
    """构造合法的报告 API 请求。"""
    return {
        "candidate_name": "张三",
        "match_result": {
            "score": 85,
            "strengths": ["具备 Python 基础"],
            "weaknesses": ["Agent 经验不足"],
        },
        "answer_results": [
            {
                "score": 100,
                "strengths": ["理解 RAG"],
                "weaknesses": [],
                "suggestions": ["补充 Embedding 细节"],
            },
            {
                "score": 80,
                "strengths": ["理解 FastAPI"],
                "weaknesses": ["流式输出不完整"],
                "suggestions": ["练习 StreamingResponse"],
            },
            {
                "score": None,
                "strengths": [],
                "weaknesses": ["评分服务不可用"],
                "suggestions": ["稍后重新评分"],
            },
        ],
    }


def test_generate_interview_report_success() -> None:
    """合法请求应该成功生成统一格式的报告。"""
    response = client.post(
        "/interview-reports/generate",
        json=build_valid_payload(),
    )

    assert response.status_code == 200

    body = response.json()

    assert body["code"] == 0
    assert body["message"] == "success"
    assert body["data"]["candidate_name"] == "张三"
    assert body["data"]["status"] == "report_generated"

    statistics = body["data"]["statistics"]

    assert statistics["total_answers"] == 3
    assert statistics["scored_answers"] == 2
    assert statistics["fallback_answers"] == 1
    assert statistics["overall_score"] == 90.0
    assert statistics["weaknesses"] == [
        "流式输出不完整",
    ]
    assert statistics["system_warnings"] == [
        "评分服务不可用",
        "稍后重新评分",
    ]

    assert body["data"]["trace"] == [
        "validate_report_input",
        "aggregate_results",
        "build_report",
    ]


def test_invalid_score_should_return_422() -> None:
    """非法评分应该在 API 入口被 Pydantic 拦截。"""
    payload = build_valid_payload()
    payload["answer_results"][0]["score"] = 120

    response = client.post(
        "/interview-reports/generate",
        json=payload,
    )

    assert response.status_code == 422


def test_blank_candidate_name_should_return_422() -> None:
    """纯空格候选人姓名应该返回 422。"""
    payload = build_valid_payload()
    payload["candidate_name"] = "   "

    response = client.post(
        "/interview-reports/generate",
        json=payload,
    )

    assert response.status_code == 422


def test_unknown_field_should_return_422() -> None:
    """请求包含未知字段时应该返回 422。"""
    payload = build_valid_payload()
    payload["unknown_field"] = "错误字段"

    response = client.post(
        "/interview-reports/generate",
        json=payload,
    )

    assert response.status_code == 422