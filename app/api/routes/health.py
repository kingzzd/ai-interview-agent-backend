from fastapi import APIRouter

from app.core.config import settings
from app.schemas.response import ApiResponse, success_response

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=ApiResponse[dict[str, str]])
def health_check() -> ApiResponse[dict[str, str]]:
    """健康检查接口。"""
    return success_response(
        data={
            "status": "ok",
            "app_name": settings.app_name,
            "version": settings.app_version,
        }
    )