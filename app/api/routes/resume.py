from fastapi import APIRouter

from app.schemas.response import ApiResponse, success_response
from app.schemas.resume import ResumeParseRequest, ResumeParseResponse
from app.services.resume_parser import parse_resume_with_llm

router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("/parse", response_model=ApiResponse[ResumeParseResponse])
def parse_resume(request: ResumeParseRequest) -> ApiResponse[ResumeParseResponse]:
    """解析简历文本，调用真实 LLM 返回结构化结果。"""
    result = parse_resume_with_llm(request.resume_text)
    return success_response(data=result)