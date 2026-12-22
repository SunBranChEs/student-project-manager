"""项目管理的查询、校验和增删改业务。"""

import sqlite3
from typing import Any, Mapping

from database.repository import execute_write, fetch_all
from utils.validators import validate_project


def add_project(
    connection: sqlite3.Connection,
    project_data: Mapping[str, object],
) -> int:
    """校验并新增项目，返回数据库生成的项目编号。"""
    cleaned = validate_project(project_data)
    try:
        cursor = connection.execute(
            """
            INSERT INTO projects (title, description, teacher, deadline, capacity)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                cleaned["title"],
                cleaned["description"],
                cleaned["teacher"],
                cleaned["deadline"],
                cleaned["capacity"],
            ),
        )
        connection.commit()
        return int(cursor.lastrowid)
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("项目信息不符合数据库约束，请检查输入。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def update_project(
    connection: sqlite3.Connection,
    project_id: int,
    changes: Mapping[str, object],
) -> bool:
    """更新指定项目，并阻止名额小于当前已选人数。"""
    current = get_project(connection, project_id)
    if current is None:
        raise ValueError("没有找到要修改的项目。")

    allowed_fields = {"title", "description", "teacher", "deadline", "capacity"}
    if set(changes) - allowed_fields:
        raise ValueError("修改内容中包含不允许更改的字段。")
    merged: dict[str, object] = dict(current)
    merged.update(changes)
    cleaned = validate_project(merged)

    selected_count = count_project_members(connection, project_id)
    old_capacity = int(current["capacity"])
    new_capacity = int(cleaned["capacity"])
    if selected_count > 0 and new_capacity != old_capacity:
        raise ValueError(
            f"该项目已有 {selected_count} 名学生，名额修改规则尚未确认。"
            "请保持原名额，或先与用户确认处理规则。"
        )

    try:
        affected = execute_write(
            connection,
            """
            UPDATE projects
            SET title = ?, description = ?, teacher = ?, deadline = ?, capacity = ?
            WHERE project_id = ?
            """,
            (
                cleaned["title"],
                cleaned["description"],
                cleaned["teacher"],
                cleaned["deadline"],
                cleaned["capacity"],
                project_id,
            ),
        )
        if affected != 1:
            connection.rollback()
            raise ValueError("项目信息没有被修改，请刷新后重试。")
        connection.commit()
        return True
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("修改后的项目信息不符合数据库约束。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def delete_project(connection: sqlite3.Connection, project_id: int) -> bool:
    """删除无关联记录的项目；有关联时安全拒绝。"""
    if get_project(connection, project_id) is None:
        raise ValueError("没有找到要删除的项目。")

    counts = _association_counts(connection, project_id)
    if any(counts.values()):
        details = []
        if counts["enrollments"]:
            details.append(f"选题 {counts['enrollments']} 条")
        if counts["tasks"]:
            details.append(f"任务 {counts['tasks']} 条")
        if counts["grades"]:
            details.append(f"成绩 {counts['grades']} 条")
        message = (
            "该项目存在关联数据（" + "、".join(details) + "），"
            "关联删除规则尚未确认，暂时不能删除。"
        )
        if counts["enrollments"]:
            message += "如需移除学生，请到选题管理选中对应记录，点击“移除选题”。"
        raise ValueError(message)

    try:
        affected = execute_write(
            connection,
            "DELETE FROM projects WHERE project_id = ?",
            (project_id,),
        )
        if affected != 1:
            connection.rollback()
            raise ValueError("项目没有被删除，请刷新后重试。")
        connection.commit()
        return True
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("该项目仍被其他数据使用，暂时不能删除。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def find_projects(
    connection: sqlite3.Connection,
    field: str | None = None,
    value: str = "",
) -> list[dict[str, Any]]:
    """列出全部项目，或按项目名称、指导教师精确筛选。"""
    normalized_value = value.strip()
    base_sql = """
        SELECT p.project_id, p.title, p.description, p.teacher, p.deadline,
               p.capacity, COUNT(e.student_id) AS selected_count
        FROM projects AS p
        LEFT JOIN enrollments AS e ON e.project_id = p.project_id
    """
    if field is None and not normalized_value:
        return fetch_all(
            connection,
            base_sql + " GROUP BY p.project_id ORDER BY p.project_id",
        )
    if not normalized_value:
        raise ValueError("请输入要查询的内容。")
    if field == "title":
        condition = " WHERE p.title = ?"
    elif field == "teacher":
        condition = " WHERE p.teacher = ?"
    else:
        raise ValueError("查询方式只能选择项目名称或指导教师。")
    return fetch_all(
        connection,
        base_sql + condition + " GROUP BY p.project_id ORDER BY p.project_id",
        (normalized_value,),
    )


def get_project(
    connection: sqlite3.Connection,
    project_id: int,
) -> dict[str, Any] | None:
    """按编号读取一个项目，不存在时返回 None。"""
    rows = fetch_all(
        connection,
        """
        SELECT project_id, title, description, teacher, deadline, capacity
        FROM projects WHERE project_id = ?
        """,
        (project_id,),
    )
    return rows[0] if rows else None


def count_project_members(connection: sqlite3.Connection, project_id: int) -> int:
    """返回项目当前选题人数。"""
    row = fetch_all(
        connection,
        "SELECT COUNT(*) AS member_count FROM enrollments WHERE project_id = ?",
        (project_id,),
    )[0]
    return int(row["member_count"])


def _association_counts(
    connection: sqlite3.Connection,
    project_id: int,
) -> dict[str, int]:
    """统计项目在选题、任务和成绩中的关联数量。"""
    row = fetch_all(
        connection,
        """
        SELECT
            (SELECT COUNT(*) FROM enrollments WHERE project_id = ?) AS enrollments,
            (SELECT COUNT(*) FROM tasks WHERE project_id = ?) AS tasks,
            (SELECT COUNT(*) FROM grades WHERE project_id = ?) AS grades
        """,
        (project_id, project_id, project_id),
    )[0]
    return {name: int(row[name]) for name in ("enrollments", "tasks", "grades")}
