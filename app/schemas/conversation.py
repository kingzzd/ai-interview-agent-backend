from pydantic import BaseModel, Field


class ConversationCreate(BaseModel):
    """创建会话请求体。"""

    title: str = Field(
        min_length=1,
        description="会话标题",
        examples=["第一场模拟面试"],
    )


class ConversationResponse(BaseModel):
    """会话响应体。"""

    id: int
    title: str
    created_at: str