"""首页指标、两项基础统计和学生插入排序。"""

import sqlite3
from typing import Any

from database.repository import fetch_all


def dashboard_counts(connection: sqlite3.Connection) -> dict[str, int]:
    # 函数定义：接收数据库连接；-> dict[str, int] 表示返回“键是字符串、值是整数”的字典（五类数据的数量）。
    """从数据库实时读取首页五类数据总量。"""
    row = fetch_all(
        connection,
        """
        SELECT
            (SELECT COUNT(*) FROM students) AS students,
            (SELECT COUNT(*) FROM projects) AS projects,
            (SELECT COUNT(*) FROM enrollments) AS enrollments,
            (SELECT COUNT(*) FROM tasks) AS tasks,
            (SELECT COUNT(*) FROM grades) AS grades
        """,
    )[0]
    return {name: int(row[name]) for name in row}
    # 又用到了字典推导式：for name in row 逐个取 row 的键，把对应的值 int(...) 转成整数组成新字典。


def project_member_counts(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    # 返回值提示 list[dict[str, Any]]：每个项目是一行字典，所有项目装成列表返回。
    """统计每个项目的参与人数，并保留零人项目。"""
    return fetch_all(
        connection,
        """
        SELECT p.project_id, p.title, COUNT(e.student_id) AS member_count, p.capacity
        FROM projects AS p
        LEFT JOIN enrollments AS e ON e.project_id = p.project_id
        GROUP BY p.project_id
        ORDER BY p.project_id
        """,
    )


def class_student_counts(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """按学生表中的班级统计人数，未填写班级统一显示。"""
    return fetch_all(
        connection,
        """
        SELECT COALESCE(NULLIF(TRIM(class_name), ''), '未填写') AS class_name,
               COUNT(*) AS student_count
        FROM students
        GROUP BY COALESCE(NULLIF(TRIM(class_name), ''), '未填写')
        ORDER BY class_name
        """,
    )


def sort_students_by_id(students: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # 排序函数：接收“字典列表”，返回的也是一个新的“字典列表”，原列表里的数据不会被修改。
    """用普通循环进行学号文本升序插入排序，不修改原列表。"""
    sorted_students = [dict(student) for student in students]
    # 列表推导式：[dict(student) for student in students] 把每个学生复制成新字典，再放进新列表。
    for index in range(1, len(sorted_students)):
        #插入排序外层函数（没学）但是len取得是sorted students的数量。
        # range(1, len(sorted_students)) 取的是下标 1 到“长度减 1”，从第二个元素开始；结束值本身不包含，所以不会越界。
        current_student = sorted_students[index]
        position = index - 1
        while (
            position >= 0
            and str(sorted_students[position]["student_id"])
            > str(current_student["student_id"])
        ):
            # while 条件：还没退到列表开头，而且左边那位学生的学号大于当前学生时，就继续把左边的元素往右挪。
            sorted_students[position + 1] = sorted_students[position]
            position -= 1
        sorted_students[position + 1] = current_student
        # 挪完后把当前学生填进空出来的位置，这一轮结束；外层 for 接着取下一个 index。
    return sorted_students
