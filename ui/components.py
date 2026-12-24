"""多个页面共用的表格和项目选项辅助函数。"""

import sqlite3
import tkinter as tk
from tkinter import ttk
from typing import Any, Iterable
# 这里的 import 用来引入模块或名字：sqlite3 是模块，ttk 是 tkinter 下的子模块，Any、Iterable 是 typing 里的类型提示。

from database.repository import fetch_all


def create_table(
    parent: tk.Misc,
    columns: tuple[tuple[str, str, int, str], ...],
    selectmode: str = "browse",
) -> tuple[ttk.Frame, ttk.Treeview]:
    # create_table 返回一个二元组 (ttk.Frame, ttk.Treeview)：外层框架和里面的表格控件。
    """创建带纵横滚动条的统一表格。"""
    frame = ttk.Frame(parent, style="Surface.TFrame")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    keys = tuple(column[0] for column in columns)
    # 圆括号里的 for 是生成器表达式：从每个列定义的四元组中取下标 0 的列名，再用 tuple(...) 合成元组。
    tree = ttk.Treeview(frame, columns=keys, show="headings", selectmode=selectmode)
    for key, title, width, anchor in columns:
        # for 依次把 columns 里的四元组解包成四个变量：key、title、width、anchor。
        tree.heading(key, text=title)
        tree.column(key, width=width, minwidth=70, anchor=anchor)
    tree.grid(row=0, column=0, sticky="nsew")
    vertical = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    horizontal.grid(row=1, column=0, sticky="ew")
    tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    return frame, tree


def replace_table_rows(
    tree: ttk.Treeview,
    rows: Iterable[dict[str, Any]],
    columns: tuple[str, ...],
    iid_field: str | None = None,
) -> int:
    """清空表格并装入新数据，返回行数。"""
    tree.delete(*tree.get_children())
    count = 0
    for row in rows:
        values = tuple("" if row.get(column) is None else row.get(column) for column in columns)
        # 生成器表达式搭配条件：row.get(column) 为 None 时换成空字符串 ""，否则保留原值，最后合成一行显示用的元组。
        options: dict[str, object] = {"values": values}
        if iid_field is not None:
            options["iid"] = str(row[iid_field])
        tree.insert("", "end", **options)
        count += 1
    return count


def load_project_options(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """读取项目下拉框需要的编号、名称和名额。"""
    return fetch_all(
        connection,
        "SELECT project_id, title, capacity FROM projects ORDER BY project_id",
    )


def load_student_options(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    """读取学生下拉框需要的学号和姓名。"""
    return fetch_all(
        connection,
        "SELECT student_id, name FROM students ORDER BY student_id",
    )


def project_display(project: dict[str, Any]) -> str:
    """把项目记录转换为下拉框显示文字。"""
    return f"{project['project_id']} | {project['title']}"


def student_display(student: dict[str, Any]) -> str:
    """把学生记录转换为下拉框显示文字。"""
    return f"{student['student_id']} | {student['name']}"


def parse_leading_integer(display_text: str) -> int | None:
    # 返回类型 int | None 表示两种可能：解析成功是整数，失败或没有输入就是 None。
    """从“编号 | 名称”文字中读取前面的整数编号。"""
    if not display_text or display_text == "全部项目":
        return None
    try:
        return int(display_text.split("|", 1)[0].strip())
        # int(...) 尝试把拆分出来的文字转成整数；如果文字不是数字，会抛出 ValueError，由下面的 except 接住。
    except ValueError:
        return None


def parse_leading_text(display_text: str) -> str:
    """从“学号 | 姓名”文字中读取前面的学号。"""
    return display_text.split("|", 1)[0].strip() if display_text else ""
    # 最后的 A if 条件 else B 是条件表达式：文字非空才分割并取“|”前面的部分，空字符串直接给空字符串。
