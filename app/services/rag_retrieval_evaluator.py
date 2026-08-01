from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any

from app.services.chroma_vector_store import (
    search_question_bank_with_chroma,
)
from app.services.rag_reranker import (
    rerank_retrieved_contexts,
)


class RAGRetrievalEvaluationError(Exception):
    """RAG 检索评估相关错误。"""


@dataclass(frozen=True)
class RetrievalEvaluationCase:
    """一条检索评估用例。"""

    name: str
    query: str
    expected_source_ids: tuple[int, ...]
    preferred_skill: str | None = None
    preferred_difficulty: str | None = None

    def __post_init__(self) -> None:
        """检查评估用例是否合法。"""
        if not self.name.strip():
            raise ValueError("评估用例名称不能为空")

        if not self.query.strip():
            raise ValueError("评估 query 不能为空")

        if not self.expected_source_ids:
            raise ValueError(
                "expected_source_ids 不能为空"
            )


def get_source_id(
    result: dict[str, Any],
) -> int | None:
    """从检索结果的 metadata 中读取 source_id。"""
    metadata = result.get("metadata", {})

    if not isinstance(metadata, dict):
        return None

    source_id = metadata.get("source_id")

    try:
        return int(source_id)
    except (TypeError, ValueError):
        return None


def calculate_hit_at_k(
    results: list[dict[str, Any]],
    expected_source_ids: tuple[int, ...],
) -> float:
    """计算正确资料是否出现在当前结果列表中。"""
    returned_source_ids = {
        source_id
        for result in results
        if (
            source_id := get_source_id(result)
        ) is not None
    }

    expected_ids = set(expected_source_ids)

    if returned_source_ids & expected_ids:
        return 1.0

    return 0.0


def calculate_reciprocal_rank(
    results: list[dict[str, Any]],
    expected_source_ids: tuple[int, ...],
) -> float:
    """计算第一条正确资料的倒数排名。"""
    expected_ids = set(expected_source_ids)

    for rank, result in enumerate(
        results,
        start=1,
    ):
        source_id = get_source_id(result)

        if source_id in expected_ids:
            return round(1.0 / rank, 4)

    return 0.0


def evaluate_one_case(
    case: RetrievalEvaluationCase,
    top_k: int = 3,
) -> dict[str, Any]:
    """比较一条用例重排前后的检索效果。"""
    if top_k < 1:
        raise RAGRetrievalEvaluationError(
            "top_k 必须大于等于 1"
        )

    # 扩大候选集合，让重排序有选择空间。
    candidate_top_k = top_k * 3

    raw_candidates = (
        search_question_bank_with_chroma(
            query=case.query,
            top_k=candidate_top_k,
            skill=None,
        )
    )

    if not raw_candidates:
        raise RAGRetrievalEvaluationError(
            f"评估用例没有检索结果：{case.name}"
        )

    # 原始结果只查看前 top_k 条。
    raw_results = raw_candidates[:top_k]

    # 重排结果也只保留前 top_k 条。
    reranked_results = rerank_retrieved_contexts(
        raw_candidates,
        preferred_skill=case.preferred_skill,
        preferred_difficulty=(
            case.preferred_difficulty
        ),
        top_k=top_k,
    )

    return {
        "case": asdict(case),
        "raw_source_ids": [
            get_source_id(result)
            for result in raw_results
        ],
        "reranked_source_ids": [
            get_source_id(result)
            for result in reranked_results
        ],
        "raw_metrics": {
            "hit_at_k": calculate_hit_at_k(
                raw_results,
                case.expected_source_ids,
            ),
            "reciprocal_rank": (
                calculate_reciprocal_rank(
                    raw_results,
                    case.expected_source_ids,
                )
            ),
        },
        "reranked_metrics": {
            "hit_at_k": calculate_hit_at_k(
                reranked_results,
                case.expected_source_ids,
            ),
            "reciprocal_rank": (
                calculate_reciprocal_rank(
                    reranked_results,
                    case.expected_source_ids,
                )
            ),
        },
    }


def evaluate_retrieval_cases(
    cases: list[RetrievalEvaluationCase],
    top_k: int = 3,
) -> dict[str, Any]:
    """评估多条用例并计算平均指标。"""
    if not cases:
        raise RAGRetrievalEvaluationError(
            "评估用例列表不能为空"
        )

    if top_k < 1:
        raise RAGRetrievalEvaluationError(
            "top_k 必须大于等于 1"
        )

    case_results = [
        evaluate_one_case(
            case,
            top_k=top_k,
        )
        for case in cases
    ]

    case_count = len(case_results)

    raw_hit_average = sum(
        result["raw_metrics"]["hit_at_k"]
        for result in case_results
    ) / case_count

    reranked_hit_average = sum(
        result["reranked_metrics"]["hit_at_k"]
        for result in case_results
    ) / case_count

    raw_mrr = sum(
        result["raw_metrics"][
            "reciprocal_rank"
        ]
        for result in case_results
    ) / case_count

    reranked_mrr = sum(
        result["reranked_metrics"][
            "reciprocal_rank"
        ]
        for result in case_results
    ) / case_count

    return {
        "top_k": top_k,
        "case_count": case_count,
        "summary": {
            "raw_hit_at_k": round(
                raw_hit_average,
                4,
            ),
            "reranked_hit_at_k": round(
                reranked_hit_average,
                4,
            ),
            "raw_mrr": round(
                raw_mrr,
                4,
            ),
            "reranked_mrr": round(
                reranked_mrr,
                4,
            ),
        },
        "case_results": case_results,
    }


DEFAULT_CASES = [
    RetrievalEvaluationCase(
        name="FastAPI 路由检索",
        query="FastAPI 路由应该如何拆分",
        expected_source_ids=(1,),
        preferred_skill="FastAPI",
    ),
    RetrievalEvaluationCase(
        name="RAG 流程检索",
        query="RAG 如何检索知识并注入上下文",
        expected_source_ids=(2,),
        preferred_skill="RAG",
    ),
    RetrievalEvaluationCase(
        name="Agent 工具检索",
        query="Agent 如何调用外部工具函数",
        expected_source_ids=(3,),
        preferred_skill="Agent",
    ),
]


if __name__ == "__main__":
    evaluation_result = evaluate_retrieval_cases(
        DEFAULT_CASES,
        top_k=2,
    )

    print(
        json.dumps(
            evaluation_result,
            ensure_ascii=False,
            indent=2,
        )
    )