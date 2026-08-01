from typing import Any


# 不同资料来源对应的轻量加分。
SOURCE_WEIGHTS = {
    "manual": 0.05,
    "generated": 0.02,
}


def get_metadata_value(
    result: dict[str, Any],
    key: str,
    default: str = "",
) -> str:
    """从检索结果的 metadata 中安全读取字符串字段。"""
    metadata = result.get("metadata", {})

    if not isinstance(metadata, dict):
        return default

    value = metadata.get(key, default)

    if not isinstance(value, str):
        return default

    return value


def get_base_score(result: dict[str, Any]) -> float:
    """读取向量检索返回的原始相似度分数。"""
    score = result.get("score", 0.0)

    if isinstance(score, (int, float)):
        return float(score)

    return 0.0


def rerank_one_result(
    result: dict[str, Any],
    preferred_skill: str | None = None,
    preferred_difficulty: str | None = None,
) -> dict[str, Any]:
    """对单条检索结果重新计算分数。"""
    base_score = get_base_score(result)
    rerank_score = base_score
    reasons = [f"原始检索分数：{base_score:.4f}"]

    result_skill = get_metadata_value(result, "skill")

    if preferred_skill:
        if result_skill == preferred_skill:
            rerank_score += 0.25
            reasons.append(f"技能匹配：{preferred_skill}")
        elif preferred_skill in result_skill or result_skill in preferred_skill:
            rerank_score += 0.12
            reasons.append(f"技能部分匹配：{result_skill}")
        else:
            rerank_score -= 0.08
            reasons.append(
                f"技能不匹配：期望 {preferred_skill}，"
                f"实际 {result_skill or '未知'}"
            )

    result_difficulty = get_metadata_value(result, "difficulty")

    if (
        preferred_difficulty
        and result_difficulty == preferred_difficulty
    ):
        rerank_score += 0.10
        reasons.append(f"难度匹配：{preferred_difficulty}")

    source = get_metadata_value(result, "source")
    source_bonus = SOURCE_WEIGHTS.get(source, 0.0)

    if source_bonus > 0:
        rerank_score += source_bonus
        reasons.append(f"来源加分：{source}")

    reranked_result = dict(result)
    reranked_result["rerank_score"] = round(rerank_score, 4)
    reranked_result["rerank_reasons"] = reasons

    return reranked_result


def rerank_retrieved_contexts(
    results: list[dict[str, Any]],
    preferred_skill: str | None = None,
    preferred_difficulty: str | None = None,
    top_k: int = 3,
) -> list[dict[str, Any]]:
    """对多条 RAG 检索结果重新排序。"""
    if top_k < 1:
        raise ValueError("top_k 必须大于等于 1")

    reranked_results = [
        rerank_one_result(
            result,
            preferred_skill=preferred_skill,
            preferred_difficulty=preferred_difficulty,
        )
        for result in results
    ]

    reranked_results.sort(
        key=lambda item: item["rerank_score"],
        reverse=True,
    )

    return reranked_results[:top_k]