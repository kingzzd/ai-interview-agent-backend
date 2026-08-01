from typing import Any

import httpx


BASE_URL = "http://127.0.0.1:8200"


class SmokeTestError(Exception):
    """真实 HTTP 冒烟测试异常。"""


def parse_json_response(
    response: httpx.Response,
    endpoint_name: str,
) -> dict[str, Any]:
    """解析并校验 HTTP JSON 响应。"""
    response.raise_for_status()
    body = response.json()

    if not isinstance(body, dict):
        raise SmokeTestError(
            f"{endpoint_name} 没有返回 JSON 对象"
        )

    return body


def validate_api_response(
    body: dict[str, Any],
    endpoint_name: str,
) -> dict[str, Any]:
    """检查统一响应中的 code、message 和 data。"""
    if body.get("code") != 0:
        raise SmokeTestError(
            f"{endpoint_name} 业务状态异常：{body}"
        )

    if body.get("message") != "success":
        raise SmokeTestError(
            f"{endpoint_name} message 不是 success"
        )

    data = body.get("data")

    if not isinstance(data, dict):
        raise SmokeTestError(
            f"{endpoint_name} data 必须是字典"
        )

    return data


def check_health(client: httpx.Client) -> None:
    """验证健康检查接口。"""
    response = client.get("/health")
    body = parse_json_response(
        response,
        endpoint_name="健康检查接口",
    )
    data = validate_api_response(
        body,
        endpoint_name="健康检查接口",
    )

    if data.get("status") != "ok":
        raise SmokeTestError(
            f"健康状态不是 ok：{data}"
        )

    print("健康检查通过")


def build_report_payload() -> dict[str, Any]:
    """构造报告接口的完整请求体。"""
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


def check_interview_report(
    client: httpx.Client,
) -> None:
    """验证 LangGraph 面试报告接口。"""
    response = client.post(
        "/interview-reports/generate",
        json=build_report_payload(),
    )
    body = parse_json_response(
        response,
        endpoint_name="面试报告接口",
    )
    data = validate_api_response(
        body,
        endpoint_name="面试报告接口",
    )

    statistics = data.get("statistics")

    if not isinstance(statistics, dict):
        raise SmokeTestError(
            "报告 statistics 必须是字典"
        )

    if statistics.get("overall_score") != 90:
        raise SmokeTestError(
            f"平均分错误：{statistics}"
        )

    if statistics.get("fallback_answers") != 1:
        raise SmokeTestError(
            f"降级数量错误：{statistics}"
        )

    expected_warnings = [
        "评分服务不可用",
        "稍后重新评分",
    ]

    if statistics.get("system_warnings") != expected_warnings:
        raise SmokeTestError(
            f"系统警告错误：{statistics}"
        )

    expected_trace = [
        "validate_report_input",
        "aggregate_results",
        "build_report",
    ]

    if data.get("trace") != expected_trace:
        raise SmokeTestError(
            f"执行轨迹错误：{data.get('trace')}"
        )

    print("面试报告接口通过")


def main() -> None:
    """执行 Week 7 核心接口冒烟测试。"""
    try:
        with httpx.Client(
            base_url=BASE_URL,
            timeout=10.0,
        ) as client:
            check_health(client)
            check_interview_report(client)
    except httpx.HTTPStatusError as exc:
        raise SmokeTestError(
            f"接口返回 HTTP {exc.response.status_code}"
        ) from exc
    except httpx.RequestError as exc:
        raise SmokeTestError(
            f"无法连接 FastAPI 服务：{exc}"
        ) from exc
    except ValueError as exc:
        raise SmokeTestError(
            f"接口没有返回合法 JSON：{exc}"
        ) from exc

    print("Week 7 冒烟测试全部通过")


if __name__ == "__main__":
    try:
        main()
    except SmokeTestError as exc:
        print(f"冒烟测试失败：{exc}")
        raise SystemExit(1) from exc