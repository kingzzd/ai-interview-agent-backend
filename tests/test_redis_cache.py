from importlib.util import find_spec
from types import ModuleType
from typing import Any

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.services import redis_cache


class FakeRedis:
    """用于单元测试的最小 Redis 替身。"""

    def __init__(self) -> None:
        self.data: dict[str, str] = {}
        self.expirations: dict[str, int | None] = {}

    def set(
        self,
        name: str,
        value: str,
        ex: int | None = None,
    ) -> bool:
        """模拟 Redis SET 命令。"""
        self.data[name] = value
        self.expirations[name] = ex
        return True

    def get(self, name: str) -> str | None:
        """模拟 Redis GET 命令。"""
        return self.data.get(name)


class FailingRedis:
    """模拟无法连接的 Redis 服务。"""

    def get(self, name: str) -> str | None:
        """读取缓存时模拟连接失败。"""
        raise RedisConnectionError(
            "模拟 Redis 连接失败"
        )


def test_redis_cache_module_should_exist() -> None:
    """项目中应该存在独立的 Redis 缓存模块。"""
    module_spec = find_spec("app.services.redis_cache")

    assert module_spec is not None


def test_build_cache_key_should_be_stable() -> None:
    """相同查询应该生成相同且长度固定的缓存键。"""
    module: ModuleType = redis_cache
    build_cache_key = getattr(module, "build_cache_key", None)

    assert callable(build_cache_key)

    first_key = build_cache_key(
        "rag_search",
        "FastAPI 路由怎么拆分",
    )
    second_key = build_cache_key(
        "rag_search",
        "FastAPI 路由怎么拆分",
    )

    assert first_key == second_key
    assert first_key.startswith("ai_interview:rag_search:")
    assert len(first_key.split(":")[-1]) == 64


def test_json_cache_should_round_trip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Python 数据写入缓存后应该能够完整读取。"""
    fake_client = FakeRedis()

    monkeypatch.setattr(
        redis_cache,
        "redis_client",
        fake_client,
    )

    cache_key = "ai_interview:test"
    original_data = {
        "skill": "RAG",
        "score": 0.86,
    }

    redis_cache.set_json_cache(
        cache_key,
        original_data,
        ttl_seconds=120,
    )
    cached_data = redis_cache.get_json_cache(cache_key)

    assert cached_data == original_data
    assert fake_client.expirations[cache_key] == 120


def test_get_or_set_should_call_loader_only_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """相同缓存键连续查询时，数据加载函数只能执行一次。"""
    fake_client = FakeRedis()

    monkeypatch.setattr(
        redis_cache,
        "redis_client",
        fake_client,
    )

    loader_call_count = 0

    def load_search_results() -> list[dict[str, Any]]:
        """模拟一次耗时的 Chroma 检索。"""
        nonlocal loader_call_count
        loader_call_count += 1

        return [
            {
                "skill": "RAG",
                "score": 0.86,
            }
        ]

    cache_key = "ai_interview:rag_search:test"

    first_result = redis_cache.get_or_set_json_cache(
        cache_key,
        load_search_results,
        ttl_seconds=300,
    )
    second_result = redis_cache.get_or_set_json_cache(
        cache_key,
        load_search_results,
        ttl_seconds=300,
    )

    assert first_result == second_result
    assert loader_call_count == 1
    assert fake_client.expirations[cache_key] == 300


def test_get_or_set_should_fallback_when_redis_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Redis 读取失败时应该降级执行原始数据查询。"""
    failing_client = FailingRedis()

    monkeypatch.setattr(
        redis_cache,
        "redis_client",
        failing_client,
    )

    loader_call_count = 0

    def load_search_results() -> list[dict[str, Any]]:
        """模拟 Redis 故障后的 Chroma 检索。"""
        nonlocal loader_call_count
        loader_call_count += 1

        return [
            {
                "skill": "Agent",
                "score": 0.91,
            }
        ]

    result = redis_cache.get_or_set_json_cache(
        key="ai_interview:rag_search:fallback",
        loader=load_search_results,
        ttl_seconds=300,
    )

    assert result == [
        {
            "skill": "Agent",
            "score": 0.91,
        }
    ]
    assert loader_call_count == 1
class WriteFailingRedis:
    """模拟能够读取、但无法写入的 Redis。"""

    def get(self, name: str) -> None:
        """模拟缓存未命中。"""
        return None

    def set(
        self,
        name: str,
        value: str,
        ex: int | None = None,
    ) -> bool:
        """模拟 Redis 写入失败。"""
        raise RedisConnectionError(
            "模拟 Redis 写入失败"
        )


def test_get_or_set_should_return_data_when_write_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """缓存写入失败时，已经查询到的数据仍应正常返回。"""
    monkeypatch.setattr(
        redis_cache,
        "redis_client",
        WriteFailingRedis(),
    )

    loader_call_count = 0

    def load_search_results() -> list[dict[str, Any]]:
        """模拟 Chroma 检索结果。"""
        nonlocal loader_call_count
        loader_call_count += 1
        return [{"skill": "FastAPI", "score": 0.88}]

    result = redis_cache.get_or_set_json_cache(
        key="ai_interview:rag_search:write_failure",
        loader=load_search_results,
        ttl_seconds=300,
    )

    assert result == [{"skill": "FastAPI", "score": 0.88}]
    assert loader_call_count == 1