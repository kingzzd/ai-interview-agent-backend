from importlib import import_module
from typing import Any

import pytest


def get_routing_graph() -> Any:
    """动态读取条件路由图，让测试先于正式代码存在。"""
    module = import_module(
        "app.graphs.conditional_routing_demo"
    )
    return module.routing_graph


def test_low_score_should_use_targeted_question() -> None:
    """低于 70 分时，应该进入短板专项题节点。"""
    graph = get_routing_graph()

    result = graph.invoke(
        {
            "match_score": 60,
            "question_type": "",
            "generated_question": "",
            "trace": [],
        }
    )

    assert result["question_type"] == "targeted"
    assert result["trace"] == [
        "validate_score",
        "targeted_question",
    ]


def test_high_score_should_use_standard_question() -> None:
    """达到 70 分时，应该进入综合面试题节点。"""
    graph = get_routing_graph()

    result = graph.invoke(
        {
            "match_score": 85,
            "question_type": "",
            "generated_question": "",
            "trace": [],
        }
    )

    assert result["question_type"] == "standard"
    assert result["trace"] == [
        "validate_score",
        "standard_question",
    ]


def test_invalid_score_should_raise_error() -> None:
    """分数不在 0 到 100 之间时，应该主动报错。"""
    graph = get_routing_graph()

    with pytest.raises(
        ValueError,
        match="岗位匹配分数必须在 0 到 100 之间",
    ):
        graph.invoke(
            {
                "match_score": 120,
                "question_type": "",
                "generated_question": "",
                "trace": [],
            }
        )