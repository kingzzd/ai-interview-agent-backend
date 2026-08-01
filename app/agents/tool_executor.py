from typing import Any

from pydantic import BaseModel, Field

from app.agents.function_calling import ToolCall
from app.agents.tool_registry import get_tool
from app.agents.tool_schema import ToolRegistryError


class ToolExecutionResult(BaseModel):
    """工具执行结果。"""

    tool_name: str = Field(..., description="被执行的工具名称")
    success: bool = Field(..., description="工具是否执行成功")
    result: Any | None = Field(default=None, description="工具执行成功时的结果")
    error: str | None = Field(default=None, description="工具执行失败时的错误信息")


def execute_tool_call(tool_call: ToolCall) -> ToolExecutionResult:
    """根据 ToolCall 执行对应工具。"""
    try:
        tool = get_tool(tool_call.tool_name)
    except ToolRegistryError as exc:
        return ToolExecutionResult(
            tool_name=tool_call.tool_name,
            success=False,
            result=None,
            error=str(exc),
        )

    try:
        result = tool.handler(**tool_call.arguments)
    except Exception as exc:
        return ToolExecutionResult(
            tool_name=tool_call.tool_name,
            success=False,
            result=None,
            error=str(exc),
        )

    return ToolExecutionResult(
        tool_name=tool_call.tool_name,
        success=True,
        result=result,
        error=None,
    )