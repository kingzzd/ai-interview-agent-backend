from typing import Generic, TypeVar

from pydantic import BaseModel


T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一 API 响应格式。"""

    code: int
    message: str
    data: T | None = None


def success_response(data: T | None = None, message: str = "success") -> ApiResponse[T]:
    """创建统一成功响应。"""
    return ApiResponse(
        code=0,
        message=message,
        data=data,
    )