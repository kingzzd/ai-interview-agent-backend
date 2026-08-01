from statistics import mean
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


class InterviewReportWorkflowError(Exception):
    """面试报告工作流异常。"""


class ReportStatistics(TypedDict):
    """面试报告的统计结果结构。"""

    total_answers: int
    scored_answers: int
    fallback_answers: int
    overall_score: float | None
    highest_score: float | None
    lowest_score: float | None
    strengths: list[str]
    weaknesses: list[str]
    suggestions: list[str]
    system_warnings: list[str]


class InterviewReportState(TypedDict, total=False):
    """LangGraph 面试报告工作流共享状态。"""

    candidate_name: str
    match_result: dict[str, Any]
    answer_results: list[dict[str, Any]]
    statistics: ReportStatistics
    report_markdown: str
    status: str
    trace: list[str]


def unique_texts(items: list[str]) -> list[str]:
    """去除空文本和重复文本，并保持原始顺序。"""
    cleaned_items: list[str] = []

    for item in items:
        if not isinstance(item, str):
            raise InterviewReportWorkflowError(
                "优势、薄弱项和建议必须是字符串"
            )

        cleaned_item = item.strip()

        if cleaned_item and cleaned_item not in cleaned_items:
            cleaned_items.append(cleaned_item)

    return cleaned_items


def validate_text_list(
    value: Any,
    field_name: str,
    result_index: int,
) -> list[str]:
    """校验评分结果中的文本列表字段。"""
    if value is None:
        return []

    if not isinstance(value, list):
        raise InterviewReportWorkflowError(
            f"第 {result_index} 条结果的 "
            f"{field_name} 必须是列表"
        )

    for item in value:
        if not isinstance(item, str):
            raise InterviewReportWorkflowError(
                f"第 {result_index} 条结果的 "
                f"{field_name} 必须只包含字符串"
            )

    return value


def validate_score(
    score: Any,
    result_index: int,
) -> float | None:
    """校验单道题评分。"""
    if score is None:
        return None

    # bool 是 int 的子类，因此需要单独排除。
    if isinstance(score, bool) or not isinstance(
        score,
        int | float,
    ):
        raise InterviewReportWorkflowError(
            f"第 {result_index} 条结果的 "
            "score 必须是数字或 None"
        )

    if not 0 <= score <= 100:
        raise InterviewReportWorkflowError(
            f"第 {result_index} 条结果的 "
            "score 必须在 0 到 100 之间"
        )

    return float(score)


def aggregate_answer_results(
    answer_results: list[dict[str, Any]],
) -> ReportStatistics:
    """聚合多道面试题的评分结果。"""
    if not isinstance(answer_results, list):
        raise InterviewReportWorkflowError(
            "answer_results 必须是列表"
        )

    if not answer_results:
        raise InterviewReportWorkflowError(
            "至少需要一条回答评分结果"
        )

    valid_scores: list[float] = []
    strengths: list[str] = []
    weaknesses: list[str] = []
    suggestions: list[str] = []
    system_warnings: list[str] = []

    for index, item in enumerate(answer_results, start=1):
        if not isinstance(item, dict):
            raise InterviewReportWorkflowError(
                f"第 {index} 条评分结果必须是字典"
            )

        score = validate_score(
            item.get("score"),
            result_index=index,
        )

        item_strengths = validate_text_list(
            item.get("strengths", []),
            field_name="strengths",
            result_index=index,
        )
        item_weaknesses = validate_text_list(
            item.get("weaknesses", []),
            field_name="weaknesses",
            result_index=index,
        )
        item_suggestions = validate_text_list(
            item.get("suggestions", []),
            field_name="suggestions",
            result_index=index,
        )

        if score is None:
            # 降级记录描述的是系统问题，不是候选人能力。
            system_warnings.extend(item_weaknesses)
            system_warnings.extend(item_suggestions)
            continue

        valid_scores.append(score)
        strengths.extend(item_strengths)
        weaknesses.extend(item_weaknesses)
        suggestions.extend(item_suggestions)

    overall_score = (
        round(mean(valid_scores), 2)
        if valid_scores
        else None
    )

    return {
        "total_answers": len(answer_results),
        "scored_answers": len(valid_scores),
        "fallback_answers": (
            len(answer_results) - len(valid_scores)
        ),
        "overall_score": overall_score,
        "highest_score": (
            max(valid_scores)
            if valid_scores
            else None
        ),
        "lowest_score": (
            min(valid_scores)
            if valid_scores
            else None
        ),
        "strengths": unique_texts(strengths),
        "weaknesses": unique_texts(weaknesses),
        "suggestions": unique_texts(suggestions),
        "system_warnings": unique_texts(system_warnings),
    }


def validate_report_input(
    state: InterviewReportState,
) -> InterviewReportState:
    """校验生成报告所需的基础输入。"""
    candidate_name = state.get(
        "candidate_name",
        "",
    ).strip()
    match_result = state.get("match_result")
    answer_results = state.get("answer_results")
    trace = list(state.get("trace", []))

    if not candidate_name:
        raise InterviewReportWorkflowError(
            "候选人姓名不能为空"
        )

    if not isinstance(match_result, dict):
        raise InterviewReportWorkflowError(
            "match_result 必须是字典"
        )

    if not isinstance(answer_results, list):
        raise InterviewReportWorkflowError(
            "answer_results 必须是列表"
        )

    trace.append("validate_report_input")

    return {
        "candidate_name": candidate_name,
        "trace": trace,
        "status": "input_validated",
    }


def aggregate_results(
    state: InterviewReportState,
) -> InterviewReportState:
    """调用纯函数聚合所有评分结果。"""
    statistics = aggregate_answer_results(
        state["answer_results"]
    )
    trace = list(state.get("trace", []))
    trace.append("aggregate_results")

    return {
        "statistics": statistics,
        "trace": trace,
        "status": "results_aggregated",
    }


def build_markdown_list(
    items: list[str],
    empty_text: str,
) -> str:
    """把字符串列表转换为 Markdown 项目符号。"""
    if not items:
        return f"- {empty_text}"

    return "\n".join(
        f"- {item}"
        for item in items
    )


def format_score(score: float | None) -> str:
    """把分数转换为适合报告展示的文本。"""
    if score is None:
        return "暂无有效评分"

    return str(score)


def build_report(
    state: InterviewReportState,
) -> InterviewReportState:
    """根据统计结果生成 Markdown 面试报告。"""
    candidate_name = state["candidate_name"]
    match_result = state["match_result"]
    statistics = state["statistics"]
    trace = list(state.get("trace", []))

    match_score = match_result.get(
        "score",
        "暂无岗位匹配数据",
    )

    strength_text = build_markdown_list(
        statistics["strengths"],
        empty_text="暂无有效优势数据",
    )
    weakness_text = build_markdown_list(
        statistics["weaknesses"],
        empty_text="暂无有效薄弱项数据",
    )
    suggestion_text = build_markdown_list(
        statistics["suggestions"],
        empty_text="暂无候选人改进建议",
    )
    warning_text = build_markdown_list(
        statistics["system_warnings"],
        empty_text="暂无系统异常",
    )

    report_markdown = f"""# {candidate_name}的模拟面试报告

## 岗位匹配结果

- 岗位匹配分数：{match_score}

## 答题统计

- 回答总数：{statistics["total_answers"]}
- 有效评分数：{statistics["scored_answers"]}
- 降级结果数：{statistics["fallback_answers"]}
- 平均分：{format_score(statistics["overall_score"])}
- 最高分：{format_score(statistics["highest_score"])}
- 最低分：{format_score(statistics["lowest_score"])}

## 主要优势

{strength_text}

## 需要提升

{weakness_text}

## 后续建议

{suggestion_text}

## 系统提示

{warning_text}
"""

    trace.append("build_report")

    return {
        "report_markdown": report_markdown,
        "trace": trace,
        "status": "report_generated",
    }


def build_interview_report_workflow() -> Any:
    """构建并编译面试报告 LangGraph 工作流。"""
    builder = StateGraph(InterviewReportState)

    builder.add_node(
        "validate_report_input",
        validate_report_input,
    )
    builder.add_node(
        "aggregate_results",
        aggregate_results,
    )
    builder.add_node(
        "build_report",
        build_report,
    )

    builder.add_edge(
        START,
        "validate_report_input",
    )
    builder.add_edge(
        "validate_report_input",
        "aggregate_results",
    )
    builder.add_edge(
        "aggregate_results",
        "build_report",
    )
    builder.add_edge(
        "build_report",
        END,
    )

    return builder.compile()


interview_report_graph = (
    build_interview_report_workflow()
)


def run_interview_report_workflow(
    candidate_name: str,
    match_result: dict[str, Any],
    answer_results: list[dict[str, Any]],
) -> InterviewReportState:
    """运行面试报告工作流。"""
    initial_state: InterviewReportState = {
        "candidate_name": candidate_name,
        "match_result": match_result,
        "answer_results": answer_results,
        "status": "pending",
        "trace": [],
    }

    return interview_report_graph.invoke(initial_state)