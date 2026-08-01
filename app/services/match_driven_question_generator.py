from typing import Any

from app.services.match_query_builder import (
    build_main_rag_query_from_match,
    build_rag_queries_from_match,
    collect_match_texts,
)
from app.services.query_rewriter import rewrite_queries
from app.services.rag_question_generator import generate_question_with_rag

MIN_QUESTION_COUNT = 1
MAX_QUESTION_COUNT = 5


def clamp_question_count(count: int) -> int:
    """限制一次生成的题目数量，避免过大或过小。"""
    if count < MIN_QUESTION_COUNT:
        return MIN_QUESTION_COUNT

    if count > MAX_QUESTION_COUNT:
        return MAX_QUESTION_COUNT

    return count


def infer_skill_from_text(text: str) -> str | None:
    """根据一段文本粗略推断优先检索的技能方向。"""
    if "RAG" in text or "检索" in text or "知识库" in text:
        return "RAG"

    if "Agent" in text or "工作流" in text or "工具" in text:
        return "Agent"

    if "FastAPI" in text or "HTTP" in text or "接口" in text:
        return "FastAPI"

    if "Python" in text or "异步" in text or "测试" in text:
        return "Python"

    if "SQLite" in text or "数据库" in text or "CRUD" in text:
        return "SQLite"

    return None


def infer_skill_from_match_result(match_result: dict[str, Any]) -> str | None:
    """根据岗位匹配结果粗略推断优先检索的技能方向。"""
    texts = collect_match_texts(match_result)
    joined_text = " ".join(texts)

    return infer_skill_from_text(joined_text)


def build_match_driven_requirement(match_result: dict[str, Any]) -> str:
    """把岗位匹配结果转换成适合 RAG 出题的需求描述。"""
    main_query = build_main_rag_query_from_match(match_result)

    return f"请基于候选人的岗位匹配短板生成一道有针对性的面试题，重点考察：{main_query}"


def build_requirement_from_query(query: str) -> str:
    """把单条 query 转换成适合 RAG 出题的需求描述。"""
    return f"请基于候选人的岗位匹配短板生成一道有针对性的面试题，重点考察：{query}"


def generate_question_from_match_result(
    match_result: dict[str, Any],
    top_k: int = 2,
) -> dict[str, Any]:
    """根据岗位匹配结果生成一题 RAG 面试题。"""
    queries = build_rag_queries_from_match(match_result)
    main_query = build_main_rag_query_from_match(match_result)
    skill = infer_skill_from_match_result(match_result)
    requirement = build_match_driven_requirement(match_result)

    rag_result = generate_question_with_rag(
        requirement,
        top_k=top_k,
        skill=skill,
    )

    return {
        "match_queries": queries,
        "main_query": main_query,
        "inferred_skill": skill,
        "requirement": requirement,
        "rag_result": rag_result,
    }


def infer_primary_skill(detected_skills: list[str]) -> str | None:
    """从多个识别技能中选择一个主要技能方向。"""
    if not detected_skills:
        return None

    return detected_skills[0]


def generate_questions_from_match_result(
    match_result: dict[str, Any],
    count: int = 3,
    top_k: int = 2,
) -> dict[str, Any]:
    """根据岗位匹配结果批量生成多道 RAG 面试题。"""
    safe_count = clamp_question_count(count)
    source_texts = collect_match_texts(match_result)
    rewritten_items = rewrite_queries(source_texts)

    selected_items = rewritten_items[:safe_count]

    generated_questions: list[dict[str, Any]] = []

    for item in selected_items:
        source_text = item["source_text"]
        rewritten_query = item["rewritten_query"]
        detected_skills = item["detected_skills"]
        skill = infer_primary_skill(detected_skills)
        requirement = build_requirement_from_query(rewritten_query)

        rag_result = generate_question_with_rag(
            requirement,
            top_k=top_k,
            skill=skill,
        )

        generated_questions.append(
            {
                "source_text": source_text,
                "rewritten_query": rewritten_query,
                "detected_skills": detected_skills,
                "inferred_skill": skill,
                "requirement": requirement,
                "status": "success",
                "rag_result": rag_result,
            }
        )

    return {
        "source_texts": source_texts,
        "rewritten_items": rewritten_items,
        "requested_count": count,
        "safe_count": safe_count,
        "actual_count": len(generated_questions),
        "generated_questions": generated_questions,
    }