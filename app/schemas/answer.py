from pydantic import BaseModel, Field


class AnswerSubmitRequest(BaseModel):
    """提交回答请求体。"""

    answer: str = Field(
        min_length=1,
        description="用户对面试题的回答",
    )


class AnswerScoreResponse(BaseModel):
    """AI 评分结果结构。"""

    score: int = Field(ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class InterviewAnswerResponse(BaseModel):
    """面试回答记录响应体。"""

    id: int
    interview_question_id: int
    answer: str
    score: int
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    created_at: str