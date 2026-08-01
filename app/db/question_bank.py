from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


# =========================
# 配置区：数据库路径
# =========================

DATABASE_PATH = Path("data") / "app.db"


# =========================
# 异常区：题库相关错误
# =========================

class QuestionBankError(Exception):
    """题库模块的自定义异常。"""



# =========================
# 数据库连接区
# =========================

def get_connection() -> sqlite3.Connection:
    """获取 SQLite 数据库连接。"""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(DATABASE_PATH))
    connection.row_factory = sqlite3.Row
    return connection



# =========================
# 数据表初始化区
# =========================

def init_question_bank_table() -> None:
    """初始化面试题库表。"""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS question_bank (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                skill TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                question TEXT NOT NULL,
                reference_answer TEXT NOT NULL,
                scoring_points TEXT NOT NULL,
                source TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()



# =========================
# 数据转换区
# =========================

def parse_question_bank_row(row: sqlite3.Row) -> dict[str, Any]:
    """把数据库行转换成 Python 字典。"""
    return {
        "id": row["id"],
        "skill": row["skill"],
        "difficulty": row["difficulty"],
        "question": row["question"],
        "reference_answer": row["reference_answer"],
        "scoring_points": json.loads(row["scoring_points"]),
        "source": row["source"],
        "created_at": row["created_at"],
    }



# =========================
# 写入区：保存题库题目
# =========================

def save_question_bank_item(
    skill: str,
    difficulty: str,
    question: str,
    reference_answer: str,
    scoring_points: list[str],
    source: str = "manual",
) -> dict[str, Any]:
    """保存一条面试题库数据。"""
    if not skill.strip():
        raise QuestionBankError("skill 不能为空")

    if not difficulty.strip():
        raise QuestionBankError("difficulty 不能为空")

    if not question.strip():
        raise QuestionBankError("question 不能为空")

    if not reference_answer.strip():
        raise QuestionBankError("reference_answer 不能为空")

    if not scoring_points:
        raise QuestionBankError("scoring_points 至少需要 1 条")

    init_question_bank_table()

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO question_bank (
                skill,
                difficulty,
                question,
                reference_answer,
                scoring_points,
                source
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                skill.strip(),
                difficulty.strip(),
                question.strip(),
                reference_answer.strip(),
                json.dumps(scoring_points, ensure_ascii=False),
                source.strip() or "manual",
            ),
        )
        connection.commit()

        item_id = cursor.lastrowid

    item = get_question_bank_item(int(item_id))
    if item is None:
        raise QuestionBankError("题库题目保存后未能读取，请检查数据库状态")

    return item



# =========================
# 查询区：按 ID 查询
# =========================

def get_question_bank_item(item_id: int) -> dict[str, Any] | None:
    """根据 ID 查询单条题库数据。"""
    init_question_bank_table()

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                id,
                skill,
                difficulty,
                question,
                reference_answer,
                scoring_points,
                source,
                created_at
            FROM question_bank
            WHERE id = ?
            """,
            (item_id,),
        ).fetchone()

    if row is None:
        return None

    return parse_question_bank_row(row)



# =========================
# 查询区：查询列表
# =========================

def list_question_bank_items(skill: str | None = None) -> list[dict[str, Any]]:
    """查询题库列表，可以按 skill 筛选。"""
    init_question_bank_table()

    with get_connection() as connection:
        if skill:
            rows = connection.execute(
                """
                SELECT
                    id,
                    skill,
                    difficulty,
                    question,
                    reference_answer,
                    scoring_points,
                    source,
                    created_at
                FROM question_bank
                WHERE skill = ?
                ORDER BY id DESC
                """,
                (skill,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT
                    id,
                    skill,
                    difficulty,
                    question,
                    reference_answer,
                    scoring_points,
                    source,
                    created_at
                FROM question_bank
                ORDER BY id DESC
                """
            ).fetchall()

    return [parse_question_bank_row(row) for row in rows]