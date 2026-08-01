from pydantic import BaseModel, Field


class GenerateQuestionsRequest(BaseModel):
    """生成面试题请求体。"""

    count: int = Field(
        default=5,
        ge=1,
        le=10,
        description="生成题目数量",
    )


class InterviewQuestionResponse(BaseModel):
    """面试题响应体。"""

    id: int
    interview_session_id: int
    question: str
    question_type: str
    skill: str
    difficulty: str
    reference_answer: str
    scoring_points: list[str] = Field(default_factory=list)
    created_at: str


class GeneratedQuestionItem(BaseModel):
    """LLM 生成的单道题结构。"""

    question: str
    question_type: str
    skill: str
    difficulty: str
    reference_answer: str
    scoring_points: list[str] = Field(default_factory=list)


class GeneratedQuestionsResponse(BaseModel):
    """LLM 生成的题目列表结构。"""

    questions: list[GeneratedQuestionItem] = Field(default_factory=list)