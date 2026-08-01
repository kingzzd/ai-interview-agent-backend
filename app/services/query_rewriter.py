from typing import Any

SKILL_KEYWORD_RULES: dict[str, list[str]] = {
    "RAG": [
        "RAG",
        "检索增强生成",
        "向量数据库",
        "Embedding",
        "上下文注入",
        "知识库",
        "面试题",
    ],
    "Agent": [
        "Agent",
        "工具调用",
        "Tool",
        "工作流",
        "记忆机制",
        "自主规划",
        "场景题",
    ],
    "FastAPI": [
        "FastAPI",
        "HTTP API",
        "接口设计",
        "Pydantic",
        "参数校验",
        "异常处理",
        "项目题",
    ],
    "Python": [
        "Python",
        "异步编程",
        "类型提示",
        "异常处理",
        "单元测试",
        "项目结构",
        "面试题",
    ],
    "SQLite": [
        "SQLite",
        "数据库设计",
        "数据持久化",
        "CRUD",
        "项目题",
    ],
}


def normalize_query_text(text: str) -> str:
    """清理 query 文本，避免空白字符影响规则判断。"""
    return text.strip()


def deduplicate_keep_order(items: list[str]) -> list[str]:
    """去重，同时保留原本顺序。"""
    seen: set[str] = set()
    result: list[str] = []

    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)

    return result


def detect_skills(text: str) -> list[str]:
    """根据文本内容识别可能涉及的技能方向。"""
    normalized_text = normalize_query_text(text)

    detected_skills: list[str] = []

    if "RAG" in normalized_text or "检索" in normalized_text or "知识库" in normalized_text:
        detected_skills.append("RAG")

    if "Agent" in normalized_text or "工作流" in normalized_text or "工具" in normalized_text:
        detected_skills.append("Agent")

    if "FastAPI" in normalized_text or "HTTP" in normalized_text or "接口" in normalized_text:
        detected_skills.append("FastAPI")

    if "Python" in normalized_text or "异步" in normalized_text or "测试" in normalized_text:
        detected_skills.append("Python")

    if "SQLite" in normalized_text or "数据库" in normalized_text or "CRUD" in normalized_text:
        detected_skills.append("SQLite")

    return detected_skills


def rewrite_query(text: str) -> str:
    """把原始短板文本改写成适合 RAG 检索的 query。"""
    normalized_text = normalize_query_text(text)

    if not normalized_text:
        return ""

    detected_skills = detect_skills(normalized_text)

    if not detected_skills:
        return normalized_text

    keywords: list[str] = []

    for skill in detected_skills:
        keywords.extend(SKILL_KEYWORD_RULES[skill])

    return " ".join(deduplicate_keep_order(keywords))


def rewrite_queries(texts: list[str]) -> list[dict[str, Any]]:
    """批量改写多条 query，并保留原始文本。"""
    rewritten_items: list[dict[str, Any]] = []

    for text in texts:
        source_text = normalize_query_text(text)

        if not source_text:
            continue

        rewritten_items.append(
            {
                "source_text": source_text,
                "rewritten_query": rewrite_query(source_text),
                "detected_skills": detect_skills(source_text),
            }
        )

    return rewritten_items