"""学生管理页面的 Tkinter 启动与数据展示测试。"""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk

from database.db import get_connection, init_db
from services.student_service import add_student
from ui.app import create_main_window
# import 引入整个模块，from ... import ... 只取列出的名字；这里导入 unittest 的测试基类、临时目录工具和项目里的函数。


class StudentPageSmokeTests(unittest.TestCase):
    # class 用来定义测试类，括号里的 unittest.TestCase 表示继承它；其中 test_ 开头的方法会自动被测试运行器执行。
    """使用临时数据库验证窗口和学生表格能够真实创建。"""

    def test_window_navigation_and_student_table_start(self) -> None:
        """主窗口应包含学生导航，表格应加载数据库中的学生。"""
        with tempfile.TemporaryDirectory() as temp_directory:
            # with 临时目录 as 名字：进入时创建目录，离开 with 时自动清理；后面的数据库文件就放在这个目录里。
            connection = get_connection(Path(temp_directory) / "ui_test.db")
            init_db(connection)
            add_student(connection, {"student_id": "UI001", "name": "界面测试学生"})
            window = create_main_window(connection)
            try:
                # try...finally：这里先运行检查；finally 里的清理无论如何都会执行。
                window.update_idletasks()
                buttons = _find_widgets(window, tk.Button)
                button_texts = {button.cget("text") for button in buttons}
                self.assertIn("学生管理", button_texts)

                trees = _find_widgets(window, ttk.Treeview)
                student_trees = [tree for tree in trees if tree.exists("UI001")]
                # 列表推导式：把 trees 中所有 tree.exists("UI001") 为真的表格挑出来，得到筛选后的新列表。
                self.assertEqual(len(student_trees), 1)
                self.assertEqual(student_trees[0].item("UI001", "values")[1], "界面测试学生")
                self.assertEqual(
                    tuple(student_trees[0].cget("columns")),
                    ("student_id", "name", "class_name", "email", "phone"),
                )
            finally:
                # finally 里销毁窗口并关闭连接，即使上面的断言失败也能做完清理。
                window.destroy()
                connection.close()


def _find_widgets(parent: tk.Misc, widget_type: type) -> list:
    """递归查找指定类型的 Tkinter 控件。"""
    found = []
    for child in parent.winfo_children():
        # 递归调用自己：检查当前子控件之后，还要对它的子控件再调用同一个函数继续向下找。
        if isinstance(child, widget_type):
            found.append(child)
        found.extend(_find_widgets(child, widget_type))
    return found


if __name__ == "__main__":
    unittest.main()
