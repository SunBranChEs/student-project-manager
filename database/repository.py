"""通用的参数化 SQLite 读写函数。"""

import sqlite3
from collections.abc import Sequence
from typing import Any
# 从 typing 导入类型提示里用的名字：Sequence 表示一排可遍历的值，Any 表示什么类型都可以。


def fetch_all(
    connection: sqlite3.Connection,
    sql: str,
    params: Sequence[object] = (),
) -> list[dict[str, Any]]:
    # 这是函数签名：参数类型和 -> 后面的返回值类型都是提示，表示最终会给出一列字典。
    """执行参数化查询，并把所有结果转换为普通字典列表。"""
    cursor = connection.execute(sql, params)
    # execute(...) 把 SQL 交给 SQLite 执行，返回 cursor；SQL 里的 ? 会按顺序用 params 里的值替换。
    return [dict(row) for row in cursor.fetchall()]
# 1..for in 和那个for i in range()一样的主要是让row从in后面的cursor里面遍历


def execute_write(
    connection: sqlite3.Connection,
    sql: str,
    params: Sequence[object] = (),
) -> int:
    # 写操作的返回值提示为 int：返回的是受影响的记录条数，比如成功插入一行就是 1。
    """执行一条参数化写入语句，返回受影响的记录数。"""
    cursor = connection.execute(sql, params)
    return cursor.rowcount
    # rowcount 是上一条写语句实际影响的行数。
