"""成绩管理基础版只读展示页面。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from services.catalog_service import list_grades
from ui.components import create_table, load_project_options, parse_leading_integer, project_display, replace_table_rows
# from ... import ... 只导入用得到的函数名；import ... 导入整个模块，后面的 sqlite3、tk、ttk、messagebox 都是这样用的。


def create_grade_page(parent: tk.Misc, connection: sqlite3.Connection) -> ttk.Frame:
    # 定义成绩页面的创建函数：传入父容器和数据库连接，返回 ttk.Frame 页面。
    """创建成绩筛选与只读列表页面；基础版不提供录入、修改和删除。"""
    page = ttk.Frame(parent, padding=(28, 22))
    page.columnconfigure(0, weight=1)
    page.rowconfigure(1, weight=1)

    filter_bar = ttk.Frame(page)
    filter_bar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
    ttk.Label(filter_bar, text="项目").pack(side="left")
    project_box = ttk.Combobox(filter_bar, state="readonly", width=28)
    project_box.pack(side="left", padx=(8, 16))
    ttk.Label(filter_bar, text="学号").pack(side="left")
    student_entry = ttk.Entry(filter_bar, width=20)
    student_entry.pack(side="left", padx=(8, 16))
    ttk.Button(filter_bar, text="查询", command=lambda: refresh_page()).pack(side="left")
    ttk.Button(filter_bar, text="重置", command=lambda: reset_filter()).pack(side="left", padx=(8, 0))
    ttk.Label(filter_bar, text="基础版只读展示", style="Muted.TLabel").pack(side="right", padx=(0, 16))
    ttk.Button(filter_bar, text="刷新", command=lambda: refresh_page()).pack(side="right", padx=(0, 12))

    table_frame, tree = create_table(
        page,
        (
            ("project_title", "项目名称", 220, "w"),
            ("student_id", "学号", 130, "center"),
            ("student_name", "姓名", 110, "center"),
            ("score", "分数", 90, "center"),
            ("comment", "评语", 330, "w"),
        ),
    )
    table_frame.grid(row=1, column=0, sticky="nsew")
    status_text = tk.StringVar(value="正在读取成绩数据……")
    ttk.Label(page, textvariable=status_text, style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(10, 0))

    def refresh_page() -> None:
        current_id = parse_leading_integer(project_box.get())
        try:
            projects = load_project_options(connection)
            rows = list_grades(connection, current_id, student_entry.get())
        except sqlite3.Error:
            messagebox.showerror("查询失败", "暂时无法读取成绩数据。", parent=page)
            return
        values = ["全部项目"] + [project_display(project) for project in projects]
        # 列表推导式生成新列表：每个项目经过 project_display 转成一条下拉选项文字，再和“全部项目”列表拼接。
        project_box.configure(values=values)
        if current_id is None:
            project_box.current(0)
        else:
            target = next((i + 1 for i, project in enumerate(projects) if project["project_id"] == current_id), 0)
            # next((生成器), 0) 从枚举结果里找匹配的项目；enumerate 给每个项目配一个从 0 开始的下标，i+1 才是下拉框里的位置。
            project_box.current(target)
        count = replace_table_rows(tree, rows, ("project_title", "student_id", "student_name", "score", "comment"))
        status_text.set(f"共显示 {count} 条成绩。" if count else "暂无符合条件的成绩数据。")
        # f-string 中 {} 会换成实际的值；后面的 A if 条件 else B 是条件表达式：有数据显示条数，没数据显示“暂无……”。

    def reset_filter() -> None:
        project_box.set("全部项目")
        student_entry.delete(0, tk.END)
        refresh_page()

    student_entry.bind("<Return>", lambda _event: refresh_page())
    # bind 的第二个参数是事件回调；lambda _event: refresh_page() 是临时的小函数，收到事件参数但不用它。
    page.refresh_page = refresh_page  # type: ignore[attr-defined]
    refresh_page()
    return page
