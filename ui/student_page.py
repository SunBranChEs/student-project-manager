"""学生管理页面和表单对话框。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

from services.student_service import (
    add_student,
    delete_student,
    find_students,
    get_student,
    update_student,
)
from services.stats_service import sort_students_by_id
# from 模块 import (...) 分行列出要导入的多个名字；这里还导入了按学号排序的函数 sort_students_by_id。


PageState = dict[str, Any]
# 类型别名：后面写 PageState 就等于写 dict[str, Any]，表示“字符串键、任意值”的字典。


def create_student_page(
    parent: tk.Misc,
    connection: sqlite3.Connection,
) -> ttk.Frame:
    # 定义学生页面的创建函数：parent 是父容器，connection 是数据库连接，返回一个 ttk.Frame 页面控件。
    """创建学生管理页面，并完成首次数据加载。"""
    page = ttk.Frame(parent, padding=(28, 22))
    page.columnconfigure(0, weight=1)
    page.rowconfigure(2, weight=1)

    action_bar = ttk.Frame(page)
    action_bar.grid(row=0, column=0, sticky="ew", pady=(0, 16))
    ttk.Button(
        action_bar,
        text="新增学生",
        style="Primary.TButton",
        command=lambda: open_student_form(page, connection, on_saved),
    ).pack(side="left")
    edit_button = ttk.Button(action_bar, text="编辑", state="disabled")
    edit_button.pack(side="left", padx=(8, 0))
    delete_button = ttk.Button(action_bar, text="删除", state="disabled")
    delete_button.pack(side="left", padx=(8, 0))
    refresh_button = ttk.Button(action_bar, text="刷新")
    refresh_button.pack(side="right")

    search_bar = ttk.Frame(page)
    search_bar.grid(row=1, column=0, sticky="ew", pady=(0, 14))
    ttk.Label(search_bar, text="查询方式").pack(side="left")
    search_type = ttk.Combobox(
        search_bar,
        values=("学号", "姓名"),
        state="readonly",
        width=9,
    )
    search_type.current(0)
    search_type.pack(side="left", padx=(8, 12))
    search_value = ttk.Entry(search_bar, width=30)
    search_value.pack(side="left")
    search_button = ttk.Button(search_bar, text="查询")
    search_button.pack(side="left", padx=(8, 0))
    reset_button = ttk.Button(search_bar, text="重置")
    reset_button.pack(side="left", padx=(8, 0))
    ttk.Label(search_bar, text="基础版使用精确匹配", foreground="#6B7280").pack(
        side="left", padx=(14, 0)
    )

    table_frame = ttk.Frame(page)
    table_frame.grid(row=2, column=0, sticky="nsew")
    table_frame.columnconfigure(0, weight=1)
    table_frame.rowconfigure(0, weight=1)
    columns = ("student_id", "name", "class_name", "email", "phone")
    tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
    headings = {
        "student_id": "学号",
        "name": "姓名",
        "class_name": "班级",
        "email": "电子邮箱",
        "phone": "联系电话",
    }
    widths = {
        "student_id": 130,
        "name": 110,
        "class_name": 130,
        "email": 230,
        "phone": 150,
    }
    for column in columns:
        # for 遍历表头字段元组；每轮用 column 当键，从 headings、widths 两个字典里取对应文字和宽度。
        tree.heading(column, text=headings[column])
        tree.column(column, width=widths[column], minwidth=80, anchor="center")
    tree.column("email", anchor="w")
    tree.grid(row=0, column=0, sticky="nsew")

    scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
    scrollbar.grid(row=0, column=1, sticky="ns")
    tree.configure(yscrollcommand=scrollbar.set)

    status_text = tk.StringVar(value="正在读取学生数据……")
    ttk.Label(page, textvariable=status_text, foreground="#4B5563").grid(
        row=3, column=0, sticky="w", pady=(10, 0)
    )

    state: PageState = {
        "tree": tree,
        "search_type": search_type,
        "search_value": search_value,
        "status_text": status_text,
        "edit_button": edit_button,
        "delete_button": delete_button,
    }

    def on_saved(message: str) -> None:
        # 嵌套函数：保存成功后的回调，先用 state 重置查询，再弹出成功提示；message: str 是参数类型，-> None 表示没有返回值。
        reset_search(state, connection)
        messagebox.showinfo("操作成功", message, parent=page)

    edit_button.configure(command=lambda: edit_selected_student(state, connection, on_saved))
    delete_button.configure(command=lambda: remove_selected_student(state, connection))
    search_button.configure(command=lambda: search_students(state, connection))
    reset_button.configure(command=lambda: reset_search(state, connection))
    refresh_button.configure(command=lambda: refresh_students(state, connection))
    search_value.bind("<Return>", lambda _event: search_students(state, connection))
    tree.bind("<<TreeviewSelect>>", lambda _event: update_action_buttons(state))
    tree.bind(
        "<Double-1>",
        lambda _event: edit_selected_student(state, connection, on_saved),
    )

    refresh_students(state, connection)
    page.refresh_page = lambda: refresh_students(state, connection)  # type: ignore[attr-defined]
    return page


def refresh_students(
    state: PageState,
    connection: sqlite3.Connection,
    field: str | None = None,
    value: str = "",
) -> None:
    # 这个函数刷新学生表格：field 和 value 都有默认值，既可以查全部，也可以带查询条件。
    """查询学生并刷新表格，空结果时显示明确提示。"""
    tree: ttk.Treeview = state["tree"]
    try:
        # try 中调用查询和排序；如果查询条件不对会抛 ValueError，由下面两个 except 分别处理。
        students = sort_students_by_id(find_students(connection, field, value))
    except ValueError as error:
        messagebox.showwarning("查询提示", str(error), parent=tree.winfo_toplevel())
        return
    except sqlite3.Error:
        messagebox.showerror(
            "查询失败",
            "暂时无法读取学生数据，请稍后重试。",
            parent=tree.winfo_toplevel(),
        )
        return

    tree.delete(*tree.get_children())
    for student in students:
        # 逐个取出学生字典；后面的 tree.insert(...) 会把这一行数据插入表格显示。
        tree.insert(
            "",
            "end",
            iid=str(student["student_id"]),
            values=(
                student["student_id"],
                student["name"],
                student["class_name"] or "",
                student["email"] or "",
                student["phone"] or "",
            ),
        )
    if students:
        # 列表非空在 if 中为真；有学生就显示人数，否则走 else 显示“未找到”。
        state["status_text"].set(f"共显示 {len(students)} 名学生。")
    else:
        state["status_text"].set("未找到符合条件的学生。")
    update_action_buttons(state)


def search_students(state: PageState, connection: sqlite3.Connection) -> None:
    """读取查询栏并按学号或姓名进行精确查询。"""
    field_map = {"学号": "student_id", "姓名": "name"}
    selected_type = state["search_type"].get()
    value = state["search_value"].get()
    refresh_students(state, connection, field_map.get(selected_type), value)


def reset_search(state: PageState, connection: sqlite3.Connection) -> None:
    """清空查询条件并重新显示全部学生。"""
    state["search_value"].delete(0, tk.END)
    state["search_type"].current(0)
    refresh_students(state, connection)


def update_action_buttons(state: PageState) -> None:
    """根据表格选择状态启用或禁用编辑、删除按钮。"""
    has_selection = bool(state["tree"].selection())
    button_state = "normal" if has_selection else "disabled"
    # 条件表达式：有选中行就给 "normal"（可点击），否则给 "disabled"。
    state["edit_button"].configure(state=button_state)
    state["delete_button"].configure(state=button_state)


def edit_selected_student(
    state: PageState,
    connection: sqlite3.Connection,
    on_saved: Callable[[str], None],
) -> None:
    """打开当前选中学生的编辑表单。"""
    student_id = _selected_student_id(state)
    if student_id is None:
        # is None 表示没有选中学生；弹窗提示后 return，后面的编辑代码不会执行。
        messagebox.showwarning("操作提示", "请先选择一名学生。", parent=state["tree"])
        return
    try:
        student = get_student(connection, student_id)
    except sqlite3.Error:
        messagebox.showerror("读取失败", "暂时无法读取学生信息。", parent=state["tree"])
        return
    if student is None:
        messagebox.showwarning("操作提示", "该学生已不存在，请刷新列表。", parent=state["tree"])
        refresh_students(state, connection)
        return
    open_student_form(state["tree"], connection, on_saved, student)


def remove_selected_student(state: PageState, connection: sqlite3.Connection) -> None:
    """确认后删除当前选中的无关联学生。"""
    student_id = _selected_student_id(state)
    if student_id is None:
        messagebox.showwarning("操作提示", "请先选择一名学生。", parent=state["tree"])
        return
    values = state["tree"].item(student_id, "values")
    name = values[1] if len(values) > 1 else ""
    confirmed = messagebox.askyesno(
        "确认删除",
        f"确定删除学生“{student_id} {name}”吗？\n此操作不能直接撤销。",
        parent=state["tree"],
    )
    if not confirmed:
        return
    try:
        delete_student(connection, student_id)
    except ValueError as error:
        messagebox.showwarning("无法删除", str(error), parent=state["tree"])
        return
    except sqlite3.Error:
        messagebox.showerror(
            "删除失败",
            "数据库暂时不可写，请稍后重试或检查文件权限。",
            parent=state["tree"],
        )
        return
    refresh_students(state, connection)
    messagebox.showinfo("操作成功", "学生已删除。", parent=state["tree"])


def open_student_form(
    parent: tk.Misc,
    connection: sqlite3.Connection,
    on_saved: Callable[[str], None],
    student: dict[str, Any] | None = None,
) -> None:
    # student 默认是 None：不传表示新增学生，传入字典表示编辑；dict[str, Any] | None 表示“字典或 None”。
    """打开新增或编辑学生的共用表单对话框。"""
    editing = student is not None
    dialog = tk.Toplevel(parent)
    dialog.title("编辑学生" if editing else "新增学生")
    dialog.geometry("500x390")
    dialog.resizable(False, False)
    dialog.transient(parent.winfo_toplevel())
    dialog.grab_set()

    form = ttk.Frame(dialog, padding=24)
    form.pack(fill="both", expand=True)
    form.columnconfigure(1, weight=1)
    fields = (
        ("student_id", "学号 *"),
        ("name", "姓名 *"),
        ("class_name", "班级"),
        ("email", "电子邮箱"),
        ("phone", "联系电话"),
    )
    entries: dict[str, ttk.Entry] = {}
    for row_index, (field, label) in enumerate(fields):
        ttk.Label(form, text=label).grid(row=row_index, column=0, sticky="e", padx=(0, 14), pady=8)
        entry = ttk.Entry(form, width=36)
        entry.grid(row=row_index, column=1, sticky="ew", pady=8)
        entries[field] = entry

    if student is not None:
        for field, _label in fields:
            value = student.get(field)
            if value is not None:
                entries[field].insert(0, str(value))
        entries["student_id"].configure(state="disabled")

    ttk.Label(form, text="* 为必填项", foreground="#6B7280").grid(
        row=len(fields), column=1, sticky="w", pady=(6, 14)
    )
    button_bar = ttk.Frame(form)
    button_bar.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e")
    ttk.Button(button_bar, text="取消", command=dialog.destroy).pack(side="right")

    def save_form() -> None:
        data = {field: entry.get() for field, entry in entries.items()}
        # 字典推导式：entries.items() 每次给出字段名和输入框，把“字段名: 输入框里的文字”组成新的 data 字典。
        try:
            if editing:
                original_id = str(student["student_id"])
                update_student(
                    connection,
                    original_id,
                    {
                        "name": data["name"],
                        "class_name": data["class_name"],
                        "email": data["email"],
                        "phone": data["phone"],
                    },
                )
                success_message = "学生信息已更新。"
            else:
                add_student(connection, data)
                success_message = "学生已新增。"
        except ValueError as error:
            messagebox.showwarning("输入有误", str(error), parent=dialog)
            return
        except sqlite3.Error:
            messagebox.showerror(
                "保存失败",
                "数据库暂时不可写，请稍后重试或检查文件权限。",
                parent=dialog,
            )
            return
        dialog.destroy()
        on_saved(success_message)

    ttk.Button(
        button_bar,
        text="保存",
        style="Primary.TButton",
        command=save_form,
    ).pack(side="right", padx=(0, 8))
    entries["name" if editing else "student_id"].focus_set()
    # 条件表达式放在下标里：编辑时把焦点放在姓名输入框，新增时放在学号输入框。
    dialog.bind("<Escape>", lambda _event: dialog.destroy())


def _selected_student_id(state: PageState) -> str | None:
    # 返回类型 str | None：有选中行就返回学号字符串，没有就返回 None。
    """取得表格中当前选中的学号。"""
    selection = state["tree"].selection()
    return str(selection[0]) if selection else None
