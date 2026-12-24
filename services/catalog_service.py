"""任务和成绩等基础版只读目录查询。"""

import sqlite3
from typing import Any
# from typing import Any：只从 typing 拿一个 Any 来用，表示这里的值类型可以是任意类型。

from database.repository import fetch_all


def list_tasks(
    connection: sqlite3.Connection,
    project_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    # 函数签名：project_id 和 status 都用 int | None / str | None 表示“可以是该类型，也可以是 None（不传）”；返回字典列表。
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
    # params 先设成空列表；类型提示 list[object] 表示里面装的值的类型不限，后面会按 ? 的顺序往里追加参数。
    if project_id is not None:
        # 如果传了项目编号（不是 None），就在 SQL 末尾加一个带 ? 的筛选条件。
        sql += " AND t.project_id = ?"
        params.append(project_id)
    if status is not None:
        if status not in {"todo", "doing", "done"}:
            raise ValueError("任务状态筛选值不正确。")
            # not in 是“不在……里面”；状态不是三种合法值之一，就主动用 raise 抛出 ValueError。
        sql += " AND t.status = ?"
        params.append(status)
    sql += " ORDER BY t.task_id"
    return fetch_all(connection, sql, tuple(params))
    # fetch_all 执行 SQL 并返回结果；tuple(params) 把参数列表变成元组，依次填进 ? 里。


def list_grades(
    connection: sqlite3.Connection,
    project_id: int | None = None,
    student_id: str = "",
) -> list[dict[str, Any]]:
    # 另一个查询函数：project_id 可以不传，student_id 默认是空字符串；返回类型仍是字典列表。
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
    # 学号先 strip() 去掉首尾空格，下面判断还有没有内容。
    if normalized_student_id:
        # 非空字符串在条件里算 True；只有输入了学号，才追加学号筛选条件。
        sql += " AND g.student_id = ?"
        params.append(normalized_student_id)
    sql += " ORDER BY g.project_id, g.student_id"
    return fetch_all(connection, sql, tuple(params))
