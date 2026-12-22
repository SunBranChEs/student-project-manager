"""多个页面共用的表格和项目选项辅助函数。"""

import sqlite3
import tkinter as tk
from tkinter import ttk
from typing import Any, Iterable

from database.repository import fetch_all


def create_table(
    parent: tk.Misc,
    columns: tuple[tuple[str, str, int, str], ...],
    selectmode: str = "browse",
) -> tuple[ttk.Frame, ttk.Treeview]:
    """创建带纵横滚动条的统一表格。"""
    frame = ttk.Frame(parent, style="Surface.TFrame")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    keys = tuple(column[0] for column in columns)
    tree = ttk.Treeview(frame, columns=keys, show="headings", selectmode=selectmode)
    for key, title, width, anchor in columns:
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
    """从“编号 | 名称”文字中读取前面的整数编号。"""
    if not display_text or display_text == "全部项目":
        return None
    try:
        return int(display_text.split("|", 1)[0].strip())
    except ValueError:
        return None


def parse_leading_text(display_text: str) -> str:
    """从“学号 | 姓名”文字中读取前面的学号。"""
    return display_text.split("|", 1)[0].strip() if display_text else ""
