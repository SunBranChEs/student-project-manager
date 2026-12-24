"""项目路径和窗口外观的统一配置。"""

from pathlib import Path
# from pathlib import Path：只从 pathlib 导入 Path 类，后面用它表示和拼接文件路径。


PROJECT_ROOT = Path(__file__).resolve().parent
# __file__ 是当前 config.py 的路径；Path(...).resolve() 转成绝对路径，.parent 再取所在的文件夹，作为项目根目录。
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "student_projects.db"
SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"
# 用 / 可以把文件夹和文件名拼成新路径：DATABASE_PATH 指向 data 下的数据库文件，SCHEMA_PATH 指向建表脚本。

WINDOW_TITLE = "学生项目管理系统"
WINDOW_SIZE = "1280x800"
WINDOW_MIN_WIDTH = 1024
WINDOW_MIN_HEIGHT = 680
