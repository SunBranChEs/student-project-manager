"""七页统一主界面的启动、切换和中文显示测试。"""

import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from tkinter import ttk
from unittest.mock import patch

from database.db import get_connection, init_db
from services.enrollment_service import enroll_student
from services.project_service import add_project
from services.student_service import add_student
from ui.app import PAGE_DESCRIPTIONS, create_main_window
# import 和 from ... import ... 引入测试工具与项目函数；括号里的多个名字用逗号分隔。


class IntegratedUiTests(unittest.TestCase):
    # 定义测试类并继承 unittest.TestCase，下面的 test_ 方法会被自动发现并执行。
    """验证所有基础页面能够整合创建并依次切换。"""

    def test_all_pages_navigation_and_empty_tables(self) -> None:
        """七个导航页应存在，空数据库也不能导致页面崩溃。"""
        with tempfile.TemporaryDirectory() as temp_directory:
            # 用 with 创建自动清理的临时目录，再把临时数据库放进去。
            connection = get_connection(Path(temp_directory) / "ui_integration.db")
            init_db(connection)
            window = create_main_window(connection)
            try:
                # try...finally 保证窗口和数据库在断言失败时也能被清理。
                window.update_idletasks()
                self.assertEqual(set(window.pages), set(PAGE_DESCRIPTIONS))
                self.assertEqual(set(window.navigation_buttons), set(PAGE_DESCRIPTIONS))
                for page_name in PAGE_DESCRIPTIONS:
                    window.navigation_buttons[page_name].invoke()
                    window.update()
                    stack_order = window.tk.call("wm", "stackorder", window.winfo_toplevel())
                    self.assertTrue(stack_order)
                    visible_widget = window.pages[page_name].winfo_containing(500, 200)
                    self.assertTrue(_is_descendant(visible_widget, window.pages[page_name]))
                for _round in range(10):
                    # for ... in range(10) 把页面来回切换十轮；_round 只表示循环次数，不需要在循环里使用。
                    for page_name in PAGE_DESCRIPTIONS:
                        window.navigation_buttons[page_name].invoke()
                        window.update()
                self.assertGreaterEqual(len(_find_widgets(window, ttk.Treeview)), 7)
                self.assertGreaterEqual(window.winfo_width(), 1024)
                self.assertGreaterEqual(window.winfo_height(), 680)
            finally:
                window.destroy()
                connection.close()

    def test_remove_enrollment_button(self) -> None:
        """选题页选中记录后能通过按钮移除该学生。"""
        with tempfile.TemporaryDirectory() as temp_directory:
            connection = get_connection(Path(temp_directory) / "ui_remove.db")
            init_db(connection)
            add_student(connection, {"student_id": "UI001", "name": "界面测试学生"})
            project_id = add_project(connection, {"title": "界面测试项目", "capacity": "1"})
            enroll_student(connection, "UI001", project_id)
            window = create_main_window(connection)
            try:
                page = window.pages["选题管理"]
                tree = _find_widgets(page, ttk.Treeview)[0]
                button = next(
                    item for item in _find_widgets(page, ttk.Button)
                    if item.cget("text") == "移除选题"
                )
                # next(...) 用生成器表达式筛选按钮控件，返回第一个“文字是移除选题”的按钮。
                self.assertEqual(str(button.cget("state")), "disabled")
                tree.selection_set(tree.get_children()[0])
                window.update()
                self.assertEqual(str(button.cget("state")), "normal")
                with patch("ui.enrollment_page.messagebox.askyesno", return_value=True), patch(
                    "ui.enrollment_page.messagebox.showinfo"
                ):
                    button.invoke()
                self.assertEqual(connection.execute("SELECT COUNT(*) FROM enrollments").fetchone()[0], 0)
                self.assertEqual(tree.get_children(), ())
                self.assertEqual(str(button.cget("state")), "disabled")
            finally:
                window.destroy()
                connection.close()


def _find_widgets(parent: tk.Misc, widget_type: type) -> list:
    # 辅助函数返回列表；参数类型 type 表示 widget_type 传的是一个类，比如 tk.Button。
    """递归查找指定类型控件。"""
    found = []
    for child in parent.winfo_children():
        if isinstance(child, widget_type):
            found.append(child)
        found.extend(_find_widgets(child, widget_type))
    return found


def _is_descendant(widget: tk.Misc | None, expected_parent: tk.Misc) -> bool:
    # widget 可能是控件对象，也可能是 None；-> bool 表示检查结果返回 True 或 False。
    """判断命中控件是否位于期望页面之内。"""
    current = widget
    while current is not None:
        # while 在 current 不是 None 时一直往父级找；找到期望的父控件就返回 True，否则最终 False。
        if current == expected_parent:
            return True
        parent_name = current.winfo_parent()
        if not parent_name:
            return False
        current = current._nametowidget(parent_name)
    return False


if __name__ == "__main__":
    unittest.main()
