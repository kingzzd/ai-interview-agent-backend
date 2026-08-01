from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class AnswerResultInput(BaseModel):
    """单道面试题的评分结果。"""

    # forbid 表示拒绝模型中没有定义的未知字段。
    model_config = ConfigDict(extra="forbid")

    score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="0-100 为有效评分，None 表示评分降级",
    )
    strengths: list[str] = Field(
        default_factory=list,
        description="候选人在本题中体现的优势",
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="候选人在本题中需要提升的内容",
    )
    suggestions: list[str] = Field(
        default_factory=list,
        description="针对候选人的改进建议",
    )


class MatchResultInput(BaseModel):
    """候选人与岗位的匹配结果。"""

    model_config = ConfigDict(extra="forbid")

    score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="岗位匹配分数",
    )
    strengths: list[str] = Field(
        default_factory=list,
        description="候选人的岗位匹配优势",
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="候选人的岗位匹配短板",
    )


class InterviewReportRequest(BaseModel):
    """生成面试报告的 HTTP 请求结构。"""

    model_config = ConfigDict(extra="forbid")

    candidate_name: str = Field(
        min_length=1,
        max_length=100,
        description="候选人姓名",
    )
    match_result: MatchResultInput
    answer_results: list[AnswerResultInput] = Field(
        min_length=1,
        description="需要聚合的单题评分结果",
    )

    @field_validator("candidate_name")
    @classmethod
    def validate_candidate_name(cls, value: str) -> str:
        """清理姓名，并拒绝纯空白字符串。"""
        cleaned_value = value.strip()

        if not cleaned_value:
            raise ValueError("候选人姓名不能为空")

        return cleaned_value


class ReportStatisticsResponse(BaseModel):
    """面试报告中的统计数据。"""

    model_config = ConfigDict(extra="forbid")

    total_answers: int = Field(
        ge=0,
        description="回答总数",
    )
    scored_answers: int = Field(
        ge=0,
        description="有效评分数量",
    )
    fallback_answers: int = Field(
        ge=0,
        description="降级评分数量",
    )
    overall_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="有效评分的平均分",
    )
    highest_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="最高有效评分",
    )
    lowest_score: float | None = Field(
        default=None,
        ge=0,
        le=100,
        description="最低有效评分",
    )
    strengths: list[str] = Field(
        default_factory=list,
        description="候选人主要优势",
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="候选人主要薄弱项",
    )
    suggestions: list[str] = Field(
        default_factory=list,
        description="候选人的改进建议",
    )
    system_warnings: list[str] = Field(
        default_factory=list,
        description="评分过程中的系统异常",
    )


class InterviewReportData(BaseModel):
    """报告接口成功返回的业务数据。"""

    model_config = ConfigDict(extra="forbid")

    candidate_name: str
    statistics: ReportStatisticsResponse
    report_markdown: str
    status: str
    trace: list[str]