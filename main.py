"""学生项目管理系统的程序入口。"""

import sqlite3
# import 模块名：把整个模块导进来，后面可以用“模块名.功能”来调用。
from tkinter import messagebox
# from 模块 import 名字：只拿出需要的名字；这里导入 messagebox 用于后面弹出错误提示框。

from database.db import get_connection, init_db
from ui.app import create_main_window
# 从自己项目的 database.db、ui.app 中导入函数，后面的 get_connection、init_db、create_main_window 才可以直接用。


def main() -> None:
    # def 定义主函数 main，它没有参数；-> None 是返回值提示：只负责启动流程，不返回值。
    """初始化 SQLite 数据库，然后直接打开基础主窗口。"""
    connection = None
    try:
        connection = get_connection()
        init_db(connection)
    except (OSError, sqlite3.Error) as error:
        # except (...) as error：捕获括号里的两种异常（系统/文件错误或数据库错误），并把它命名为 error 供下面使用。
        if connection is not None:
            # is not None 用来判断“不是空值”：连接确实建立了，才调用 close() 关掉它。
            connection.close()
        messagebox.showerror("数据库启动失败", "无法初始化数据库，请检查数据目录和文件权限。\n\n" + str(error))
        return

    try:
        window = create_main_window(connection)
        window.mainloop()
        # mainloop() 是窗口的事件循环：程序停在这里等待鼠标、键盘事件，窗口关闭后才继续往下走。
    finally:
        connection.close()
        # finally 里的收尾代码无论 try 中是否出错都会执行，保证数据库连接会被关闭。


if __name__ == "__main__":
    # 只有直接运行 main.py 时 __name__ 才是 "__main__"，条件成立才调用 main()；被别的程序导入时不会自动执行。
    main()
