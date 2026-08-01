from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import (
    chat,
    conversations,
    health,
    interview_reports,
    interviews,
    job,
    question_bank,
    resume,
)
from app.core.config import settings
from app.core.exceptions import AppError


app = FastAPI(
    title=settings.app_name,
    description="AI Agent 后端服务骨架",
    version=settings.app_version,
)


@app.exception_handler(AppError)
def app_error_handler(
    request: Request,
    exc: AppError,
) -> JSONResponse:
    """统一处理业务异常。"""
    return JSONResponse(
        status_code=400,
        content={
            "code": exc.code,
            "message": exc.message,
            "data": None,
        },
    )


@app.get("/")
def read_root() -> dict[str, str]:
    """根路径接口，用来返回服务欢迎信息。"""
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": settings.app_version,
    }


app.include_router(health.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(resume.router)
app.include_router(job.router)
app.include_router(interviews.router)
app.include_router(question_bank.router)
app.include_router(interview_reports.router)