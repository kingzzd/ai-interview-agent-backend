from typing import Any

from pydantic import BaseModel, Field

from app.agents.function_calling import ToolCall
from app.agents.tool_executor import execute_tool_call


class ReActAgentError(Exception):
    """ReAct Agent 输入或运行过程中的业务错误。"""


class ReActStep(BaseModel):
    """ReAct 循环中的一轮执行记录。"""

    iteration: int = Field(
        ...,
        description="当前循环轮次",
    )
    decision_summary: str = Field(
        ...,
        description="当前步骤的可审计决策摘要",
    )
    action: dict[str, Any] = Field(
        ...,
        description="当前步骤调用的工具及参数",
    )
    observation: dict[str, Any] = Field(
        ...,
        description="工具执行后返回的观察结果",
    )


class ReActRunResult(BaseModel):
    """ReAct Agent 的完整运行结果。"""

    success: bool = Field(
        ...,
        description="任务是否成功完成",
    )
    steps: list[ReActStep] = Field(
        default_factory=list,
        description="全部 ReAct 执行步骤",
    )
    final_result: dict[str, Any] | None = Field(
        default=None,
        description="最终生成的面试题",
    )
    error: str | None = Field(
        default=None,
        description="任务失败时的错误信息",
    )


def validate_inputs(
    resume_text: str,
    job_description: str,
    max_steps: int,
) -> None:
    """校验 Agent 输入和最大执行步数。"""
    if not resume_text.strip():
        raise ReActAgentError("简历文本不能为空")

    if not job_description.strip():
        raise ReActAgentError("岗位描述不能为空")

    if max_steps < 1:
        raise ReActAgentError("最大执行步数必须大于等于 1")


def infer_target_skill(
    match_result: dict[str, Any],
) -> str:
    """根据岗位匹配短板选择需要考察的技能。"""
    weaknesses = match_result.get("weaknesses", [])

    weakness_text = " ".join(
        str(item)
        for item in weaknesses
    )

    if "RAG" in weakness_text.upper():
        return "RAG"

    if "AGENT" in weakness_text.upper():
        return "Agent"

    return "Python"


def plan_next_action(
    state: dict[str, Any],
    resume_text: str,
    job_description: str,
) -> tuple[ToolCall | None, str]:
    """根据当前状态决定下一步调用哪个工具。"""
    if "parsed_resume" not in state:
        return (
            ToolCall(
                tool_name="parse_resume",
                arguments={
                    "resume_text": resume_text,
                },
            ),
            "当前还没有简历解析结果，需要先解析候选人简历。",
        )

    if "match_result" not in state:
        parsed_resume = state["parsed_resume"]

        return (
            ToolCall(
                tool_name="match_job",
                arguments={
                    "resume_summary": parsed_resume["summary"],
                    "job_description": job_description,
                },
            ),
            "已经获得简历摘要，下一步需要计算岗位匹配结果。",
        )

    if "generated_question" not in state:
        skill = infer_target_skill(
            state["match_result"]
        )

        return (
            ToolCall(
                tool_name="generate_question",
                arguments={
                    "skill": skill,
                    "difficulty": "medium",
                },
            ),
            f"已经获得岗位短板，下一步生成 {skill} 专项面试题。",
        )

    return None, "面试题已经生成，任务完成。"


def update_state(
    state: dict[str, Any],
    tool_call: ToolCall,
    tool_result: dict[str, Any],
) -> None:
    """根据工具名称把执行结果保存到对应状态字段。"""
    if tool_call.tool_name == "parse_resume":
        state["parsed_resume"] = tool_result
    elif tool_call.tool_name == "match_job":
        state["match_result"] = tool_result
    elif tool_call.tool_name == "generate_question":
        state["generated_question"] = tool_result


def run_interview_react_agent(
    resume_text: str,
    job_description: str,
    max_steps: int = 3,
) -> ReActRunResult:
    """运行简历解析、岗位匹配和专项出题工作流。"""
    try:
        validate_inputs(
            resume_text=resume_text,
            job_description=job_description,
            max_steps=max_steps,
        )
    except ReActAgentError as exc:
        return ReActRunResult(
            success=False,
            steps=[],
            final_result=None,
            error=str(exc),
        )

    state: dict[str, Any] = {}
    steps: list[ReActStep] = []

    for iteration in range(1, max_steps + 1):
        tool_call, decision_summary = plan_next_action(
            state=state,
            resume_text=resume_text,
            job_description=job_description,
        )

        if tool_call is None:
            break

        execution_result = execute_tool_call(
            tool_call
        )

        steps.append(
            ReActStep(
                iteration=iteration,
                decision_summary=decision_summary,
                action=tool_call.model_dump(),
                observation=execution_result.model_dump(),
            )
        )

        if not execution_result.success:
            return ReActRunResult(
                success=False,
                steps=steps,
                final_result=None,
                error=execution_result.error,
            )

        update_state(
            state=state,
            tool_call=tool_call,
            tool_result=execution_result.result,
        )

    generated_question = state.get(
        "generated_question"
    )

    if generated_question is None:
        return ReActRunResult(
            success=False,
            steps=steps,
            final_result=None,
            error=(
                f"达到最大执行步数 {max_steps}，任务尚未完成"
            ),
        )

    return ReActRunResult(
        success=True,
        steps=steps,
        final_result=generated_question,
        error=None,
    )