from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    """测试健康检查接口是否正常返回统一响应。"""
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()
    assert data["code"] == 0
    assert data["message"] == "success"
    assert data["data"]["status"] == "ok"