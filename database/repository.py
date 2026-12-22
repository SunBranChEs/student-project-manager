"""通用的参数化 SQLite 读写函数。"""

import sqlite3
from collections.abc import Sequence
from typing import Any


def fetch_all(
    connection: sqlite3.Connection,
    sql: str,
    params: Sequence[object] = (),
) -> list[dict[str, Any]]:
    """执行参数化查询，并把所有结果转换为普通字典列表。"""
    cursor = connection.execute(sql, params)
    return [dict(row) for row in cursor.fetchall()]


def execute_write(
    connection: sqlite3.Connection,
    sql: str,
    params: Sequence[object] = (),
) -> int:
    """执行一条参数化写入语句，返回受影响的记录数。"""
    cursor = connection.execute(sql, params)
    return cursor.rowcount
