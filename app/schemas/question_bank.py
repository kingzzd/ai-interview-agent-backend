from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# =========================
# 请求模型区：题库检索
# =========================

class QuestionBankSearchRequest(BaseModel):
    """题库检索请求。"""

    query: str = Field(..., min_length=1, description="检索关键词或问题")
    top_k: int = Field(default=3, ge=1, le=10, description="返回最相关的前几条")
    skill: str | None = Field(default=None, description="可选技能筛选，如 FastAPI、RAG、Agent")


# =========================
# 请求模型区：RAG 出题
# =========================

class RAGQuestionGenerateRequest(BaseModel):
    """RAG 出题请求。"""

    requirement: str = Field(..., min_length=1, description="出题需求")
    top_k: int = Field(default=3, ge=1, le=10, description="检索题库资料数量")
    skill: str | None = Field(default=None, description="可选技能筛选，如 FastAPI、RAG、Agent")


# =========================
# 响应模型区：题库检索结果
# =========================

class QuestionBankSearchResult(BaseModel):
    """题库检索结果。"""

    id: str
    distance: float
    score: float
    content: str
    metadata: dict[str, Any]


# =========================
# 响应模型区：RAG 生成题目
# =========================

class GeneratedRAGQuestion(BaseModel):
    """RAG 生成的结构化面试题。"""

    question: str
    question_type: str
    skill: str
    difficulty: str
    reference_answer: str
    scoring_points: list[str]
    source_ids: list[int]


class RAGQuestionGenerateResponse(BaseModel):
    """RAG 出题响应数据。"""

    requirement: str
    retrieved_context: list[QuestionBankSearchResult]
    generated_question: GeneratedRAGQuestion