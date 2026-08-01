import operator
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class RoutingState(TypedDict):
    """条件路由工作流中的共享状态。"""

    match_score: int
    question_type: str
    generated_question: str
    trace: Annotated[list[str], operator.add]


def validate_score_node(
    state: RoutingState,
) -> dict[str, object]:
    """校验岗位匹配分数是否合法。"""
    score = state["match_score"]

    if not 0 <= score <= 100:
        raise ValueError(
            "岗位匹配分数必须在 0 到 100 之间"
        )

    return {
        "trace": ["validate_score"],
    }


def route_by_score(
    state: RoutingState,
) -> Literal[
    "targeted_question",
    "standard_question",
]:
    """根据岗位匹配分数选择出题路线。"""
    if state["match_score"] < 70:
        return "targeted_question"

    return "standard_question"


def targeted_question_node(
    state: RoutingState,
) -> dict[str, object]:
    """生成针对候选人短板的专项面试题。"""
    return {
        "question_type": "targeted",
        "generated_question": (
            "请说明 RAG 检索结果"
            "如何注入大模型上下文。"
        ),
        "trace": ["targeted_question"],
    }


def standard_question_node(
    state: RoutingState,
) -> dict[str, object]:
    """生成考察整体项目能力的综合面试题。"""
    return {
        "question_type": "standard",
        "generated_question": (
            "请介绍 AI-Interview 项目的"
            "完整业务链路。"
        ),
        "trace": ["standard_question"],
    }


def build_routing_graph():
    """创建并编译条件路由状态图。"""
    builder = StateGraph(RoutingState)

    builder.add_node(
        "validate_score",
        validate_score_node,
    )
    builder.add_node(
        "targeted_question",
        targeted_question_node,
    )
    builder.add_node(
        "standard_question",
        standard_question_node,
    )

    builder.add_edge(
        START,
        "validate_score",
    )

    builder.add_conditional_edges(
        "validate_score",
        route_by_score,
        {
            "targeted_question": "targeted_question",
            "standard_question": "standard_question",
        },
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


routing_graph = build_routing_graph()