from pydantic import BaseModel, Field


class GeneratedReportResponse(BaseModel):
    """LLM 生成的面试报告结构。"""

    overall_score: int = Field(ge=0, le=100)
    summary: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class InterviewReportResponse(BaseModel):
    """面试报告响应体。"""

    id: int
    interview_session_id: int
    overall_score: int
    summary: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    created_at: str