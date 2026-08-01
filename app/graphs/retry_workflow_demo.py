import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy


class TemporaryQuestionError(ConnectionError):
    """表示可以通过重试恢复的临时出题错误。"""


class RetryState(TypedDict, total=False):
    """重试演示工作流的共享状态。"""

    prompt: str
    result: str
    attempt_count: int
    status: str
    trace: Annotated[list[str], operator.add]


class FlakyQuestionService:
    """模拟前几次调用失败、随后恢复的出题服务。"""

    def __init__(
        self,
        fail_times: int = 2,
    ) -> None:
        if fail_times < 0:
            raise ValueError(
                "失败次数不能小于 0"
            )

        self.fail_times = fail_times
        self.attempts = 0

    def generate(
        self,
        prompt: str,
    ) -> str:
        """调用模拟出题服务并记录调用次数。"""
        self.attempts += 1

        if self.attempts <= self.fail_times:
            raise TemporaryQuestionError(
                f"第 {self.attempts} 次调用临时失败"
            )

        return (
            f"根据要求生成面试题：{prompt}"
        )


def build_retry_workflow(
    service: FlakyQuestionService,
) -> Any:
    """构建带有自动重试能力的 LangGraph。"""

    def generate_question_node(
        state: RetryState,
    ) -> dict[str, object]:
        """校验输入并调用出题服务。"""
        prompt = state.get(
            "prompt",
            "",
        ).strip()

        if not prompt:
            raise ValueError(
                "出题要求不能为空"
            )

        result = service.generate(prompt)

        return {
            "result": result,
            "attempt_count": service.attempts,
            "status": "success",
            "trace": ["generate_question"],
        }

    builder = StateGraph(RetryState)

    builder.add_node(
        "generate_question",
        generate_question_node,
        retry_policy=RetryPolicy(
            initial_interval=0.01,
            backoff_factor=1.0,
            max_interval=0.01,
            max_attempts=3,
            jitter=False,
            retry_on=TemporaryQuestionError,
        ),
    )

    builder.add_edge(
        START,
        "generate_question",
    )
    builder.add_edge(
        "generate_question",
        END,
    )

    return builder.compile()


def run_retry_demo(
    prompt: str,
    fail_times: int = 2,
) -> RetryState:
    """创建模拟服务并运行重试工作流。"""
    service = FlakyQuestionService(
        fail_times=fail_times,
    )
    graph = build_retry_workflow(
        service
    )

    return graph.invoke(
        {
            "prompt": prompt,
            "trace": [],
        }
    )