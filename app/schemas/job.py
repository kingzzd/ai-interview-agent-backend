from pydantic import BaseModel, Field

from app.schemas.resume import ResumeParseResponse


class JobParseRequest(BaseModel):
    """岗位 JD 解析请求体。"""

    job_text: str = Field(
        min_length=20,
        description="岗位 JD 文本",
        examples=[
            "AI Agent 开发实习生，要求熟悉 Python、FastAPI、LLM API，有 RAG 或 Agent 项目经验优先。"
        ],
    )


class JobParseResponse(BaseModel):
    """岗位 JD 解析响应体。"""

    title: str
    responsibilities: list[str] = Field(default_factory=list)
    required_skills: list[str] = Field(default_factory=list)
    nice_to_have_skills: list[str] = Field(default_factory=list)
    experience_requirements: str
    summary: str


class JobMatchRequest(BaseModel):
    """岗位匹配请求体。"""

    resume: ResumeParseResponse
    job: JobParseResponse


class JobMatchResponse(BaseModel):
    """岗位匹配响应体。"""

    score: int = Field(ge=0, le=100)
    reasons: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)