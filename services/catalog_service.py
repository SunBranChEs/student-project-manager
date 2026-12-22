"""任务和成绩等基础版只读目录查询。"""

import sqlite3
from typing import Any

from database.repository import fetch_all


def list_tasks(
    connection: sqlite3.Connection,
    project_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """列出任务，可按项目和状态筛选。"""
    sql = """
        SELECT t.task_id, t.project_id, p.title AS project_title,
               t.title, t.owner_id, s.name AS owner_name,
               t.status, t.due_date
        FROM tasks AS t
        JOIN projects AS p ON p.project_id = t.project_id
        LEFT JOIN students AS s ON s.student_id = t.owner_id
        WHERE 1 = 1
    """
    params: list[object] = []
    if project_id is not None:
        sql += " AND t.project_id = ?"
        params.append(project_id)
    if status is not None:
        if status not in {"todo", "doing", "done"}:
            raise ValueError("任务状态筛选值不正确。")
        sql += " AND t.status = ?"
        params.append(status)
    sql += " ORDER BY t.task_id"
    return fetch_all(connection, sql, tuple(params))


def list_grades(
    connection: sqlite3.Connection,
    project_id: int | None = None,
    student_id: str = "",
) -> list[dict[str, Any]]:
    """列出成绩，可按项目或学号精确筛选。"""
    sql = """
        SELECT g.project_id, p.title AS project_title,
               g.student_id, s.name AS student_name,
               g.score, g.comment
        FROM grades AS g
        JOIN projects AS p ON p.project_id = g.project_id
        JOIN students AS s ON s.student_id = g.student_id
        WHERE 1 = 1
    """
    params: list[object] = []
    if project_id is not None:
        sql += " AND g.project_id = ?"
        params.append(project_id)
    normalized_student_id = student_id.strip()
    if normalized_student_id:
        sql += " AND g.student_id = ?"
        params.append(normalized_student_id)
    sql += " ORDER BY g.project_id, g.student_id"
    return fetch_all(connection, sql, tuple(params))
