"""五表 CRUD、数据库约束、统计和重启持久化的系统测试。"""

import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from database.db import get_connection, init_db
from services.catalog_service import list_grades, list_tasks
from services.enrollment_service import enroll_student
from services.stats_service import class_student_counts, dashboard_counts, project_member_counts
# 导入项目模块和标准测试工具；从 concurrent.futures 导入 ThreadPoolExecutor 用来模拟两个线程同时抢名额。


class SystemRuleTests(unittest.TestCase):
    # 测试类继承 unittest.TestCase；setUp 里用临时数据库，tearDown 里清理，测试不碰正式数据库。
    """所有写入均使用临时数据库，不接触正式数据文件。"""

    def setUp(self) -> None:
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "system_rules.db"
        self.connection = get_connection(self.db_path)
        init_db(self.connection)

    def tearDown(self) -> None:
        self.connection.close()
        self.temp_directory.cleanup()

    def test_five_tables_database_crud(self) -> None:
        """五类数据应能按外键顺序完成新增、查询、修改和删除。"""
        connection = self.connection
        connection.execute(
            "INSERT INTO students (student_id, name, class_name) VALUES (?, ?, ?)",
            ("CRUD001", "测试学生", "测试一班"),
        )
        project_id = connection.execute(
            "INSERT INTO projects (title, capacity) VALUES (?, ?)",
            ("CRUD测试项目", 2),
        ).lastrowid
        connection.execute(
            "INSERT INTO enrollments (student_id, project_id, role) VALUES (?, ?, ?)",
            ("CRUD001", project_id, "成员"),
        )
        task_id = connection.execute(
            "INSERT INTO tasks (project_id, title, owner_id, status) VALUES (?, ?, ?, ?)",
            (project_id, "初始任务", "CRUD001", "todo"),
        ).lastrowid
        connection.execute(
            "INSERT INTO grades (project_id, student_id, score, comment) VALUES (?, ?, ?, ?)",
            (project_id, "CRUD001", 80, "初始成绩"),
        )
        connection.commit()

        self.assertEqual(connection.execute("SELECT name FROM students WHERE student_id = ?", ("CRUD001",)).fetchone()[0], "测试学生")
        # 这里连着用了两个下标：fetchone() 返回一行，[0] 取这一行的第一列，因为 SQL 只选了一列 name。
        self.assertEqual(connection.execute("SELECT title FROM projects WHERE project_id = ?", (project_id,)).fetchone()[0], "CRUD测试项目")
        self.assertEqual(connection.execute("SELECT role FROM enrollments WHERE student_id = ? AND project_id = ?", ("CRUD001", project_id)).fetchone()[0], "成员")
        self.assertEqual(list_tasks(connection, project_id)[0]["title"], "初始任务")
        self.assertEqual(list_grades(connection, project_id, "CRUD001")[0]["score"], 80)

        connection.execute("UPDATE students SET name = ? WHERE student_id = ?", ("修改后学生", "CRUD001"))
        connection.execute("UPDATE projects SET title = ? WHERE project_id = ?", ("修改后项目", project_id))
        connection.execute("UPDATE enrollments SET role = ? WHERE student_id = ? AND project_id = ?", ("组长", "CRUD001", project_id))
        connection.execute("UPDATE tasks SET title = ?, status = ? WHERE task_id = ?", ("修改后任务", "doing", task_id))
        connection.execute("UPDATE grades SET score = ?, comment = ? WHERE project_id = ? AND student_id = ?", (90, "修改后成绩", project_id, "CRUD001"))
        connection.commit()
        self.assertEqual(connection.execute("SELECT name FROM students WHERE student_id = ?", ("CRUD001",)).fetchone()[0], "修改后学生")
        self.assertEqual(connection.execute("SELECT title FROM projects WHERE project_id = ?", (project_id,)).fetchone()[0], "修改后项目")
        self.assertEqual(connection.execute("SELECT role FROM enrollments WHERE student_id = ? AND project_id = ?", ("CRUD001", project_id)).fetchone()[0], "组长")
        self.assertEqual(list_tasks(connection, project_id, "doing")[0]["title"], "修改后任务")
        self.assertEqual(list_grades(connection, project_id, "CRUD001")[0]["score"], 90)

        connection.execute("DELETE FROM grades WHERE project_id = ? AND student_id = ?", (project_id, "CRUD001"))
        connection.execute("DELETE FROM tasks WHERE task_id = ?", (task_id,))
        connection.execute("DELETE FROM enrollments WHERE student_id = ? AND project_id = ?", ("CRUD001", project_id))
        connection.execute("DELETE FROM projects WHERE project_id = ?", (project_id,))
        connection.execute("DELETE FROM students WHERE student_id = ?", ("CRUD001",))
        connection.commit()
        for table in ("students", "projects", "enrollments", "tasks", "grades"):
            # for 遍历五个表名的元组；f-string 会把当前表名填进 SQL 的 FROM 后面。
            self.assertEqual(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0)

    def test_task_owner_foreign_key_and_status_constraints(self) -> None:
        """不存在的任务负责人和非法任务状态必须被数据库拒绝。"""
        project_id = self.connection.execute(
            "INSERT INTO projects (title, capacity) VALUES (?, ?)",
            ("任务约束项目", 2),
        ).lastrowid
        self.connection.commit()
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO tasks (project_id, title, owner_id, status) VALUES (?, ?, ?, ?)",
                (project_id, "无效负责人", "NOT-EXISTS", "todo"),
            )
        self.connection.rollback()
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO tasks (project_id, title, status) VALUES (?, ?, ?)",
                (project_id, "无效状态", "invalid"),
            )
        self.connection.rollback()
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 0)

    def test_grade_unique_foreign_keys_update_and_query(self) -> None:
        """成绩关联必须有效，同一项目同一学生只能有一条且可更新查询。"""
        self.connection.execute(
            "INSERT INTO students (student_id, name) VALUES (?, ?)",
            ("GRADE001", "成绩学生"),
        )
        project_id = self.connection.execute(
            "INSERT INTO projects (title, capacity) VALUES (?, ?)",
            ("成绩项目", 2),
        ).lastrowid
        self.connection.execute(
            "INSERT INTO grades (project_id, student_id, score, comment) VALUES (?, ?, ?, ?)",
            (project_id, "GRADE001", 86, "首次录入"),
        )
        self.connection.commit()

        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO grades (project_id, student_id, score) VALUES (?, ?, ?)",
                (project_id, "GRADE001", 90),
            )
        self.connection.rollback()
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "INSERT INTO grades (project_id, student_id, score) VALUES (?, ?, ?)",
                (project_id, "NOT-EXISTS", 90),
            )
        self.connection.rollback()

        self.connection.execute(
            "UPDATE grades SET score = ?, comment = ? WHERE project_id = ? AND student_id = ?",
            (91.5, "修改成功", project_id, "GRADE001"),
        )
        self.connection.commit()
        grade = list_grades(self.connection, project_id, "GRADE001")[0]
        self.assertEqual(grade["score"], 91.5)
        self.assertEqual(grade["comment"], "修改成功")

    def test_statistics_match_hand_calculation(self) -> None:
        """首页、项目人数和班级人数应与手工计算样本一致。"""
        students = (("A001", "甲", "一班"), ("A002", "乙", "一班"), ("B001", "丙", "二班"))
        self.connection.executemany(
            "INSERT INTO students (student_id, name, class_name) VALUES (?, ?, ?)",
            students,
        )
        project_one = self.connection.execute("INSERT INTO projects (title, capacity) VALUES (?, ?)", ("项目一", 3)).lastrowid
        project_two = self.connection.execute("INSERT INTO projects (title, capacity) VALUES (?, ?)", ("项目二", 2)).lastrowid
        self.connection.executemany(
            "INSERT INTO enrollments (student_id, project_id) VALUES (?, ?)",
            (("A001", project_one), ("A002", project_one), ("B001", project_two)),
        )
        self.connection.commit()

        project_counts = {row["title"]: row["member_count"] for row in project_member_counts(self.connection)}
        # 字典推导式：把每个项目的 title 作为键、member_count 作为值，拼成新的统计字典。
        class_counts = {row["class_name"]: row["student_count"] for row in class_student_counts(self.connection)}
        self.assertEqual(project_counts, {"项目一": 2, "项目二": 1})
        self.assertEqual(class_counts, {"一班": 2, "二班": 1})
        self.assertEqual(dashboard_counts(self.connection)["students"], 3)
        self.assertEqual(dashboard_counts(self.connection)["enrollments"], 3)

    def test_reopen_preserves_all_five_types_and_init_is_idempotent(self) -> None:
        """关闭连接、重新初始化后五类记录必须全部保留。"""
        self.connection.execute("INSERT INTO students (student_id, name) VALUES (?, ?)", ("KEEP001", "持久学生"))
        project_id = self.connection.execute("INSERT INTO projects (title, capacity) VALUES (?, ?)", ("持久项目", 2)).lastrowid
        self.connection.execute("INSERT INTO enrollments (student_id, project_id) VALUES (?, ?)", ("KEEP001", project_id))
        self.connection.execute("INSERT INTO tasks (project_id, title, owner_id) VALUES (?, ?, ?)", (project_id, "持久任务", "KEEP001"))
        self.connection.execute("INSERT INTO grades (project_id, student_id, score) VALUES (?, ?, ?)", (project_id, "KEEP001", 89))
        self.connection.commit()
        self.connection.close()

        self.connection = get_connection(self.db_path)
        init_db(self.connection)
        counts = {table: self.connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("students", "projects", "enrollments", "tasks", "grades")}
        # 又是字典推导式：遍历表名元组，用 f-string 查每张表的 COUNT(*)，键是表名、值是记录数。
        self.assertEqual(counts, {"students": 1, "projects": 1, "enrollments": 1, "tasks": 1, "grades": 1})
        self.assertEqual(self.connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_concurrent_last_capacity_allows_only_one_student(self) -> None:
        """两个连接同时争抢最后名额时只能成功写入一条选题。"""
        self.connection.executemany(
            "INSERT INTO students (student_id, name) VALUES (?, ?)",
            (("RACE001", "并发甲"), ("RACE002", "并发乙")),
        )
        project_id = self.connection.execute(
            "INSERT INTO projects (title, capacity) VALUES (?, ?)",
            ("单名额项目", 1),
        ).lastrowid
        self.connection.commit()
        barrier = threading.Barrier(2)

        def try_enroll(student_id: str) -> str:
            # 嵌套函数也可以带参数类型和返回值类型提示；它会被下面的线程池当作任务函数调用。
            connection = get_connection(self.db_path)
            try:
                barrier.wait(timeout=5)
                enroll_student(connection, student_id, project_id)
                return "success"
            except ValueError as error:
                return str(error)
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as executor:
            # with ThreadPoolExecutor(...) as ...：退出 with 时会等线程跑完并自动关闭执行器；map 把两个学号分别交给 try_enroll 并收集返回值。
            results = list(executor.map(try_enroll, ("RACE001", "RACE002")))

        self.assertEqual(results.count("success"), 1)
        self.assertEqual(sum("名额已满" in result for result in results), 1)
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM enrollments WHERE project_id = ?",
                (project_id,),
            ).fetchone()[0],
            1,
        )


if __name__ == "__main__":
    unittest.main()
