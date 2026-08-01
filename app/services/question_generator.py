import json
import re
from typing import Any, Dict, List

from app.core.exceptions import AppError
from app.schemas.question import GeneratedQuestionsResponse
from app.services.llm_client import chat_with_messages


def build_question_generate_messages(
    match_result: Dict[str, Any],
    count: int,
) -> List[Dict[str, str]]:
    """构造生成面试题的 messages。"""
    return [
        {
            "role": "system",
            "content": (
                "你是一个专业技术面试官。"
                "请根据候选人简历、岗位要求和匹配分析生成结构化面试题。"
                "你必须只返回 JSON，不要返回 Markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": f"""
请基于下面的岗位匹配结果，生成 {count} 道针对性面试题，并严格返回 JSON：

{{
  "questions": [
    {{
      "question": "面试题正文",
      "question_type": "概念题/项目题/场景题/排错题",
      "skill": "考察技能",
      "difficulty": "easy/medium/hard",
      "reference_answer": "参考答案",
      "scoring_points": ["评分点1", "评分点2", "评分点3"]
    }}
  ]
}}

要求：
1. 问题要结合岗位 required_skills。
2. 问题要覆盖候选人的 weaknesses。
3. 问题要参考 suggestions 给出追问方向。
4. 不要生成和岗位无关的问题。
5. difficulty 只能是 easy、medium、hard。
6. question_type 只能是 概念题、项目题、场景题、排错题。

岗位匹配结果 JSON：
{json.dumps(match_result, ensure_ascii=False)}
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


def generate_questions_with_llm(
    match_result: Dict[str, Any],
    count: int,
) -> GeneratedQuestionsResponse:
    """调用 LLM 生成面试题，并用 Pydantic 校验结构。"""
    messages = build_question_generate_messages(
        match_result=match_result,
        count=count,
    )
    raw_answer = chat_with_messages(messages)
    json_text = extract_json_text(raw_answer)

    try:
        data: Dict[str, Any] = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise AppError(
            code=8001,
            message=f"模型返回的面试题结果不是合法 JSON：{raw_answer}",
        ) from exc

    try:
        return GeneratedQuestionsResponse.model_validate(data)
    except ValueError as exc:
        raise AppError(
            code=8002,
            message=f"模型返回 JSON 不符合面试题结构：{data}",
        ) from exc