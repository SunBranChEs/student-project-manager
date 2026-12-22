"""主界面的统一颜色、字体和 ttk 样式。"""

import tkinter as tk
from tkinter import ttk


COLORS = {
    "background": "#F3F6FA",
    "surface": "#FFFFFF",
    "sidebar": "#173B63",
    "primary": "#2F80ED",
    "primary_dark": "#1D4ED8",
    "text": "#1F2937",
    "muted": "#6B7280",
    "border": "#DCE3EC",
    "success": "#17824B",
    "warning": "#B76E00",
}

FONT_FAMILY = "Microsoft YaHei UI"


def configure_styles(window: tk.Misc) -> None:
    """配置应用内所有 ttk 控件共用的基础样式。"""
    style = ttk.Style(window)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure("TFrame", background=COLORS["background"])
    style.configure(
        "Surface.TFrame",
        background=COLORS["surface"],
        relief="flat",
    )
    style.configure(
        "TLabel",
        background=COLORS["background"],
        foreground=COLORS["text"],
        font=(FONT_FAMILY, 10),
    )
    style.configure(
        "Surface.TLabel",
        background=COLORS["surface"],
        foreground=COLORS["text"],
        font=(FONT_FAMILY, 10),
    )
    style.configure(
        "Muted.TLabel",
        background=COLORS["background"],
        foreground=COLORS["muted"],
        font=(FONT_FAMILY, 9),
    )
    style.configure("TButton", font=(FONT_FAMILY, 10), padding=(12, 7))
    style.configure(
        "Primary.TButton",
        font=(FONT_FAMILY, 10, "bold"),
        foreground="#FFFFFF",
        background=COLORS["primary"],
        padding=(14, 8),
    )
    style.map(
        "Primary.TButton",
        background=[("active", COLORS["primary_dark"]), ("disabled", "#9FBFEA")],
        foreground=[("disabled", "#F4F7FB")],
    )
    style.configure(
        "Danger.TButton",
        font=(FONT_FAMILY, 10),
        foreground="#B42318",
        padding=(12, 7),
    )
    style.configure(
        "Treeview",
        font=(FONT_FAMILY, 10),
        rowheight=31,
        background=COLORS["surface"],
        fieldbackground=COLORS["surface"],
        foreground=COLORS["text"],
        bordercolor=COLORS["border"],
    )
    style.map("Treeview", background=[("selected", "#D9EAFE")], foreground=[("selected", COLORS["text"])])
    style.configure(
        "Treeview.Heading",
        font=(FONT_FAMILY, 10, "bold"),
        background="#EAF0F7",
        foreground="#344054",
        padding=(8, 8),
    )
    style.map("Treeview.Heading", background=[("active", "#DDE7F2")])
    style.configure("TEntry", padding=6)
    style.configure("TCombobox", padding=5)
