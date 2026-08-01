from pydantic import BaseModel, Field


class ResumeParseRequest(BaseModel):
    """简历解析请求体。"""

    resume_text: str = Field(
        min_length=20,
        description="用户粘贴的简历文本",
        examples=[
            "张三，本科，计算机科学与技术，熟悉 Python、FastAPI，做过 AI 面试系统项目。"
        ],
    )


class ResumeProject(BaseModel):
    """简历中的项目经历。"""

    name: str
    description: str
    technologies: list[str] = Field(default_factory=list)


class ResumeExperience(BaseModel):
    """简历中的工作或实习经历。"""

    company: str
    role: str
    description: str


class ResumeParseResponse(BaseModel):
    """简历解析响应体。"""

    name: str
    education: str
    skills: list[str] = Field(default_factory=list)
    projects: list[ResumeProject] = Field(default_factory=list)
    experiences: list[ResumeExperience] = Field(default_factory=list)
    summary: str