"""业务表单使用的输入校验函数。"""

from datetime import datetime
from typing import Mapping
# 只从 typing 导入 Mapping，用来提示参数是“可以按键取值、像字典一样”的映射对象。


def validate_student(student_data: Mapping[str, object]) -> dict[str, str | None]:
    # 函数签名：student_data 是字段映射；-> dict[str, str | None] 表示返回字典，值要么是字符串、要么是 None。
    """校验学生必填项和基础邮箱格式，返回清理后的字段。"""
    student_id = _clean_required(student_data.get("student_id"), "学号")
    name = _clean_required(student_data.get("name"), "姓名")
    class_name = _clean_optional(student_data.get("class_name"))
    email = _clean_optional(student_data.get("email"))
    phone = _clean_optional(student_data.get("phone"))

    if email is not None:
        # 邮箱不是 None 才继续做格式检查；None 在这里表示“没填这一项”。
        if any(character.isspace() for character in email):
            # any(...) 里是生成器表达式：逐个取邮箱里的字符，检查是否有空白；找到任意一个就为 True，然后报错。
            raise ValueError("电子邮箱中不能包含空格。")
        parts = email.split("@")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            # or 只要任一条件成立就为真：不是恰好一个 @（不等于 2 段），或者 @ 前后为空，都算格式不对。
            raise ValueError("电子邮箱格式不正确，请输入类似 name@example.com 的地址。")

    return {
        "student_id": student_id,
        "name": name,
        "class_name": class_name,
        "email": email,
        "phone": phone,
    }


def validate_project(project_data: Mapping[str, object]) -> dict[str, object]:
    # 项目校验的返回值是 dict[str, object]，表示“字段名到任意值”的字典。
    """校验项目名称、名额和可选日期，返回清理后的字段。"""
    title = _clean_required(project_data.get("title"), "项目名称")
    description = _clean_optional(project_data.get("description"))
    teacher = _clean_optional(project_data.get("teacher"))
    deadline = _clean_optional(project_data.get("deadline"))
    capacity_text = _clean_required(project_data.get("capacity"), "项目名额")

    try:
        capacity = int(capacity_text)
    except ValueError as error:
        # except ValueError as error 接住 int(...) 的转换异常，再用 raise ... from error 换成更易懂的提示。
        raise ValueError("项目名额必须是正整数。") from error
    if capacity <= 0 or str(capacity) != capacity_text:
        raise ValueError("项目名额必须是正整数。")

    if deadline is not None:
        try:
            datetime.strptime(deadline, "%Y-%m-%d")
            # strptime 按格式解析日期：%Y 是四位年、%m 是月、%d 是日；格式或日期不合法会抛出 ValueError。
        except ValueError as error:
            raise ValueError("截止日期格式不正确，请使用 YYYY-MM-DD。") from error

    return {
        "title": title,
        "description": description,
        "teacher": teacher,
        "deadline": deadline,
        "capacity": capacity,
    }


def _clean_required(value: object, field_name: str) -> str:
    """清理必填文本，空值时给出具体字段提示。"""
    text = "" if value is None else str(value).strip()
    # 条件表达式：value 是 None 就用空字符串，否则 str(value) 转成文本再 strip() 去首尾空格。
    if not text:
        # 空字符串在 if 里当 False，not text 就是 True，所以没填必填项时会主动报错。
        raise ValueError(f"{field_name}不能为空。")
    return text


def _clean_optional(value: object) -> str | None:
    """清理可选文本，将空白内容统一转换为 None。"""
    text = "" if value is None else str(value).strip()
    return text or None
    # text or None：text 非空就得到 text，空字符串则会取后面的 None，把可选字段的空内容统一成 None。
