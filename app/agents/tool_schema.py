from typing import Any, Callable

from pydantic import BaseModel, Field


class ToolParameter(BaseModel):
    """单个工具参数的说明。"""

    name: str = Field(..., description="参数名称")
    type: str = Field(..., description="参数类型，例如 str、int、dict")
    description: str = Field(..., description="参数用途说明")
    required: bool = Field(default=True, description="参数是否必填")


class ToolDefinition(BaseModel):
    """Agent 可调用工具的结构化定义。"""

    name: str = Field(..., description="工具名称，必须唯一")
    description: str = Field(..., description="工具能完成什么任务")
    parameters: list[ToolParameter] = Field(default_factory=list, description="工具参数列表")
    handler: Callable[..., Any] = Field(..., description="真正执行工具逻辑的 Python 函数")

    model_config = {
        "arbitrary_types_allowed": True,
    }


class ToolRegistryError(Exception):
    """工具注册表相关错误。"""