"""项目管理页面和新增、编辑表单。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable
# 从 typing 取 Any、Callable：Any 表示任意类型，Callable[[str], None] 表示接收字符串、不返回值的函数。

from services.project_service import (
    add_project,
    delete_project,
    find_projects,
    get_project,
    update_project,
)
from ui.components import create_table, replace_table_rows


PageState = dict[str, Any]
# 类型别名：以后写 PageState 就等于写 dict[str, Any]，表示“字符串键、任意类型的值”的字典。


def create_project_page(
    parent: tk.Misc,
    connection: sqlite3.Connection,
) -> ttk.Frame:
    # 定义项目页面：parent 是父容器，connection 是数据库连接；-> ttk.Frame 表示返回页面控件。
    """创建包含完整项目 CRUD 和精确筛选的页面。"""
    page = ttk.Frame(parent, padding=(28, 22))
    page.columnconfigure(0, weight=1)
    page.rowconfigure(2, weight=1)

    action_bar = ttk.Frame(page)
    action_bar.grid(row=0, column=0, sticky="ew", pady=(0, 16))
    ttk.Button(
        action_bar,
        text="新增项目",
        style="Primary.TButton",
        command=lambda: open_project_form(page, connection, on_saved),
    ).pack(side="left")
    edit_button = ttk.Button(action_bar, text="编辑", state="disabled")
    edit_button.pack(side="left", padx=(8, 0))
    delete_button = ttk.Button(action_bar, text="删除项目", style="Danger.TButton", state="disabled")
    delete_button.pack(side="left", padx=(8, 0))
    refresh_button = ttk.Button(action_bar, text="刷新")
    refresh_button.pack(side="right")

    search_bar = ttk.Frame(page)
    search_bar.grid(row=1, column=0, sticky="ew", pady=(0, 14))
    ttk.Label(search_bar, text="查询方式").pack(side="left")
    search_type = ttk.Combobox(search_bar, values=("项目名称", "指导教师"), state="readonly", width=11)
    search_type.current(0)
    search_type.pack(side="left", padx=(8, 12))
    search_value = ttk.Entry(search_bar, width=30)
    search_value.pack(side="left")
    query_button = ttk.Button(search_bar, text="查询")
    query_button.pack(side="left", padx=(8, 0))
    reset_button = ttk.Button(search_bar, text="重置")
    reset_button.pack(side="left", padx=(8, 0))
    ttk.Label(search_bar, text="基础版使用精确匹配", style="Muted.TLabel").pack(side="left", padx=(14, 0))

    table_frame, tree = create_table(
        page,
        (
            ("project_id", "编号", 75, "center"),
            ("title", "项目名称", 220, "w"),
            ("teacher", "指导教师", 130, "center"),
            ("deadline", "截止日期", 115, "center"),
            ("capacity", "名额", 75, "center"),
            ("selected_count", "已选人数", 85, "center"),
            ("description", "项目简介", 260, "w"),
        ),
    )
    table_frame.grid(row=2, column=0, sticky="nsew")
    status_text = tk.StringVar(value="正在读取项目数据……")
    ttk.Label(page, textvariable=status_text, style="Muted.TLabel").grid(row=3, column=0, sticky="w", pady=(10, 0))

    state: PageState = {
        "tree": tree,
        "search_type": search_type,
        "search_value": search_value,
        "status_text": status_text,
        "edit_button": edit_button,
        "delete_button": delete_button,
    }

    def on_saved(message: str) -> None:
        reset_search(state, connection)
        messagebox.showinfo("操作成功", message, parent=page)

    edit_button.configure(command=lambda: edit_selected_project(state, connection, on_saved))
    delete_button.configure(command=lambda: remove_selected_project(state, connection))
    query_button.configure(command=lambda: search_projects(state, connection))
    reset_button.configure(command=lambda: reset_search(state, connection))
    refresh_button.configure(command=lambda: refresh_projects(state, connection))
    search_value.bind("<Return>", lambda _event: search_projects(state, connection))
    # lambda _event: ... 会生成一个匿名小函数作为回调；按下回车时 Tk 会调用它，_event 是事件对象，这里用不到。
    tree.bind("<<TreeviewSelect>>", lambda _event: update_action_buttons(state))
    tree.bind("<Double-1>", lambda _event: edit_selected_project(state, connection, on_saved))

    refresh_projects(state, connection)
    page.refresh_page = lambda: refresh_projects(state, connection)  # type: ignore[attr-defined]
    return page


def refresh_projects(
    state: PageState,
    connection: sqlite3.Connection,
    field: str | None = None,
    value: str = "",
) -> None:
    """查询并刷新项目表格。"""
    try:
        projects = find_projects(connection, field, value)
    except ValueError as error:
        messagebox.showwarning("查询提示", str(error), parent=state["tree"])
        return
    except sqlite3.Error:
        messagebox.showerror("查询失败", "暂时无法读取项目数据。", parent=state["tree"])
        return
    count = replace_table_rows(
        state["tree"],
        projects,
        ("project_id", "title", "teacher", "deadline", "capacity", "selected_count", "description"),
        "project_id",
    )
    state["status_text"].set(f"共显示 {count} 个项目。" if count else "未找到符合条件的项目。")
    update_action_buttons(state)


def search_projects(state: PageState, connection: sqlite3.Connection) -> None:
    """按项目名称或指导教师精确查询。"""
    field = {"项目名称": "title", "指导教师": "teacher"}.get(state["search_type"].get())
    # 字典字面量 + .get(...)：把下拉框显示的中文映射成数据库字段名，查不到就返回 None。
    refresh_projects(state, connection, field, state["search_value"].get())


def reset_search(state: PageState, connection: sqlite3.Connection) -> None:
    """重置项目查询条件并显示全部数据。"""
    state["search_value"].delete(0, tk.END)
    state["search_type"].current(0)
    refresh_projects(state, connection)


def update_action_buttons(state: PageState) -> None:
    """根据表格选择状态控制编辑和删除按钮。"""
    button_state = "normal" if state["tree"].selection() else "disabled"
    # A if 条件 else B 是条件表达式：表格有选中项就给 "normal"，否则给 "disabled"。
    state["edit_button"].configure(state=button_state)
    state["delete_button"].configure(state=button_state)


def edit_selected_project(
    state: PageState,
    connection: sqlite3.Connection,
    on_saved: Callable[[str], None],
) -> None:
    """读取选中项目并打开编辑表单。"""
    project_id = _selected_project_id(state)
    if project_id is None:
        messagebox.showwarning("操作提示", "请先选择一个项目。", parent=state["tree"])
        return
    try:
        project = get_project(connection, project_id)
    except sqlite3.Error:
        messagebox.showerror("读取失败", "暂时无法读取项目信息。", parent=state["tree"])
        return
    if project is None:
        messagebox.showwarning("操作提示", "该项目已不存在，请刷新列表。", parent=state["tree"])
        refresh_projects(state, connection)
        return
    open_project_form(state["tree"], connection, on_saved, project)


def remove_selected_project(state: PageState, connection: sqlite3.Connection) -> None:
    """确认后删除选中的无关联项目。"""
    project_id = _selected_project_id(state)
    if project_id is None:
        messagebox.showwarning("操作提示", "请先选择一个项目。", parent=state["tree"])
        return
    values = state["tree"].item(str(project_id), "values")
    title = values[1] if len(values) > 1 else ""
    if not messagebox.askyesno("确认删除", f"确定删除项目“{project_id} {title}”吗？\n此操作不能直接撤销。", parent=state["tree"]):
        return
    try:
        delete_project(connection, project_id)
    except ValueError as error:
        messagebox.showwarning("无法删除", str(error), parent=state["tree"])
        return
    except sqlite3.Error:
        messagebox.showerror("删除失败", "数据库暂时不可写，请稍后重试。", parent=state["tree"])
        return
    refresh_projects(state, connection)
    messagebox.showinfo("操作成功", "项目已删除。", parent=state["tree"])


def open_project_form(
    parent: tk.Misc,
    connection: sqlite3.Connection,
    on_saved: Callable[[str], None],
    project: dict[str, Any] | None = None,
) -> None:
    # project 参数默认是 None：不传表示新增；传了项目字典表示编辑。dict[str, Any] | None 也是“字典或 None”的类型提示。
    """打开新增或编辑项目的统一表单。"""
    editing = project is not None
    dialog = tk.Toplevel(parent)
    dialog.title("编辑项目" if editing else "新增项目")
    dialog.geometry("570x500")
    dialog.resizable(False, False)
    dialog.transient(parent.winfo_toplevel())
    dialog.grab_set()

    form = ttk.Frame(dialog, padding=24)
    form.pack(fill="both", expand=True)
    form.columnconfigure(1, weight=1)
    entries: dict[str, tk.Widget] = {}
    fields = (
        ("title", "项目名称 *"),
        ("teacher", "指导教师"),
        ("deadline", "截止日期"),
        ("capacity", "项目名额 *"),
    )
    for row, (field, label) in enumerate(fields):
        # enumerate(fields) 同时得到行号和当前二元组；二元组再解包成 field（字段名）和 label（标签文字）。
        ttk.Label(form, text=label).grid(row=row, column=0, sticky="e", padx=(0, 14), pady=8)
        entry = ttk.Entry(form, width=40)
        entry.grid(row=row, column=1, sticky="ew", pady=8)
        entries[field] = entry
    ttk.Label(form, text="日期格式：YYYY-MM-DD；日期可留空", style="Muted.TLabel").grid(row=4, column=1, sticky="w")
    ttk.Label(form, text="项目简介").grid(row=5, column=0, sticky="ne", padx=(0, 14), pady=(12, 8))
    description = tk.Text(form, width=40, height=6, font=("Microsoft YaHei UI", 10), wrap="word")
    description.grid(row=5, column=1, sticky="ew", pady=(12, 8))
    entries["description"] = description

    if project is not None:
        for field in ("title", "teacher", "deadline", "capacity"):
            value = project.get(field)
            if value is not None:
                entries[field].insert(0, str(value))  # type: ignore[attr-defined]
        if project.get("description"):
            description.insert("1.0", str(project["description"]))

    button_bar = ttk.Frame(form)
    button_bar.grid(row=6, column=0, columnspan=2, sticky="e", pady=(16, 0))
    ttk.Button(button_bar, text="取消", command=dialog.destroy).pack(side="right")

    def save_form() -> None:
        data = {
            "title": entries["title"].get(),  # type: ignore[attr-defined]
            "teacher": entries["teacher"].get(),  # type: ignore[attr-defined]
            "deadline": entries["deadline"].get(),  # type: ignore[attr-defined]
            "capacity": entries["capacity"].get(),  # type: ignore[attr-defined]
            "description": description.get("1.0", "end-1c"),
        }
        try:
            if editing:
                update_project(connection, int(project["project_id"]), data)
                # 实际上调用 update_project 的地方：connection 是连接，project_id 转成 int，data 是表单里收集的新内容。
                message = "项目信息已更新。"
            else:
                new_id = add_project(connection, data)
                message = f"项目已新增，编号为 {new_id}。"
        except ValueError as error:
            messagebox.showwarning("输入有误", str(error), parent=dialog)
            return
        except sqlite3.Error:
            messagebox.showerror("保存失败", "数据库暂时不可写，请稍后重试。", parent=dialog)
            return
        dialog.destroy()
        on_saved(message)

    ttk.Button(button_bar, text="保存", style="Primary.TButton", command=save_form).pack(side="right", padx=(0, 8))
    entries["title"].focus_set()
    dialog.bind("<Escape>", lambda _event: dialog.destroy())


def _selected_project_id(state: PageState) -> int | None:
    # -> int | None：如果有选中的行就返回 int，没选中就返回 None，调用方会用 is None 判断。
    """取得当前选中项目编号。"""
    selection = state["tree"].selection()
    return int(selection[0]) if selection else None
