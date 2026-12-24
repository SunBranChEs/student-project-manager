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
# from 模块 import (...) 可以分成多行导入多个函数名；这里把要测试的函数取出来直接用。


class StudentServiceTests(unittest.TestCase):
    # 定义测试类继承 unittest.TestCase；setUp、tearDown 这些固定名字的方法由 unittest 自动调用。
    """在临时数据库中测试学生管理，不污染正式数据。"""

    def setUp(self) -> None:
        # setUp 在每个 test_ 测试开始前执行：创建临时目录、临时数据库和表，准备干净的数据环境。
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "test_students.db"
        self.connection = get_connection(self.db_path)
        init_db(self.connection)

    def tearDown(self) -> None:
        # tearDown 在每个测试结束后执行：关连接、删临时目录。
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
        # 连续取值：find_students(...) 返回列表，[0] 取第一行字典，["name"] 再取姓名字段的值。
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
            # with self.assertRaisesRegex(异常类型, 匹配文字)：这段代码必须抛出指定类型的异常，而且提示信息要匹配给出的文字。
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
        """已有选题关联的学生不能被直接误删。"""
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

        with self.assertRaisesRegex(ValueError, "不能直接删除"):
            delete_student(self.connection, "004")
        self.assertIsNotNone(get_student(self.connection, "004"))


if __name__ == "__main__":
    unittest.main()
