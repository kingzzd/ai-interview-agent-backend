from typing import Any

import pytest

from app.services.rag_retrieval_evaluator import (
    RetrievalEvaluationCase,
    calculate_hit_at_k,
    calculate_reciprocal_rank,
    get_source_id,
)


def build_test_results() -> list[dict[str, Any]]:
    """构造三条有固定排名的模拟检索结果。"""
    return [
        {
            "content": "FastAPI 资料",
            "metadata": {
                "source_id": 1,
                "skill": "FastAPI",
            },
        },
        {
            "content": "Agent 资料",
            "metadata": {
                "source_id": 3,
                "skill": "Agent",
            },
        },
        {
            "content": "RAG 资料",
            "metadata": {
                "source_id": 2,
                "skill": "RAG",
            },
        },
    ]


@pytest.mark.parametrize(
    ("expected_source_ids", "expected_hit"),
    [
        ((1,), 1.0),
        ((3,), 1.0),
        ((4,), 0.0),
    ],
)
def test_calculate_hit_at_k(
    expected_source_ids: tuple[int, ...],
    expected_hit: float,
) -> None:
    """正确资料存在于前两条时返回 1，否则返回 0。"""
    results = build_test_results()[:2]

    hit_at_k = calculate_hit_at_k(
        results,
        expected_source_ids,
    )

    assert hit_at_k == expected_hit


@pytest.mark.parametrize(
    ("expected_source_ids", "expected_rank"),
    [
        ((1,), 1.0),
        ((3,), 0.5),
        ((2,), 0.3333),
        ((4,), 0.0),
    ],
)
def test_calculate_reciprocal_rank(
    expected_source_ids: tuple[int, ...],
    expected_rank: float,
) -> None:
    """根据正确资料的位置计算倒数排名。"""
    reciprocal_rank = calculate_reciprocal_rank(
        build_test_results(),
        expected_source_ids,
    )

    assert reciprocal_rank == expected_rank


def test_get_source_id_accepts_string_number() -> None:
    """字符串形式的 source_id 也应该转换成整数。"""
    result = {
        "metadata": {
            "source_id": "3",
        }
    }

    assert get_source_id(result) == 3


def test_evaluation_case_requires_expected_source_ids() -> None:
    """没有标准答案的评估用例应该被拒绝。"""
    with pytest.raises(
        ValueError,
        match="expected_source_ids",
    ):
        RetrievalEvaluationCase(
            name="错误测试用例",
            query="Agent 如何调用工具",
            expected_source_ids=(),
            preferred_skill="Agent",
        )