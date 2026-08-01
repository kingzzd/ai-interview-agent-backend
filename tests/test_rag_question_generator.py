import json
from typing import Any
from collections.abc import Callable

import pytest

from app.services import rag_question_generator


def build_fake_search_results() -> list[dict[str, Any]]:
    """构造不同技能的模拟检索结果。"""
    return [
        {
            "id": "question_bank_1",
            "score": 0.60,
            "content": "FastAPI 路由拆分资料",
            "metadata": {
                "source_id": 1,
                "skill": "FastAPI",
                "difficulty": "easy",
                "source": "manual",
            },
        },
        {
            "id": "question_bank_2",
            "score": 0.55,
            "content": "RAG 检索与上下文注入资料",
            "metadata": {
                "source_id": 2,
                "skill": "RAG",
                "difficulty": "medium",
                "source": "manual",
            },
        },
        {
            "id": "question_bank_3",
            "score": 0.50,
            "content": "Agent 工具调用资料",
            "metadata": {
                "source_id": 3,
                "skill": "Agent",
                "difficulty": "medium",
                "source": "manual",
            },
        },
    ]


def fake_search_question_bank_with_chroma(
    query: str,
    top_k: int = 3,
    skill: str | None = None,
) -> list[dict[str, Any]]:
    """代替真实 Chroma，避免依赖向量数据库。"""
    return build_fake_search_results()


def fake_chat_with_messages(
    messages: list[dict[str, str]],
) -> str:
    """代替真实 LLM API，返回固定 JSON。"""
    return json.dumps(
        {
            "question": "请解释 Agent 如何调用 Tool。",
            "question_type": "概念题",
            "skill": "Agent",
            "difficulty": "medium",
            "reference_answer": "Agent 根据任务选择并调用外部工具。",
            "scoring_points": [
                "能说明 Tool 是外部能力",
                "能说明函数封装",
                "能说明工具调用流程",
            ],
            "source_ids": [3],
        },
        ensure_ascii=False,
    )


def test_retrieve_question_context_should_use_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """题库检索应该先经过 Redis 缓存层。"""
    cache_was_called = False

    def fake_build_cache_key(
        namespace: str,
        query: str,
    ) -> str:
        """模拟缓存键生成。"""
        return f"ai_interview:{namespace}:test_key"

    def fake_get_or_set_json_cache(
        key: str,
        loader: Callable[[], Any],
        ttl_seconds: int = 600,
    ) -> Any:
        """模拟缓存层，并记录它是否被调用。"""
        nonlocal cache_was_called
        cache_was_called = True

        assert key == "ai_interview:rag_search:test_key"
        assert ttl_seconds == 600

        return loader()

    monkeypatch.setattr(
        rag_question_generator,
        "search_question_bank_with_chroma",
        fake_search_question_bank_with_chroma,
    )
    monkeypatch.setattr(
        rag_question_generator,
        "build_cache_key",
        fake_build_cache_key,
        raising=False,
    )
    monkeypatch.setattr(
        rag_question_generator,
        "get_or_set_json_cache",
        fake_get_or_set_json_cache,
        raising=False,
    )

    results = rag_question_generator.retrieve_question_context(
        query="Agent 工具调用",
        top_k=3,
        skill="Agent",
    )

    assert cache_was_called is True
    assert results == build_fake_search_results()


def test_generate_question_should_use_reranked_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """RAG 出题应该使用重排序后的上下文。"""
    monkeypatch.setattr(
        rag_question_generator,
        "search_question_bank_with_chroma",
        fake_search_question_bank_with_chroma,
    )
    monkeypatch.setattr(
        rag_question_generator,
        "chat_with_messages",
        fake_chat_with_messages,
    )

    result = rag_question_generator.generate_question_with_rag(
        "请生成一道 Agent 工具调用面试题",
        top_k=2,
        skill="Agent",
    )

    contexts = result["retrieved_context"]

    assert len(contexts) == 2
    assert contexts[0]["metadata"]["skill"] == "Agent"
    assert "rerank_score" in contexts[0]
    assert "rerank_reasons" in contexts[0]
    assert result["generated_question"]["source_ids"] == [3]