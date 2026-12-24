"""程序窗口启动、页面响应和正常退出测试。"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
# 导入标准库中的测试相关模块；from pathlib import Path 只取 Path 这个类来拼路径。


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class ProgramLifecycleTests(unittest.TestCase):
    # 测试类继承 unittest.TestCase，里面每个 test_ 开头的方法都是一个独立测试。
    """在独立进程和临时数据库中验证窗口生命周期。"""

    def test_window_starts_switches_pages_and_exits(self) -> None:
        """完整窗口应启动、响应七页切换并在计划关闭后正常退出。"""
        with tempfile.TemporaryDirectory() as temp_directory:
            # with TemporaryDirectory() as temp_directory：临时目录用完后自动删除，测试数据不会留在磁盘上。
            db_path = Path(temp_directory) / "lifecycle.db"
            script = (
                "from pathlib import Path; "
                "from database.db import get_connection, init_db; "
                "from ui.app import create_main_window; "
                f"c=get_connection(Path(r'{db_path}')); init_db(c); "
                "w=create_main_window(c); w.update(); "
                "[w.navigation_buttons[name].invoke() for name in w.pages]; w.update(); "
                "w.after(100, w.destroy); w.mainloop(); c.close(); print('LIFECYCLE_OK')"
            )
            result = subprocess.run(
                [sys.executable, "-c", script],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            # subprocess.run(...) 启动一个新的 Python 子进程执行 script 字符串，并收集它的标准输出、错误和返回码。
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("LIFECYCLE_OK", result.stdout)

    def test_main_entrypoint_initializes_window_and_closes_connection(self) -> None:
        """正式 main() 流程应初始化临时数据库、启动窗口并正常返回。"""
        with tempfile.TemporaryDirectory() as temp_directory:
            db_path = Path(temp_directory) / "main_entry.db"
            script = f"""
from pathlib import Path
import main
from database.db import get_connection

main.get_connection = lambda: get_connection(Path(r"{db_path}"))
original_create = main.create_main_window

def create_and_close(connection):
    window = original_create(connection)
    window.after(100, window.destroy)
    return window

main.create_main_window = create_and_close
main.main()
check = get_connection(Path(r"{db_path}"))
print("TABLES=" + str(check.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0]))
check.close()
print("MAIN_OK")
"""
            # f"""...""" 是多行 f-string：里面的 {db_path} 会被换成真实路径，其余内容会作为一段 Python 代码交给子进程运行。
            result = subprocess.run(
                [sys.executable, "-c", script],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("TABLES=5", result.stdout)
            self.assertIn("MAIN_OK", result.stdout)


if __name__ == "__main__":
    # 直接运行这个文件时，__name__ 等于 "__main__"，才调用 unittest.main() 运行测试；被导入时不自动运行。
    unittest.main()
