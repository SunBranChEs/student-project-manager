"""首页指标、两项基础统计和学生插入排序。"""

import sqlite3
from typing import Any

from database.repository import fetch_all


def dashboard_counts(connection: sqlite3.Connection) -> dict[str, int]:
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


def project_member_counts(connection: sqlite3.Connection) -> list[dict[str, Any]]:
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
    """用普通循环进行学号文本升序插入排序，不修改原列表。"""
    sorted_students = [dict(student) for student in students]
    for index in range(1, len(sorted_students)):
        current_student = sorted_students[index]
        position = index - 1
        while (
            position >= 0
            and str(sorted_students[position]["student_id"])
            > str(current_student["student_id"])
        ):
            sorted_students[position + 1] = sorted_students[position]
            position -= 1
        sorted_students[position + 1] = current_student
    return sorted_students
