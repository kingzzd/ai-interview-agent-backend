from typing import Any

from app.agents.tool_schema import ToolDefinition, ToolParameter, ToolRegistryError


def parse_resume_tool(resume_text: str) -> dict[str, Any]:
    """模拟简历解析工具，后续可以接入真实简历解析逻辑。"""
    if not resume_text.strip():
        raise ToolRegistryError("简历文本不能为空")

    return {
        "name": "待识别",
        "skills": ["Python", "FastAPI"],
        "summary": "这是模拟的简历解析结果",
    }


def match_job_tool(resume_summary: str, job_description: str) -> dict[str, Any]:
    """模拟岗位匹配工具，后续可以接入真实岗位匹配逻辑。"""
    if not resume_summary.strip():
        raise ToolRegistryError("简历摘要不能为空")

    if not job_description.strip():
        raise ToolRegistryError("岗位描述不能为空")

    return {
        "score": 80,
        "strengths": ["具备 Python 和 FastAPI 基础"],
        "weaknesses": ["RAG 和 Agent 工作流经验还需要加强"],
    }


def generate_question_tool(skill: str, difficulty: str = "medium") -> dict[str, Any]:
    """模拟 RAG 出题工具，后续可以接入 generate_question_with_rag。"""
    if not skill.strip():
        raise ToolRegistryError("技能名称不能为空")

    return {
        "question": f"请结合项目经验解释 {skill} 的核心作用。",
        "skill": skill,
        "difficulty": difficulty,
    }


_TOOL_REGISTRY: dict[str, ToolDefinition] = {}


def register_tool(tool: ToolDefinition) -> None:
    """注册一个工具到全局工具表。"""
    if tool.name in _TOOL_REGISTRY:
        raise ToolRegistryError(f"工具已经注册：{tool.name}")

    _TOOL_REGISTRY[tool.name] = tool


def get_tool(name: str) -> ToolDefinition:
    """根据工具名获取工具定义。"""
    if name not in _TOOL_REGISTRY:
        raise ToolRegistryError(f"工具未注册：{name}")

    return _TOOL_REGISTRY[name]


def list_tools() -> list[dict[str, Any]]:
    """返回当前所有工具的简要信息，方便调试和后续接口展示。"""
    return [
        {
            "name": tool.name,
            "description": tool.description,
            "parameters": [parameter.model_dump() for parameter in tool.parameters],
        }
        for tool in _TOOL_REGISTRY.values()
    ]


def register_default_tools() -> None:
    """注册 AI-Interview 当前阶段需要的默认工具。"""
    if _TOOL_REGISTRY:
        return

    register_tool(
        ToolDefinition(
            name="parse_resume",
            description="解析候选人简历文本，提取技能、项目和摘要信息",
            parameters=[
                ToolParameter(
                    name="resume_text",
                    type="str",
                    description="候选人的原始简历文本",
                    required=True,
                ),
            ],
            handler=parse_resume_tool,
        )
    )

    register_tool(
        ToolDefinition(
            name="match_job",
            description="根据简历摘要和岗位描述计算岗位匹配结果",
            parameters=[
                ToolParameter(
                    name="resume_summary",
                    type="str",
                    description="简历解析后的摘要",
                    required=True,
                ),
                ToolParameter(
                    name="job_description",
                    type="str",
                    description="岗位 JD 文本",
                    required=True,
                ),
            ],
            handler=match_job_tool,
        )
    )

    register_tool(
        ToolDefinition(
            name="generate_question",
            description="根据技能方向生成一道针对性面试题",
            parameters=[
                ToolParameter(
                    name="skill",
                    type="str",
                    description="要考察的技能，例如 RAG、Agent、FastAPI",
                    required=True,
                ),
                ToolParameter(
                    name="difficulty",
                    type="str",
                    description="题目难度，例如 easy、medium、hard",
                    required=False,
                ),
            ],
            handler=generate_question_tool,
        )
    )


register_default_tools()