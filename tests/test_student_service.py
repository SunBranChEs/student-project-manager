"""学生管理业务的增删改查、校验和持久化测试。"""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from database.db import get_connection, init_db
from services.student_service import (
    add_student,
    delete_student,
    find_students,
    get_student,
    update_student,
)


class StudentServiceTests(unittest.TestCase):
    """在临时数据库中测试学生管理，不污染正式数据。"""

    def setUp(self) -> None:
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "test_students.db"
        self.connection = get_connection(self.db_path)
        init_db(self.connection)

    def tearDown(self) -> None:
        self.connection.close()
        self.temp_directory.cleanup()

    def test_crud_search_and_persistence(self) -> None:
        """新增、查询、修改、重连持久化和删除应形成完整闭环。"""
        self.assertTrue(
            add_student(
                self.connection,
                {
                    "student_id": "20260002",
                    "name": "李华",
                    "class_name": "软件一班",
                    "email": "lihua@example.com",
                    "phone": "13800000002",
                },
            )
        )
        self.assertEqual(find_students(self.connection, "student_id", "20260002")[0]["name"], "李华")
        self.assertEqual(len(find_students(self.connection, "name", "李华")), 1)

        self.assertTrue(
            update_student(
                self.connection,
                "20260002",
                {"name": "李华新", "class_name": "软件二班", "email": "", "phone": "13800000003"},
            )
        )
        self.assertEqual(get_student(self.connection, "20260002")["class_name"], "软件二班")
        self.assertIsNone(get_student(self.connection, "20260002")["email"])

        self.connection.close()
        self.connection = get_connection(self.db_path)
        persisted = get_student(self.connection, "20260002")
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted["name"], "李华新")

        self.assertTrue(delete_student(self.connection, "20260002"))
        self.assertIsNone(get_student(self.connection, "20260002"))

    def test_duplicate_and_invalid_input_are_rejected(self) -> None:
        """重复学号、缺失姓名和错误邮箱应得到明确错误。"""
        data = {"student_id": "001", "name": "王同学", "email": "wang@example.com"}
        add_student(self.connection, data)
        with self.assertRaisesRegex(ValueError, "学号已经存在"):
            add_student(self.connection, data)
        with self.assertRaisesRegex(ValueError, "姓名不能为空"):
            add_student(self.connection, {"student_id": "002", "name": "  "})
        with self.assertRaisesRegex(ValueError, "电子邮箱格式不正确"):
            add_student(
                self.connection,
                {"student_id": "003", "name": "赵同学", "email": "wrong-email"},
            )
        self.assertEqual(
            find_students(self.connection, "student_id", "' OR 1=1 --"),
            [],
        )
        with self.assertRaisesRegex(ValueError, "没有找到要修改的学生"):
            update_student(self.connection, "not-found", {"name": "不存在"})
        with self.assertRaisesRegex(ValueError, "没有找到要删除的学生"):
            delete_student(self.connection, "not-found")

    def test_delete_with_association_is_blocked(self) -> None:
        """关联删除规则未确认时，已有选题的学生不能被误删。"""
        add_student(self.connection, {"student_id": "004", "name": "关联学生"})
        cursor = self.connection.execute(
            "INSERT INTO projects (title, capacity) VALUES (?, ?)",
            ("测试项目", 2),
        )
        project_id = cursor.lastrowid
        self.connection.execute(
            "INSERT INTO enrollments (student_id, project_id) VALUES (?, ?)",
            ("004", project_id),
        )
        self.connection.commit()

        with self.assertRaisesRegex(ValueError, "关联删除规则尚未确认"):
            delete_student(self.connection, "004")
        self.assertIsNotNone(get_student(self.connection, "004"))


if __name__ == "__main__":
    unittest.main()
