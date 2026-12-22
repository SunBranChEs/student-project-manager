"""业务表单使用的输入校验函数。"""

from datetime import datetime
from typing import Mapping


def validate_student(student_data: Mapping[str, object]) -> dict[str, str | None]:
    """校验学生必填项和基础邮箱格式，返回清理后的字段。"""
    student_id = _clean_required(student_data.get("student_id"), "学号")
    name = _clean_required(student_data.get("name"), "姓名")
    class_name = _clean_optional(student_data.get("class_name"))
    email = _clean_optional(student_data.get("email"))
    phone = _clean_optional(student_data.get("phone"))

    if email is not None:
        if any(character.isspace() for character in email):
            raise ValueError("电子邮箱中不能包含空格。")
        parts = email.split("@")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            raise ValueError("电子邮箱格式不正确，请输入类似 name@example.com 的地址。")

    return {
        "student_id": student_id,
        "name": name,
        "class_name": class_name,
        "email": email,
        "phone": phone,
    }


def validate_project(project_data: Mapping[str, object]) -> dict[str, object]:
    """校验项目名称、名额和可选日期，返回清理后的字段。"""
    title = _clean_required(project_data.get("title"), "项目名称")
    description = _clean_optional(project_data.get("description"))
    teacher = _clean_optional(project_data.get("teacher"))
    deadline = _clean_optional(project_data.get("deadline"))
    capacity_text = _clean_required(project_data.get("capacity"), "项目名额")

    try:
        capacity = int(capacity_text)
    except ValueError as error:
        raise ValueError("项目名额必须是正整数。") from error
    if capacity <= 0 or str(capacity) != capacity_text:
        raise ValueError("项目名额必须是正整数。")

    if deadline is not None:
        try:
            datetime.strptime(deadline, "%Y-%m-%d")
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
    if not text:
        raise ValueError(f"{field_name}不能为空。")
    return text


def _clean_optional(value: object) -> str | None:
    """清理可选文本，将空白内容统一转换为 None。"""
    text = "" if value is None else str(value).strip()
    return text or None
