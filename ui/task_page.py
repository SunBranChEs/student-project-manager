"""任务管理基础版只读展示页面。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from services.catalog_service import list_tasks
from ui.components import create_table, load_project_options, parse_leading_integer, project_display, replace_table_rows
# from 模块 import 名字（或函数）只导入列出的名字，多个名字可以写在一行用逗号隔开。


def create_task_page(parent: tk.Misc, connection: sqlite3.Connection) -> ttk.Frame:
    # 定义任务页面的创建函数：传入父容器和数据库连接，返回值是一个 ttk.Frame 页面。
    """创建任务筛选与只读列表页面；基础版不提供任务增删改。"""
    page = ttk.Frame(parent, padding=(28, 22))
    page.columnconfigure(0, weight=1)
    page.rowconfigure(1, weight=1)

    filter_bar = ttk.Frame(page)
    filter_bar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
    ttk.Label(filter_bar, text="项目").pack(side="left")
    project_box = ttk.Combobox(filter_bar, state="readonly", width=28)
    project_box.pack(side="left", padx=(8, 16))
    ttk.Label(filter_bar, text="状态").pack(side="left")
    status_box = ttk.Combobox(filter_bar, values=("全部状态", "待办", "进行中", "已完成"), state="readonly", width=10)
    status_box.current(0)
    status_box.pack(side="left", padx=(8, 16))
    ttk.Button(filter_bar, text="查询", command=lambda: refresh_page()).pack(side="left")
    ttk.Button(filter_bar, text="重置", command=lambda: reset_filter()).pack(side="left", padx=(8, 0))
    ttk.Label(filter_bar, text="基础版只读展示", style="Muted.TLabel").pack(side="right", padx=(0, 16))
    ttk.Button(filter_bar, text="刷新", command=lambda: refresh_page()).pack(side="right", padx=(0, 12))

    table_frame, tree = create_table(
        page,
        (
            ("task_id", "任务编号", 85, "center"),
            ("project_title", "所属项目", 190, "w"),
            ("title", "任务名称", 210, "w"),
            ("owner", "负责人", 160, "center"),
            ("status_text", "状态", 95, "center"),
            ("due_date", "截止日期", 120, "center"),
        ),
    )
    table_frame.grid(row=1, column=0, sticky="nsew")
    status_text = tk.StringVar(value="正在读取任务数据……")
    ttk.Label(page, textvariable=status_text, style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(10, 0))

    status_map = {"全部状态": None, "待办": "todo", "进行中": "doing", "已完成": "done"}
    display_status = {"todo": "待办", "doing": "进行中", "done": "已完成"}

    def refresh_page() -> None:
        current_id = parse_leading_integer(project_box.get())
        try:
            projects = load_project_options(connection)
            rows = list_tasks(connection, current_id, status_map.get(status_box.get()))
        except (sqlite3.Error, ValueError) as error:
            # except (sqlite3.Error, ValueError) as error：这两种异常出现任意一种都会走到这里，并命名成 error；下面根据类型决定提示文字。
            messagebox.showerror("查询失败", str(error) if isinstance(error, ValueError) else "暂时无法读取任务数据。", parent=page)
            return
        values = ["全部项目"] + [project_display(project) for project in projects]
        # 列表推导式 + 拼接：先把每个项目转换成显示文字，放进列表，再和 ["全部项目"] 拼成一个更长的列表。
        project_box.configure(values=values)
        if current_id is None:
            project_box.current(0)
        else:
            target = next((i + 1 for i, project in enumerate(projects) if project["project_id"] == current_id), 0)
            # next((生成器), 0) 找项目对应的下拉框位置；找不到就用默认值 0（全部项目）。
            project_box.current(target)
        prepared = []
        for row in rows:
            # 逐条遍历查询结果；dict(row) 先复制成普通字典，再改它的显示字段，避免改动原始查询结果。
            item = dict(row)
            item["owner"] = f"{row['owner_id']} {row['owner_name'] or ''}".strip()
            item["status_text"] = display_status.get(str(row["status"]), row["status"])
            prepared.append(item)
        count = replace_table_rows(tree, prepared, ("task_id", "project_title", "title", "owner", "status_text", "due_date"))
        status_text.set(f"共显示 {count} 条任务。" if count else "暂无符合条件的任务数据。")

    def reset_filter() -> None:
        project_box.set("全部项目")
        status_box.current(0)
        refresh_page()

    page.refresh_page = refresh_page  # type: ignore[attr-defined]
    refresh_page()
    return page
