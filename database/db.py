"""数据库连接与幂等初始化。"""

import sqlite3
from pathlib import Path

from config import DATABASE_PATH, SCHEMA_PATH


def get_connection(db_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    """打开数据库连接，并为该连接启用外键约束。"""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(db_path))
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection
    except Exception:
        connection.close()
        raise


def init_db(connection: sqlite3.Connection) -> None:
    """按建表脚本创建尚不存在的五类数据表，不删除已有数据。"""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    connection.executescript(schema)
    connection.commit()
