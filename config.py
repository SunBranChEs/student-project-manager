"""项目路径和窗口外观的统一配置。"""

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
DATABASE_PATH = DATA_DIR / "student_projects.db"
SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"

WINDOW_TITLE = "学生项目管理系统"
WINDOW_SIZE = "1280x800"
WINDOW_MIN_WIDTH = 1024
WINDOW_MIN_HEIGHT = 680
