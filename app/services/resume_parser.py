import json
import re
from typing import Any

from app.core.exceptions import AppError
from app.schemas.resume import ResumeParseResponse
from app.services.llm_client import chat_with_messages


def build_resume_parse_messages(resume_text: str) -> list[dict[str, str]]:
    """构造简历解析 messages，要求模型返回严格 JSON。"""
    return [
        {
            "role": "system",
            "content": (
                "你是一个简历解析助手。"
                "请从用户提供的简历文本中提取结构化信息。"
                "你必须只返回 JSON，不要返回 Markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": f"""
请解析下面的简历文本，并严格返回 JSON：

{{
  "name": "候选人姓名，无法识别则写待进一步识别",
  "education": "教育背景，无法识别则写待进一步识别",
  "skills": ["技能1", "技能2"],
  "projects": [
    {{
      "name": "项目名称",
      "description": "项目描述",
      "technologies": ["技术1", "技术2"]
    }}
  ],
  "experiences": [
    {{
      "company": "公司名称，无法识别则写待进一步识别",
      "role": "岗位名称，无法识别则写待进一步识别",
      "description": "经历描述"
    }}
  ],
  "summary": "用一句话总结候选人特点"
}}

简历文本：
{resume_text}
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


def parse_resume_with_llm(resume_text: str) -> ResumeParseResponse:
    """调用 LLM 解析简历，并用 Pydantic 校验结构。"""
    messages = build_resume_parse_messages(resume_text)
    raw_answer = chat_with_messages(messages)
    json_text = extract_json_text(raw_answer)

    try:
        data: dict[str, Any] = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise AppError(
            code=6001,
            message=f"模型返回的内容不是合法 JSON：{raw_answer}",
        ) from exc

    try:
        return ResumeParseResponse.model_validate(data)
    except ValueError as exc:
        raise AppError(
            code=6002,
            message=f"模型返回 JSON 不符合简历结构：{data}",
        ) from exc