import operator
from typing import Annotated, Any, TypedDict


class InterviewState(TypedDict, total=False):
    """AI-Interview LangGraph 共享状态。"""

    # 用户输入
    resume_text: str
    job_description: str

    # 简历处理结果
    normalized_resume_text: str
    resume_summary: str

    # 岗位匹配结果
    match_result: dict[str, Any]
    match_status: str
    error_message: str

    # 出题结果
    question_type: str
    generated_question: str
    question_result: dict[str, Any]

    # 工作流控制信息
    status: str

    # Reducer 会累积各节点返回的执行轨迹
    trace: Annotated[list[str], operator.add]