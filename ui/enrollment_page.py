"""学生选题与教师分配共用页面。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

from services.enrollment_service import (
    enroll_student,
    get_project_capacity_status,
    list_enrollments,
    remove_enrollment,
)
from ui.components import (
    create_table,
    load_project_options,
    load_student_options,
    parse_leading_integer,
    parse_leading_text,
    project_display,
    replace_table_rows,
    student_display,
)
# from 模块 import (...) 可以用括号把多个名字分行写，只导入这些函数；import sqlite3/tkinter 则导入整个模块。


def create_enrollment_page(parent: tk.Misc, connection: sqlite3.Connection) -> ttk.Frame:
    # 定义创建选题页面的函数：parent 是父容器，connection 是数据库连接，返回值是一个 ttk.Frame 页面。
    """创建选题页面，提供学生选题和教师分配两个入口。"""
    page = ttk.Frame(parent, padding=(28, 22))
    page.columnconfigure(0, weight=1)
    page.rowconfigure(2, weight=1)

    control = ttk.Frame(page, padding=16, style="Surface.TFrame")
    control.grid(row=0, column=0, sticky="ew", pady=(0, 14))
    ttk.Label(control, text="项目", style="Surface.TLabel").grid(row=0, column=0, sticky="w")
    project_box = ttk.Combobox(control, state="readonly", width=30)
    project_box.grid(row=1, column=0, sticky="w", padx=(0, 16), pady=(6, 0))
    ttk.Label(control, text="学生", style="Surface.TLabel").grid(row=0, column=1, sticky="w")
    student_box = ttk.Combobox(control, state="readonly", width=28)
    student_box.grid(row=1, column=1, sticky="w", padx=(0, 16), pady=(6, 0))
    ttk.Label(control, text="组内角色", style="Surface.TLabel").grid(row=0, column=2, sticky="w")
    role_entry = ttk.Entry(control, width=16)
    role_entry.insert(0, "member")
    role_entry.grid(row=1, column=2, sticky="w", padx=(0, 16), pady=(6, 0))
    student_button = ttk.Button(control, text="学生选题", style="Primary.TButton")
    student_button.grid(row=1, column=3, padx=(0, 8), pady=(6, 0))
    teacher_button = ttk.Button(control, text="教师分配")
    teacher_button.grid(row=1, column=4, pady=(6, 0))

    filter_bar = ttk.Frame(page)
    filter_bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))
    capacity_text = tk.StringVar(value="请选择项目查看名额")
    ttk.Label(filter_bar, textvariable=capacity_text).pack(side="left")
    ttk.Button(filter_bar, text="刷新", command=lambda: refresh_page()).pack(side="right")
    remove_button = ttk.Button(filter_bar, text="移除选题", style="Danger.TButton", state="disabled")
    remove_button.pack(side="right", padx=(0, 8))

    table_frame, tree = create_table(
        page,
        (
            ("project_id", "项目编号", 85, "center"),
            ("project_title", "项目名称", 210, "w"),
            ("student_id", "学号", 125, "center"),
            ("student_name", "姓名", 105, "center"),
            ("role", "组内角色", 110, "center"),
            ("joined_at", "加入时间", 165, "center"),
        ),
    )
    table_frame.grid(row=2, column=0, sticky="nsew")
    status_text = tk.StringVar(value="正在读取选题数据……")
    ttk.Label(page, textvariable=status_text, style="Muted.TLabel").grid(row=3, column=0, sticky="w", pady=(10, 0))

    state: dict[str, Any] = {
        "projects": [],
        "students": [],
        "project_box": project_box,
        "student_box": student_box,
        "role_entry": role_entry,
        "capacity_text": capacity_text,
        "tree": tree,
        "remove_button": remove_button,
        "status_text": status_text,
    }
    # state 是一个字典，类型提示 dict[str, Any] 表示键是字符串、值可以是控件、列表等任意类型；界面事件会从里面拿控件。

    def selected_project_id() -> int | None:
        # 内部函数 selected_project_id 的返回类型是 int | None：能从下拉框文字解析出编号就返回 int，否则返回 None。
        return parse_leading_integer(project_box.get())

    def update_capacity() -> None:
        project_id = selected_project_id()
        if project_id is None:
            capacity_text.set("请选择项目查看名额")
            return
        try:
            item = get_project_capacity_status(connection, project_id)
        except sqlite3.Error:
            capacity_text.set("名额读取失败")
            return
        if item is None:
            capacity_text.set("项目已不存在，请刷新")
            return
        capacity_text.set(f"{item['title']}：已选 {item['selected_count']} / 名额 {item['capacity']}")
        # f-string 里花括号 {} 中的表达式会先算出结果再放进字符串里，用来显示项目名、已选人数和名额。

    def refresh_page() -> None:
        current_project = selected_project_id()
        try:
            projects = load_project_options(connection)
            students = load_student_options(connection)
            rows = list_enrollments(connection)
        except sqlite3.Error:
            messagebox.showerror("刷新失败", "暂时无法读取选题数据。", parent=page)
            return
        state["projects"] = projects
        state["students"] = students
        project_values = [project_display(project) for project in projects]
        # 列表推导式：对 projects 的每个元素调用 project_display，返回的字符串组成新的列表，供下拉框使用。
        student_values = [student_display(student) for student in students]
        project_box.configure(values=project_values)
        student_box.configure(values=student_values)
        matching_project = next(
            (index for index, project in enumerate(projects) if project["project_id"] == current_project),
            None,
        )
        # next(生成器, None) 找第一个满足条件的下标；如果全部不满足就用默认值 None。生成器里的 if 是筛选条件。
        if matching_project is not None:
            project_box.current(matching_project)
        elif project_values:
            project_box.current(0)
        else:
            project_box.set("")
        if student_values and not student_box.get():
            student_box.current(0)
        elif not student_values:
            student_box.set("")
        count = replace_table_rows(
            tree,
            rows,
            ("project_id", "project_title", "student_id", "student_name", "role", "joined_at"),
        )
        status_text.set(f"共显示 {count} 条选题关系。" if count else "暂无选题数据，请先准备学生和项目。")
        remove_button.configure(state="disabled")
        update_capacity()

    def remove_selected() -> None:
        """确认后移除表格中选中的学生选题关系。"""
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("操作提示", "请先在下方表格中选择一条选题记录。", parent=page)
            return
        values = tree.item(selected[0], "values")
        # selected 是当前选中的行编号序列，selected[0] 取第一条；tree.item(..., "values") 再从这行取出各列的值。
        project_id = int(values[0])
        student_id = str(values[2])
        if not messagebox.askyesno(
            "确认移除选题",
            f"确定将“{values[3]}（{student_id}）”从项目“{values[1]}”中移除吗？\n"
            "只删除这条选题关系，已有任务和成绩记录会保留。",
            parent=page,
        ):
            return
        try:
            remove_enrollment(connection, student_id, project_id)
        except ValueError as error:
            messagebox.showwarning("无法移除", str(error), parent=page)
            refresh_page()
            return
        except sqlite3.Error:
            messagebox.showerror("移除失败", "数据库暂时不可写，请稍后重试。", parent=page)
            return
        refresh_page()
        messagebox.showinfo("操作成功", "该学生已从项目选题中移除。", parent=page)

    def submit(source: str) -> None:
        project_id = selected_project_id()
        student_id = parse_leading_text(student_box.get())
        if project_id is None:
            # is None 表示下拉框没解析出项目编号；下面的 return 提前结束本次操作，不再查询或报错。
            messagebox.showwarning("操作提示", "请先选择项目。", parent=page)
            return
        if not student_id:
            # 空字符串在 if 中是假，not student_id 就是 True：没选学生时弹出提示并 return。
            messagebox.showwarning("操作提示", "请先选择学生。", parent=page)
            return
        try:
            enroll_student(connection, student_id, project_id, role_entry.get(), source)
        except ValueError as error:
            messagebox.showwarning("无法完成选题", str(error), parent=page)
            return
        except sqlite3.Error:
            messagebox.showerror("选题失败", "数据库暂时不可写，请稍后重试。", parent=page)
            return
        refresh_page()
        action_name = "学生选题" if source == "student" else "教师分配"
        messagebox.showinfo("操作成功", f"{action_name}已完成。", parent=page)

    project_box.bind("<<ComboboxSelected>>", lambda _event: update_capacity())
    student_button.configure(command=lambda: submit("student"))
    teacher_button.configure(command=lambda: submit("teacher"))
    remove_button.configure(command=remove_selected)
    tree.bind(
        "<<TreeviewSelect>>",
        lambda _event: remove_button.configure(state="normal" if tree.selection() else "disabled"),
    )
    page.refresh_page = refresh_page  # type: ignore[attr-defined]
    refresh_page()
    return page
