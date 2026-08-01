from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """聊天接口请求体。"""

    message: str = Field(
        min_length=1,
        description="用户输入的问题或消息",
        examples=["请用一句话解释 FastAPI"],
    )


class ChatResponse(BaseModel):
    """聊天接口响应体。"""

    answer: str = Field(
        description="后端返回的模拟回答",
        examples=["这是一个模拟回答。"],
    )