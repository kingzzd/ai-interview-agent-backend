import json
import re
from typing import Any

from app.core.exceptions import AppError
from app.schemas.job import JobMatchResponse, JobParseResponse
from app.schemas.resume import ResumeParseResponse
from app.services.llm_client import chat_with_messages


def build_job_parse_messages(job_text: str) -> list[dict[str, str]]:
    """构造岗位 JD 解析 messages。"""
    return [
        {
            "role": "system",
            "content": (
                "你是一个岗位 JD 解析助手。"
                "请从用户提供的岗位描述中提取结构化信息。"
                "你必须只返回 JSON，不要返回 Markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": f"""
请解析下面的岗位 JD，并严格返回 JSON：

{{
  "title": "岗位名称，无法识别则写待进一步识别",
  "responsibilities": ["岗位职责1", "岗位职责2"],
  "required_skills": ["必须技能1", "必须技能2"],
  "nice_to_have_skills": ["加分技能1", "加分技能2"],
  "experience_requirements": "经验要求，无法识别则写待进一步识别",
  "summary": "用一句话总结这个岗位需要什么样的人"
}}

岗位 JD：
{job_text}
""",
        },
    ]


def build_job_match_messages(
    resume: ResumeParseResponse,
    job: JobParseResponse,
) -> list[dict[str, str]]:
    """构造简历与岗位匹配 messages。"""
    return [
        {
            "role": "system",
            "content": (
                "你是一个招聘匹配分析助手。"
                "请根据候选人简历和岗位 JD，输出结构化匹配结果。"
                "你必须只返回 JSON，不要返回 Markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": f"""
请根据下面的简历和岗位 JD，判断候选人与岗位的匹配程度，并严格返回 JSON：

{{
  "score": 0到100之间的整数,
  "reasons": ["匹配理由1", "匹配理由2"],
  "strengths": ["候选人优势1", "候选人优势2"],
  "weaknesses": ["候选人短板1", "候选人短板2"],
  "suggestions": ["改进建议1", "改进建议2"]
}}

候选人简历 JSON：
{resume.model_dump_json(ensure_ascii=False)}

岗位 JD JSON：
{job.model_dump_json(ensure_ascii=False)}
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


def parse_job_with_llm(job_text: str) -> JobParseResponse:
    """调用 LLM 解析岗位 JD，并用 Pydantic 校验结构。"""
    messages = build_job_parse_messages(job_text)
    raw_answer = chat_with_messages(messages)
    json_text = extract_json_text(raw_answer)

    try:
        data: dict[str, Any] = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise AppError(
            code=6101,
            message=f"模型返回的岗位解析结果不是合法 JSON：{raw_answer}",
        ) from exc

    try:
        return JobParseResponse.model_validate(data)
    except ValueError as exc:
        raise AppError(
            code=6102,
            message=f"模型返回 JSON 不符合岗位结构：{data}",
        ) from exc


def match_resume_and_job_with_llm(
    resume: ResumeParseResponse,
    job: JobParseResponse,
) -> JobMatchResponse:
    """调用 LLM 分析简历和岗位的匹配程度。"""
    messages = build_job_match_messages(resume, job)
    raw_answer = chat_with_messages(messages)
    json_text = extract_json_text(raw_answer)

    try:
        data: dict[str, Any] = json.loads(json_text)
    except json.JSONDecodeError as exc:
        raise AppError(
            code=6201,
            message=f"模型返回的岗位匹配结果不是合法 JSON：{raw_answer}",
        ) from exc

    try:
        return JobMatchResponse.model_validate(data)
    except ValueError as exc:
        raise AppError(
            code=6202,
            message=f"模型返回 JSON 不符合岗位匹配结构：{data}",
        ) from exc