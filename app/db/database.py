import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional

DATABASE_PATH = Path("data/app.db")


def get_connection() -> sqlite3.Connection:
    """获取 SQLite 数据库连接。"""
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DATABASE_PATH))
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    """初始化数据库表。"""
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS match_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resume_json TEXT NOT NULL,
                job_json TEXT NOT NULL,
                match_json TEXT NOT NULL,
                score INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS interview_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                match_result_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'created',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (match_result_id) REFERENCES match_results (id)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS interview_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                interview_session_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                question_type TEXT NOT NULL,
                skill TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                reference_answer TEXT NOT NULL,
                scoring_points_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (interview_session_id) REFERENCES interview_sessions (id)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS interview_answers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                interview_question_id INTEGER NOT NULL,
                answer TEXT NOT NULL,
                score INTEGER NOT NULL,
                strengths_json TEXT NOT NULL,
                weaknesses_json TEXT NOT NULL,
                suggestions_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (interview_question_id) REFERENCES interview_questions (id)
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS interview_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                interview_session_id INTEGER NOT NULL,
                overall_score INTEGER NOT NULL,
                summary TEXT NOT NULL,
                strengths_json TEXT NOT NULL,
                weaknesses_json TEXT NOT NULL,
                suggestions_json TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (interview_session_id) REFERENCES interview_sessions (id)
            )
            """
        )
        connection.commit()


def create_conversation(title: str) -> Dict[str, Any]:
    """创建一条会话记录。"""
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("会话标题不能为空")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO conversations (title)
            VALUES (?)
            """,
            (clean_title,),
        )
        connection.commit()
        conversation_id = cursor.lastrowid
        row = connection.execute(
            """
            SELECT id, title, created_at
            FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

    if row is None:
        raise RuntimeError("创建会话后未能读取记录")

    return dict(row)


def list_conversations() -> List[Dict[str, Any]]:
    """查询所有会话记录。"""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, title, created_at
            FROM conversations
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def get_conversation(conversation_id: int) -> Optional[Dict[str, Any]]:
    """根据 ID 查询单个会话。"""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, title, created_at
            FROM conversations
            WHERE id = ?
            """,
            (conversation_id,),
        ).fetchone()

    if row is None:
        return None

    return dict(row)


def save_match_result(
    resume: Dict[str, Any],
    job: Dict[str, Any],
    match: Dict[str, Any],
) -> Dict[str, Any]:
    """保存岗位匹配结果。"""
    score = int(match.get("score", 0))

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO match_results (resume_json, job_json, match_json, score)
            VALUES (?, ?, ?, ?)
            """,
            (
                json.dumps(resume, ensure_ascii=False),
                json.dumps(job, ensure_ascii=False),
                json.dumps(match, ensure_ascii=False),
                score,
            ),
        )
        connection.commit()
        match_result_id = cursor.lastrowid

    result = get_match_result(match_result_id)

    if result is None:
        raise RuntimeError("保存匹配结果后未能读取记录")

    return result


def get_match_result(match_result_id: int) -> Optional[Dict[str, Any]]:
    """根据 ID 查询岗位匹配结果。"""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, resume_json, job_json, match_json, score, created_at
            FROM match_results
            WHERE id = ?
            """,
            (match_result_id,),
        ).fetchone()

    if row is None:
        return None

    result = dict(row)
    result["resume"] = json.loads(result.pop("resume_json"))
    result["job"] = json.loads(result.pop("job_json"))
    result["match"] = json.loads(result.pop("match_json"))
    return result


def list_match_results() -> List[Dict[str, Any]]:
    """查询所有岗位匹配结果。"""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, resume_json, job_json, match_json, score, created_at
            FROM match_results
            ORDER BY id DESC
            """
        ).fetchall()

    results = []
    for row in rows:
        item = dict(row)
        item["resume"] = json.loads(item.pop("resume_json"))
        item["job"] = json.loads(item.pop("job_json"))
        item["match"] = json.loads(item.pop("match_json"))
        results.append(item)

    return results


def create_interview_session(
    match_result_id: int,
    title: str,
) -> Dict[str, Any]:
    """根据岗位匹配结果创建面试会话。"""
    clean_title = title.strip()

    if not clean_title:
        raise ValueError("面试会话标题不能为空")

    if get_match_result(match_result_id) is None:
        raise ValueError("匹配结果不存在")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO interview_sessions (match_result_id, title)
            VALUES (?, ?)
            """,
            (match_result_id, clean_title),
        )
        connection.commit()
        interview_session_id = cursor.lastrowid

        row = connection.execute(
            """
            SELECT id, match_result_id, title, status, created_at
            FROM interview_sessions
            WHERE id = ?
            """,
            (interview_session_id,),
        ).fetchone()

    if row is None:
        raise RuntimeError("创建面试会话后未能读取记录")

    return dict(row)


def list_interview_sessions() -> List[Dict[str, Any]]:
    """查询所有面试会话。"""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT id, match_result_id, title, status, created_at
            FROM interview_sessions
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def get_interview_session(
    interview_session_id: int,
) -> Optional[Dict[str, Any]]:
    """根据 ID 查询面试会话。"""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT id, match_result_id, title, status, created_at
            FROM interview_sessions
            WHERE id = ?
            """,
            (interview_session_id,),
        ).fetchone()

    if row is None:
        return None

    return dict(row)


def save_interview_questions(
    interview_session_id: int,
    questions: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """保存面试题列表。"""
    if get_interview_session(interview_session_id) is None:
        raise ValueError("面试会话不存在")

    saved_questions = []

    with get_connection() as connection:
        for question in questions:
            cursor = connection.execute(
                """
                INSERT INTO interview_questions (
                    interview_session_id,
                    question,
                    question_type,
                    skill,
                    difficulty,
                    reference_answer,
                    scoring_points_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    interview_session_id,
                    question["question"],
                    question["question_type"],
                    question["skill"],
                    question["difficulty"],
                    question["reference_answer"],
                    json.dumps(
                        question.get("scoring_points", []),
                        ensure_ascii=False,
                    ),
                ),
            )
            saved_question_id = cursor.lastrowid
            row = connection.execute(
                """
                SELECT
                    id,
                    interview_session_id,
                    question,
                    question_type,
                    skill,
                    difficulty,
                    reference_answer,
                    scoring_points_json,
                    created_at
                FROM interview_questions
                WHERE id = ?
                """,
                (saved_question_id,),
            ).fetchone()

            if row is not None:
                item = dict(row)
                item["scoring_points"] = json.loads(
                    item.pop("scoring_points_json")
                )
                saved_questions.append(item)

        connection.commit()

    return saved_questions


def get_interview_question(
    interview_question_id: int,
) -> Optional[Dict[str, Any]]:
    """根据 ID 查询面试题。"""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                id,
                interview_session_id,
                question,
                question_type,
                skill,
                difficulty,
                reference_answer,
                scoring_points_json,
                created_at
            FROM interview_questions
            WHERE id = ?
            """,
            (interview_question_id,),
        ).fetchone()

    if row is None:
        return None

    item = dict(row)
    item["scoring_points"] = json.loads(item.pop("scoring_points_json"))
    return item


def list_interview_questions(
    interview_session_id: int,
) -> List[Dict[str, Any]]:
    """查询某个面试会话下的所有问题。"""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                interview_session_id,
                question,
                question_type,
                skill,
                difficulty,
                reference_answer,
                scoring_points_json,
                created_at
            FROM interview_questions
            WHERE interview_session_id = ?
            ORDER BY id ASC
            """,
            (interview_session_id,),
        ).fetchall()

    questions = []
    for row in rows:
        item = dict(row)
        item["scoring_points"] = json.loads(
            item.pop("scoring_points_json")
        )
        questions.append(item)

    return questions


def save_interview_answer(
    interview_question_id: int,
    answer: str,
    score: int,
    strengths: List[str],
    weaknesses: List[str],
    suggestions: List[str],
) -> Dict[str, Any]:
    """保存用户回答和 AI 评分结果。"""
    clean_answer = answer.strip()

    if not clean_answer:
        raise ValueError("回答内容不能为空")

    if get_interview_question(interview_question_id) is None:
        raise ValueError("面试题不存在")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO interview_answers (
                interview_question_id,
                answer,
                score,
                strengths_json,
                weaknesses_json,
                suggestions_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                interview_question_id,
                clean_answer,
                int(score),
                json.dumps(strengths, ensure_ascii=False),
                json.dumps(weaknesses, ensure_ascii=False),
                json.dumps(suggestions, ensure_ascii=False),
            ),
        )
        connection.commit()
        answer_id = cursor.lastrowid

        row = connection.execute(
            """
            SELECT
                id,
                interview_question_id,
                answer,
                score,
                strengths_json,
                weaknesses_json,
                suggestions_json,
                created_at
            FROM interview_answers
            WHERE id = ?
            """,
            (answer_id,),
        ).fetchone()

    if row is None:
        raise RuntimeError("保存回答后未能读取记录")

    item = dict(row)
    item["strengths"] = json.loads(item.pop("strengths_json"))
    item["weaknesses"] = json.loads(item.pop("weaknesses_json"))
    item["suggestions"] = json.loads(item.pop("suggestions_json"))
    return item


def list_interview_answers(
    interview_question_id: int,
) -> List[Dict[str, Any]]:
    """查询某道题下的所有回答记录。"""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                interview_question_id,
                answer,
                score,
                strengths_json,
                weaknesses_json,
                suggestions_json,
                created_at
            FROM interview_answers
            WHERE interview_question_id = ?
            ORDER BY id DESC
            """,
            (interview_question_id,),
        ).fetchall()

    answers = []
    for row in rows:
        item = dict(row)
        item["strengths"] = json.loads(item.pop("strengths_json"))
        item["weaknesses"] = json.loads(item.pop("weaknesses_json"))
        item["suggestions"] = json.loads(item.pop("suggestions_json"))
        answers.append(item)

    return answers


def save_interview_report(
    interview_session_id: int,
    overall_score: int,
    summary: str,
    strengths: List[str],
    weaknesses: List[str],
    suggestions: List[str],
) -> Dict[str, Any]:
    """保存面试报告。"""
    clean_summary = summary.strip()

    if not clean_summary:
        raise ValueError("报告总结不能为空")

    if get_interview_session(interview_session_id) is None:
        raise ValueError("面试会话不存在")

    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO interview_reports (
                interview_session_id,
                overall_score,
                summary,
                strengths_json,
                weaknesses_json,
                suggestions_json
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                interview_session_id,
                int(overall_score),
                clean_summary,
                json.dumps(strengths, ensure_ascii=False),
                json.dumps(weaknesses, ensure_ascii=False),
                json.dumps(suggestions, ensure_ascii=False),
            ),
        )
        connection.commit()
        report_id = cursor.lastrowid

        row = connection.execute(
            """
            SELECT
                id,
                interview_session_id,
                overall_score,
                summary,
                strengths_json,
                weaknesses_json,
                suggestions_json,
                created_at
            FROM interview_reports
            WHERE id = ?
            """,
            (report_id,),
        ).fetchone()

    if row is None:
        raise RuntimeError("保存报告后未能读取记录")

    return _parse_interview_report_row(dict(row))


def get_interview_report_by_session(
    interview_session_id: int,
) -> Optional[Dict[str, Any]]:
    """查询某个面试会话的最新报告。"""
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                id,
                interview_session_id,
                overall_score,
                summary,
                strengths_json,
                weaknesses_json,
                suggestions_json,
                created_at
            FROM interview_reports
            WHERE interview_session_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (interview_session_id,),
        ).fetchone()

    if row is None:
        return None

    return _parse_interview_report_row(dict(row))


def list_interview_reports() -> List[Dict[str, Any]]:
    """查询所有面试报告。"""
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                id,
                interview_session_id,
                overall_score,
                summary,
                strengths_json,
                weaknesses_json,
                suggestions_json,
                created_at
            FROM interview_reports
            ORDER BY id DESC
            """
        ).fetchall()

    return [
        _parse_interview_report_row(dict(row))
        for row in rows
    ]


def _parse_interview_report_row(
    row: Dict[str, Any],
) -> Dict[str, Any]:
    """把报告 JSON 字段恢复成 Python 列表。"""
    row["strengths"] = json.loads(row.pop("strengths_json"))
    row["weaknesses"] = json.loads(row.pop("weaknesses_json"))
    row["suggestions"] = json.loads(row.pop("suggestions_json"))
    return row