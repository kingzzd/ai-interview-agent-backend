from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class AgentMemoryError(Exception):
    """Agent Memory 相关业务错误。"""


class MemoryMessage(BaseModel):
    """保存在短期记忆中的一条消息。"""

    role: str = Field(
        ...,
        description="消息角色，例如 user、assistant、tool",
    )
    content: str = Field(
        ...,
        description="消息正文",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="消息创建时间",
    )


class AgentMemory(BaseModel):
    """一个面试会话对应的短期记忆。"""

    session_id: str = Field(
        ...,
        description="面试会话唯一标识",
    )
    messages: list[MemoryMessage] = Field(
        default_factory=list,
        description="当前会话的消息列表",
    )
    facts: dict[str, Any] = Field(
        default_factory=dict,
        description="当前会话的结构化事实",
    )


_MEMORY_STORE: dict[str, AgentMemory] = {}

_ALLOWED_ROLES = {
    "system",
    "user",
    "assistant",
    "tool",
}


def validate_session_id(session_id: str) -> str:
    """校验并清理会话标识。"""
    cleaned_session_id = session_id.strip()

    if not cleaned_session_id:
        raise AgentMemoryError("会话标识不能为空")

    return cleaned_session_id


def get_or_create_memory(
    session_id: str,
) -> AgentMemory:
    """读取已有记忆，不存在时创建独立记忆对象。"""
    cleaned_session_id = validate_session_id(
        session_id
    )

    if cleaned_session_id not in _MEMORY_STORE:
        _MEMORY_STORE[cleaned_session_id] = AgentMemory(
            session_id=cleaned_session_id,
        )

    return _MEMORY_STORE[cleaned_session_id]


def add_message(
    session_id: str,
    role: str,
    content: str,
) -> MemoryMessage:
    """向指定面试会话追加一条消息。"""
    cleaned_role = role.strip().lower()
    cleaned_content = content.strip()

    if cleaned_role not in _ALLOWED_ROLES:
        raise AgentMemoryError(
            f"不支持的消息角色：{role}"
        )

    if not cleaned_content:
        raise AgentMemoryError("消息内容不能为空")

    memory = get_or_create_memory(session_id)

    message = MemoryMessage(
        role=cleaned_role,
        content=cleaned_content,
    )

    memory.messages.append(message)

    return message


def set_fact(
    session_id: str,
    key: str,
    value: Any,
) -> None:
    """保存或更新当前会话中的结构化事实。"""
    cleaned_key = key.strip()

    if not cleaned_key:
        raise AgentMemoryError("事实名称不能为空")

    memory = get_or_create_memory(session_id)
    memory.facts[cleaned_key] = value


def get_memory_snapshot(
    session_id: str,
) -> dict[str, Any]:
    """返回可用于日志、API 或 Prompt 的记忆快照。"""
    memory = get_or_create_memory(session_id)
    return memory.model_dump()


def clear_memory(session_id: str) -> bool:
    """清除指定会话，返回是否删除了已有数据。"""
    cleaned_session_id = validate_session_id(
        session_id
    )

    if cleaned_session_id not in _MEMORY_STORE:
        return False

    del _MEMORY_STORE[cleaned_session_id]
    return True


def clear_all_memories() -> int:
    """清除全部会话，主要用于测试和服务维护。"""
    memory_count = len(_MEMORY_STORE)
    _MEMORY_STORE.clear()
    return memory_count