import json
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.agents.tool_registry import get_tool
from app.agents.tool_schema import ToolRegistryError


class FunctionCallingError(Exception):
    """Function Calling 解析或校验相关错误。"""


class ToolCall(BaseModel):
    """一次工具调用意图。"""

    tool_name: str = Field(..., description="要调用的工具名称")
    arguments: dict[str, Any] = Field(default_factory=dict, description="工具调用参数")


def parse_tool_call(raw_text: str) -> ToolCall:
    """把模型返回的 JSON 字符串解析成 ToolCall。"""
    if not raw_text.strip():
        raise FunctionCallingError("工具调用内容不能为空")

    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise FunctionCallingError(f"工具调用 JSON 解析失败：{exc}") from exc

    try:
        return ToolCall.model_validate(data)
    except ValidationError as exc:
        raise FunctionCallingError(f"工具调用结构校验失败：{exc}") from exc


def validate_tool_call(tool_call: ToolCall) -> ToolCall:
    """校验工具调用中的工具名是否已经注册。"""
    try:
        get_tool(tool_call.tool_name)
    except ToolRegistryError as exc:
        raise FunctionCallingError(f"工具调用校验失败：{exc}") from exc

    if not isinstance(tool_call.arguments, dict):
        raise FunctionCallingError("工具调用参数必须是字典")

    return tool_call


def parse_and_validate_tool_call(raw_text: str) -> ToolCall:
    """解析并校验一次工具调用。"""
    tool_call = parse_tool_call(raw_text)
    return validate_tool_call(tool_call)