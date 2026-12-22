"""为界面验收创建独立的虚构演示数据库并启动系统。"""

import sys
import tempfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.db import get_connection, init_db
from services.enrollment_service import enroll_student
from services.project_service import add_project
from services.student_service import add_student
from ui.app import create_main_window


def seed_demo_data(connection) -> None:
    """向独立演示数据库写入虚构学生、项目、任务和成绩。"""
    add_student(connection, {"student_id": "20260001", "name": "李明", "class_name": "软件一班", "email": "liming@example.com", "phone": "13800000001"})
    add_student(connection, {"student_id": "20260002", "name": "王芳", "class_name": "软件一班", "email": "wangfang@example.com", "phone": "13800000002"})
    add_student(connection, {"student_id": "20260003", "name": "陈宇", "class_name": "数据二班", "email": "chenyu@example.com", "phone": "13800000003"})
    project_one = add_project(connection, {"title": "校园活动管理平台", "teacher": "张老师", "deadline": "2026-12-25", "capacity": "3", "description": "管理校园活动报名和签到。"})
    project_two = add_project(connection, {"title": "图书借阅分析系统", "teacher": "刘老师", "deadline": "2026-12-28", "capacity": "2", "description": "分析图书借阅情况。"})
    enroll_student(connection, "20260001", project_one, "组长", "student")
    enroll_student(connection, "20260002", project_one, "成员", "teacher")
    enroll_student(connection, "20260003", project_two, "组长", "student")
    connection.execute("INSERT INTO tasks (project_id, title, owner_id, status, due_date) VALUES (?, ?, ?, ?, ?)", (project_one, "完成界面原型", "20260001", "doing", "2026-12-15"))
    connection.execute("INSERT INTO tasks (project_id, title, owner_id, status, due_date) VALUES (?, ?, ?, ?, ?)", (project_two, "整理需求清单", "20260003", "done", "2026-12-10"))
    connection.execute("INSERT INTO grades (project_id, student_id, score, comment) VALUES (?, ?, ?, ?)", (project_one, "20260001", 92, "分工清晰，完成度较高"))
    connection.execute("INSERT INTO grades (project_id, student_id, score, comment) VALUES (?, ?, ?, ?)", (project_one, "20260002", 88, "按时完成负责内容"))
    connection.commit()


def main() -> None:
    """使用临时数据库启动带虚构数据的完整界面。"""
    with tempfile.TemporaryDirectory() as temp_directory:
        connection = get_connection(Path(temp_directory) / "demo.db")
        init_db(connection)
        seed_demo_data(connection)
        window = create_main_window(connection)
        window.mainloop()
        connection.close()


if __name__ == "__main__":
    main()
