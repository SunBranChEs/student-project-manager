"""两项基础统计的统一展示页面。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from services.stats_service import class_student_counts, project_member_counts
from ui.components import create_table, replace_table_rows
from ui.theme import FONT_FAMILY
# import 用来引入整个模块，from ... import ... 只取指定的名字；这几行把统计函数、表格工具和字体常量拿过来用。


def create_stats_page(parent: tk.Misc, connection: sqlite3.Connection) -> ttk.Frame:
    # 定义统计页面创建函数：parent 是父容器、connection 是数据库连接，返回一个 ttk.Frame 页面。
    """创建项目人数和班级人数两项真实数据库统计。"""
    page = ttk.Frame(parent, padding=(28, 22))
    page.columnconfigure(0, weight=1)
    page.rowconfigure(3, weight=1)

    summary = ttk.Frame(page)
    summary.grid(row=0, column=0, sticky="ew", pady=(0, 16))
    summary.columnconfigure(0, weight=1)
    summary.columnconfigure(1, weight=1)
    project_total_text = tk.StringVar(value="0")
    class_total_text = tk.StringVar(value="0")
    for column, (title, variable) in enumerate((("已建立项目", project_total_text), ("有记录的班级", class_total_text))):
        # for 可以解包元组：enumerate(...) 产生 (下标, (标题, 变量))，外层取 column，内层再取 title 和 variable。
        card = ttk.Frame(summary, padding=18, style="Surface.TFrame")
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 8 if column == 0 else 0))
        ttk.Label(card, text=title, style="Surface.TLabel").pack(anchor="w")
        ttk.Label(card, textvariable=variable, font=(FONT_FAMILY, 22, "bold"), style="Surface.TLabel").pack(anchor="w", pady=(6, 0))

    tabs = ttk.Notebook(page)
    tabs.grid(row=3, column=0, sticky="nsew")
    project_tab = ttk.Frame(tabs, padding=12, style="Surface.TFrame")
    class_tab = ttk.Frame(tabs, padding=12, style="Surface.TFrame")
    for tab in (project_tab, class_tab):
        # for 遍历一个二元组里的两个页面容器，tab 依次指向 project_tab 和 class_tab。
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)
    tabs.add(project_tab, text="按项目人数")
    tabs.add(class_tab, text="按班级人数")

    ttk.Label(project_tab, text="口径：每个项目对应的选题关系数量；无成员项目也显示 0。", style="Surface.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 10))
    project_frame, project_tree = create_table(
        project_tab,
        (("project_id", "项目编号", 100, "center"), ("title", "项目名称", 280, "w"), ("member_count", "参与人数", 110, "center"), ("capacity", "项目名额", 110, "center")),
    )
    project_frame.grid(row=1, column=0, sticky="nsew")

    ttk.Label(class_tab, text="口径：直接按学生表的班级字段统计，每名学生只计算一次。", style="Surface.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 10))
    class_frame, class_tree = create_table(class_tab, (("class_name", "班级", 300, "w"), ("student_count", "学生人数", 130, "center")))
    class_frame.grid(row=1, column=0, sticky="nsew")

    status_text = tk.StringVar(value="正在计算统计数据……")
    ttk.Label(page, textvariable=status_text, style="Muted.TLabel").grid(row=4, column=0, sticky="w", pady=(10, 0))
    ttk.Button(page, text="刷新统计", command=lambda: refresh_page()).grid(row=2, column=0, sticky="e", pady=(0, 10))

    def refresh_page() -> None:
        try:
            project_rows = project_member_counts(connection)
            class_rows = class_student_counts(connection)
        except sqlite3.Error:
            messagebox.showerror("统计失败", "暂时无法读取数据库统计数据。", parent=page)
            return
        replace_table_rows(project_tree, project_rows, ("project_id", "title", "member_count", "capacity"))
        replace_table_rows(class_tree, class_rows, ("class_name", "student_count"))
        project_total_text.set(str(len(project_rows)))
        class_total_text.set(str(len(class_rows)))
        status_text.set("统计已根据当前数据库重新计算。" if project_rows or class_rows else "暂无可统计的数据。")
        # 条件表达式：project_rows or class_rows 只要有一个非空就是真，显示前一句，否则显示后一句。

    page.refresh_page = refresh_page  # type: ignore[attr-defined]
    refresh_page()
    return page
