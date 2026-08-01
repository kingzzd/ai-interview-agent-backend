import json
import re
from typing import Any, Dict, List

from app.core.exceptions import AppError
from app.schemas.report import GeneratedReportResponse
from app.services.llm_client import chat_with_messages


def build_report_generate_messages(
    interview: Dict[str, Any],
    question_answer_items: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """构造面试报告生成 messages。"""
    return [
        {
            "role": "system",
            "content": (
                "你是一名专业技术面试官和面试复盘导师。"
                "请根据整场模拟面试的问题、用户回答和评分结果，生成结构化面试报告。"
                "你必须只返回 JSON，不要返回 Markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": f"""
请根据下面的面试会话和问答评分记录，生成一份完整面试报告，并严格返回 JSON：

{{
  "overall_score": 0到100之间的整数,
  "summary": "对整场面试表现的总结",
  "strengths": ["整体优势1", "整体优势2"],
  "weaknesses": ["整体短板1", "整体短板2"],
  "suggestions": ["后续提升建议1", "后续提升建议2"]
}}

要求：
1. overall_score 要综合所有单题 score。
2. summary 要说明候选人的整体水平。
3. strengths 要总结多题中反复出现的优势。
4. weaknesses 要总结多题中反复出现的问题。
5. suggestions 要能指导下一步学习。
6. 不要编造没有出现在问答记录里的事实。

面试会话 JSON：
{json.dumps(interview, ensure_ascii=False)}

问答评分记录 JSON：
{json.dumps(question_answer_items, ensure_ascii=False)}
""",
        },
    ]


def extract_json_text(raw_text: str) -> str:
    """从模型输出中提取 JSON 文本。"""
    clean_text = raw_text.strip()

    code_block_match = re.search(
        r"```(?:json)?\s*(.*?)\s*```",
        clean_text,
        flags=re.DOTALL,
    )

    if code_block_match:
        return code_block_match.group(1).strip()

    return clean_text


def generate_report_with_llm(
    interview: Dict[str, Any],
    question_answer_items: List[Dict[str, Any]],
) -> GeneratedReportResponse:
    """调用 LLM 生成面试报告，并用 Pydantic 校验结构。"""
    if not question_answer_items:
        raise AppError(code=9001, message="没有可用回答记录，无法生成报告")

    messages = build_report_generate_messages(
        interview=interview,
        question_answer_items=question_answer_items,
    )
    raw_answer = chat_with_messages(messages)
    json_text = extract_json_text(raw_answer)

    try:
        data: Dict[str, Any] = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise AppError(
            code=9002,
            message=f"模型返回的报告不是合法 JSON：{raw_answer}",
        ) from exc

    try:
        return GeneratedReportResponse.model_validate(data)
    except ValueError as exc:
        raise AppError(
            code=9003,
            message=f"模型返回 JSON 不符合报告结构：{data}",
        ) from exc