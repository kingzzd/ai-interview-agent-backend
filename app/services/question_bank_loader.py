from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.db.question_bank import list_question_bank_items


# =========================
# 文档模型区：定义 RAG 文档对象
# =========================

@dataclass
class QuestionBankDocument:
    """面试题库文档对象。

    content：后续会被 Embedding 向量化的正文。
    metadata：用于筛选、追踪来源和调试。
    """

    content: str
    metadata: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """转换成字典，方便命令行打印和后续 API 返回。"""
        return {
            "content": self.content,
            "metadata": self.metadata,
        }


# =========================
# 内容构建区：把题库字段拼成检索文本
# =========================

def build_question_bank_content(item: dict[str, Any]) -> str:
    """把一条题库数据转换成适合 RAG 检索的正文文本。"""
    question = str(item.get("question", "")).strip()
    reference_answer = str(item.get("reference_answer", "")).strip()
    scoring_points = item.get("scoring_points", [])

    if not question:
        raise ValueError("题库数据缺少 question，无法构建文档内容")

    if not reference_answer:
        raise ValueError("题库数据缺少 reference_answer，无法构建文档内容")

    if not isinstance(scoring_points, list) or not scoring_points:
        raise ValueError("题库数据 scoring_points 必须是非空列表")

    scoring_text = "\n".join(
        f"{index}. {point}"
        for index, point in enumerate(scoring_points, start=1)
    )

    return (
        f"题目：{question}\n"
        f"参考答案：{reference_answer}\n"
        f"评分点：\n{scoring_text}"
    )


# =========================
# metadata 构建区：保留来源和筛选信息
# =========================

def build_question_bank_metadata(item: dict[str, Any]) -> dict[str, Any]:
    """把题库数据转换成 metadata。"""
    item_id = item.get("id")
    skill = str(item.get("skill", "")).strip()
    difficulty = str(item.get("difficulty", "")).strip()
    source = str(item.get("source", "")).strip() or "manual"
    created_at = str(item.get("created_at", "")).strip()

    if item_id is None:
        raise ValueError("题库数据缺少 id，无法追踪来源")

    if not skill:
        raise ValueError("题库数据缺少 skill，无法按技能筛选")

    if not difficulty:
        raise ValueError("题库数据缺少 difficulty，无法按难度筛选")

    return {
        "source_id": int(item_id),
        "skill": skill,
        "difficulty": difficulty,
        "source": source,
        "created_at": created_at,
    }


# =========================
# 文档加载区：从题库读取并转换为文档
# =========================

def load_question_bank_documents(
    skill: str | None = None,
) -> list[QuestionBankDocument]:
    """从题库加载 RAG 文档，可以按 skill 筛选。"""
    items = list_question_bank_items(skill=skill)

    documents: list[QuestionBankDocument] = []

    for item in items:
        try:
            content = build_question_bank_content(item)
            metadata = build_question_bank_metadata(item)
        except ValueError as exc:
            raise ValueError(
                f"题库数据转换文档失败，item_id={item.get('id')}，原因：{exc}"
            ) from exc

        documents.append(
            QuestionBankDocument(
                content=content,
                metadata=metadata,
            )
        )

    return documents


# =========================
# 调试输出区：转换成普通字典列表
# =========================

def load_question_bank_document_dicts(
    skill: str | None = None,
) -> list[dict[str, Any]]:
    """加载题库文档并转换成字典列表，方便命令行查看。"""
    documents = load_question_bank_documents(skill=skill)
    return [document.to_dict() for document in documents]