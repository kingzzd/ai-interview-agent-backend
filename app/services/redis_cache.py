"""AI-Interview 的 Redis 缓存服务模块。"""

import hashlib
import json
import logging
import os
from collections.abc import Callable
from typing import Any

from dotenv import load_dotenv
from redis import Redis
from redis.exceptions import RedisError


load_dotenv(override=False)

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0",
)

try:
    DEFAULT_CACHE_TTL = int(
        os.getenv("REDIS_CACHE_TTL", "600")
    )
except ValueError as exc:
    raise RuntimeError(
        "REDIS_CACHE_TTL 必须是整数"
    ) from exc

if DEFAULT_CACHE_TTL <= 0:
    raise RuntimeError(
        "REDIS_CACHE_TTL 必须大于 0"
    )

redis_client = Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)


class RedisCacheError(Exception):
    """Redis 缓存读写失败时抛出的异常。"""


def build_cache_key(namespace: str, query: str) -> str:
    """根据业务命名空间和查询内容生成稳定缓存键。"""
    clean_namespace = namespace.strip()
    clean_query = query.strip()

    if not clean_namespace:
        raise ValueError("namespace 不能为空")
    if not clean_query:
        raise ValueError("query 不能为空")

    query_hash = hashlib.sha256(
        clean_query.encode("utf-8")
    ).hexdigest()

    return f"ai_interview:{clean_namespace}:{query_hash}"


def set_json_cache(
    key: str,
    value: Any,
    ttl_seconds: int | None = None,
) -> None:
    """将 Python 数据序列化后写入 Redis。"""
    effective_ttl = (
        ttl_seconds
        if ttl_seconds is not None
        else DEFAULT_CACHE_TTL
    )

    if effective_ttl <= 0:
        raise ValueError("ttl_seconds 必须大于 0")

    try:
        json_value = json.dumps(
            value,
            ensure_ascii=False,
        )
        redis_client.set(
            name=key,
            value=json_value,
            ex=effective_ttl,
        )
    except (RedisError, TypeError) as exc:
        raise RedisCacheError(
            f"Redis 缓存写入失败：{exc}"
        ) from exc


def get_json_cache(key: str) -> Any | None:
    """读取 Redis 缓存并还原为 Python 数据。"""
    try:
        cached_value = redis_client.get(key)

        if cached_value is None:
            return None

        return json.loads(cached_value)
    except (RedisError, json.JSONDecodeError) as exc:
        raise RedisCacheError(
            f"Redis 缓存读取失败：{exc}"
        ) from exc


def get_or_set_json_cache(
    key: str,
    loader: Callable[[], Any],
    ttl_seconds: int | None = None,
) -> Any:
    """优先读取缓存，缓存故障时保证主业务继续运行。"""
    try:
        cached_value = get_json_cache(key)
    except RedisCacheError as exc:
        logger.warning(
            "Redis 读取失败，降级执行原始查询：%s",
            exc,
        )
        return loader()

    if cached_value is not None:
        return cached_value

    loaded_value = loader()

    try:
        set_json_cache(
            key=key,
            value=loaded_value,
            ttl_seconds=ttl_seconds,
        )
    except RedisCacheError as exc:
        logger.warning(
            "Redis 写入失败，直接返回查询结果：%s",
            exc,
        )

    return loaded_value