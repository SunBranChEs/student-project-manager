"""数据库连接与幂等初始化。"""

import sqlite3
from pathlib import Path

from config import DATABASE_PATH, SCHEMA_PATH
# 11..from import 意思是从config里面调用DATABASE_PATH, SCHEMA_PATH函数
# 11..form A import B 意思是从A中把B调用出来

def get_connection(db_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    # 定义一个打开数据库的函数：db_path 有默认值，可以不传；-> sqlite3.Connection 表示返回的是数据库连接对象。
    """打开数据库连接，并为该连接启用外键约束。"""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # db_path 是 Path 路径对象；.parent.mkdir(...) 先保证数据库所在的文件夹存在，exist_ok=True 表示目录已经存在也不报错。
    connection = sqlite3.connect(str(db_path))
    # sqlite3.connect(...) 真正打开（或新建）数据库文件；str(db_path) 把路径对象转成字符串。
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection
    except Exception:
        # except Exception 接住这一段里的普通异常；先关掉连接，再用下一行 raise 把错误继续往外抛。
        connection.close()
        raise


def init_db(connection: sqlite3.Connection) -> None:
    # 建表函数 init_db 接收连接对象；-> None 表示它只做初始化，不返回结果。
    """按建表脚本创建尚不存在的五类数据表，不删除已有数据。"""
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    connection.executescript(schema)
    connection.commit()
    # commit() 提交事务，让上面的建表操作真正保存到数据库。
