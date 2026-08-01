from importlib import import_module
from types import ModuleType

import pytest


def load_agent_memory() -> ModuleType:
    """动态导入 Memory 模块，让模块缺失表现为测试失败。"""
    try:
        return import_module("app.agents.agent_memory")
    except ModuleNotFoundError:
        pytest.fail("尚未创建 app.agents.agent_memory 模块")


def test_memory_should_store_messages_and_facts() -> None:
    """同一会话应该同时保存消息和结构化事实。"""
    agent_memory = load_agent_memory()
    agent_memory.clear_all_memories()

    agent_memory.add_message(
        session_id="interview-001",
        role="user",
        content="我熟悉 Python 和 FastAPI",
    )
    agent_memory.set_fact(
        session_id="interview-001",
        key="target_skill",
        value="RAG",
    )

    snapshot = agent_memory.get_memory_snapshot(
        "interview-001"
    )

    assert snapshot["session_id"] == "interview-001"
    assert len(snapshot["messages"]) == 1
    assert snapshot["messages"][0]["role"] == "user"
    assert snapshot["facts"]["target_skill"] == "RAG"


def test_different_sessions_should_be_isolated() -> None:
    """不同 session_id 不应该共享消息和事实。"""
    agent_memory = load_agent_memory()
    agent_memory.clear_all_memories()

    agent_memory.add_message(
        "interview-001",
        "user",
        "我熟悉 Python",
    )
    agent_memory.add_message(
        "interview-002",
        "user",
        "我熟悉 Java",
    )

    first = agent_memory.get_memory_snapshot(
        "interview-001"
    )
    second = agent_memory.get_memory_snapshot(
        "interview-002"
    )

    assert first["messages"][0]["content"] == "我熟悉 Python"
    assert second["messages"][0]["content"] == "我熟悉 Java"
    assert first["messages"] is not second["messages"]


def test_memory_should_reject_invalid_role() -> None:
    """不支持的消息角色应该触发明确错误。"""
    agent_memory = load_agent_memory()
    agent_memory.clear_all_memories()

    with pytest.raises(
        agent_memory.AgentMemoryError,
        match="不支持的消息角色",
    ):
        agent_memory.add_message(
            "interview-001",
            "unknown",
            "测试消息",
        )


def test_clear_memory_should_remove_session() -> None:
    """清除会话后，再次读取应该得到空记忆。"""
    agent_memory = load_agent_memory()
    agent_memory.clear_all_memories()

    agent_memory.add_message(
        "interview-001",
        "user",
        "测试消息",
    )

    deleted = agent_memory.clear_memory(
        "interview-001"
    )
    snapshot = agent_memory.get_memory_snapshot(
        "interview-001"
    )

    assert deleted is True
    assert snapshot["messages"] == []
    assert snapshot["facts"] == {}


def test_memory_instances_should_use_separate_containers() -> None:
    """不同 AgentMemory 实例应该拥有独立的可变容器。"""
    agent_memory = load_agent_memory()

    first = agent_memory.AgentMemory(
        session_id="interview-001"
    )
    second = agent_memory.AgentMemory(
        session_id="interview-002"
    )

    first.messages.append(
        agent_memory.MemoryMessage(
            role="user",
            content="Python",
        )
    )
    first.facts["skill"] = "Python"

    assert second.messages == []
    assert second.facts == {}