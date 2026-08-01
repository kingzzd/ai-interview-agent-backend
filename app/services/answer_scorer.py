import json
import re
from typing import Any, Dict, List

from app.core.exceptions import AppError
from app.schemas.answer import AnswerScoreResponse
from app.services.llm_client import chat_with_messages


def build_answer_score_messages(
    question: Dict[str, Any],
    answer: str,
) -> List[Dict[str, str]]:
    """构造回答评分 messages。"""
    return [
        {
            "role": "system",
            "content": (
                "你是一个严格但友好的技术面试评分官。"
                "请根据面试题、参考答案、评分点和用户回答进行评分。"
                "你必须只返回 JSON，不要返回 Markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": f"""
请根据下面的信息，对用户回答进行评分，并严格返回 JSON：

{{
  "score": 0到100之间的整数,
  "strengths": ["回答优点1", "回答优点2"],
  "weaknesses": ["回答不足1", "回答不足2"],
  "suggestions": ["改进建议1", "改进建议2"]
}}

面试题：
{question["question"]}

题目类型：
{question["question_type"]}

考察技能：
{question["skill"]}

难度：
{question["difficulty"]}

参考答案：
{question["reference_answer"]}

评分点：
{json.dumps(question["scoring_points"], ensure_ascii=False)}

用户回答：
{answer}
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


def score_answer_with_llm(
    question: Dict[str, Any],
    answer: str,
) -> AnswerScoreResponse:
    """调用 LLM 对用户回答进行评分，并用 Pydantic 校验结构。"""
    messages = build_answer_score_messages(
        question=question,
        answer=answer,
    )
    raw_answer = chat_with_messages(messages)
    json_text = extract_json_text(raw_answer)

    try:
        data: Dict[str, Any] = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise AppError(
            code=8101,
            message=f"模型返回的评分结果不是合法 JSON：{raw_answer}",
        ) from exc

    try:
        return AnswerScoreResponse.model_validate(data)
    except ValueError as exc:
        raise AppError(
            code=8102,
            message=f"模型返回 JSON 不符合评分结构：{data}",
        ) from exc