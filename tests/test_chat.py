from fastapi.testclient import TestClient
import pytest

from app.main import app

client = TestClient(app)


def fake_chat_with_llm(message: str) -> str:
    """假的模型回复，避免测试时真的请求 LLM API。"""
    if not message.strip():
        raise ValueError("消息不能为空")
    return f"测试模型回复：{message}"


def test_chat_success(monkeypatch: pytest.MonkeyPatch) -> None:
    """测试 /chat 正常返回统一响应。"""
    monkeypatch.setattr(
        "app.api.routes.chat.chat_with_llm",
        fake_chat_with_llm,
    )

    response = client.post(
        "/chat",
        json={"message": "请解释 FastAPI"},
    )

    assert response.status_code == 200

    data = response.json()
    assert data["code"] == 0
    assert data["message"] == "success"
    assert data["data"]["answer"] == "测试模型回复：请解释 FastAPI"


def test_chat_empty_message() -> None:
    """测试空消息会被 Pydantic 拦截。"""
    response = client.post(
        "/chat",
        json={"message": ""},
    )

    assert response.status_code == 422