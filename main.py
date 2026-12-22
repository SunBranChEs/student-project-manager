"""学生项目管理系统的程序入口。"""

import sqlite3
from tkinter import messagebox

from database.db import get_connection, init_db
from ui.app import create_main_window


def main() -> None:
    """初始化 SQLite 数据库，然后直接打开基础主窗口。"""
    connection = None
    try:
        connection = get_connection()
        init_db(connection)
    except (OSError, sqlite3.Error) as error:
        if connection is not None:
            connection.close()
        messagebox.showerror("数据库启动失败", "无法初始化数据库，请检查数据目录和文件权限。\n\n" + str(error))
        return

    try:
        window = create_main_window(connection)
        window.mainloop()
    finally:
        connection.close()


if __name__ == "__main__":
    main()
