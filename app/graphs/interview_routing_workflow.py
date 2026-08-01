from typing import Any, Literal, TypedDict, cast

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from app.agents.tool_registry import (
    generate_question_tool,
    match_job_tool,
)
from app.graphs.interview_state import InterviewState
from app.graphs.simple_workflow import (
    InterviewWorkflowError,
    prepare_interview_node,
    validate_resume_node,
)


class TemporaryJobMatchError(ConnectionError):
    """表示可以通过重试恢复的临时岗位匹配错误。"""


class MatchRetryState(TypedDict, total=False):
    """岗位匹配重试子图的状态。"""

    resume_summary: str
    job_description: str
    match_result: dict[str, Any]


def validate_match_score(score: object) -> float:
    """校验岗位匹配工具返回的分数。"""
    if isinstance(score, bool) or not isinstance(
        score,
        (int, float),
    ):
        raise InterviewWorkflowError(
            "岗位匹配结果缺少有效分数"
        )

    if not 0 <= score <= 100:
        raise InterviewWorkflowError(
            "岗位匹配分数必须在 0 到 100 之间"
        )

    return float(score)


def match_job_retry_node(
    state: MatchRetryState,
) -> dict[str, Any]:
    """调用岗位匹配工具，由子图负责自动重试。"""
    match_result = match_job_tool(
        resume_summary=state["resume_summary"],
        job_description=state["job_description"],
    )

    validate_match_score(
        match_result.get("score")
    )

    return {
        "match_result": match_result,
    }


def build_match_job_retry_graph() -> Any:
    """构建只负责岗位匹配重试的子图。"""
    builder = StateGraph(MatchRetryState)

    builder.add_node(
        "call_match_job",
        match_job_retry_node,
        retry_policy=RetryPolicy(
            initial_interval=0.01,
            backoff_factor=1.0,
            max_interval=0.01,
            max_attempts=3,
            jitter=False,
            retry_on=(
                ConnectionError,
                TimeoutError,
            ),
        ),
    )

    builder.add_edge(
        START,
        "call_match_job",
    )
    builder.add_edge(
        "call_match_job",
        END,
    )

    return builder.compile()


match_job_retry_graph = (
    build_match_job_retry_graph()
)


def match_job_node(
    state: InterviewState,
) -> dict[str, Any]:
    """校验输入，运行岗位匹配重试子图。"""
    resume_summary = state.get(
        "resume_summary",
        "",
    ).strip()
    job_description = state.get(
        "job_description",
        "",
    ).strip()

    if not resume_summary:
        raise InterviewWorkflowError(
            "简历摘要不能为空"
        )

    if not job_description:
        raise InterviewWorkflowError(
            "岗位描述不能为空"
        )

    try:
        retry_result = match_job_retry_graph.invoke(
            {
                "resume_summary": resume_summary,
                "job_description": job_description,
            }
        )
    except (ConnectionError, TimeoutError) as exc:
        return {
            "match_result": {},
            "match_status": "failed",
            "error_message": str(exc),
            "status": "match_failed",
            "trace": ["match_job_failed"],
        }

    return {
        "match_result": retry_result["match_result"],
        "match_status": "success",
        "error_message": "",
        "status": "job_matched",
        "trace": ["match_job"],
    }


def route_after_match(
    state: InterviewState,
) -> Literal[
    "fallback_question",
    "targeted_question",
    "standard_question",
]:
    """根据匹配状态和分数决定出题路线。"""
    if state.get("match_status") == "failed":
        return "fallback_question"

    match_result = state.get(
        "match_result",
        {},
    )
    score = validate_match_score(
        match_result.get("score")
    )

    if score < 70:
        return "targeted_question"

    return "standard_question"


def infer_target_skill(
    state: InterviewState,
) -> str:
    """从岗位匹配短板中推断重点技能。"""
    match_result = state.get(
        "match_result",
        {},
    )
    weaknesses = match_result.get(
        "weaknesses",
        [],
    )

    if not isinstance(weaknesses, list):
        return "综合项目能力"

    weakness_text = " ".join(
        str(item) for item in weaknesses
    ).lower()

    skill_keywords = (
        ("rag", "RAG"),
        ("agent", "Agent"),
        ("fastapi", "FastAPI"),
        ("python", "Python"),
    )

    for keyword, skill in skill_keywords:
        if keyword in weakness_text:
            return skill

    return "综合项目能力"


def targeted_question_node(
    state: InterviewState,
) -> dict[str, Any]:
    """根据候选人短板生成专项题。"""
    skill = infer_target_skill(state)

    question_result = generate_question_tool(
        skill=skill,
        difficulty="medium",
    )

    return {
        "question_type": "targeted",
        "generated_question": question_result["question"],
        "question_result": question_result,
        "status": "question_generated",
        "trace": ["targeted_question"],
    }


def standard_question_node(
    state: InterviewState,
) -> dict[str, Any]:
    """为高匹配候选人生成综合题。"""
    question_result = generate_question_tool(
        skill="综合项目能力",
        difficulty="medium",
    )

    return {
        "question_type": "standard",
        "generated_question": question_result["question"],
        "question_result": question_result,
        "status": "question_generated",
        "trace": ["standard_question"],
    }


def fallback_question_node(
    state: InterviewState,
) -> dict[str, Any]:
    """岗位匹配服务不可用时返回固定降级题目。"""
    question_result = {
        "question": (
            "请介绍一个你最熟悉的 Python 项目，"
            "并说明其中的技术难点。"
        ),
        "skill": "Python",
        "difficulty": "easy",
        "source": "fallback",
    }

    return {
        "question_type": "fallback",
        "generated_question": question_result["question"],
        "question_result": question_result,
        "status": "fallback",
        "trace": ["fallback_question"],
    }


def build_interview_routing_workflow() -> Any:
    """构建带重试和降级能力的面试工作流。"""
    builder = StateGraph(InterviewState)

    builder.add_node(
        "validate_resume",
        validate_resume_node,
    )
    builder.add_node(
        "prepare_interview",
        prepare_interview_node,
    )
    builder.add_node(
        "match_job",
        match_job_node,
    )
    builder.add_node(
        "targeted_question",
        targeted_question_node,
    )
    builder.add_node(
        "standard_question",
        standard_question_node,
    )
    builder.add_node(
        "fallback_question",
        fallback_question_node,
    )

    builder.add_edge(
        START,
        "validate_resume",
    )
    builder.add_edge(
        "validate_resume",
        "prepare_interview",
    )
    builder.add_edge(
        "prepare_interview",
        "match_job",
    )

    builder.add_conditional_edges(
        "match_job",
        route_after_match,
        {
            "fallback_question": "fallback_question",
            "targeted_question": "targeted_question",
            "standard_question": "standard_question",
        },
    )

    builder.add_edge(
        "fallback_question",
        END,
    )
    builder.add_edge(
        "targeted_question",
        END,
    )
    builder.add_edge(
        "standard_question",
        END,
    )

    return builder.compile()


interview_routing_workflow = (
    build_interview_routing_workflow()
)


def run_interview_routing_workflow(
    resume_text: str,
    job_description: str,
) -> InterviewState:
    """运行带重试和降级能力的面试工作流。"""
    result = interview_routing_workflow.invoke(
        {
            "resume_text": resume_text,
            "job_description": job_description,
            "trace": [],
        }
    )

    return cast(
        InterviewState,
        result,
    )