"""学生选题和教师分配共用的业务规则。"""

import sqlite3
from datetime import datetime

from database.repository import execute_write, fetch_all


def enroll_student(
    connection: sqlite3.Connection,
    student_id: str,
    project_id: int,
    role: str = "member",
    source: str = "student",
) -> bool:
    """检查存在性、防重和名额后建立一条选题关系。"""
    normalized_student_id = student_id.strip()
    normalized_role = role.strip() or "member"
    if not normalized_student_id:
        raise ValueError("请选择学生。")
    if source not in {"student", "teacher"}:
        raise ValueError("选题入口不正确。")

    try:
        connection.execute("BEGIN IMMEDIATE")
        student = connection.execute(
            "SELECT name FROM students WHERE student_id = ?",
            (normalized_student_id,),
        ).fetchone()
        if student is None:
            raise ValueError("所选学生不存在，请刷新后重试。")

        project = connection.execute(
            "SELECT title, capacity FROM projects WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        if project is None:
            raise ValueError("所选项目不存在，请刷新后重试。")

        duplicate = connection.execute(
            """
            SELECT 1 FROM enrollments
            WHERE student_id = ? AND project_id = ?
            """,
            (normalized_student_id, project_id),
        ).fetchone()
        if duplicate is not None:
            raise ValueError("该学生已经参加此项目，不能重复选题。")

        other_project = connection.execute(
            """
            SELECT p.title
            FROM enrollments AS e
            JOIN projects AS p ON p.project_id = e.project_id
            WHERE e.student_id = ? AND e.project_id <> ?
            LIMIT 1
            """,
            (normalized_student_id, project_id),
        ).fetchone()
        if other_project is not None:
            raise ValueError(
                f"该学生已经参加项目“{other_project['title']}”。"
                "一名学生能否参加多个不同项目尚未确认，暂时不能继续添加。"
            )

        current_count = connection.execute(
            "SELECT COUNT(*) FROM enrollments WHERE project_id = ?",
            (project_id,),
        ).fetchone()[0]
        if int(current_count) >= int(project["capacity"]):
            raise ValueError("该项目名额已满，不能继续添加学生。")

        execute_write(
            connection,
            """
            INSERT INTO enrollments (student_id, project_id, role, joined_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                normalized_student_id,
                project_id,
                normalized_role,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        connection.commit()
        return True
    except ValueError:
        connection.rollback()
        raise
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("选题数据重复或关联对象不存在，请刷新后重试。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def list_enrollments(
    connection: sqlite3.Connection,
    project_id: int | None = None,
) -> list[dict[str, object]]:
    """列出选题关系，可按项目编号筛选。"""
    sql = """
        SELECT e.project_id, p.title AS project_title, e.student_id,
               s.name AS student_name, e.role, e.joined_at
        FROM enrollments AS e
        JOIN students AS s ON s.student_id = e.student_id
        JOIN projects AS p ON p.project_id = e.project_id
    """
    params: tuple[object, ...] = ()
    if project_id is not None:
        sql += " WHERE e.project_id = ?"
        params = (project_id,)
    sql += " ORDER BY e.project_id, e.student_id"
    return fetch_all(connection, sql, params)


def remove_enrollment(
    connection: sqlite3.Connection,
    student_id: str,
    project_id: int,
) -> bool:
    """移除一名学生与一个项目的选题关系，保留双方基础资料。"""
    normalized_student_id = student_id.strip()
    if not normalized_student_id:
        raise ValueError("请选择要移除的学生。")

    try:
        connection.execute("BEGIN IMMEDIATE")
        affected = execute_write(
            connection,
            "DELETE FROM enrollments WHERE student_id = ? AND project_id = ?",
            (normalized_student_id, project_id),
        )
        if affected != 1:
            raise ValueError("这条选题关系已不存在，请刷新后重试。")
        connection.commit()
        return True
    except (ValueError, sqlite3.Error):
        connection.rollback()
        raise


def get_project_capacity_status(
    connection: sqlite3.Connection,
    project_id: int,
) -> dict[str, object] | None:
    """读取项目名称、当前人数和名额。"""
    rows = fetch_all(
        connection,
        """
        SELECT p.project_id, p.title, p.capacity,
               COUNT(e.student_id) AS selected_count
        FROM projects AS p
        LEFT JOIN enrollments AS e ON e.project_id = p.project_id
        WHERE p.project_id = ?
        GROUP BY p.project_id
        """,
        (project_id,),
    )
    return rows[0] if rows else None
