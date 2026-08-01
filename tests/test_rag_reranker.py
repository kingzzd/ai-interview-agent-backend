import pytest

from app.services.rag_reranker import rerank_retrieved_contexts


def build_test_results() -> list[dict]:
    """构造三条模拟的向量检索结果。"""
    return [
        {
            "score": 0.43,
            "content": "FastAPI 题目",
            "metadata": {
                "skill": "FastAPI",
                "difficulty": "easy",
                "source": "manual",
            },
        },
        {
            "score": 0.54,
            "content": "RAG 题目",
            "metadata": {
                "skill": "RAG",
                "difficulty": "medium",
                "source": "manual",
            },
        },
        {
            "score": 0.48,
            "content": "Agent 题目",
            "metadata": {
                "skill": "Agent",
                "difficulty": "medium",
                "source": "manual",
            },
        },
    ]


def test_preferred_skill_should_rank_first() -> None:
    """技能和难度匹配的资料应该排在第一位。"""
    results = rerank_retrieved_contexts(
        build_test_results(),
        preferred_skill="Agent",
        preferred_difficulty="medium",
        top_k=3,
    )

    assert results[0]["content"] == "Agent 题目"
    assert results[0]["rerank_score"] == pytest.approx(0.88)
    assert "技能匹配：Agent" in results[0]["rerank_reasons"]


def test_top_k_should_limit_result_count() -> None:
    """top_k 应该限制最终返回数量。"""
    results = rerank_retrieved_contexts(
        build_test_results(),
        preferred_skill="RAG",
        top_k=2,
    )

    assert len(results) == 2
    assert results[0]["content"] == "RAG 题目"


def test_invalid_top_k_should_raise_error() -> None:
    """top_k 小于 1 时应该主动报错。"""
    with pytest.raises(ValueError, match="top_k"):
        rerank_retrieved_contexts(
            build_test_results(),
            top_k=0,
        )