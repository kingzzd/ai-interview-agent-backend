from pydantic import BaseModel, Field


class InterviewSessionCreate(BaseModel):
    """创建面试会话请求体。"""

    match_result_id: int
    title: str = Field(
        min_length=1,
        description="面试会话标题",
        examples=["张三 - AI Agent 模拟面试"],
    )


class InterviewSessionResponse(BaseModel):
    """面试会话响应体。"""

    id: int
    match_result_id: int
    title: str
    status: str
    created_at: str