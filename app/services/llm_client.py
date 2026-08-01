import os
from typing import Any

import httpx
from dotenv import load_dotenv

from app.core.exceptions import AppError

load_dotenv()


class LLMClientError(Exception):
    """LLM 客户端异常，用来表示模型调用失败。"""


def get_llm_config() -> tuple[str, str, str]:
    """读取 LLM 相关配置。"""
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "").strip()
    model = os.getenv("LLM_MODEL", "").strip()

    if not api_key:
        raise LLMClientError("缺少 LLM_API_KEY，请检查 .env 文件")

    if not base_url:
        raise LLMClientError("缺少 LLM_BASE_URL，请检查 .env 文件")

    if not model:
        raise LLMClientError("缺少 LLM_MODEL，请检查 .env 文件")

    return api_key, base_url.rstrip("/"), model


def chat_with_messages(messages: list[dict[str, str]]) -> str:
    """使用完整 messages 调用真实 LLM API。"""
    if not messages:
        raise AppError(code=4003, message="messages 不能为空")

    try:
        api_key, base_url, model = get_llm_config()

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": 0.2,
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            response.raise_for_status()

        data = response.json()
        return data["choices"][0]["message"]["content"]

    except httpx.HTTPStatusError as exc:
        status_code = exc.response.status_code
        detail = exc.response.text
        raise AppError(
            code=5001,
            message=f"模型 API 返回 HTTP {status_code}：{detail}",
        ) from exc

    except httpx.RequestError as exc:
        raise AppError(
            code=5002,
            message=f"模型 API 请求失败：{exc}",
        ) from exc

    except (KeyError, IndexError, TypeError) as exc:
        raise AppError(
            code=5003,
            message="模型 API 返回格式不符合预期",
        ) from exc

    except LLMClientError as exc:
        raise AppError(
            code=5004,
            message=str(exc),
        ) from exc


def chat_with_llm(message: str) -> str:
    """兼容旧聊天接口：把单条用户消息包装成 messages。"""
    clean_message = message.strip()

    if not clean_message:
        raise AppError(code=4002, message="消息内容不能为空")

    return chat_with_messages(
        [
            {
                "role": "user",
                "content": clean_message,
            }
        ]
    )