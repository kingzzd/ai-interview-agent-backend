from importlib import import_module
from typing import Any

import pytest


def get_retry_module() -> Any:
    """动态导入待实现的重试工作流模块。"""
    return import_module(
        "app.graphs.retry_workflow_demo"
    )


def test_temporary_error_should_succeed_on_third_attempt() -> None:
    """前两次临时失败后，第三次应该成功。"""
    module = get_retry_module()

    result = module.run_retry_demo(
        prompt="生成一道 RAG 面试题",
        fail_times=2,
    )

    assert result["attempt_count"] == 3
    assert result["status"] == "success"
    assert result["trace"] == [
        "generate_question",
    ]


def test_temporary_error_should_stop_after_three_attempts() -> None:
    """连续失败时，最多只能尝试三次。"""
    module = get_retry_module()

    service = module.FlakyQuestionService(
        fail_times=3,
    )
    graph = module.build_retry_workflow(
        service
    )

    with pytest.raises(
        module.TemporaryQuestionError,
    ):
        graph.invoke(
            {
                "prompt": "生成一道 Agent 面试题",
                "trace": [],
            }
        )

    assert service.attempts == 3


def test_empty_prompt_should_not_call_service() -> None:
    """业务参数错误不应该触发服务调用和重试。"""
    module = get_retry_module()

    service = module.FlakyQuestionService(
        fail_times=0,
    )
    graph = module.build_retry_workflow(
        service
    )

    with pytest.raises(
        ValueError,
        match="出题要求不能为空",
    ):
        graph.invoke(
            {
                "prompt": "   ",
                "trace": [],
            }
        )

    assert service.attempts == 0