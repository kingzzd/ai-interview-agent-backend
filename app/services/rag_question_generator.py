from __future__ import annotations

import json
import re
from typing import Any

from app.services.chroma_vector_store import (
    search_question_bank_with_chroma,
)
from app.services.llm_client import chat_with_messages
from app.services.rag_reranker import (
    rerank_retrieved_contexts,
)
from app.services.redis_cache import (
    build_cache_key,
    get_or_set_json_cache,
)


class RAGQuestionGeneratorError(Exception):
    """RAG 出题模块的自定义异常。"""


def extract_json_text(text: str) -> str:
    """从模型回复中提取 JSON 文本。"""
    stripped_text = text.strip()

    code_block_match = re.search(
        r"```(?:json)?\s*(.*?)```",
        stripped_text,
        re.DOTALL,
    )

    if code_block_match:
        return code_block_match.group(1).strip()

    start_index = stripped_text.find("{")
    end_index = stripped_text.rfind("}")

    if (
        start_index == -1
        or end_index == -1
        or end_index <= start_index
    ):
        raise RAGQuestionGeneratorError(
            "模型回复中没有找到合法 JSON 对象"
        )

    return stripped_text[start_index : end_index + 1]


def parse_json_object(text: str) -> dict[str, Any]:
    """把模型回复解析成 JSON 对象。"""
    json_text = extract_json_text(text)

    try:
        parsed = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise RAGQuestionGeneratorError(
            f"模型回复不是合法 JSON：{exc}"
        ) from exc

    if not isinstance(parsed, dict):
        raise RAGQuestionGeneratorError(
            "模型回复 JSON 必须是对象"
        )

    return parsed


def retrieve_question_context(
    query: str,
    top_k: int = 3,
    skill: str | None = None,
) -> list[dict[str, Any]]:
    """优先从 Redis 缓存读取题库检索结果。"""
    if not query.strip():
        raise RAGQuestionGeneratorError(
            "检索 query 不能为空"
        )

    if top_k < 1:
        raise RAGQuestionGeneratorError(
            "top_k 必须大于等于 1"
        )

    # 将影响检索结果的参数全部放进缓存键。
    cache_query = json.dumps(
        {
            "query": query.strip(),
            "top_k": top_k,
            "skill": skill,
        },
        ensure_ascii=False,
        sort_keys=True,
    )

    cache_key = build_cache_key(
        namespace="rag_search",
        query=cache_query,
    )

    def load_from_chroma() -> list[dict[str, Any]]:
        """缓存未命中时执行真实 Chroma 检索。"""
        return search_question_bank_with_chroma(
            query=query,
            top_k=top_k,
            skill=skill,
        )

    results = get_or_set_json_cache(
        key=cache_key,
        loader=load_from_chroma,
        ttl_seconds=600,
    )

    if not isinstance(results, list):
        raise RAGQuestionGeneratorError(
            "题库检索缓存结果必须是列表"
        )

    if not results:
        raise RAGQuestionGeneratorError(
            "没有检索到相关题库资料"
        )

    return results


def build_context_text(
    search_results: list[dict[str, Any]],
) -> str:
    """把重排后的检索结果转换成 Prompt 上下文。"""
    context_blocks: list[str] = []

    for index, result in enumerate(
        search_results,
        start=1,
    ):
        metadata = result.get("metadata", {})

        if not isinstance(metadata, dict):
            raise RAGQuestionGeneratorError(
                "检索结果中的 metadata 必须是对象"
            )

        source_id = metadata.get(
            "source_id",
            "unknown",
        )
        skill = metadata.get(
            "skill",
            "unknown",
        )
        difficulty = metadata.get(
            "difficulty",
            "unknown",
        )

        content = str(
            result.get("content", "")
        ).strip()

        if not content:
            raise RAGQuestionGeneratorError(
                "检索结果缺少 content"
            )

        score = result.get(
            "score",
            "unknown",
        )
        rerank_score = result.get(
            "rerank_score",
            "unknown",
        )
        rerank_reasons = result.get(
            "rerank_reasons",
            [],
        )

        if isinstance(rerank_reasons, list):
            reason_text = "；".join(
                str(reason)
                for reason in rerank_reasons
            )
        else:
            reason_text = str(rerank_reasons)

        context_blocks.append(
            "\n".join(
                [
                    f"【资料 {index}】",
                    f"source_id: {source_id}",
                    f"skill: {skill}",
                    f"difficulty: {difficulty}",
                    f"score: {score}",
                    f"rerank_score: {rerank_score}",
                    f"rerank_reasons: {reason_text}",
                    content,
                ]
            )
        )

    return "\n\n".join(context_blocks)


def build_rag_question_messages(
    user_requirement: str,
    context_text: str,
) -> list[dict[str, str]]:
    """构造 RAG 出题 Prompt。"""
    if not user_requirement.strip():
        raise RAGQuestionGeneratorError(
            "出题需求不能为空"
        )

    system_message = (
        "你是一个严谨的 AI 面试题生成助手。"
        "你必须基于用户提供的题库资料生成面试题，"
        "不能脱离资料自由发挥。"
        "请只输出 JSON，不要输出 Markdown，不要解释。"
    )

    user_message = f"""
用户出题需求：
{user_requirement}

题库检索资料：
{context_text}

请基于上面的题库资料，生成 1 道新的面试题。

输出 JSON 格式必须严格如下：
{{
  "question": "面试题正文",
  "question_type": "概念题/项目题/场景题/排错题",
  "skill": "考察技能",
  "difficulty": "easy/medium/hard",
  "reference_answer": "参考答案",
  "scoring_points": ["评分点1", "评分点2", "评分点3"],
  "source_ids": [1, 2]
}}

要求：
1. question 必须和用户出题需求相关。
2. reference_answer 必须参考题库资料。
3. scoring_points 至少 3 条。
4. source_ids 必须来自检索资料中的 source_id。
5. 不要编造不存在的 source_id。
""".strip()

    return [
        {
            "role": "system",
            "content": system_message,
        },
        {
            "role": "user",
            "content": user_message,
        },
    ]


def validate_generated_question(
    data: dict[str, Any],
) -> dict[str, Any]:
    """校验并整理 RAG 生成的面试题。"""
    required_fields = [
        "question",
        "question_type",
        "skill",
        "difficulty",
        "reference_answer",
        "scoring_points",
        "source_ids",
    ]

    for field in required_fields:
        if field not in data:
            raise RAGQuestionGeneratorError(
                f"模型输出缺少字段：{field}"
            )

    if (
        not isinstance(data["scoring_points"], list)
        or not data["scoring_points"]
    ):
        raise RAGQuestionGeneratorError(
            "scoring_points 必须是非空列表"
        )

    if (
        not isinstance(data["source_ids"], list)
        or not data["source_ids"]
    ):
        raise RAGQuestionGeneratorError(
            "source_ids 必须是非空列表"
        )

    return {
        "question": str(data["question"]).strip(),
        "question_type": str(
            data["question_type"]
        ).strip(),
        "skill": str(data["skill"]).strip(),
        "difficulty": str(
            data["difficulty"]
        ).strip(),
        "reference_answer": str(
            data["reference_answer"]
        ).strip(),
        "scoring_points": [
            str(point).strip()
            for point in data["scoring_points"]
            if str(point).strip()
        ],
        "source_ids": [
            int(source_id)
            for source_id in data["source_ids"]
        ],
    }


def generate_question_with_rag(
    user_requirement: str,
    top_k: int = 3,
    skill: str | None = None,
    difficulty: str | None = None,
) -> dict[str, Any]:
    """基于检索、缓存和重排序结果生成面试题。"""
    if top_k < 1:
        raise RAGQuestionGeneratorError(
            "top_k 必须大于等于 1"
        )

    # 多检索一些候选资料，为重排序提供选择空间。
    candidate_top_k = top_k * 3

    raw_search_results = retrieve_question_context(
        query=user_requirement,
        top_k=candidate_top_k,
        skill=None,
    )

    reranked_results = rerank_retrieved_contexts(
        raw_search_results,
        preferred_skill=skill,
        preferred_difficulty=difficulty,
        top_k=top_k,
    )

    context_text = build_context_text(
        reranked_results
    )

    messages = build_rag_question_messages(
        user_requirement=user_requirement,
        context_text=context_text,
    )

    raw_response = chat_with_messages(messages)
    parsed_response = parse_json_object(
        raw_response
    )
    generated_question = validate_generated_question(
        parsed_response
    )

    return {
        "requirement": user_requirement,
        "raw_retrieved_context": raw_search_results,
        "retrieved_context": reranked_results,
        "generated_question": generated_question,
    }