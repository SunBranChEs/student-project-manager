"""学生选题和教师分配共用的业务规则。"""

import sqlite3
from datetime import datetime

from database.repository import execute_write, fetch_all


def enroll_student(
    connection: sqlite3.Connection,
    student_id: str,
    project_id: int,
    role: str = "member",
    source: str = "student",
) -> bool:
    # -> bool 是返回值类型提示：这个函数成功时返回布尔值 True；即使返回 False 也不会被强制转换。
    """检查存在性、同项目防重和名额后建立一条选题关系。

    选题关系是多对多关系：同一名学生可以参加多个不同项目，但在同一个
    项目中只能有一条记录。名额检查与写入放在同一个写事务中。
    """
    normalized_student_id = student_id.strip()
    normalized_role = role.strip() or "member"
    if not normalized_student_id:
        raise ValueError("请选择学生。")
    # 11..如果不满足上述条件，则主动报错下一行的内容
    if source not in {"student", "teacher"}:
        raise ValueError("选题入口不正确。")

    try:
        connection.execute("BEGIN IMMEDIATE")
        student = connection.execute(
            "SELECT name FROM students WHERE student_id = ?",
            (normalized_student_id,),
            # 单元素元组末尾的逗号不能少；SQL 里这个 ? 就用元组里的学生学号来填。
        ).fetchone()
        if student is None:
            # 11..这个if的意思是如果student的值为空或未设置，那么执行下面的主动报错
            raise ValueError("所选学生不存在，请刷新后重试。")
        # 11..bool(None)是false

        project = connection.execute(
            "SELECT title, capacity FROM projects WHERE project_id = ?",
            (project_id,),
        ).fetchone()
        if project is None:
            raise ValueError("所选项目不存在，请刷新后重试。")

        duplicate = connection.execute(
            """
            SELECT 1 FROM enrollments
            WHERE student_id = ? AND project_id = ?
            """,
            (normalized_student_id, project_id),
        ).fetchone()
        if duplicate is not None:
            raise ValueError("该学生已经参加此项目，不能重复选题。")

        current_count = connection.execute(
            "SELECT COUNT(*) FROM enrollments WHERE project_id = ?",
            (project_id,),
        ).fetchone()[0]
        if int(current_count) >= int(project["capacity"]):
            # >= 是“大于或等于”；把人数和名额都 int 后再比较，人数达到名额就报错。
            raise ValueError("该项目名额已满，不能继续添加学生。")

        execute_write(
            connection,
            """
            INSERT INTO enrollments (student_id, project_id, role, joined_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                normalized_student_id,
                project_id,
                normalized_role,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        # 11..这里的"%Y-%m-%d %H:%M:%S"意思是说x年x月x日x时x分x秒
        # 11..这里的每一个%Y这属于一个占位符，
        # 意思就是说strftime会把时间对应的部分导入进去
        connection.commit()
        return True
    except ValueError:
        connection.rollback()
        raise
    except sqlite3.IntegrityError as error:
        # 11..意思是说把sqlite3这个异常对象赋值给error
        connection.rollback()
        raise ValueError("选题数据重复或关联对象不存在，请刷新后重试。") from error
        # raise ... from error：在抛出新异常时保留原始异常 error，排查问题时能看到两层原因。
    except sqlite3.Error:
        connection.rollback()
        # 11..前面有一个大的try,意思是说他先try,如果try里面出错了，就捕获错误，
        # 然后就执行except里面的代码，避免程序崩溃
        raise


def list_enrollments(
    connection: sqlite3.Connection,
    project_id: int | None = None,
) -> list[dict[str, object]]:
    # 这个查询返回“字典列表”：每条选题关系对应一个字典；列表里的值类型是 object，表示不限。
    """列出选题关系，可按项目编号筛选。"""
    sql = """
        SELECT e.project_id, p.title AS project_title, e.student_id,
               s.name AS student_name, e.role, e.joined_at
        FROM enrollments AS e
        JOIN students AS s ON s.student_id = e.student_id
        JOIN projects AS p ON p.project_id = e.project_id
    """
    params: tuple[object, ...] = ()
    if project_id is not None:
        sql += " WHERE e.project_id = ?"
        params = (project_id,)
    sql += " ORDER BY e.project_id, e.student_id"
    return fetch_all(connection, sql, params)


def remove_enrollment(
    connection: sqlite3.Connection,
    student_id: str,
    project_id: int,
) -> bool:
    # 移除选题也返回 bool：删除成功是 True；相关参数的类型写法与前面一样。
    """移除一名学生与一个项目的选题关系，保留双方基础资料。"""
    normalized_student_id = student_id.strip()
    if not normalized_student_id:
        raise ValueError("请选择要移除的学生。")

    try:
        connection.execute("BEGIN IMMEDIATE")
        affected = execute_write(
            connection,
            "DELETE FROM enrollments WHERE student_id = ? AND project_id = ?",
            (normalized_student_id, project_id),
        )
        if affected != 1:
            raise ValueError("这条选题关系已不存在，请刷新后重试。")
        connection.commit()
        return True
    except (ValueError, sqlite3.Error):
        # except 后面用括号放多个异常：ValueError 或 sqlite3.Error 出现任意一个都会进入这里，先回滚再抛出。
        connection.rollback()
        raise


def get_project_capacity_status(
    connection: sqlite3.Connection,
    project_id: int,
) -> dict[str, object] | None:
    # 返回类型 dict[str, object] | None：查到就返回一个字典，查不到就是 None；竖线表示“或”。
    """读取项目名称、当前人数和名额。"""
    rows = fetch_all(
        connection,
        """
        SELECT p.project_id, p.title, p.capacity,
               COUNT(e.student_id) AS selected_count
        FROM projects AS p
        LEFT JOIN enrollments AS e ON e.project_id = p.project_id
        WHERE p.project_id = ?
        GROUP BY p.project_id
        """,
        (project_id,),
    )
    return rows[0] if rows else None
    # 条件表达式：rows 拿到数据就取第一条 rows[0]，否则取 None。
