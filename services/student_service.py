"""学生管理的校验、查询和增删改业务。"""

import sqlite3
from typing import Any, Mapping
# from typing import Any, Mapping：从 typing 取两个类型名；Any 表示任意类型，Mapping 表示可以像字典一样按键取值。

from database.repository import execute_write, fetch_all
from utils.validators import validate_student


def add_student(
    connection: sqlite3.Connection,
    student_data: Mapping[str, object],
) -> bool:
    # 新增函数的签名：connection 是数据库连接，student_data 是字段映射，-> bool 表示成功返回 True。
    """校验并新增一名学生，成功返回 True。"""
    cleaned = validate_student(student_data)
    try:
        execute_write(
            connection,
            """
            INSERT INTO students (student_id, name, class_name, email, phone)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                cleaned["student_id"],
                cleaned["name"],
                cleaned["class_name"],
                cleaned["email"],
                cleaned["phone"],
            ),
        )
        connection.commit()
        return True
    except sqlite3.IntegrityError as error:
        # 捕获数据库完整性错误并保存成 error；下面会回滚并转成更好懂的中文提示。
        connection.rollback()
        if _student_exists(connection, str(cleaned["student_id"])):
            raise ValueError("该学号已经存在，请检查后重新输入。") from error
        raise ValueError("学生信息不符合数据库约束，请检查输入。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def update_student(
    connection: sqlite3.Connection,
    student_id: str,
    changes: Mapping[str, object],
) -> bool:
    """修改指定学生的姓名、班级、邮箱和电话。"""
    current = get_student(connection, student_id)
    if current is None:
        # is None 表示 get_student 没查到这名学生；下面主动报错，后面的更新不会再执行。
        raise ValueError("没有找到要修改的学生。")

    allowed_fields = {"name", "class_name", "email", "phone"}
    # 这是集合（不是字典）：花括号里只有元素、没有“键: 值”，常用来快速判断某个字段是否在允许名单里。
    unknown_fields = set(changes) - allowed_fields
    # set(changes) 把修改字典的键变成集合；- 求差集，得到“不在 allowed_fields 中”的字段。
    if unknown_fields:
        raise ValueError("修改内容中包含不允许更改的字段。")

    merged: dict[str, object] = dict(current)
    merged.update(changes)
    cleaned = validate_student(merged)

    try:
        affected = execute_write(
            connection,
            """
            UPDATE students
            SET name = ?, class_name = ?, email = ?, phone = ?
            WHERE student_id = ?
            """,
            (
                cleaned["name"],
                cleaned["class_name"],
                cleaned["email"],
                cleaned["phone"],
                student_id.strip(),
            ),
        )
        if affected != 1:
            connection.rollback()
            raise ValueError("学生信息没有被修改，请刷新后重试。")
        connection.commit()
        return True
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("修改后的学生信息不符合数据库约束。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def delete_student(connection: sqlite3.Connection, student_id: str) -> bool:
    # 删除函数的签名：传入数据库连接和学号，返回 bool；学号参数的类型是 str。
    """删除无关联数据的学生；有关联时暂时拒绝并给出提示。"""
    normalized_id = student_id.strip()
    if not normalized_id:
        raise ValueError("请先选择要删除的学生。")
    if not _student_exists(connection, normalized_id):
        # not _student_exists(...)：函数返回 False 时 not 就是 True，表示学生根本不存在，直接报错。
        raise ValueError("没有找到要删除的学生。")

    association_counts = _association_counts(connection, normalized_id)
    if any(association_counts.values()):
        # association_counts 是数量字典；values() 取三个数，any(...) 只要有一个非 0 就判断为 True，说明有关联，不能删。
        details = []
        if association_counts["enrollments"]:
            details.append(f"选题 {association_counts['enrollments']} 条")
        if association_counts["tasks"]:
            details.append(f"负责的任务 {association_counts['tasks']} 条")
        if association_counts["grades"]:
            details.append(f"成绩 {association_counts['grades']} 条")
        raise ValueError(
            "该学生存在关联数据（" + "、".join(details) + "），"
            "为保护关联数据，不能直接删除。请先处理相关选题、任务或成绩记录。"
        )

    try:
        affected = execute_write(
            connection,
            "DELETE FROM students WHERE student_id = ?",
            (normalized_id,),
        )
        if affected != 1:
            connection.rollback()
            raise ValueError("学生没有被删除，请刷新后重试。")
        connection.commit()
        return True
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("该学生仍被其他数据使用，暂时不能删除。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def find_students(
    connection: sqlite3.Connection,
    field: str | None = None,
    value: str = "",
) -> list[dict[str, Any]]:
    """列出全部学生，或按学号、姓名进行精确查询。"""
    normalized_value = value.strip()
    if field is None and not normalized_value:
        # 和项目查询同一个套路：既没选查询字段，也还没输入内容时，先直接返回全部学生。
        return fetch_all(
            connection,
            """
            SELECT student_id, name, class_name, email, phone
            FROM students
            """,
        )
    if not normalized_value:
        raise ValueError("请输入要查询的内容。")
    if field == "student_id":
        return fetch_all(
            connection,
            """
            SELECT student_id, name, class_name, email, phone
            FROM students
            WHERE student_id = ?
            """,
            (normalized_value,),
            # 这是一个单元素元组（末尾逗号必须有），SQL 里的 ? 会按位置换成 normalized_value。
        )
    if field == "name":
        return fetch_all(
            connection,
            """
            SELECT student_id, name, class_name, email, phone
            FROM students
            WHERE name = ?
            """,
            (normalized_value,),
        )
    raise ValueError("查询方式只能选择学号或姓名。")


def get_student(
    connection: sqlite3.Connection,
    student_id: str,
) -> dict[str, Any] | None:
    # 返回类型用 | 表示“或者”：查到给一个学生字典，查不到给 None。
    """按学号读取一名学生，不存在时返回 None。"""
    rows = fetch_all(
        connection,
        """
        SELECT student_id, name, class_name, email, phone
        FROM students
        WHERE student_id = ?
        """,
        (student_id.strip(),),
    )
    return rows[0] if rows else None
    # 条件表达式：rows 列表不是空的时候取第一条字典，否则取 None。


def _student_exists(connection: sqlite3.Connection, student_id: str) -> bool:
    """检查学号是否已经存在。"""
    rows = fetch_all(
        connection,
        "SELECT 1 AS found FROM students WHERE student_id = ?",
        (student_id,),
    )
    return bool(rows)
    # bool(rows)：列表有元素就是 True，空列表就是 False，用它来判断学号是否存在。


def _association_counts(
    connection: sqlite3.Connection,
    student_id: str,
) -> dict[str, int]:
    """统计学生在选题、任务和成绩中的关联数量。"""
    row = fetch_all(
        connection,
        """
        SELECT
            (SELECT COUNT(*) FROM enrollments WHERE student_id = ?) AS enrollments,
            (SELECT COUNT(*) FROM tasks WHERE owner_id = ?) AS tasks,
            (SELECT COUNT(*) FROM grades WHERE student_id = ?) AS grades
        """,
        (student_id, student_id, student_id),
    )[0]
    # fetch_all 返回列表，[0] 取第一行字典；后面再用 row["enrollments"] 等键取出三个数量。
    return {
        "enrollments": int(row["enrollments"]),
        "tasks": int(row["tasks"]),
        "grades": int(row["grades"]),
    }
    # 花括号里写“键: 值”就是字典；这里的三个值都先用 int(...) 转成整数。
