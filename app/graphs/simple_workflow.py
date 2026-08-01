from typing import Any, cast

from langgraph.graph import END, START, StateGraph

from app.graphs.interview_state import InterviewState


class InterviewWorkflowError(Exception):
    """AI-Interview 工作流相关业务错误。"""


def validate_resume_node(
    state: InterviewState,
) -> dict[str, Any]:
    """校验并标准化简历文本。"""
    resume_text = state.get(
        "resume_text",
        "",
    )
    normalized_text = resume_text.strip()

    if not normalized_text:
        raise InterviewWorkflowError(
            "简历文本不能为空"
        )

    return {
        "normalized_resume_text": normalized_text,
        "status": "resume_validated",
        "trace": ["validate_resume"],
    }


def prepare_interview_node(
    state: InterviewState,
) -> dict[str, Any]:
    """根据标准化简历生成最小摘要。"""
    normalized_text = state.get(
        "normalized_resume_text",
        "",
    )

    if not normalized_text:
        raise InterviewWorkflowError(
            "缺少标准化简历文本"
        )

    resume_length = len(normalized_text)

    summary = (
        f"候选人简历已读取，共 {resume_length} 个字符"
    )

    return {
        "resume_summary": summary,
        "status": "ready",
        "trace": ["prepare_interview"],
    }


def build_simple_workflow() -> Any:
    """构建并编译最小 LangGraph 工作流。"""
    builder = StateGraph(InterviewState)

    # 注册工作流中的两个业务节点。
    builder.add_node(
        "validate_resume",
        validate_resume_node,
    )
    builder.add_node(
        "prepare_interview",
        prepare_interview_node,
    )

    # 定义固定执行顺序。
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
        END,
    )

    return builder.compile()


# 模块加载时构建一次，后续可以重复调用。
simple_workflow = build_simple_workflow()


def run_simple_workflow(
    resume_text: str,
) -> InterviewState:
    """运行最小 AI-Interview LangGraph 工作流。"""
    result = simple_workflow.invoke(
        {
            "resume_text": resume_text,
            "trace": [],
        }
    )

    return cast(
        InterviewState,
        result,
    )