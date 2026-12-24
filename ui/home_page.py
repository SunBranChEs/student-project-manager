"""首页实时统计卡片和快捷入口。"""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from services.stats_service import dashboard_counts
from ui.theme import COLORS, FONT_FAMILY
# import 引入整个模块；from ... import ... 只取列出的名字。Callable 是 typing 的类型提示，表示可调用的函数对象。


def create_home_page(
    parent: tk.Misc,
    connection: sqlite3.Connection,
    navigate: Callable[[str], None],
) -> ttk.Frame:
    # create_home_page：parent 是父容器，connection 是数据库连接，navigate 是一个“接收页面名字、没有返回值”的函数。
    """创建首页，卡片数据每次打开页面时从数据库刷新。"""
    page = ttk.Frame(parent, padding=(28, 24))
    page.columnconfigure(0, weight=1)
    ttk.Label(page, text="系统概览", font=(FONT_FAMILY, 18, "bold")).grid(
        row=0, column=0, sticky="w"
    )
    ttk.Button(page, text="刷新数据", command=lambda: refresh_page()).grid(row=0, column=0, sticky="e")
    ttk.Label(
        page,
        text="数据来自当前 SQLite 数据库，切换回首页即可刷新。",
        style="Muted.TLabel",
    ).grid(row=1, column=0, sticky="w", pady=(6, 18))

    cards = ttk.Frame(page)
    cards.grid(row=2, column=0, sticky="ew")
    for column in range(5):
        # range(5) 产生 0、1、2、3、4 五个整数，for 依次赋给 column，给五列分别设权重。
        cards.columnconfigure(column, weight=1)

    card_specs = (
        ("students", "学生总数", "学生管理", "#E8F1FF"),
        ("projects", "项目总数", "项目管理", "#E9F8F0"),
        ("enrollments", "选题关系", "选题管理", "#FFF4DD"),
        ("tasks", "任务数量", "任务管理", "#F1ECFF"),
        ("grades", "成绩记录", "成绩管理", "#FFECEF"),
    )
    value_labels: dict[str, tk.Label] = {}
    for column, (key, title, page_name, color) in enumerate(card_specs):
        # enumerate(card_specs) 同时给下标和当前卡片数据；当前数据是四元组，直接解包成 key、title、page_name、color。
        card = tk.Frame(cards, bg=color, highlightthickness=1, highlightbackground="#DCE3EC")
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 7, 0 if column == 4 else 7))
        tk.Label(card, text=title, bg=color, fg=COLORS["muted"], font=(FONT_FAMILY, 10)).pack(
            anchor="w", padx=16, pady=(15, 4)
        )
        value_label = tk.Label(card, text="0", bg=color, fg=COLORS["text"], font=(FONT_FAMILY, 24, "bold"))
        value_label.pack(anchor="w", padx=16)
        tk.Button(
            card,
            text="查看详情 →",
            command=lambda name=page_name: navigate(name),
            bg=color,
            fg=COLORS["primary_dark"],
            activebackground=color,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=(FONT_FAMILY, 9),
        ).pack(anchor="w", padx=12, pady=(4, 12))
        value_labels[key] = value_label

    guide = ttk.Frame(page, padding=22, style="Surface.TFrame")
    guide.grid(row=3, column=0, sticky="ew", pady=(24, 0))
    ttk.Label(guide, text="基础版使用提示", font=(FONT_FAMILY, 13, "bold"), style="Surface.TLabel").pack(anchor="w")
    ttk.Label(
        guide,
        text="先维护学生和项目，再进入选题管理建立关系；任务与成绩页面在基础版中提供筛选与只读展示。",
        style="Surface.TLabel",
    ).pack(anchor="w", pady=(10, 0))

    def refresh_page() -> None:
        try:
            counts = dashboard_counts(connection)
        except sqlite3.Error:
            messagebox.showerror("首页刷新失败", "暂时无法读取数据库统计数据。", parent=page)
            return
        for key, label in value_labels.items():
            # 遍历字典的 .items()：key 是字段名，label 是显示的控件；counts[key] 按键取出数量再转成字符串。
            label.configure(text=str(counts[key]))

    page.refresh_page = refresh_page  # type: ignore[attr-defined]
    refresh_page()
    return page
