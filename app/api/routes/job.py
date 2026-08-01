from fastapi import APIRouter

from app.db.database import init_db, list_match_results, save_match_result
from app.schemas.job import (
    JobMatchRequest,
    JobParseRequest,
    JobParseResponse,
)
from app.schemas.match import SavedMatchResultResponse
from app.schemas.response import ApiResponse, success_response
from app.services.job_parser import (
    match_resume_and_job_with_llm,
    parse_job_with_llm,
)

router = APIRouter(prefix="/job", tags=["job"])


@router.post("/parse", response_model=ApiResponse[JobParseResponse])
def parse_job(request: JobParseRequest) -> ApiResponse[JobParseResponse]:
    """解析岗位 JD，调用真实 LLM 返回结构化结果。"""
    result = parse_job_with_llm(request.job_text)
    return success_response(data=result)


@router.post("/match", response_model=ApiResponse[SavedMatchResultResponse])
def match_job(request: JobMatchRequest) -> ApiResponse[SavedMatchResultResponse]:
    """分析简历和岗位 JD 的匹配程度，并保存结果。"""
    init_db()

    match_result = match_resume_and_job_with_llm(request.resume, request.job)

    saved_result = save_match_result(
        resume=request.resume.model_dump(),
        job=request.job.model_dump(),
        match=match_result.model_dump(),
    )

    return success_response(data=SavedMatchResultResponse(**saved_result))


@router.get("/matches", response_model=ApiResponse[list[SavedMatchResultResponse]])
def list_matches() -> ApiResponse[list[SavedMatchResultResponse]]:
    """查询历史岗位匹配结果。"""
    init_db()
    results = [SavedMatchResultResponse(**item) for item in list_match_results()]
    return success_response(data=results)