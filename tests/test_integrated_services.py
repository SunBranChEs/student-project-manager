"""项目、选题、只读展示和统计的整合业务测试。"""

import tempfile
import unittest
from pathlib import Path

from database.db import get_connection, init_db
from services.catalog_service import list_grades, list_tasks
from services.enrollment_service import enroll_student, list_enrollments, remove_enrollment
from services.project_service import (
    add_project,
    delete_project,
    find_projects,
    get_project,
    update_project,
)
from services.stats_service import (
    class_student_counts,
    dashboard_counts,
    project_member_counts,
    sort_students_by_id,
)
from services.student_service import add_student
# 用 from 模块 import 名字的方式引入被测函数；多个名字时可以加括号分行写。


class IntegratedServiceTests(unittest.TestCase):
    # 定义测试类，继承 unittest.TestCase；setUp 和 tearDown 分别负责每个测试前的准备和测试后的清理。
    """使用临时数据库验证模块之间的真实数据联动。"""

    def setUp(self) -> None:
        # setUp 里用的临时目录和临时数据库只属于当前测试；每条数据都是真实写入后再查询。
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_directory.name) / "integrated.db"
        self.connection = get_connection(self.db_path)
        init_db(self.connection)
        add_student(self.connection, {"student_id": "S002", "name": "李同学", "class_name": "软件一班"})
        add_student(self.connection, {"student_id": "S001", "name": "王同学", "class_name": "软件一班"})

    def tearDown(self) -> None:
        self.connection.close()
        self.temp_directory.cleanup()

    def test_project_crud_search_and_persistence(self) -> None:
        """项目新增、精确筛选、修改、重连和删除应正常。"""
        project_id = add_project(
            self.connection,
            {"title": "智慧校园", "teacher": "张老师", "deadline": "2026-12-31", "capacity": "3", "description": "测试项目"},
        )
        self.assertEqual(find_projects(self.connection, "title", "智慧校园")[0]["teacher"], "张老师")
        self.assertEqual(len(find_projects(self.connection, "teacher", "张老师")), 1)
        self.assertTrue(update_project(self.connection, project_id, {"title": "智慧校园系统", "teacher": "李老师", "deadline": "", "capacity": "4", "description": "已修改"}))
        self.assertEqual(get_project(self.connection, project_id)["capacity"], 4)

        self.connection.close()
        self.connection = get_connection(self.db_path)
        self.assertEqual(get_project(self.connection, project_id)["title"], "智慧校园系统")
        self.assertTrue(delete_project(self.connection, project_id))
        self.assertIsNone(get_project(self.connection, project_id))

    def test_project_invalid_input_is_rejected(self) -> None:
        """空名称、错误名额和错误日期不能写入。"""
        with self.assertRaisesRegex(ValueError, "项目名称不能为空"):
            add_project(self.connection, {"title": " ", "capacity": "2"})
        with self.assertRaisesRegex(ValueError, "项目名额必须是正整数"):
            add_project(self.connection, {"title": "项目", "capacity": "0"})
        with self.assertRaisesRegex(ValueError, "截止日期格式不正确"):
            add_project(self.connection, {"title": "项目", "capacity": "2", "deadline": "2026-02-30"})
        self.assertEqual(find_projects(self.connection, "title", "' OR 1=1 --"), [])

    def test_enrollment_capacity_duplicate_and_linkage(self) -> None:
        """选题应防重、防止超额，并联动项目人数与删除限制。"""
        project_id = add_project(self.connection, {"title": "容量项目", "capacity": "1"})
        self.assertTrue(enroll_student(self.connection, "S001", project_id, "组长", "student"))
        self.assertEqual(list_enrollments(self.connection, project_id)[0]["role"], "组长")
        with self.assertRaisesRegex(ValueError, "不能重复选题"):
            enroll_student(self.connection, "S001", project_id, "成员", "teacher")
        with self.assertRaisesRegex(ValueError, "名额已满"):
            enroll_student(self.connection, "S002", project_id, "成员", "teacher")
        with self.assertRaisesRegex(ValueError, "不能直接删除"):
            delete_project(self.connection, project_id)
        self.assertTrue(
            update_project(self.connection, project_id, {"capacity": "2"})
        )
        self.assertEqual(get_project(self.connection, project_id)["capacity"], 2)
        self.assertTrue(enroll_student(self.connection, "S002", project_id, "成员", "teacher"))
        with self.assertRaisesRegex(ValueError, "新名额不能小于当前已选人数 2"):
            update_project(self.connection, project_id, {"capacity": "1"})
        self.assertEqual(get_project(self.connection, project_id)["capacity"], 2)
        stats = project_member_counts(self.connection)
        self.assertEqual(stats[0]["member_count"], 2)

    def test_student_can_join_multiple_projects_but_not_same_twice(self) -> None:
        """多对多选题允许参加不同项目，同一项目仍不可重复。"""
        first_project_id = add_project(self.connection, {"title": "第一项目", "capacity": "2"})
        second_project_id = add_project(self.connection, {"title": "第二项目", "capacity": "2"})
        self.assertTrue(enroll_student(self.connection, "S001", first_project_id))
        self.assertTrue(enroll_student(self.connection, "S001", second_project_id, "成员", "teacher"))
        enrolled_projects = {row["project_id"] for row in list_enrollments(self.connection) if row["student_id"] == "S001"}
        # 集合推导式：从所有选题记录中筛出 S001 的，再只取 project_id 放进集合 {}；集合会自动去重。
        self.assertEqual(enrolled_projects, {first_project_id, second_project_id})
        with self.assertRaisesRegex(ValueError, "不能重复选题"):
            enroll_student(self.connection, "S001", second_project_id)

    def test_remove_enrollment_frees_capacity_and_preserves_other_records(self) -> None:
        """移除选题后名额可复用，项目、学生及已有任务成绩仍保留。"""
        project_id = add_project(self.connection, {"title": "移除测试项目", "capacity": "1"})
        enroll_student(self.connection, "S001", project_id)
        self.connection.execute(
            "INSERT INTO tasks (project_id, title, owner_id) VALUES (?, ?, ?)",
            (project_id, "已有任务", "S001"),
        )
        self.connection.execute(
            "INSERT INTO grades (project_id, student_id, score) VALUES (?, ?, ?)",
            (project_id, "S001", 88),
        )
        self.connection.commit()

        self.assertTrue(remove_enrollment(self.connection, "S001", project_id))
        self.assertEqual(list_enrollments(self.connection, project_id), [])
        self.assertEqual(self.connection.execute("SELECT COUNT(*) FROM students WHERE student_id = ?", ("S001",)).fetchone()[0], 1)
        self.assertIsNotNone(get_project(self.connection, project_id))
        self.assertEqual(len(list_tasks(self.connection, project_id)), 1)
        self.assertEqual(len(list_grades(self.connection, project_id, "S001")), 1)
        with self.assertRaisesRegex(ValueError, "已不存在"):
            remove_enrollment(self.connection, "S001", project_id)
        self.assertTrue(enroll_student(self.connection, "S002", project_id))
        self.assertEqual(list_enrollments(self.connection, project_id)[0]["student_id"], "S002")

    def test_catalog_statistics_dashboard_and_sorting(self) -> None:
        """任务、成绩、首页和两项统计均应来自数据库真实记录。"""
        project_id = add_project(self.connection, {"title": "联动项目", "capacity": "3"})
        enroll_student(self.connection, "S001", project_id)
        self.connection.execute(
            "INSERT INTO tasks (project_id, title, owner_id, status, due_date) VALUES (?, ?, ?, ?, ?)",
            (project_id, "完成原型", "S001", "doing", "2026-12-20"),
        )
        self.connection.execute(
            "INSERT INTO grades (project_id, student_id, score, comment) VALUES (?, ?, ?, ?)",
            (project_id, "S001", 95, "表现优秀"),
        )
        self.connection.commit()

        self.assertEqual(list_tasks(self.connection, project_id, "doing")[0]["title"], "完成原型")
        self.assertEqual(list_grades(self.connection, project_id, "S001")[0]["score"], 95)
        self.assertEqual(class_student_counts(self.connection)[0]["student_count"], 2)
        counts = dashboard_counts(self.connection)
        self.assertEqual(counts, {"students": 2, "projects": 1, "enrollments": 1, "tasks": 1, "grades": 1})

        original = [{"student_id": "S010"}, {"student_id": "S002"}, {"student_id": "S001"}]
        sorted_rows = sort_students_by_id(original)
        self.assertEqual([row["student_id"] for row in sorted_rows], ["S001", "S002", "S010"])
        # 列表推导式：只把每行字典里的 student_id 取出来组成新列表，方便和期望结果比较。
        self.assertEqual(original[0]["student_id"], "S010")

    def test_task_and_grade_associations_block_parent_deletion(self) -> None:
        """任务或成绩关联也必须阻止学生、项目被误删。"""
        project_id = add_project(self.connection, {"title": "关联保护项目", "capacity": "2"})
        self.connection.execute(
            "INSERT INTO tasks (project_id, title, owner_id) VALUES (?, ?, ?)",
            (project_id, "关联任务", "S001"),
        )
        self.connection.execute(
            "INSERT INTO grades (project_id, student_id, score) VALUES (?, ?, ?)",
            (project_id, "S002", 85),
        )
        self.connection.commit()
        from services.student_service import delete_student

        with self.assertRaisesRegex(ValueError, "负责的任务 1 条"):
            delete_student(self.connection, "S001")
        with self.assertRaisesRegex(ValueError, "成绩 1 条"):
            delete_student(self.connection, "S002")
        with self.assertRaisesRegex(ValueError, "任务 1 条.*成绩 1 条"):
            delete_project(self.connection, project_id)


if __name__ == "__main__":
    # 直接运行本文件时才执行 unittest.main() 来跑这些测试；被导入时不会自动运行。
    unittest.main()
