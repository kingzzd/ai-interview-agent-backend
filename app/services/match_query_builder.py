from typing import Any


def normalize_text(text: str) -> str:
    """清理文本两端空白，避免空字符串进入 query。"""
    return text.strip()


def collect_match_texts(match_result: dict[str, Any]) -> list[str]:
    """从岗位匹配结果中收集适合构造 query 的文本。"""
    texts: list[str] = []

    for field_name in [
        "weaknesses",
        "suggestions",
        "required_skills",
        "nice_to_have_skills",
        "reasons",
    ]:
        value = match_result.get(field_name)

        if isinstance(value, list):
            for item in value:
                if isinstance(item, str):
                    text = normalize_text(item)
                    if text:
                        texts.append(text)

        elif isinstance(value, str):
            text = normalize_text(value)
            if text:
                texts.append(text)

    return texts


def expand_skill_keywords(text: str) -> list[str]:
    """根据文本中的技能词，扩展更适合 RAG 检索的关键词。"""
    keywords: list[str] = []

    if "RAG" in text or "检索" in text or "知识库" in text:
        keywords.extend(
            [
                "RAG",
                "检索增强生成",
                "向量数据库",
                "上下文注入",
                "Embedding",
                "知识库",
                "面试题",
            ]
        )

    if "Agent" in text or "工作流" in text or "工具" in text:
        keywords.extend(
            [
                "Agent",
                "工具调用",
                "Tool",
                "工作流",
                "记忆机制",
                "自主规划",
                "场景题",
            ]
        )

    if "FastAPI" in text or "接口" in text or "HTTP" in text:
        keywords.extend(
            [
                "FastAPI",
                "HTTP API",
                "接口设计",
                "Pydantic",
                "参数校验",
                "异常处理",
                "项目题",
            ]
        )

    if "SQLite" in text or "数据库" in text:
        keywords.extend(
            [
                "SQLite",
                "数据库设计",
                "数据持久化",
                "CRUD",
                "项目题",
            ]
        )

    return keywords


def deduplicate_keep_order(items: list[str]) -> list[str]:
    """去重，同时保留原来的顺序。"""
    seen: set[str] = set()
    result: list[str] = []

    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)

    return result


def build_rag_queries_from_match(match_result: dict[str, Any]) -> list[str]:
    """把岗位匹配结果转换成多条 RAG 检索 query。"""
    source_texts = collect_match_texts(match_result)

    queries: list[str] = []

    for text in source_texts:
        expanded_keywords = expand_skill_keywords(text)

        if expanded_keywords:
            query = " ".join(deduplicate_keep_order(expanded_keywords))
            queries.append(query)
        else:
            queries.append(text)

    return deduplicate_keep_order(queries)


def build_main_rag_query_from_match(match_result: dict[str, Any]) -> str:
    """从岗位匹配结果中生成一条主检索 query。"""
    queries = build_rag_queries_from_match(match_result)

    if not queries:
        return "AI Agent FastAPI RAG 面试题"

    return " ".join(queries[:3])