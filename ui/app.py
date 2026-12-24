"""学生项目管理系统的主窗口、导航与统一页面切换。"""

import sqlite3
import tkinter as tk
from tkinter import ttk
# import 模块名：导入整个模块；from tkinter import ttk 只导入需要的 ttk。后面的 from ... import ... 也是同一个用法。
from typing import Callable
# Callable[[str], None] 表示“接收一个字符串、没有返回值”的可调用对象（通常指函数）。

from config import WINDOW_MIN_HEIGHT, WINDOW_MIN_WIDTH, WINDOW_SIZE, WINDOW_TITLE
from ui.enrollment_page import create_enrollment_page
from ui.grade_page import create_grade_page
from ui.home_page import create_home_page
from ui.project_page import create_project_page
from ui.stats_page import create_stats_page
from ui.student_page import create_student_page
from ui.task_page import create_task_page
from ui.theme import COLORS, FONT_FAMILY, configure_styles


PAGE_DESCRIPTIONS = {
    "首页": "查看数据库中的实时概览与快捷入口",
    "学生管理": "维护学生基础资料，支持按学号或姓名精确查询",
    "项目管理": "维护项目信息，支持按名称或指导教师精确筛选",
    "选题管理": "学生选题与教师分配共用名额、防重校验",
    "任务管理": "基础版展示任务数据，可按项目和状态筛选",
    "成绩管理": "基础版展示成绩数据，可按项目和学号筛选",
    "统计分析": "按项目参与人数和班级学生人数进行统计",
}


def create_main_window(connection: sqlite3.Connection) -> tk.Tk:
    # 定义主窗口工厂函数：传进来的 connection 是数据库连接，返回类型是 tk.Tk，也就是 Tk 主窗口对象。
    """创建并整合七个基础页面的中文桌面主窗口。"""
    window = tk.Tk()
    window.title(WINDOW_TITLE)
    window.geometry(WINDOW_SIZE)
    window.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
    window.configure(bg=COLORS["background"])
    configure_styles(window)

    window.columnconfigure(1, weight=1)
    window.rowconfigure(0, weight=1)
    sidebar = tk.Frame(window, bg=COLORS["sidebar"], width=215)
    sidebar.grid(row=0, column=0, sticky="ns")
    sidebar.grid_propagate(False)
    tk.Label(sidebar, text="学生项目\n管理系统", bg=COLORS["sidebar"], fg="#FFFFFF", font=(FONT_FAMILY, 16, "bold"), justify="left").pack(anchor="w", padx=22, pady=(28, 8))
    tk.Label(sidebar, text="基础功能整合版", bg=COLORS["sidebar"], fg="#BFD4EA", font=(FONT_FAMILY, 9)).pack(anchor="w", padx=22, pady=(0, 24))

    content = tk.Frame(window, bg=COLORS["background"])
    content.grid(row=0, column=1, sticky="nsew")
    content.columnconfigure(0, weight=1)
    content.rowconfigure(1, weight=1)
    header = tk.Frame(content, bg=COLORS["surface"], height=78, highlightthickness=1, highlightbackground=COLORS["border"])
    header.grid(row=0, column=0, sticky="ew")
    header.grid_propagate(False)
    title_block = tk.Frame(header, bg=COLORS["surface"])
    title_block.pack(side="left", padx=28, pady=13)
    title_label = tk.Label(title_block, text="首页", bg=COLORS["surface"], fg=COLORS["text"], font=(FONT_FAMILY, 18, "bold"))
    title_label.pack(anchor="w")
    description_label = tk.Label(title_block, text=PAGE_DESCRIPTIONS["首页"], bg=COLORS["surface"], fg=COLORS["muted"], font=(FONT_FAMILY, 9))
    description_label.pack(anchor="w", pady=(3, 0))
    tk.Label(header, text="SQLite · Tkinter", bg=COLORS["surface"], fg=COLORS["muted"], font=(FONT_FAMILY, 9)).pack(side="right", padx=26)

    page_container = ttk.Frame(content)
    page_container.grid(row=1, column=0, sticky="nsew")
    page_container.columnconfigure(0, weight=1)
    page_container.rowconfigure(0, weight=1)

    pages: dict[str, ttk.Frame] = {}
    navigation_buttons: dict[str, tk.Button] = {}
    # 冒号后的 dict[str, ttk.Frame] 等是变量类型提示；花括号 {} 表示新建空字典，用来按名字查页面或按钮。

    def show_page(page_name: str) -> None:
        # 嵌套函数：写在 create_main_window 内部，可以直接使用外层的 pages、navigation_buttons 等变量。
        """抬升目标页面，刷新其真实数据，并同步导航高亮。"""
        page = pages[page_name]
        refresh_page = getattr(page, "refresh_page", None)
        if callable(refresh_page):
            refresh_page()
        page.tkraise()
        title_label.configure(text=page_name)
        description_label.configure(text=PAGE_DESCRIPTIONS[page_name])
        for name, button in navigation_buttons.items():
            # 字典.items() 每次给出一对“键, 值”；这里 name 是页面名，button 是对应按钮。
            button.configure(bg=COLORS["primary"] if name == page_name else COLORS["sidebar"], activebackground=COLORS["primary_dark"] if name == page_name else "#214C78")

    factories: tuple[tuple[str, Callable[[], ttk.Frame]], ...] = (
        ("首页", lambda: create_home_page(page_container, connection, show_page)),
        ("学生管理", lambda: create_student_page(page_container, connection)),
        ("项目管理", lambda: create_project_page(page_container, connection)),
        ("选题管理", lambda: create_enrollment_page(page_container, connection)),
        ("任务管理", lambda: create_task_page(page_container, connection)),
        ("成绩管理", lambda: create_grade_page(page_container, connection)),
        ("统计分析", lambda: create_stats_page(page_container, connection)),
    )
    # 每一项是“页面名 + 工厂小函数（lambda）”；factory 后面加 () 才会真正调用并创建页面。
    for page_name, _factory in factories:
        # for 逐个遍历 factories，两项分别赋给 page_name 和 _factory；下划线开头只是表示“这个变量这轮不用”。
        button = tk.Button(
            sidebar, text=page_name, command=lambda name=page_name: show_page(name),
            bg=COLORS["sidebar"], fg="#FFFFFF", activebackground="#214C78", activeforeground="#FFFFFF",
            relief="flat", bd=0, anchor="w", padx=18, pady=10, cursor="hand2", font=(FONT_FAMILY, 10),
        )
        button.pack(fill="x", padx=12, pady=2)
        navigation_buttons[page_name] = button

    for page_name, factory in factories:
        # 再遍历一次工厂元组，这次调用 factory() 得到页面对象，再放进 pages 字典。
        page = factory()
        page.grid(row=0, column=0, sticky="nsew")
        pages[page_name] = page

    window.show_page = show_page  # type: ignore[attr-defined]
    window.pages = pages  # type: ignore[attr-defined]
    window.navigation_buttons = navigation_buttons  # type: ignore[attr-defined]
    show_page("首页")
    return window
