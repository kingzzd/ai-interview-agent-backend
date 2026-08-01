from app.agents.function_calling import ToolCall
from app.agents.tool_executor import ToolExecutionResult, execute_tool_call


class SimpleAgentError(Exception):
    """简单 Agent 运行过程中的业务错误。"""


def infer_skill_from_message(message: str) -> str:
    """从用户输入中推断要考察的技能方向。

    这是规则版 Planner（规划器），先用关键词判断。
    后面接入真实 LLM 后，这一层可以升级为模型判断。
    """
    cleaned_message = message.strip()

    if not cleaned_message:
        raise SimpleAgentError("用户输入不能为空")

    upper_message = cleaned_message.upper()

    if "RAG" in upper_message or "检索" in cleaned_message or "知识库" in cleaned_message:
        return "RAG"

    if "AGENT" in upper_message or "智能体" in cleaned_message or "工具调用" in cleaned_message:
        return "Agent"

    if "FASTAPI" in upper_message or "接口" in cleaned_message or "路由" in cleaned_message:
        return "FastAPI"

    if "PYTHON" in upper_message or "异步" in cleaned_message or "函数" in cleaned_message:
        return "Python"

    raise SimpleAgentError(f"暂时无法从输入中识别技能方向：{message}")


def plan_tool_call(message: str) -> ToolCall:
    """根据用户输入规划下一步工具调用。

    Planner（规划器）的职责：
    1. 理解用户输入。
    2. 判断要调用哪个工具。
    3. 组装 ToolCall（工具调用意图）。
    """
    skill = infer_skill_from_message(message)

    return ToolCall(
        tool_name="generate_question",
        arguments={
            "skill": skill,
            "difficulty": "medium",
        },
    )


def run_simple_agent(message: str) -> ToolExecutionResult:
    """运行一个最小版 Agent。

    完整流程：
    用户输入 -> Planner 生成 ToolCall -> Executor 执行工具 -> 返回执行结果。
    """
    try:
        tool_call = plan_tool_call(message)
    except SimpleAgentError as exc:
        return ToolExecutionResult(
            tool_name="unknown",
            success=False,
            result=None,
            error=str(exc),
        )

    return execute_tool_call(tool_call)