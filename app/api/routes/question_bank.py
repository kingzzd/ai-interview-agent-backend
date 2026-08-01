from __future__ import annotations

from fastapi import APIRouter

from app.core.exceptions import AppError
from app.schemas.question_bank import (
    QuestionBankSearchRequest,
    QuestionBankSearchResult,
    RAGQuestionGenerateRequest,
    RAGQuestionGenerateResponse,
)
from app.schemas.response import ApiResponse, success_response
from app.services.chroma_vector_store import search_question_bank_with_chroma
from app.services.rag_question_generator import (
    RAGQuestionGeneratorError,
    generate_question_with_rag,
)


# =========================
# Router 区：题库 RAG 接口分组
# =========================

router = APIRouter(
    prefix="/question-bank",
    tags=["question-bank"],
)


# =========================
# 接口区：题库检索
# =========================

@router.post("/search", response_model=ApiResponse[list[QuestionBankSearchResult]])
def search_question_bank_api(
    request: QuestionBankSearchRequest,
) -> ApiResponse[list[QuestionBankSearchResult]]:
    """检索题库文档。"""
    try:
        results = search_question_bank_with_chroma(
            query=request.query,
            top_k=request.top_k,
            skill=request.skill,
        )
    except ValueError as exc:
        raise AppError(
            code=8201,
            message=str(exc),
        ) from exc

    return success_response(data=results)


# =========================
# 接口区：RAG 出题
# =========================

@router.post("/rag-generate", response_model=ApiResponse[RAGQuestionGenerateResponse])
def generate_rag_question_api(
    request: RAGQuestionGenerateRequest,
) -> ApiResponse[RAGQuestionGenerateResponse]:
    """基于题库 RAG 生成面试题。"""
    try:
        result = generate_question_with_rag(
            user_requirement=request.requirement,
            top_k=request.top_k,
            skill=request.skill,
        )
    except RAGQuestionGeneratorError as exc:
        raise AppError(
            code=8202,
            message=str(exc),
        ) from exc
    except ValueError as exc:
        raise AppError(
            code=8203,
            message=str(exc),
        ) from exc

    return success_response(data=result)