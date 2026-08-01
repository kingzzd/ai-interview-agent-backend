import operator
import re
from typing import (
    Annotated,
    Any,
    Callable,
    Literal,
    TypedDict,
)

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from app.core.exceptions import AppError
from app.schemas.answer import AnswerScoreResponse
from app.services.answer_scorer import (
    score_answer_with_llm,
)


class AnswerScoringWorkflowError(Exception):
    """回答评分工作流业务异常。"""


class TemporaryScoringError(ConnectionError):
    """可以通过重试恢复的临时评分错误。"""


class AnswerScoringState(TypedDict, total=False):
    """回答评分工作流共享状态。"""

    question: dict[str, Any]
    answer: str
    normalized_answer: str
    score_result: dict[str, Any]
    score_status: str
    error_message: str
    status: str
    trace: Annotated[list[str], operator.add]


class ScoringRetryState(TypedDict, total=False):
    """评分重试子图状态。"""

    question: dict[str, Any]
    answer: str
    score_result: dict[str, Any]


ScoreHandler = Callable[
    [dict[str, Any], str],
    AnswerScoreResponse,
]


REQUIRED_QUESTION_FIELDS = (
    "question",
    "question_type",
    "skill",
    "difficulty",
    "reference_answer",
    "scoring_points",
)


def validate_answer_node(
    state: AnswerScoringState,
) -> dict[str, object]:
    """校验题目和候选人回答。"""
    question = state.get("question", {})
    answer = state.get("answer", "").strip()

    if not answer:
        raise AnswerScoringWorkflowError(
            "候选人回答不能为空"
        )

    missing_fields = [
        field
        for field in REQUIRED_QUESTION_FIELDS
        if field not in question
    ]

    if missing_fields:
        field_text = ", ".join(missing_fields)
        raise AnswerScoringWorkflowError(
            f"面试题缺少必要字段：{field_text}"
        )

    if not isinstance(
        question.get("scoring_points"),
        list,
    ):
        raise AnswerScoringWorkflowError(
            "评分点必须是列表"
        )

    return {
        "normalized_answer": answer,
        "status": "answer_validated",
        "trace": ["validate_answer"],
    }


def is_retryable_scoring_error(
    exc: Exception,
) -> bool:
    """判断评分异常是否适合重试。"""
    if isinstance(
        exc,
        TemporaryScoringError,
    ):
        return True

    if not isinstance(exc, AppError):
        return False

    # 网络请求失败或模型返回格式异常，重新调用可能恢复。
    if exc.code in {
        5002,
        5003,
        8101,
        8102,
    }:
        return True

    # HTTP 429 和 5xx 通常属于临时服务错误。
    if exc.code == 5001:
        return (
            "HTTP 429" in exc.message
            or re.search(
                r"HTTP 5\d{2}",
                exc.message,
            )
            is not None
        )

    # 配置错误、鉴权错误等不应盲目重试。
    return False


def build_scoring_retry_graph(
    scorer: ScoreHandler,
) -> Any:
    """构建只负责调用评分器的重试子图。"""

    def call_scorer_node(
        state: ScoringRetryState,
    ) -> dict[str, object]:
        """调用评分器并检查返回类型。"""
        score_response = scorer(
            state["question"],
            state["answer"],
        )

        if not isinstance(
            score_response,
            AnswerScoreResponse,
        ):
            raise AnswerScoringWorkflowError(
                "评分器必须返回 AnswerScoreResponse"
            )

        return {
            "score_result": (
                score_response.model_dump()
            )
        }

    builder = StateGraph(
        ScoringRetryState
    )

    builder.add_node(
        "call_scorer",
        call_scorer_node,
        retry_policy=RetryPolicy(
            initial_interval=0.01,
            backoff_factor=1.0,
            max_interval=0.01,
            max_attempts=3,
            jitter=False,
            retry_on=is_retryable_scoring_error,
        ),
    )

    builder.add_edge(
        START,
        "call_scorer",
    )
    builder.add_edge(
        "call_scorer",
        END,
    )

    return builder.compile()


def build_answer_scoring_workflow(
    scorer: ScoreHandler = score_answer_with_llm,
) -> Any:
    """构建带重试和降级能力的评分工作流。"""
    retry_graph = build_scoring_retry_graph(
        scorer
    )

    def score_answer_node(
        state: AnswerScoringState,
    ) -> dict[str, object]:
        """运行评分重试子图。"""
        try:
            retry_result = retry_graph.invoke(
                {
                    "question": state["question"],
                    "answer": state[
                        "normalized_answer"
                    ],
                }
            )
        except Exception as exc:
            if not is_retryable_scoring_error(
                exc
            ):
                raise

            return {
                "score_status": "failed",
                "error_message": str(exc),
                "status": "score_failed",
                "trace": [
                    "score_answer_failed"
                ],
            }

        return {
            "score_result": retry_result[
                "score_result"
            ],
            "score_status": "success",
            "error_message": "",
            "status": "answer_scored",
            "trace": ["score_answer"],
        }

    def route_after_score(
        state: AnswerScoringState,
    ) -> Literal["success", "fallback"]:
        """根据评分状态决定是否降级。"""
        if state.get(
            "score_status"
        ) == "failed":
            return "fallback"

        return "success"

    def fallback_score_node(
        state: AnswerScoringState,
    ) -> dict[str, object]:
        """生成明确标记的降级评分结果。"""
        return {
            "score_result": {
                "score": None,
                "strengths": [],
                "weaknesses": [
                    "AI 评分服务暂时不可用"
                ],
                "suggestions": [
                    "请稍后重新提交评分"
                ],
                "source": "fallback",
            },
            "status": "fallback",
            "trace": ["fallback_score"],
        }

    builder = StateGraph(
        AnswerScoringState
    )

    builder.add_node(
        "validate_answer",
        validate_answer_node,
    )
    builder.add_node(
        "score_answer",
        score_answer_node,
    )
    builder.add_node(
        "fallback_score",
        fallback_score_node,
    )

    builder.add_edge(
        START,
        "validate_answer",
    )
    builder.add_edge(
        "validate_answer",
        "score_answer",
    )

    builder.add_conditional_edges(
        "score_answer",
        route_after_score,
        {
            "success": END,
            "fallback": "fallback_score",
        },
    )

    builder.add_edge(
        "fallback_score",
        END,
    )

    return builder.compile()


answer_scoring_workflow = (
    build_answer_scoring_workflow()
)


def run_answer_scoring_workflow(
    question: dict[str, Any],
    answer: str,
) -> AnswerScoringState:
    """使用真实 LLM 运行评分工作流。"""
    return answer_scoring_workflow.invoke(
        {
            "question": question,
            "answer": answer,
            "trace": [],
        }
    )