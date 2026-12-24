"""项目管理的查询、校验和增删改业务。"""

import sqlite3
#直接调用这个模块
from typing import Any, Mapping

from database.repository import execute_write, fetch_all
from utils.validators import validate_project


def add_project(
    connection: sqlite3.Connection,
    project_data: Mapping[str, object],
) -> int:
    # add_project 的返回值提示为 int：新增成功会返回数据库自动生成的项目编号。
    """校验并新增项目，返回数据库生成的项目编号。"""
    cleaned = validate_project(project_data)
    try:
        cursor = connection.execute(
            """
            INSERT INTO projects (title, description, teacher, deadline, capacity)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                cleaned["title"],
                cleaned["description"],
                cleaned["teacher"],
                cleaned["deadline"],
                cleaned["capacity"],
            ),
        )
        connection.commit()
        return int(cursor.lastrowid)
        # lastrowid 是刚才 INSERT 生成的自增编号，int(...) 把它转成整数后返回。
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("项目信息不符合数据库约束，请检查输入。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def update_project(
    connection: sqlite3.Connection,
    project_id: int,
    changes: Mapping[str, object],
) -> bool:
    # update_project 的返回值提示是 bool：改成功返回 True；有问题则 raise 异常。
    """更新指定项目，新名额不得小于当前已选人数。"""
    current = get_project(connection, project_id)
    if current is None:
        raise ValueError("没有找到要修改的项目。")

    allowed_fields = {"title", "description", "teacher", "deadline", "capacity"}
    if set(changes) - allowed_fields:
        # set(changes) 取出“要修改的字段名”组成集合；减号 - 求差集，剩下不在 allowed_fields 里的字段，就说明有不允许修改的项。
        raise ValueError("修改内容中包含不允许更改的字段。")
    merged: dict[str, object] = dict(current)
    merged.update(changes)
    # merged 已带类型提示 dict[str, object]；dict(current) 先复制原数据，update(changes) 再把修改的字段覆盖进去。
    cleaned = validate_project(merged)

    selected_count = count_project_members(connection, project_id)
    new_capacity = int(cleaned["capacity"])
    if new_capacity < selected_count:
        raise ValueError(
            f"新名额不能小于当前已选人数 {selected_count}。"
            "如需缩减名额，请先移除部分选题关系。"
        )

    try:
        affected = execute_write(
            connection,
            """
            UPDATE projects
            SET title = ?, description = ?, teacher = ?, deadline = ?, capacity = ?
            WHERE project_id = ?
            """,
            (
                cleaned["title"],
                cleaned["description"],
                cleaned["teacher"],
                cleaned["deadline"],
                cleaned["capacity"],
                project_id,
            ),
        )
        if affected != 1:
            connection.rollback()
            raise ValueError("项目信息没有被修改，请刷新后重试。")
        connection.commit()
        return True
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("修改后的项目信息不符合数据库约束。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def delete_project(connection: sqlite3.Connection, project_id: int) -> bool:
    """删除无关联记录的项目；有关联时安全拒绝。"""
    if get_project(connection, project_id) is None:
        raise ValueError("没有找到要删除的项目。")

    counts = _association_counts(connection, project_id)
    if any(counts.values()):
        # counts 是字典型计数；.values() 取出所有数量，any(...) 只要有一个不是 0 就返回 True，说明有关联数据，不能删除。
        details = []
        if counts["enrollments"]:
            details.append(f"选题 {counts['enrollments']} 条")
        if counts["tasks"]:
            details.append(f"任务 {counts['tasks']} 条")
        if counts["grades"]:
            details.append(f"成绩 {counts['grades']} 条")
        message = (
            "该项目存在关联数据（" + "、".join(details) + "），"
            "为保护关联数据，不能直接删除。请先处理相关选题、任务或成绩记录。"
        )
        if counts["enrollments"]:
            message += "如需移除学生，请到选题管理选中对应记录，点击“移除选题”。"
        raise ValueError(message)

    try:
        affected = execute_write(
            connection,
            "DELETE FROM projects WHERE project_id = ?",
            (project_id,),
        )
        if affected != 1:
            connection.rollback()
            raise ValueError("项目没有被删除，请刷新后重试。")
        connection.commit()
        return True
    except sqlite3.IntegrityError as error:
        connection.rollback()
        raise ValueError("该项目仍被其他数据使用，暂时不能删除。") from error
    except sqlite3.Error:
        connection.rollback()
        raise


def find_projects(
    connection: sqlite3.Connection,
    field: str | None = None,
    value: str = "",
) -> list[dict[str, Any]]:
    #返回一个列表，里面装的是“字符串键 → 任意类型值”的字典
    #Any：任意类型，来自 typing。
    #dict[str, Any]：一个字典，键是字符串 str，值可以是任意类型 Any。
    #list[...]：一个列表，列表里的每个元素都是上面这种字典。
    """列出全部项目，或按项目名称、指导教师精确筛选。"""
    normalized_value = value.strip()
    base_sql = """
        SELECT p.project_id, p.title, p.description, p.teacher, p.deadline,
               p.capacity, COUNT(e.student_id) AS selected_count
        FROM projects AS p
        LEFT JOIN enrollments AS e ON e.project_id = p.project_id
    """
    if field is None and not normalized_value:
    #not normalized_value：去空格后是空字符串，也就是没有输入查询内容。
    #既没选筛选字段，也没输入内容时，返回所有项目。
        return fetch_all(
            connection,
            base_sql + " GROUP BY p.project_id ORDER BY p.project_id",
        )
    if not normalized_value:
        raise ValueError("请输入要查询的内容。")
    if field == "title":
        condition = " WHERE p.title = ?"
    elif field == "teacher":
        condition = " WHERE p.teacher = ?"
    else:
        raise ValueError("查询方式只能选择项目名称或指导教师。")
    return fetch_all(
        connection,
        base_sql + condition + " GROUP BY p.project_id ORDER BY p.project_id",
        (normalized_value,),
    )


def get_project(
    connection: sqlite3.Connection,
    project_id: int,
) -> dict[str, Any] | None:
    # get_project 的返回类型是“项目字典 或 None”：查到给字典，查不到给 None，调用处必须判断。
    """按编号读取一个项目，不存在时返回 None。"""
    rows = fetch_all(
        connection,
        """
        SELECT project_id, title, description, teacher, deadline, capacity
        FROM projects WHERE project_id = ?
        """,
        (project_id,),
        #单元组
    )
    return rows[0] if rows else None
    # 条件表达式：rows 有查询结果就取第一条字典，没有结果就返回 None。


def count_project_members(connection: sqlite3.Connection, project_id: int) -> int:
    #箭头-> 后面写的 int 表示：这个函数应该返回整数。
    #箭头表示它只是给读代码的人和 IDE 看的说明；不会自动把返回值转成 int。
    #Python 运行时一般不会因为这个提示就不允许返回别的类型。
    #其实这句话在 enrollments（选题关系表）里数一数有多少条记录的 project_id 等于传入的编号。
    #COUNT(*) 返回数量，[0] 取出查询结果的第一行，最后把 member_count 转成整数返回。
    #如果没人选这个项目，就返回 0。
    """返回项目当前选题人数。"""
    row = fetch_all(
        connection,
        "SELECT COUNT(*) AS member_count FROM enrollments WHERE project_id = ?",
        (project_id,),
    )[0]
    #这个不是代表列表0，而是读取列表中第一个元素，因为下标从零开始
    return int(row["member_count"])


def _association_counts(
    connection: sqlite3.Connection,
    project_id: int,
) -> dict[str, int]:
    # 返回类型 dict[str, int]：一个字典里装三个整数计数，键分别是 enrollments、tasks、grades。
    """统计项目在选题、任务和成绩中的关联数量。"""
    row = fetch_all(
        connection,
        """
        SELECT
            (SELECT COUNT(*) FROM enrollments WHERE project_id = ?) AS enrollments,
            (SELECT COUNT(*) FROM tasks WHERE project_id = ?) AS tasks,
            (SELECT COUNT(*) FROM grades WHERE project_id = ?) AS grades
        """,
        (project_id, project_id, project_id),
        # 这条 SQL 有三个 ?，所以传一个含三个 project_id 的元组，按从左到右的顺序分别填进去。
    )[0]
    return {name: int(row[name]) for name in ("enrollments", "tasks", "grades")}
# 字典推导式：{键: 值 for 变量 in 可迭代对象}，用一行生成一个新字典。
    # name 依次取元组 ("enrollments", "tasks", "grades") 里的字符串。
    # row[name] 是用 name 当前的字符串作键取字典的值，int(...) 把值转成整数。
    # 等价于：
    # result = {}
    # for name in ("enrollments", "tasks", "grades"):
    #     result[name] = int(row[name])
    # return result
