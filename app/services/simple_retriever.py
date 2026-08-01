from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

from app.services.question_bank_loader import (
    QuestionBankDocument,
    load_question_bank_documents,
)


# =========================
# 检索结果模型区
# =========================

@dataclass
class RetrievalResult:
    """一次检索返回的结果。

    score：相似度分数，越高说明越相关。
    content：被检索到的文档正文。
    metadata：文档来源、技能、难度等附加信息。
    """

    score: float
    content: str
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """转换成字典，方便命令行查看和后续 API 返回。"""
        return {
            "score": round(self.score, 4),
            "content": self.content,
            "metadata": self.metadata,
        }


# =========================
# 分词区：把文本拆成可比较的片段
# =========================

def tokenize_text(text: str) -> list[str]:
    """把文本拆成 token。

    这是一个教学版简化分词：
    - 英文、数字会按单词保留。
    - 中文会按单个字符保留。
    - 空白和标点会被过滤。
    """
    if not text.strip():
        raise ValueError("待分词文本不能为空")

    tokens: list[str] = []

    for part in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", text.lower()):
        clean_part = part.strip()
        if clean_part:
            tokens.append(clean_part)

    if not tokens:
        raise ValueError("文本没有可用 token，无法构建向量")

    return tokens


# =========================
# 向量构建区：把文本转换成词频向量
# =========================

def build_term_vector(text: str) -> dict[str, float]:
    """把文本转换成简单词频向量。

    返回示例：
    {
        "fastapi": 1.0,
        "路": 1.0,
        "由": 1.0
    }
    """
    tokens = tokenize_text(text)
    vector: dict[str, float] = {}

    for token in tokens:
        vector[token] = vector.get(token, 0.0) + 1.0

    return vector


# =========================
# 相似度计算区：余弦相似度
# =========================

def cosine_similarity(
    vector_a: dict[str, float],
    vector_b: dict[str, float],
) -> float:
    """计算两个词频向量之间的余弦相似度。"""
    if not vector_a:
        raise ValueError("vector_a 不能为空")

    if not vector_b:
        raise ValueError("vector_b 不能为空")

    common_tokens = set(vector_a) & set(vector_b)

    dot_product = sum(
        vector_a[token] * vector_b[token]
        for token in common_tokens
    )

    norm_a = math.sqrt(sum(value * value for value in vector_a.values()))
    norm_b = math.sqrt(sum(value * value for value in vector_b.values()))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (norm_a * norm_b)


# =========================
# 单条文档评分区
# =========================

def score_document(query: str, document: QuestionBankDocument) -> RetrievalResult:
    """计算 query 和单条文档的相似度。"""
    query_vector = build_term_vector(query)
    document_vector = build_term_vector(document.content)

    score = cosine_similarity(query_vector, document_vector)

    return RetrievalResult(
        score=score,
        content=document.content,
        metadata=document.metadata,
    )


# =========================
# 检索主逻辑区
# =========================

def search_question_bank_documents(
    query: str,
    top_k: int = 3,
    skill: str | None = None,
) -> list[RetrievalResult]:
    """从题库文档中检索最相关的内容。

    query：用户输入的问题。
    top_k：返回最相关的前几条。
    skill：可选技能筛选，比如 FastAPI、RAG、Agent。
    """
    if not query.strip():
        raise ValueError("query 不能为空")

    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    documents = load_question_bank_documents(skill=skill)

    if not documents:
        return []

    results = [
        score_document(query=query, document=document)
        for document in documents
    ]

    results.sort(key=lambda result: result.score, reverse=True)

    return results[:top_k]


# =========================
# 调试输出区
# =========================

def search_question_bank_document_dicts(
    query: str,
    top_k: int = 3,
    skill: str | None = None,
) -> list[dict[str, Any]]:
    """检索题库文档，并转换成字典列表。"""
    results = search_question_bank_documents(
        query=query,
        top_k=top_k,
        skill=skill,
    )
    return [result.to_dict() for result in results]