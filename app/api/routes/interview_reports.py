from fastapi import APIRouter
from pydantic import ValidationError

from app.core.exceptions import AppError
from app.graphs.interview_report_workflow import (
    InterviewReportWorkflowError,
    run_interview_report_workflow,
)
from app.schemas.interview_report import (
    InterviewReportData,
    InterviewReportRequest,
)
from app.schemas.response import (
    ApiResponse,
    success_response,
)


router = APIRouter(
    prefix="/interview-reports",
    tags=["interview-reports"],
)


@router.post(
    "/generate",
    response_model=ApiResponse[InterviewReportData],
)
def generate_interview_report(
    request: InterviewReportRequest,
) -> ApiResponse[InterviewReportData]:
    """根据结构化评分结果生成即时面试报告。"""
    try:
        # 将 Pydantic 对象转换为 LangGraph 使用的字典。
        workflow_result = run_interview_report_workflow(
            candidate_name=request.candidate_name,
            match_result=request.match_result.model_dump(),
            answer_results=[
                item.model_dump()
                for item in request.answer_results
            ],
        )

        # 使用响应模型再次校验工作流输出。
        report_data = InterviewReportData(
            candidate_name=workflow_result[
                "candidate_name"
            ],
            statistics=workflow_result["statistics"],
            report_markdown=workflow_result[
                "report_markdown"
            ],
            status=workflow_result["status"],
            trace=workflow_result["trace"],
        )
    except InterviewReportWorkflowError as exc:
        raise AppError(
            code=9201,
            message=str(exc),
        ) from exc
    except (KeyError, ValidationError) as exc:
        raise AppError(
            code=9202,
            message=f"面试报告结果结构异常：{exc}",
        ) from exc

    return success_response(data=report_data)