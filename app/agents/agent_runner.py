from typing import Any

from pydantic import BaseModel, Field

from app.agents.function_calling import ToolCall
from app.agents.simple_agent import SimpleAgentError, plan_tool_call
from app.agents.tool_executor import (
    ToolExecutionResult,
    execute_tool_call,
)


class AgentStep(BaseModel):
    """Agent 执行过程中的一个步骤。"""

    step_name: str = Field(
        ...,
        description="步骤名称，例如 input、planning、execution",
    )
    description: str = Field(
        ...,
        description="该步骤完成了什么工作",
    )
    tool_call: dict[str, Any] | None = Field(
        default=None,
        description="规划阶段生成的工具调用",
    )
    tool_result: dict[str, Any] | None = Field(
        default=None,
        description="执行阶段返回的工具结果",
    )


class AgentRunResult(BaseModel):
    """包含完整执行轨迹的 Agent 运行结果。"""

    message: str = Field(
        ...,
        description="用户的原始输入",
    )
    success: bool = Field(
        ...,
        description="Agent 是否成功完成任务",
    )
    steps: list[AgentStep] = Field(
        default_factory=list,
        description="Agent 的执行步骤",
    )
    final_result: Any | None = Field(
        default=None,
        description="Agent 最终返回的业务结果",
    )
    error: str | None = Field(
        default=None,
        description="Agent 运行失败时的错误信息",
    )


def build_input_step(message: str) -> AgentStep:
    """生成输入阶段的轨迹记录。"""
    return AgentStep(
        step_name="input",
        description=f"接收到用户输入：{message}",
    )


def build_planning_step(tool_call: ToolCall) -> AgentStep:
    """生成规划阶段的轨迹记录。"""
    return AgentStep(
        step_name="planning",
        description=(
            f"Planner 决定调用工具：{tool_call.tool_name}"
        ),
        tool_call=tool_call.model_dump(),
    )


def build_execution_step(
    tool_result: ToolExecutionResult,
) -> AgentStep:
    """生成工具执行阶段的轨迹记录。"""
    return AgentStep(
        step_name="execution",
        description=(
            f"Executor 执行工具：{tool_result.tool_name}"
        ),
        tool_result=tool_result.model_dump(),
    )


def run_agent_with_trace(message: str) -> AgentRunResult:
    """运行 Agent，并记录输入、规划和执行过程。"""
    steps: list[AgentStep] = [
        build_input_step(message)
    ]

    try:
        tool_call = plan_tool_call(message)
    except SimpleAgentError as exc:
        return AgentRunResult(
            message=message,
            success=False,
            steps=steps,
            final_result=None,
            error=str(exc),
        )

    steps.append(
        build_planning_step(tool_call)
    )

    tool_result = execute_tool_call(tool_call)

    steps.append(
        build_execution_step(tool_result)
    )

    if not tool_result.success:
        return AgentRunResult(
            message=message,
            success=False,
            steps=steps,
            final_result=None,
            error=tool_result.error,
        )

    return AgentRunResult(
        message=message,
        success=True,
        steps=steps,
        final_result=tool_result.result,
        error=None,
    )