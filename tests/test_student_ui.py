"""学生管理页面的 Tkinter 启动与数据展示测试。"""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk

from database.db import get_connection, init_db
from services.student_service import add_student
from ui.app import create_main_window


class StudentPageSmokeTests(unittest.TestCase):
    """使用临时数据库验证窗口和学生表格能够真实创建。"""

    def test_window_navigation_and_student_table_start(self) -> None:
        """主窗口应包含学生导航，表格应加载数据库中的学生。"""
        with tempfile.TemporaryDirectory() as temp_directory:
            connection = get_connection(Path(temp_directory) / "ui_test.db")
            init_db(connection)
            add_student(connection, {"student_id": "UI001", "name": "界面测试学生"})
            window = create_main_window(connection)
            try:
                window.update_idletasks()
                buttons = _find_widgets(window, tk.Button)
                button_texts = {button.cget("text") for button in buttons}
                self.assertIn("学生管理", button_texts)

                trees = _find_widgets(window, ttk.Treeview)
                student_trees = [tree for tree in trees if tree.exists("UI001")]
                self.assertEqual(len(student_trees), 1)
                self.assertEqual(student_trees[0].item("UI001", "values")[1], "界面测试学生")
                self.assertEqual(
                    tuple(student_trees[0].cget("columns")),
                    ("student_id", "name", "class_name", "email", "phone"),
                )
            finally:
                window.destroy()
                connection.close()


def _find_widgets(parent: tk.Misc, widget_type: type) -> list:
    """递归查找指定类型的 Tkinter 控件。"""
    found = []
    for child in parent.winfo_children():
        if isinstance(child, widget_type):
            found.append(child)
        found.extend(_find_widgets(child, widget_type))
    return found


if __name__ == "__main__":
    unittest.main()
