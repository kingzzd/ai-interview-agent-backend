from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

import chromadb

from app.services.question_bank_loader import (
    QuestionBankDocument,
    load_question_bank_documents,
)


# =========================
# 配置区：Chroma 本地存储路径和集合名称
# =========================

CHROMA_PATH = Path("data") / "chroma"
COLLECTION_NAME = "question_bank_v1"


# =========================
# 分词区：和 simple_retriever 保持一致
# =========================

def tokenize_text(text: str) -> list[str]:
    """把文本拆成 token。"""
    if not text.strip():
        raise ValueError("待分词文本不能为空")

    tokens: list[str] = []

    for part in re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", text.lower()):
        clean_part = part.strip()
        if clean_part:
            tokens.append(clean_part)

    if not tokens:
        raise ValueError("文本没有可用 token，无法构建向量")

    return tokens


# =========================
# 向量工具区：构建固定维度词表和向量
# =========================

def build_vocabulary(documents: list[QuestionBankDocument]) -> list[str]:
    """根据所有文档 content 构建固定词表。

    Chroma 要求同一个 collection 里的向量维度一致。
    所以我们先基于全部文档构建一个固定词表，再用这个词表生成向量。
    """
    token_set: set[str] = set()

    for document in documents:
        token_set.update(tokenize_text(document.content))

    if not token_set:
        raise ValueError("无法从题库文档中构建词表")

    return sorted(token_set)


def build_vector(text: str, vocabulary: list[str]) -> list[float]:
    """把文本转换成固定维度词频向量。"""
    if not vocabulary:
        raise ValueError("vocabulary 不能为空")

    tokens = tokenize_text(text)
    token_counts: dict[str, float] = {}

    for token in tokens:
        token_counts[token] = token_counts.get(token, 0.0) + 1.0

    vector = [
        token_counts.get(token, 0.0)
        for token in vocabulary
    ]

    norm = math.sqrt(sum(value * value for value in vector))

    if norm == 0:
        return vector

    return [
        value / norm
        for value in vector
    ]


# =========================
# Chroma 客户端区
# =========================

def get_chroma_client() -> chromadb.PersistentClient:
    """获取本地持久化 Chroma 客户端。"""
    CHROMA_PATH.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_PATH))


def reset_question_bank_collection() -> None:
    """重置题库 collection，避免重复索引和向量维度冲突。"""
    client = get_chroma_client()

    try:
        client.delete_collection(name=COLLECTION_NAME)
    except Exception:
        # 如果 collection 不存在，删除失败是可以接受的。
        # 教学代码先保持简单，真正生产代码应捕获明确的 NotFound 异常。
        return


def get_question_bank_collection() -> Any:
    """获取或创建题库 collection。

    embedding_function=None 表示我们会手动传入 embeddings。
    """
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=None,
    )


# =========================
# 索引区：把题库文档写入 Chroma
# =========================

def index_question_bank_documents() -> int:
    """把 question_bank 文档写入 Chroma，并返回写入数量。"""
    documents = load_question_bank_documents()

    if not documents:
        raise ValueError("没有可索引的题库文档，请先检查 question_bank 数据")

    reset_question_bank_collection()
    collection = get_question_bank_collection()

    vocabulary = build_vocabulary(documents)

    ids: list[str] = []
    contents: list[str] = []
    metadatas: list[dict[str, Any]] = []
    embeddings: list[list[float]] = []

    for document in documents:
        source_id = document.metadata.get("source_id")

        if source_id is None:
            raise ValueError("文档 metadata 缺少 source_id，无法写入 Chroma")

        ids.append(f"question_bank_{source_id}")
        contents.append(document.content)

        metadata = {
            "source_id": int(source_id),
            "skill": str(document.metadata.get("skill", "")),
            "difficulty": str(document.metadata.get("difficulty", "")),
            "source": str(document.metadata.get("source", "")),
            "created_at": str(document.metadata.get("created_at", "")),
        }
        metadatas.append(metadata)

        embeddings.append(build_vector(document.content, vocabulary))

    collection.add(
        ids=ids,
        documents=contents,
        metadatas=metadatas,
        embeddings=embeddings,
    )

    return collection.count()


# =========================
# 查询区：使用 Chroma 检索题库
# =========================

def search_question_bank_with_chroma(
    query: str,
    top_k: int = 3,
    skill: str | None = None,
) -> list[dict[str, Any]]:
    """使用 Chroma 检索题库文档。"""
    if not query.strip():
        raise ValueError("query 不能为空")

    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    documents = load_question_bank_documents()

    if not documents:
        return []

    vocabulary = build_vocabulary(documents)
    query_embedding = build_vector(query, vocabulary)

    collection = get_question_bank_collection()

    where = None
    if skill:
        where = {"skill": skill}

    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    return parse_chroma_query_result(result)


# =========================
# 结果解析区：整理 Chroma 返回结构
# =========================

def parse_chroma_query_result(result: dict[str, Any]) -> list[dict[str, Any]]:
    """把 Chroma query 返回值整理成普通列表。"""
    ids = result.get("ids", [[]])[0]
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    parsed_results: list[dict[str, Any]] = []

    for index, item_id in enumerate(ids):
        distance = float(distances[index])

        parsed_results.append(
            {
                "id": item_id,
                "distance": round(distance, 4),
                "score": round(1 / (1 + distance), 4),
                "content": documents[index],
                "metadata": metadatas[index],
            }
        )

    return parsed_results